from pathlib import Path

import numpy as np
import pytest
from numpy.testing import assert_allclose

from foilgeom import (
    Airfoil,
    AirfoilFormatError,
    AmbiguousFormatError,
    read_airfoil,
)
from foilgeom.io import looks_like_lednicer, parse_lednicer_rows

FIXTURES = Path(__file__).parent / "fixtures" / "airfoil"


def test_parse_lednicer_rows_splits_declared_surfaces_and_preserves_raw_points() -> (
    None
):
    rows = np.array(
        [
            [3, 3],
            [0.0, 0.0],
            [0.5, 0.1],
            [1.0, 0.01],
            [0.0, 0.0],
            [0.5, -0.1],
            [1.0, -0.02],
        ]
    )

    airfoil = parse_lednicer_rows(rows, name="example")

    assert airfoil.name == "example"
    assert_allclose(airfoil.upper.points, rows[1:4])
    assert_allclose(airfoil.lower.points, rows[4:])
    assert_allclose(airfoil.raw_points, rows[1:])
    assert airfoil.metadata["format"] == "lednicer"
    assert airfoil.metadata["declared_counts"] == (3, 3)


def test_parse_lednicer_rows_normalizes_independent_surface_directions() -> None:
    rows = [
        [3, 3],
        [1.0, 0.01],
        [0.5, 0.1],
        [0.0, 0.0],
        [0.0, 0.0],
        [0.5, -0.1],
        [1.0, -0.02],
    ]

    airfoil = parse_lednicer_rows(rows)

    assert_allclose(airfoil.upper.leading_edge, [0.0, 0.0])
    assert_allclose(airfoil.lower.leading_edge, [0.0, 0.0])
    assert_allclose(airfoil.upper.trailing_edge, [1.0, 0.01])
    assert_allclose(airfoil.lower.trailing_edge, [1.0, -0.02])


def test_parse_lednicer_rows_removes_adjacent_duplicates_within_each_surface() -> None:
    rows = [
        [4, 4],
        [0.0, 0.0],
        [0.0, 0.0],
        [0.5, 0.1],
        [1.0, 0.0],
        [0.0, 0.0],
        [0.5, -0.1],
        [0.5, -0.1],
        [1.0, 0.0],
    ]

    airfoil = parse_lednicer_rows(rows)

    assert len(airfoil.upper.points) == 3
    assert len(airfoil.lower.points) == 3
    assert airfoil.metadata["removed_duplicates"] == 2


def test_lednicer_detection_requires_counts_to_match_data() -> None:
    assert looks_like_lednicer([[2, 2], [0, 0], [1, 0], [0, 0], [1, 0]])
    assert not looks_like_lednicer([[2, 3], [0, 0], [1, 0], [0, 0], [1, 0]])
    assert not looks_like_lednicer([[1, 0], [0.5, 0.1], [0, 0], [1, 0]])


def test_auto_does_not_misread_integer_selig_coordinate_as_counts(
    tmp_path: Path,
) -> None:
    path = tmp_path / "integer-start.dat"
    path.write_text(
        "2 2\n1 2.1\n0 0\n1 1.9\n2 2\n",
        encoding="utf-8",
    )

    airfoil = read_airfoil(path)

    assert airfoil.metadata["format"] == "selig"


def test_parse_lednicer_lines_accepts_adjacent_count_declarations() -> None:
    lines = [
        "example",
        "3",
        "3",
        "0 0",
        "0.5 0.1",
        "1 0",
        "0 0",
        "0.5 -0.1",
        "1 0",
    ]

    airfoil = parse_lednicer_rows(lines)

    assert len(airfoil.upper.points) == 3
    assert len(airfoil.lower.points) == 3


@pytest.mark.parametrize("fixture", ["e184.dat", "ch10sm.dat"])
def test_read_airfoil_supports_real_lednicer_fixtures(fixture: str) -> None:
    path = FIXTURES / "lednicer" / fixture

    automatic = read_airfoil(path)
    explicit = read_airfoil(path, format="lednicer")

    assert automatic.metadata["format"] == "lednicer"
    assert_allclose(automatic.upper.points, explicit.upper.points)
    assert_allclose(automatic.lower.points, explicit.lower.points)
    assert_allclose(automatic.upper.leading_edge, automatic.lower.leading_edge)


def test_read_airfoil_supports_explicit_and_auto_selig() -> None:
    path = FIXTURES / "selig" / "2032c.dat"

    automatic = read_airfoil(path)
    explicit = Airfoil.read(path, format="selig")

    assert automatic.metadata["format"] == "selig"
    assert_allclose(automatic.upper.points, explicit.upper.points)


def test_read_airfoil_auto_rejects_input_without_reliable_format(
    tmp_path: Path,
) -> None:
    path = tmp_path / "ambiguous.dat"
    path.write_text("airfoil\n3 3\n0 0\n1 0\n", encoding="utf-8")

    with pytest.raises(AmbiguousFormatError, match="format"):
        read_airfoil(path)


def test_explicit_lednicer_reports_mismatched_declaration(tmp_path: Path) -> None:
    path = tmp_path / "bad.dat"
    path.write_text("airfoil\n3 3\n0 0\n1 0\n", encoding="utf-8")

    with pytest.raises(AirfoilFormatError, match="declared point counts"):
        read_airfoil(path, format="lednicer")


def test_read_airfoil_rejects_unknown_format(tmp_path: Path) -> None:
    path = tmp_path / "foil.dat"
    path.write_text("1 0\n0 0\n1 0\n", encoding="utf-8")

    with pytest.raises(ValueError, match="auto.*selig.*lednicer"):
        read_airfoil(path, format="unknown")  # type: ignore[arg-type]


def test_lednicer_title_numbers_are_not_point_counts() -> None:
    # Seven numeric rows follow the title, so "4 3" would also match as counts.
    rows = ["FOIL 4 3", "3 3", "0 0", "0.5 0.1", "1 0", "0 0", "0.5 -0.1", "1 0"]

    airfoil = parse_lednicer_rows(rows)

    assert airfoil.metadata["declared_counts"] == (3, 3)
    assert_allclose(airfoil.upper.points, [[0.0, 0.0], [0.5, 0.1], [1.0, 0.0]])
