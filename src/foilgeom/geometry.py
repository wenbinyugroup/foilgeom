"""Topology and geometry operations for ordered airfoil contours."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from foilgeom.core import PointArray
from foilgeom.exceptions import GeometryError

__all__ = ["SeligTopology", "split_selig_contour"]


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
