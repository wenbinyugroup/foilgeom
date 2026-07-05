"""Validation result types and geometric checks for airfoil geometry."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from foilgeom.core import Airfoil, PointArray
from foilgeom.exceptions import GeometryError, ValidationError

__all__ = ["ValidationReport", "validate_airfoil"]

# Minimum number of points needed to describe a curved surface.
MIN_SURFACE_POINTS = 3
# Chord length below this fraction of the overall point spread is degenerate.
NEGLIGIBLE_CHORD_FRACTION = 1e-6
# Leading edges further apart than this fraction of the chord do not coincide.
LEADING_EDGE_TOLERANCE = 1e-3
# Segments shorter than this fraction of the chord are near-duplicate points.
SHORT_EDGE_FRACTION = 1e-6
# Trailing-edge gaps wider than this fraction of the chord are suspicious.
TE_GAP_WARN_FRACTION = 0.1
# Chordwise backtracking (in normalized units) above this is non-monotonic.
BACKTRACKING_TOLERANCE = 1e-9
# Negative sampled thickness beyond this (normalized units) means a crossing.
THICKNESS_TOLERANCE = 1e-9
# Number of interior chordwise stations used to sample thickness.
THICKNESS_SAMPLES = 65


@dataclass(frozen=True)
class ValidationReport:
    """Errors, warnings, and metrics produced by geometry validation."""

    errors: list[str]
    warnings: list[str]
    metrics: dict[str, float]

    @property
    def ok(self) -> bool:
        """Whether validation found no errors."""
        return not self.errors

    def raise_for_errors(self) -> None:
        """Raise one actionable exception when validation found errors."""
        if self.errors:
            raise ValidationError("; ".join(self.errors))


def _cross(origin: PointArray, a: PointArray, b: PointArray) -> np.ndarray:
    """Return the z-component of ``(a - origin) x (b - origin)``.

    Broadcasts over leading axes so a single segment can be tested against many.
    """
    return (a[..., 0] - origin[..., 0]) * (b[..., 1] - origin[..., 1]) - (
        a[..., 1] - origin[..., 1]
    ) * (b[..., 0] - origin[..., 0])


def _contour_self_intersects(contour: PointArray) -> bool:
    """Return whether any two non-adjacent contour segments properly cross."""
    starts = contour[:-1]
    ends = contour[1:]
    segment_count = len(starts)
    for index in range(segment_count - 2):
        head = starts[index]
        tail = ends[index]
        others = np.arange(index + 2, segment_count)
        other_starts = starts[others]
        other_ends = ends[others]
        d1 = _cross(other_starts, other_ends, head)
        d2 = _cross(other_starts, other_ends, tail)
        d3 = _cross(head, tail, other_starts)
        d4 = _cross(head, tail, other_ends)
        straddles = (np.sign(d1) * np.sign(d2) < 0) & (np.sign(d3) * np.sign(d4) < 0)
        if np.any(straddles):
            return True
    return False


def _contour(airfoil: Airfoil) -> PointArray:
    """Return the upper-TE to LE to lower-TE polyline without a duplicated LE."""
    lower_points = airfoil.lower.points
    if np.array_equal(airfoil.upper.leading_edge, airfoil.lower.leading_edge):
        lower_points = lower_points[1:]
    return np.vstack((airfoil.upper.points[::-1], lower_points))


def _check_surface_edges(
    points: PointArray,
    name: str,
    chord_length: float,
    warnings: list[str],
) -> None:
    segment_lengths = np.linalg.norm(np.diff(points, axis=0), axis=1)
    duplicate_count = int(np.count_nonzero(segment_lengths == 0.0))
    short_threshold = SHORT_EDGE_FRACTION * chord_length
    short_count = int(
        np.count_nonzero((segment_lengths > 0.0) & (segment_lengths < short_threshold))
    )
    if duplicate_count:
        warnings.append(f"{name} surface has {duplicate_count} duplicate point(s)")
    if short_count:
        warnings.append(f"{name} surface has {short_count} near-duplicate point(s)")


def validate_airfoil(airfoil: Airfoil) -> ValidationReport:
    """Classify an airfoil's geometry into errors, warnings, and metrics."""
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, float] = {}

    upper = airfoil.upper.points
    lower = airfoil.lower.points
    metrics["upper_point_count"] = float(len(upper))
    metrics["lower_point_count"] = float(len(lower))

    if not (np.all(np.isfinite(upper)) and np.all(np.isfinite(lower))):
        errors.append("surface points contain non-finite values")
    if len(upper) < MIN_SURFACE_POINTS or len(lower) < MIN_SURFACE_POINTS:
        errors.append(f"each surface needs at least {MIN_SURFACE_POINTS} points")

    chord_length = airfoil.chord_length
    trailing_edge_gap = airfoil.trailing_edge_gap
    metrics["chord_length"] = chord_length
    metrics["trailing_edge_gap"] = trailing_edge_gap

    all_points = np.vstack((upper, lower))
    point_spread = float(
        np.linalg.norm(all_points.max(axis=0) - all_points.min(axis=0))
    )
    if chord_length <= NEGLIGIBLE_CHORD_FRACTION * max(point_spread, chord_length):
        errors.append("chord length is negligible relative to airfoil size")
        return ValidationReport(errors, warnings, metrics)

    metrics["trailing_edge_gap_ratio"] = trailing_edge_gap / chord_length
    if trailing_edge_gap > TE_GAP_WARN_FRACTION * chord_length:
        warnings.append("trailing-edge gap is unusually wide")

    leading_edge_gap = float(
        np.linalg.norm(airfoil.upper.leading_edge - airfoil.lower.leading_edge)
    )
    if leading_edge_gap > LEADING_EDGE_TOLERANCE * chord_length:
        errors.append("upper and lower leading edges do not coincide")

    _check_surface_edges(upper, "upper", chord_length, warnings)
    _check_surface_edges(lower, "lower", chord_length, warnings)

    if _contour_self_intersects(_contour(airfoil)):
        errors.append("airfoil contour self-intersects")

    try:
        normalized = airfoil.normalize()
    except GeometryError as exc:
        errors.append(f"cannot establish a chord frame: {exc}")
        return ValidationReport(errors, warnings, metrics)

    for surface in (normalized.upper, normalized.lower):
        steps = np.diff(surface.points[:, 0])
        backtracking = float(-np.minimum(steps, 0.0).sum())
        if backtracking > BACKTRACKING_TOLERANCE:
            warnings.append(f"{surface.name} surface is not chordwise monotonic")

    edge = 1.0 / (THICKNESS_SAMPLES + 1)
    stations = np.linspace(edge, 1.0 - edge, THICKNESS_SAMPLES)
    try:
        thickness = np.atleast_1d(normalized.thickness_at(stations))
    except (GeometryError, ValueError) as exc:
        errors.append(f"cannot sample thickness: {exc}")
    else:
        metrics["min_thickness"] = float(thickness.min())
        metrics["max_thickness"] = float(thickness.max())
        if thickness.min() < -THICKNESS_TOLERANCE:
            errors.append("upper and lower surfaces cross (negative thickness)")

    return ValidationReport(errors, warnings, metrics)
