from pathlib import Path

import numpy as np
import pytest
from numpy.testing import assert_allclose

from foilgeom import Airfoil, GeometryError, Surface

FIXTURES = Path(__file__).parent / "fixtures" / "airfoil"
AIRFOIL_FIXTURES = sorted(FIXTURES.glob("*/*.dat"))


def _airfoil() -> Airfoil:
    upper = np.array([[0.0, 0.0], [0.4, 0.12], [1.0, 0.02]])
    lower = np.array([[0.0, 0.0], [0.4, -0.08], [1.0, -0.01]])
    raw = np.vstack((upper[::-1], lower[1:]))
    return Airfoil(
        upper=Surface(upper, name="upper"),
        lower=Surface(lower, name="lower"),
        raw_points=raw,
    )


def test_transform_applies_affine_map_immutably_and_clears_raw_points() -> None:
    airfoil = _airfoil()
    matrix = np.array([[2.0, 0.5], [-0.25, 1.5]])
    offset = np.array([3.0, -2.0])

    transformed = airfoil.transform(matrix, offset)

    assert transformed is not airfoil
    assert_allclose(transformed.upper.points, airfoil.upper.points @ matrix.T + offset)
    assert_allclose(transformed.lower.points, airfoil.lower.points @ matrix.T + offset)
    assert transformed.raw_points is None
    assert_allclose(airfoil.leading_edge, [0.0, 0.0])


def test_translate_offsets_all_coordinates() -> None:
    airfoil = _airfoil()
    offset = np.array([-1.5, 2.25])

    translated = airfoil.translate(offset)

    assert_allclose(translated.upper.points, airfoil.upper.points + offset)
    assert_allclose(translated.lower.points, airfoil.lower.points + offset)
    assert translated.raw_points is None


def test_rotate_degrees_defaults_to_leading_edge_origin() -> None:
    airfoil = _airfoil().translate([2.0, 3.0])
    rotation = np.array([[0.0, -1.0], [1.0, 0.0]])
    origin = airfoil.leading_edge

    rotated = airfoil.rotate(90.0, degrees=True)

    expected = (airfoil.upper.points - origin) @ rotation.T + origin
    assert_allclose(rotated.upper.points, expected, atol=1e-15)
    assert_allclose(rotated.leading_edge, origin, atol=1e-15)


def test_scale_accepts_nonuniform_factor_and_trailing_edge_origin() -> None:
    airfoil = _airfoil()
    factors = np.array([2.0, 0.5])
    origin = airfoil.trailing_edge

    scaled = airfoil.scale(factors, origin="trailing_edge")

    expected = (airfoil.upper.points - origin) * factors + origin
    assert_allclose(scaled.upper.points, expected)
    assert_allclose(scaled.trailing_edge, origin)


def test_mirror_about_chord_reflects_and_swaps_surface_roles() -> None:
    airfoil = _airfoil().rotate(31.0, degrees=True).translate([2.0, -3.0])
    chord_direction = (
        airfoil.trailing_edge - airfoil.leading_edge
    ) / airfoil.chord_length
    reflection = 2.0 * np.outer(chord_direction, chord_direction) - np.eye(2)
    origin = airfoil.leading_edge

    mirrored = airfoil.mirror(axis="chord")

    expected_upper = (airfoil.lower.points - origin) @ reflection.T + origin
    expected_lower = (airfoil.upper.points - origin) @ reflection.T + origin
    assert_allclose(mirrored.upper.points, expected_upper)
    assert_allclose(mirrored.lower.points, expected_lower)
    assert mirrored.upper.name == "upper"
    assert mirrored.lower.name == "lower"


def test_similarity_transform_does_not_change_normalized_geometry() -> None:
    airfoil = _airfoil()

    baseline = airfoil.normalize()
    transformed = (
        airfoil.rotate(0.73, origin=[0.2, -0.4])
        .translate([3.0, -2.0])
        .scale(2.7)
        .normalize()
    )

    assert_allclose(transformed.upper.points, baseline.upper.points, atol=1e-10)
    assert_allclose(transformed.lower.points, baseline.lower.points, atol=1e-10)


@pytest.mark.parametrize(
    ("matrix", "offset", "message"),
    [
        (np.eye(3), [0.0, 0.0], r"matrix.*\(2, 2\)"),
        (np.eye(2), [0.0, 0.0, 0.0], r"offset.*\(2,\)"),
        ([[1.0, 0.0], [0.0, np.nan]], [0.0, 0.0], "finite"),
        ([[1.0, 0.0], [0.0, 0.0]], [0.0, 0.0], "invertible"),
    ],
)
def test_transform_rejects_invalid_affine_parameters(
    matrix: object,
    offset: object,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        _airfoil().transform(matrix, offset)  # type: ignore[arg-type]


def test_transform_helpers_reject_invalid_parameters() -> None:
    airfoil = _airfoil()

    with pytest.raises(ValueError):
        airfoil.translate([1.0])
    with pytest.raises(ValueError):
        airfoil.rotate(np.nan)
    with pytest.raises(ValueError):
        airfoil.rotate(0.5, origin="center")  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        airfoil.scale(0.0)
    with pytest.raises(ValueError):
        airfoil.scale([-1.0, 1.0])
    with pytest.raises(ValueError):
        airfoil.scale([1.0])
    with pytest.raises(ValueError):
        airfoil.mirror(axis="x")  # type: ignore[arg-type]


def test_chord_mirror_rejects_zero_length_chord_as_geometry_error() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [1.0, 0.0]], name="upper"),
        lower=Surface([[0.0, 0.0], [-1.0, 0.0]], name="lower"),
    )

    with pytest.raises(GeometryError, match="chord"):
        airfoil.mirror()


def test_mirroring_twice_restores_geometry() -> None:
    airfoil = _airfoil().rotate(-17.0, degrees=True).translate([1.2, 0.7])

    restored = airfoil.mirror().mirror()

    assert_allclose(restored.upper.points, airfoil.upper.points, atol=1e-15)
    assert_allclose(restored.lower.points, airfoil.lower.points, atol=1e-15)
    assert restored.raw_points is None


@pytest.mark.parametrize(
    "path",
    AIRFOIL_FIXTURES,
    ids=lambda path: f"{path.parent.name}-{path.stem}",
)
def test_read_transform_normalize_real_airfoil_end_to_end(path: Path) -> None:
    airfoil = Airfoil.read(path)
    baseline = airfoil.normalize()

    transformed = (
        airfoil.rotate(43.0, degrees=True).translate([1.7, -2.4]).scale(1.8).normalize()
    )

    assert_allclose(transformed.upper.points, baseline.upper.points, atol=1e-9)
    assert_allclose(transformed.lower.points, baseline.lower.points, atol=1e-9)
