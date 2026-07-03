from pathlib import Path

import numpy as np
import pytest
from numpy.testing import assert_allclose

from foilgeom import AirfoilFormatError, GeometryError
from foilgeom.io import parse_numeric_rows, parse_selig_rows

FIXTURES = Path(__file__).parent / "fixtures" / "airfoil" / "selig"
SELIG_FIXTURES = sorted(FIXTURES.glob("*.dat"))


def test_parse_selig_rows_splits_real_contour_into_le_to_te_surfaces() -> None:
    path = FIXTURES / "2032c.dat"
    rows, _ = parse_numeric_rows(path.read_text().splitlines())

    airfoil = parse_selig_rows(rows, name="20-32C")

    assert airfoil.name == "20-32C"
    assert_allclose(airfoil.upper.leading_edge, airfoil.lower.leading_edge)
    assert_allclose(airfoil.upper.trailing_edge, rows[0])
    assert_allclose(airfoil.lower.trailing_edge, rows[-1])
    assert len(airfoil.upper.points) + len(airfoil.lower.points) == len(rows) + 1
    assert_allclose(airfoil.raw_points, rows)
    assert airfoil.metadata["format"] == "selig"


def test_parse_selig_rows_preserves_open_trailing_edge() -> None:
    rows = [
        [1.0, 0.02],
        [0.5, 0.1],
        [0.0, 0.0],
        [0.5, -0.08],
        [1.0, -0.01],
    ]

    airfoil = parse_selig_rows(rows)

    assert_allclose(airfoil.trailing_edge_upper, [1.0, 0.02])
    assert_allclose(airfoil.trailing_edge_lower, [1.0, -0.01])
    assert airfoil.trailing_edge_gap == pytest.approx(0.03)


def test_parse_selig_rows_handles_reversed_contour_order() -> None:
    path = FIXTURES / "2032c.dat"
    rows, _ = parse_numeric_rows(path.read_text().splitlines())
    expected = parse_selig_rows(rows)

    reversed_airfoil = parse_selig_rows(rows[::-1])

    assert_allclose(reversed_airfoil.upper.points, expected.upper.points)
    assert_allclose(reversed_airfoil.lower.points, expected.lower.points)


def test_parse_selig_rows_is_invariant_to_similarity_transform() -> None:
    path = FIXTURES / "2032c.dat"
    rows, _ = parse_numeric_rows(path.read_text().splitlines())
    expected = parse_selig_rows(rows)
    angle = np.deg2rad(67.0)
    rotation = np.array(
        [[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]]
    )
    scale = 2.75
    offset = np.array([4.2, -3.1])
    transformed_rows = scale * (rows @ rotation.T) + offset

    transformed = parse_selig_rows(transformed_rows)

    assert_allclose(
        transformed.upper.points,
        scale * (expected.upper.points @ rotation.T) + offset,
    )
    assert_allclose(
        transformed.lower.points,
        scale * (expected.lower.points @ rotation.T) + offset,
    )


def test_parse_selig_rows_split_is_not_captured_by_one_isolated_outlier() -> None:
    rows = np.array(
        [
            [1.0, 0.01],
            [3.0, 3.0],  # isolated bad sample near the upper TE
            [0.8, 0.05],
            [0.4, 0.12],
            [0.0, 0.0],
            [0.4, -0.08],
            [0.8, -0.04],
            [1.0, -0.01],
        ]
    )

    airfoil = parse_selig_rows(rows)

    assert_allclose(airfoil.leading_edge, [0.0, 0.0])
    assert airfoil.metadata["split_index"] == 4
    assert any("backtracking" in warning for warning in airfoil.metadata["warnings"])


@pytest.mark.parametrize(
    "rows",
    [
        [1.0, 0.0],
        [[1.0, 0.0], [0.5, 0.1], [0.0, 0.0], [1.0, -0.01]],
        [[1.0, 0.0], [0.5, np.nan], [0.0, 0.0], [0.5, -0.1], [1.0, 0.0]],
    ],
)
def test_parse_selig_rows_rejects_malformed_coordinate_arrays(
    rows: list[float] | list[list[float]],
) -> None:
    with pytest.raises(AirfoilFormatError, match=r"Selig.*finite.*\(n, 2\)"):
        parse_selig_rows(rows)


def test_parse_selig_rows_rejects_zero_chord_topology() -> None:
    rows = np.zeros((5, 2))

    with pytest.raises(GeometryError, match="chord"):
        parse_selig_rows(rows)


def test_parse_selig_rows_rejects_endpoints_that_are_not_a_trailing_edge_pair() -> None:
    rows = [
        [1.0, 0.0],
        [0.5, 0.1],
        [0.0, 0.0],
        [0.5, -0.1],
        [0.0, -0.2],
    ]

    with pytest.raises(GeometryError, match="trailing edge"):
        parse_selig_rows(rows)


def test_parse_selig_rows_rejects_indistinguishable_surface_branches() -> None:
    rows = [
        [1.0, 0.0],
        [0.5, 0.0],
        [0.0, 0.0],
        [0.5, 0.0],
        [1.0, 0.0],
    ]

    with pytest.raises(GeometryError, match="distinguish upper and lower"):
        parse_selig_rows(rows)


@pytest.mark.parametrize("path", SELIG_FIXTURES, ids=lambda path: path.stem)
def test_parse_selig_rows_accepts_real_selig_fixtures(path: Path) -> None:
    rows, _ = parse_numeric_rows(path.read_text().splitlines())

    airfoil = parse_selig_rows(rows, name=path.stem)

    assert airfoil.name == path.stem
    assert len(airfoil.upper.points) >= 2
    assert len(airfoil.lower.points) >= 2
    assert_allclose(airfoil.raw_points, rows)
    assert airfoil.metadata["warnings"] == ()
