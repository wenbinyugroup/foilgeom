from pathlib import Path

import numpy as np
import pytest
from numpy.testing import assert_allclose

from foilgeom import Airfoil, GeometryError, Surface, read_airfoil

FIXTURES = Path(__file__).parent / "fixtures" / "airfoil"
AIRFOIL_FIXTURES = sorted(FIXTURES.glob("*/*.dat"))


def test_normalize_sets_chord_frame_and_preserves_open_trailing_edge() -> None:
    upper_points = np.array([[2.0, 3.0], [3.0, 4.0], [4.0, 5.1]])
    lower_points = np.array([[2.0, 3.0], [3.1, 3.0], [4.0, 4.9]])
    airfoil = Airfoil(
        upper=Surface(upper_points, name="upper"),
        lower=Surface(lower_points, name="lower"),
    )

    normalized = airfoil.normalize()

    assert_allclose(normalized.leading_edge, [0.0, 0.0], atol=1e-12)
    assert_allclose(normalized.trailing_edge, [1.0, 0.0], atol=1e-12)
    assert normalized.trailing_edge_gap > 0.0
    assert_allclose(airfoil.upper.points, upper_points)
    assert_allclose(airfoil.lower.points, lower_points)


def test_normalize_refines_leading_edge_between_contour_samples() -> None:
    airfoil = Airfoil(
        upper=Surface(
            [[0.01, 0.1], [0.09, 0.3], [0.36, 0.6], [1.0, 0.0]],
            name="upper",
        ),
        lower=Surface(
            [
                [0.01, -0.1],
                [0.09, -0.3],
                [0.36, -0.6],
                [1.0, 0.0],
            ],
            name="lower",
        ),
    )

    normalized = airfoil.normalize()

    continuous_le = np.asarray(normalized.metadata["continuous_leading_edge"])
    assert continuous_le[0] < 0.01
    assert -0.1 < continuous_le[1] < 0.1
    assert_allclose(normalized.upper.leading_edge, normalized.lower.leading_edge)


def test_normalize_is_invariant_to_translation_rotation_and_uniform_scale() -> None:
    upper = np.array([[0.0, 0.0], [0.3, 0.12], [0.7, 0.08], [1.0, 0.01]])
    lower = np.array([[0.0, 0.0], [0.3, -0.08], [0.7, -0.05], [1.0, -0.01]])
    baseline = Airfoil(
        upper=Surface(upper, name="upper"),
        lower=Surface(lower, name="lower"),
    ).normalize()
    angle = np.deg2rad(71.0)
    rotation = np.array(
        [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
    )
    offset = np.array([3.2, -4.7])

    transformed = Airfoil(
        upper=Surface(2.4 * (upper @ rotation.T) + offset, name="upper"),
        lower=Surface(2.4 * (lower @ rotation.T) + offset, name="lower"),
    ).normalize()

    assert_allclose(transformed.upper.points, baseline.upper.points, atol=1e-10)
    assert_allclose(transformed.lower.points, baseline.lower.points, atol=1e-10)


def test_normalize_rejects_zero_discrete_chord() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [1.0, 0.0]], name="upper"),
        lower=Surface([[0.0, 0.0], [-1.0, 0.0]], name="lower"),
    )

    with pytest.raises(GeometryError, match="chord"):
        airfoil.normalize()


@pytest.mark.parametrize(
    "path",
    AIRFOIL_FIXTURES,
    ids=lambda path: f"{path.parent.name}-{path.stem}",
)
def test_read_airfoil_normalize_end_to_end(path: Path) -> None:
    airfoil = read_airfoil(path)

    normalized = airfoil.normalize()

    assert_allclose(normalized.upper.leading_edge, [0.0, 0.0], atol=1e-12)
    assert_allclose(normalized.lower.leading_edge, [0.0, 0.0], atol=1e-12)
    assert_allclose(normalized.trailing_edge, [1.0, 0.0], atol=1e-12)


def test_normalize_does_not_repeat_a_leading_edge_that_is_in_the_file() -> None:
    airfoil = read_airfoil(FIXTURES / "selig" / "rae101.dat")

    # Rounding decides on which side of the file's point the optimizer ends, and
    # differs between machines. Many rotations cover both sides on any of them.
    for angle in range(0, 360, 5):
        normalized = airfoil.rotate(angle, degrees=True).normalize()
        assert len(normalized.upper.points) == len(airfoil.upper.points)
        assert len(normalized.lower.points) == len(airfoil.lower.points)
