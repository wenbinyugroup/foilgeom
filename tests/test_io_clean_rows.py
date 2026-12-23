import pytest
from numpy.testing import assert_allclose

from foilgeom import AirfoilFormatError
from foilgeom.io import ParseMetadata, parse_numeric_rows


def test_parse_numeric_rows_returns_coordinates_and_metadata() -> None:
    points, metadata = parse_numeric_rows(["1.0 0.0", "0.5 0.125"])

    assert_allclose(points, [[1.0, 0.0], [0.5, 0.125]])
    assert metadata == ParseMetadata(
        total_lines=2,
        parsed_lines=2,
        ignored_lines=0,
        removed_duplicates=0,
    )


def test_parse_numeric_rows_ignores_non_data_lines_and_uses_parseable_values() -> None:
    points, metadata = parse_numeric_rows(
        [
            "NACA 0012",
            "",
            "station 1.0 0.0 trailing text",
            "0.5 value 0.125 extra",
        ]
    )

    assert_allclose(points, [[1.0, 0.0], [0.5, 0.125]])
    assert metadata.parsed_lines == 2
    assert metadata.ignored_lines == 2


@pytest.mark.parametrize(
    "title",
    [
        "BOEING 707 .08 SPAN AIRFOIL",
        "BW 05 02 09",
        "Eiffel 10 (Wright) - 1903 Wright Flyer airfoil",
        "RAF 6 AIRFOIL, 12%, LE rad. 0.012, TE rad. 0.0092",
    ],
)
def test_parse_numeric_rows_does_not_read_numbers_in_the_title(title: str) -> None:
    points, metadata = parse_numeric_rows(["", title, "1.0 0.0", "0.5 0.125"])

    assert_allclose(points, [[1.0, 0.0], [0.5, 0.125]])
    assert metadata.parsed_lines == 2
    assert metadata.ignored_lines == 2


def test_parse_numeric_rows_ignores_columns_after_the_first_two_values() -> None:
    points, _ = parse_numeric_rows(["1.0 0.0 99.0", "0.5 0.125 -99.0"])

    assert_allclose(points, [[1.0, 0.0], [0.5, 0.125]])


def test_parse_numeric_rows_accepts_supported_syntax_and_strips_comments() -> None:
    points, metadata = parse_numeric_rows(
        [
            "1.0D+00,\t0.0 # upper TE 99 99",
            "5.0d-1, 1.25D-1 ! surface point",
            "0.0 0.0 // leading edge",
        ]
    )

    assert_allclose(points, [[1.0, 0.0], [0.5, 0.125], [0.0, 0.0]])
    assert metadata.parsed_lines == 3
    assert metadata.ignored_lines == 0


def test_parse_numeric_rows_removes_only_adjacent_duplicate_points() -> None:
    points, metadata = parse_numeric_rows(["1.0 0.0", "1.0 0.0", "0.5 0.1", "1.0 0.0"])

    assert_allclose(points, [[1.0, 0.0], [0.5, 0.1], [1.0, 0.0]])
    assert metadata.parsed_lines == 4
    assert metadata.ignored_lines == 0
    assert metadata.removed_duplicates == 1


@pytest.mark.parametrize("value", ["nan", "inf", "-inf"])
def test_parse_numeric_rows_rejects_non_finite_coordinates(value: str) -> None:
    with pytest.raises(AirfoilFormatError, match="line 2.*finite"):
        parse_numeric_rows(["1.0 0.0", f"0.5 {value}"])


def test_parse_numeric_rows_requires_two_points_after_cleanup() -> None:
    with pytest.raises(AirfoilFormatError, match="at least two.*points"):
        parse_numeric_rows(["airfoil title", "1.0 0.0", "1.0 0.0"])
