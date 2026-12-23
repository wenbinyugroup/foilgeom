"""Text parsing helpers for airfoil coordinate files."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from os import PathLike
from pathlib import Path
from typing import Literal

import numpy as np
from numpy.typing import ArrayLike

from foilgeom.core import Airfoil, PointArray, Surface
from foilgeom.exceptions import AirfoilFormatError, AmbiguousFormatError, GeometryError
from foilgeom.geometry import split_selig_contour

AirfoilFormat = Literal["auto", "selig", "lednicer"]

__all__ = [
    "ParseMetadata",
    "looks_like_lednicer",
    "parse_lednicer_rows",
    "parse_numeric_rows",
    "parse_selig_rows",
    "read_airfoil",
]


@dataclass(frozen=True)
class ParseMetadata:
    """Counts describing how numeric coordinate rows were extracted."""

    total_lines: int
    parsed_lines: int
    ignored_lines: int
    removed_duplicates: int


def _tokens(line: str) -> list[str]:
    for marker in ("#", "!", "//"):
        line = line.split(marker, maxsplit=1)[0]
    return line.replace(",", " ").split()


def _number(token: str) -> float | None:
    try:
        return float(token.replace("D", "E").replace("d", "e"))
    except ValueError:
        return None


def _data_tokens(lines: Iterable[str]) -> list[list[str]]:
    """Return the tokens of every line, with the title line emptied.

    Titles often contain numbers ("BOEING 707 .08 SPAN AIRFOIL"), which must not
    become a coordinate. The first non-blank line is the title unless it starts
    with numbers, as a coordinate or a point count does. The title keeps its
    place as an empty entry, so indices still correspond to file lines.
    """
    rows = [_tokens(line) for line in lines]
    first = next((index for index, row in enumerate(rows) if row), None)
    if first is not None and any(_number(token) is None for token in rows[first][:2]):
        rows[first] = []
    return rows


def _numeric_values(tokens: list[str]) -> list[float]:
    values = [value for token in tokens if (value := _number(token)) is not None]
    return values if all(map(math.isfinite, values)) else []


def _point_count(value: float) -> int | None:
    count = int(value)
    if value != count or count < 2:
        return None
    return count


def _lednicer_from_lines(lines: Iterable[str]) -> tuple[tuple[int, int], PointArray]:
    values = [_numeric_values(tokens) for tokens in _data_tokens(lines)]
    candidates: list[tuple[int, int, int]] = []
    for index, row in enumerate(values):
        if len(row) == 2:
            upper_count = _point_count(row[0])
            lower_count = _point_count(row[1])
            if upper_count is not None and lower_count is not None:
                candidates.append((index + 1, upper_count, lower_count))
        if len(row) == 1 and index + 1 < len(values) and len(values[index + 1]) == 1:
            upper_count = _point_count(row[0])
            lower_count = _point_count(values[index + 1][0])
            if upper_count is not None and lower_count is not None:
                candidates.append((index + 2, upper_count, lower_count))

    matches: list[tuple[tuple[int, int], PointArray]] = []
    for data_start, upper_count, lower_count in candidates:
        data_rows = [row[:2] for row in values[data_start:] if len(row) >= 2]
        if len(data_rows) == upper_count + lower_count:
            matches.append(
                ((upper_count, lower_count), np.asarray(data_rows, dtype=float))
            )
    if len(matches) != 1:
        msg = "Lednicer declared point counts do not uniquely match the coordinate data"
        raise AirfoilFormatError(msg)
    return matches[0]


def _lednicer_input(
    rows: ArrayLike | Iterable[str],
) -> tuple[tuple[int, int], PointArray]:
    if not isinstance(rows, np.ndarray):
        materialized = list(rows)
        if materialized and isinstance(materialized[0], str):
            return _lednicer_from_lines(materialized)  # type: ignore[arg-type]
        rows = materialized
    message = "Lednicer rows must start with two declared point counts"
    try:
        array = np.asarray(rows, dtype=float)
    except (TypeError, ValueError) as error:
        raise AirfoilFormatError(message) from error
    if array.ndim != 2 or array.shape[1] != 2 or len(array) < 5:
        raise AirfoilFormatError(message)
    upper_count = _point_count(float(array[0, 0]))
    lower_count = _point_count(float(array[0, 1]))
    if (
        upper_count is None
        or lower_count is None
        or len(array) - 1 != upper_count + lower_count
        or not np.all(np.isfinite(array))
    ):
        msg = "Lednicer declared point counts do not match the coordinate data"
        raise AirfoilFormatError(msg)
    return (upper_count, lower_count), np.array(array[1:], copy=True)


def looks_like_lednicer(rows: ArrayLike | Iterable[str]) -> bool:
    """Return whether a count declaration exactly matches two surface groups."""
    try:
        counts, points = _lednicer_input(rows)
    except AirfoilFormatError:
        return False
    upper_count, lower_count = counts
    upper = points[:upper_count]
    lower = points[upper_count : upper_count + lower_count]
    pairings = (
        ((upper[0], lower[0]), (upper[-1], lower[-1])),
        ((upper[0], lower[-1]), (upper[-1], lower[0])),
    )
    for start_pair, end_pair in pairings:
        start_gap = float(np.linalg.norm(start_pair[0] - start_pair[1]))
        end_gap = float(np.linalg.norm(end_pair[0] - end_pair[1]))
        start_midpoint = 0.5 * (start_pair[0] + start_pair[1])
        end_midpoint = 0.5 * (end_pair[0] + end_pair[1])
        chord_length = float(np.linalg.norm(end_midpoint - start_midpoint))
        if chord_length > 0.0 and max(start_gap, end_gap) < chord_length:
            return True
    return False


def _as_selig_rows(rows: ArrayLike) -> PointArray:
    message = "Selig rows must be a finite (n, 2) array with at least five points"
    try:
        points = np.array(rows, dtype=float, copy=True)
    except (TypeError, ValueError) as error:
        raise AirfoilFormatError(message) from error
    if (
        points.ndim != 2
        or points.shape[1] != 2
        or len(points) < 5
        or not np.all(np.isfinite(points))
    ):
        raise AirfoilFormatError(message)
    return points


def parse_numeric_rows(lines: Iterable[str]) -> tuple[PointArray, ParseMetadata]:
    """Return the first two parseable coordinates per line and parse counts.

    The first non-blank line is skipped as the title unless it starts with
    numbers.
    """
    rows: list[tuple[float, float]] = []
    total_lines = 0
    parsed_lines = 0
    removed_duplicates = 0

    for tokens in _data_tokens(lines):
        total_lines += 1
        values: list[float] = []
        for token in tokens:
            value = _number(token)
            if value is None:
                continue
            if not math.isfinite(value):
                msg = f"line {total_lines} contains a non-finite coordinate"
                raise AirfoilFormatError(msg)
            values.append(value)
            if len(values) == 2:
                parsed_lines += 1
                point = (values[0], values[1])
                if rows and point == rows[-1]:
                    removed_duplicates += 1
                else:
                    rows.append(point)
                break

    if len(rows) < 2:
        msg = "airfoil input must contain at least two distinct points"
        raise AirfoilFormatError(msg)

    points = np.asarray(rows, dtype=float)
    metadata = ParseMetadata(
        total_lines=total_lines,
        parsed_lines=parsed_lines,
        ignored_lines=total_lines - parsed_lines,
        removed_duplicates=removed_duplicates,
    )
    return points, metadata


def _remove_adjacent_duplicates(points: PointArray) -> tuple[PointArray, int]:
    keep = np.concatenate(([True], np.any(points[1:] != points[:-1], axis=1)))
    return points[keep], int(np.count_nonzero(~keep))


def parse_lednicer_rows(
    rows: ArrayLike | Iterable[str], name: str | None = None
) -> Airfoil:
    """Split declared Lednicer surface groups and orient both LE to TE."""
    (upper_count, lower_count), points = _lednicer_input(rows)
    first, removed_first = _remove_adjacent_duplicates(points[:upper_count])
    second, removed_second = _remove_adjacent_duplicates(points[upper_count:])
    if len(first) < 2 or len(second) < 2:
        msg = "Lednicer surfaces need at least two distinct points after cleanup"
        raise AirfoilFormatError(msg)

    same_pairing = np.linalg.norm(first[0] - second[0]) + np.linalg.norm(
        first[-1] - second[-1]
    )
    crossed_pairing = np.linalg.norm(first[0] - second[-1]) + np.linalg.norm(
        first[-1] - second[0]
    )
    second_reversed = crossed_pairing < same_pairing
    if second_reversed:
        second = second[::-1]

    leading_edge = 0.5 * (first[0] + second[0])
    trailing_edge = 0.5 * (first[-1] + second[-1])
    chord = trailing_edge - leading_edge
    chord_length = float(np.linalg.norm(chord))
    if chord_length == 0.0:
        msg = "Lednicer surface endpoints produce zero chord length"
        raise GeometryError(msg)
    normal = np.array([-chord[1], chord[0]]) / chord_length
    first_height = float(np.mean((first - leading_edge) @ normal))
    second_height = float(np.mean((second - leading_edge) @ normal))
    tolerance = 64.0 * np.finfo(float).eps * chord_length
    if abs(first_height - second_height) <= tolerance:
        msg = "Lednicer surface groups cannot distinguish upper and lower branches"
        raise GeometryError(msg)
    both_reversed = first_height < second_height
    if both_reversed:
        first = first[::-1]
        second = second[::-1]

    shared_leading_edge = 0.5 * (first[0] + second[0])
    first = np.array(first, copy=True)
    second = np.array(second, copy=True)
    first[0] = shared_leading_edge
    second[0] = shared_leading_edge
    return Airfoil(
        upper=Surface(first, name="upper"),
        lower=Surface(second, name="lower"),
        name=name,
        raw_points=points,
        metadata={
            "format": "lednicer",
            "declared_counts": (upper_count, lower_count),
            "removed_duplicates": removed_first + removed_second,
            "second_surface_reversed": second_reversed,
            "both_surfaces_reversed": both_reversed,
        },
    )


def parse_selig_rows(rows: ArrayLike, name: str | None = None) -> Airfoil:
    """Split an ordered Selig contour into LE-to-TE surfaces."""
    points = _as_selig_rows(rows)
    topology = split_selig_contour(points)
    upper = Surface(topology.upper_points, name="upper")
    lower = Surface(topology.lower_points, name="lower")
    return Airfoil(
        upper=upper,
        lower=lower,
        name=name,
        raw_points=points,
        metadata={
            "format": "selig",
            "split_index": topology.split_index,
            "input_order": topology.input_order,
            "split_score": topology.split_score,
            "te_endpoint_score": topology.te_endpoint_score,
            "upper_backtracking": topology.upper_backtracking,
            "lower_backtracking": topology.lower_backtracking,
            "warnings": topology.warnings,
        },
    )


def read_airfoil(
    path: str | PathLike[str], *, format: AirfoilFormat = "auto"
) -> Airfoil:
    """Read a Selig or Lednicer coordinate file without normalizing geometry."""
    if format not in ("auto", "selig", "lednicer"):
        msg = "format must be 'auto', 'selig', or 'lednicer'"
        raise ValueError(msg)
    source = Path(path)
    lines = source.read_text(encoding="utf-8-sig").splitlines()
    name = source.stem

    if format == "lednicer" or (format == "auto" and looks_like_lednicer(lines)):
        return parse_lednicer_rows(lines, name=name)

    if format == "selig":
        points, parse_metadata = parse_numeric_rows(lines)
        airfoil = parse_selig_rows(points, name=name)
    else:
        try:
            points, parse_metadata = parse_numeric_rows(lines)
            airfoil = parse_selig_rows(points, name=name)
        except (AirfoilFormatError, GeometryError) as error:
            msg = (
                "airfoil format is ambiguous; specify format='selig' or "
                "format='lednicer'"
            )
            raise AmbiguousFormatError(msg) from error
    metadata = {**airfoil.metadata, "parse": asdict(parse_metadata)}
    return airfoil.copy_with(metadata=metadata)
