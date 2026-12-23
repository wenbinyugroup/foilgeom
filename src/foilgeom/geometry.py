"""Topology and geometry operations for ordered airfoil contours."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize_scalar

from foilgeom.core import Airfoil, PointArray, Surface
from foilgeom.exceptions import GeometryError

_TE_BLEND_START = 0.9
_TE_BLEND_EXPONENT = 2

__all__ = [
    "SeligTopology",
    "adjust_trailing_edge",
    "normalize_airfoil",
    "split_selig_contour",
]


@dataclass(frozen=True)
class SeligTopology:
    """A Selig contour split into classified LE-to-TE surfaces."""

    upper_points: PointArray
    lower_points: PointArray
    split_index: int
    input_order: str
    split_score: float
    te_endpoint_score: float
    upper_backtracking: float
    lower_backtracking: float
    warnings: tuple[str, ...]


def adjust_trailing_edge(
    airfoil: Airfoil,
    *,
    mode: Literal["preserve", "close", "set_gap"] = "preserve",
    gap: float | None = None,
) -> Airfoil:
    """Return an airfoil with the requested trailing-edge gap behavior."""
    if mode == "preserve":
        if gap is not None:
            msg = "gap is only valid when mode='set_gap'"
            raise ValueError(msg)
        return airfoil.copy_with()
    if mode not in ("close", "set_gap"):
        msg = "mode must be 'preserve', 'close', or 'set_gap'"
        raise ValueError(msg)
    if mode == "close" and gap is not None:
        msg = "gap is only valid when mode='set_gap'"
        raise ValueError(msg)
    if mode == "set_gap" and (gap is None or not np.isfinite(gap) or gap < 0.0):
        msg = "mode='set_gap' requires a finite, non-negative gap"
        raise ValueError(msg)

    chord = airfoil.trailing_edge - airfoil.leading_edge
    chord_length = float(np.linalg.norm(chord))
    if chord_length == 0.0:
        msg = "trailing edge cannot be adjusted when chord length is zero"
        raise GeometryError(msg)
    chord_direction = chord / chord_length
    normal = np.array([-chord_direction[1], chord_direction[0]])
    target_gap = 0.0 if mode == "close" else float(gap)
    target_gap_vector = target_gap * normal
    current_gap_vector = airfoil.trailing_edge_upper - airfoil.trailing_edge_lower
    gap_change = target_gap_vector - current_gap_vector

    def shifted(points: PointArray, fraction: float) -> PointArray:
        xi = ((points - airfoil.leading_edge) @ chord_direction) / chord_length
        weights = (
            np.clip((xi - _TE_BLEND_START) / (1.0 - _TE_BLEND_START), 0.0, 1.0)
            ** _TE_BLEND_EXPONENT
        )
        weights[-1] = 1.0
        return points + fraction * weights[:, np.newaxis] * gap_change

    metadata = {**airfoil.metadata, "te_mode": mode, "te_target_gap": target_gap}
    return airfoil.copy_with(
        upper=Surface(shifted(airfoil.upper.points, 0.5), name="upper"),
        lower=Surface(shifted(airfoil.lower.points, -0.5), name="lower"),
        metadata=metadata,
    )


def _refine_leading_edge(airfoil: Airfoil) -> tuple[Airfoil, PointArray]:
    lower_points = airfoil.lower.points
    if np.array_equal(airfoil.upper.leading_edge, airfoil.lower.leading_edge):
        lower_points = lower_points[1:]
    contour = np.vstack((airfoil.upper.points[::-1], lower_points))
    segment_lengths = np.linalg.norm(np.diff(contour, axis=0), axis=1)
    if np.any(segment_lengths == 0.0):
        msg = "airfoil contour contains a zero-length segment near its leading edge"
        raise GeometryError(msg)
    arc_length = np.concatenate(([0.0], np.cumsum(segment_lengths)))
    curve = CubicSpline(arc_length, contour, axis=0)
    discrete_index = len(airfoil.upper.points) - 1
    lower_bound = float(arc_length[discrete_index - 1])
    discrete_parameter = float(arc_length[discrete_index])
    upper_bound = float(arc_length[discrete_index + 1])
    trailing_edge = airfoil.trailing_edge

    def negative_distance_squared(parameter: float) -> float:
        offset = curve(parameter) - trailing_edge
        return -float(offset @ offset)

    result = minimize_scalar(
        negative_distance_squared,
        bounds=(lower_bound, upper_bound),
        method="bounded",
        options={"xatol": np.finfo(float).eps * arc_length[-1]},
    )
    if not result.success:
        msg = "continuous leading-edge optimization did not converge"
        raise GeometryError(msg)
    candidates = np.array(
        [lower_bound, discrete_parameter, upper_bound, float(result.x)]
    )
    candidate_scores = [negative_distance_squared(value) for value in candidates]
    leading_parameter = float(candidates[np.argmin(candidate_scores)])
    leading_edge = np.asarray(curve(leading_parameter), dtype=float)

    # A maximum is located to about sqrt(eps). A sample within that distance is the
    # leading edge itself; keeping it would add a segment of nearly zero length.
    tolerance = np.sqrt(np.finfo(float).eps) * arc_length[-1]
    upper_tail = contour[arc_length < leading_parameter - tolerance][::-1]
    lower_tail = contour[arc_length > leading_parameter + tolerance]
    if len(upper_tail) == 0 or len(lower_tail) == 0:
        msg = "continuous leading edge does not split two usable surface branches"
        raise GeometryError(msg)
    upper_points = np.vstack((leading_edge, upper_tail))
    lower_points = np.vstack((leading_edge, lower_tail))
    refined = airfoil.copy_with(
        upper=Surface(upper_points, name="upper"),
        lower=Surface(lower_points, name="lower"),
    )
    return refined, leading_edge


def normalize_airfoil(airfoil: Airfoil) -> Airfoil:
    """Return an airfoil expressed in its unit chord coordinate frame."""
    if airfoil.chord_length == 0.0:
        msg = "airfoil cannot be normalized because its chord length is zero"
        raise GeometryError(msg)
    refined, continuous_leading_edge = _refine_leading_edge(airfoil)
    leading_edge = refined.leading_edge
    chord = refined.trailing_edge - leading_edge
    chord_length = float(np.linalg.norm(chord))
    if chord_length == 0.0:
        msg = "airfoil cannot be normalized because its chord length is zero"
        raise GeometryError(msg)
    chord_direction = chord / chord_length
    normal = np.array([-chord_direction[1], chord_direction[0]])

    def normalized(points: PointArray) -> PointArray:
        relative = points - leading_edge
        return (
            np.column_stack((relative @ chord_direction, relative @ normal))
            / chord_length
        )

    metadata = {
        **airfoil.metadata,
        "normalized": True,
        "source_chord_length": chord_length,
        "continuous_leading_edge": tuple(continuous_leading_edge),
    }
    return refined.copy_with(
        upper=Surface(normalized(refined.upper.points), name="upper"),
        lower=Surface(normalized(refined.lower.points), name="lower"),
        metadata=metadata,
    )


def _find_split_index(
    points: PointArray, trailing_edge: PointArray
) -> tuple[int, float]:
    distances = np.linalg.norm(points - trailing_edge, axis=1)
    local_scores = np.full(len(points), -np.inf)
    for index in range(1, len(points) - 1):
        local_scores[index] = np.median(distances[index - 1 : index + 2])

    best_local_score = float(np.max(local_scores))
    candidates = np.flatnonzero(np.isclose(local_scores, best_local_score))
    split_index = int(candidates[np.argmax(distances[candidates])])
    return split_index, best_local_score


def _backtracking_ratio(
    surface_points: PointArray,
    leading_edge: PointArray,
    chord_direction: PointArray,
    chord_length: float,
) -> float:
    projections = (surface_points - leading_edge) @ chord_direction
    steps = np.diff(projections)
    return float(np.maximum(-steps, 0.0).sum() / chord_length)


def split_selig_contour(points: PointArray) -> SeligTopology:
    """Find the discrete LE and classify both branches of a Selig contour."""
    trailing_edge = 0.5 * (points[0] + points[-1])
    split_index, best_local_score = _find_split_index(points, trailing_edge)
    leading_edge = points[split_index]

    chord = trailing_edge - leading_edge
    chord_length = float(np.linalg.norm(chord))
    if chord_length == 0.0:
        msg = "Selig contour has zero chord length"
        raise GeometryError(msg)

    trailing_edge_gap = float(np.linalg.norm(points[0] - points[-1]))
    endpoint_chords = np.linalg.norm(points[[0, -1]] - leading_edge, axis=1)
    if trailing_edge_gap >= float(np.min(endpoint_chords)):
        msg = "Selig contour endpoints do not form a plausible trailing edge pair"
        raise GeometryError(msg)

    chord_direction = chord / chord_length
    normal = np.array([-chord_direction[1], chord_direction[0]])
    first_surface = points[: split_index + 1][::-1]
    second_surface = points[split_index:]
    first_height = float(np.mean((first_surface - leading_edge) @ normal))
    second_height = float(np.mean((second_surface - leading_edge) @ normal))
    numerical_tolerance = 64.0 * np.finfo(float).eps
    if abs(first_height - second_height) <= numerical_tolerance * chord_length:
        msg = "Selig contour cannot distinguish upper and lower surface branches"
        raise GeometryError(msg)
    if first_height > second_height:
        upper_points, lower_points = first_surface, second_surface
        input_order = "upper-first"
    else:
        upper_points, lower_points = second_surface, first_surface
        input_order = "lower-first"

    upper_backtracking = _backtracking_ratio(
        upper_points, leading_edge, chord_direction, chord_length
    )
    lower_backtracking = _backtracking_ratio(
        lower_points, leading_edge, chord_direction, chord_length
    )
    warnings: list[str] = []
    if upper_backtracking > numerical_tolerance:
        warnings.append("upper surface has chordwise backtracking")
    if lower_backtracking > numerical_tolerance:
        warnings.append("lower surface has chordwise backtracking")

    shortest_endpoint_chord = float(np.min(endpoint_chords))
    return SeligTopology(
        upper_points=upper_points,
        lower_points=lower_points,
        split_index=split_index,
        input_order=input_order,
        split_score=best_local_score / chord_length,
        te_endpoint_score=shortest_endpoint_chord
        / (shortest_endpoint_chord + trailing_edge_gap),
        upper_backtracking=upper_backtracking,
        lower_backtracking=lower_backtracking,
        warnings=tuple(warnings),
    )
