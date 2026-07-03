"""Text parsing helpers for airfoil coordinate files."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike

from foilgeom.core import Airfoil, PointArray, Surface
from foilgeom.exceptions import AirfoilFormatError
from foilgeom.geometry import split_selig_contour

__all__ = ["ParseMetadata", "parse_numeric_rows", "parse_selig_rows"]


@dataclass(frozen=True)
class ParseMetadata:
    """Counts describing how numeric coordinate rows were extracted."""

    total_lines: int
    parsed_lines: int
    ignored_lines: int
    removed_duplicates: int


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
    """Return the first two parseable coordinates per line and parse counts."""
    rows: list[tuple[float, float]] = []
    total_lines = 0
    parsed_lines = 0
    removed_duplicates = 0

    for line in lines:
        total_lines += 1
        for marker in ("#", "!", "//"):
            line = line.split(marker, maxsplit=1)[0]
        values: list[float] = []
        for token in line.replace(",", " ").split():
            try:
                value = float(token.replace("D", "E").replace("d", "e"))
            except ValueError:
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
