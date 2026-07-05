"""Immutable affine transforms for airfoil geometry."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from foilgeom.core import Airfoil, PointArray, Surface
from foilgeom.exceptions import GeometryError

__all__ = ["affine_transform", "mirror_airfoil", "rotate_airfoil", "scale_airfoil"]


def _transform_origin(airfoil: Airfoil, origin: str | ArrayLike) -> PointArray:
    if isinstance(origin, str):
        if origin == "leading_edge":
            return airfoil.leading_edge
        if origin == "trailing_edge":
            return airfoil.trailing_edge
        msg = "origin must be 'leading_edge', 'trailing_edge', or a point"
        raise ValueError(msg)
    point = np.asarray(origin, dtype=float)
    if point.shape != (2,) or not np.all(np.isfinite(point)):
        msg = "origin point must be a finite shape-(2,) coordinate"
        raise ValueError(msg)
    return point


def affine_transform(airfoil: Airfoil, matrix: ArrayLike, offset: ArrayLike) -> Airfoil:
    """Apply ``P' = A P + b`` and clear source-frame raw points."""
    linear = np.asarray(matrix, dtype=float)
    translation = np.asarray(offset, dtype=float)
    if linear.shape != (2, 2):
        msg = "transform matrix must have shape (2, 2)"
        raise ValueError(msg)
    if translation.shape != (2,):
        msg = "transform offset must have shape (2,)"
        raise ValueError(msg)
    if not np.all(np.isfinite(linear)) or not np.all(np.isfinite(translation)):
        msg = "transform matrix and offset must be finite"
        raise ValueError(msg)
    if np.linalg.det(linear) == 0.0:
        msg = "transform matrix must be invertible"
        raise ValueError(msg)

    def transformed(points: PointArray) -> PointArray:
        return points @ linear.T + translation

    return airfoil.copy_with(
        upper=Surface(transformed(airfoil.upper.points), name="upper"),
        lower=Surface(transformed(airfoil.lower.points), name="lower"),
        raw_points=None,
    )


def rotate_airfoil(
    airfoil: Airfoil,
    angle: float,
    *,
    degrees: bool = False,
    origin: str | ArrayLike = "leading_edge",
) -> Airfoil:
    """Rotate an airfoil around a named or explicit origin."""
    radians = np.deg2rad(angle) if degrees else float(angle)
    cosine = np.cos(radians)
    sine = np.sin(radians)
    matrix = np.array([[cosine, -sine], [sine, cosine]])
    center = _transform_origin(airfoil, origin)
    offset = center - matrix @ center
    return affine_transform(airfoil, matrix, offset)


def scale_airfoil(
    airfoil: Airfoil,
    factor: float | ArrayLike,
    *,
    origin: str | ArrayLike = "leading_edge",
) -> Airfoil:
    """Scale an airfoil uniformly or independently along global axes."""
    factors = np.asarray(factor, dtype=float)
    if factors.ndim == 0:
        factors = np.repeat(factors, 2)
    if (
        factors.shape != (2,)
        or not np.all(np.isfinite(factors))
        or np.any(factors <= 0.0)
    ):
        msg = "scale factor must be positive, finite, and scalar or shape (2,)"
        raise ValueError(msg)
    matrix = np.diag(factors)
    center = _transform_origin(airfoil, origin)
    offset = center - matrix @ center
    return affine_transform(airfoil, matrix, offset)


def mirror_airfoil(airfoil: Airfoil, *, axis: str = "chord") -> Airfoil:
    """Reflect around the chord line and restore upper/lower roles."""
    if axis != "chord":
        msg = "mirror axis must be 'chord'"
        raise ValueError(msg)
    chord = airfoil.trailing_edge - airfoil.leading_edge
    chord_length = float(np.linalg.norm(chord))
    if chord_length == 0.0:
        msg = "airfoil cannot be mirrored around a zero-length chord"
        raise GeometryError(msg)
    chord_direction = chord / chord_length
    matrix = 2.0 * np.outer(chord_direction, chord_direction) - np.eye(2)
    origin = airfoil.leading_edge
    transformed = affine_transform(airfoil, matrix, origin - matrix @ origin)
    return transformed.copy_with(
        upper=Surface(transformed.lower.points, name="upper"),
        lower=Surface(transformed.upper.points, name="lower"),
    )
