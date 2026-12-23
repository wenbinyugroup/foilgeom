"""Interpolation of normalized airfoil surfaces and derived geometry."""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike, NDArray
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.optimize import brentq

from foilgeom.core import Airfoil, Surface
from foilgeom.exceptions import GeometryError
from foilgeom.spacing import spacing_values

FloatArray = NDArray[np.float64]
_XI_TOLERANCE = np.sqrt(np.finfo(float).eps)

__all__ = ["contour_at", "repanel_airfoil", "surface_at", "xi_at_thickness"]


def _unit_interval_query(values: ArrayLike, *, label: str) -> FloatArray:
    query = np.asarray(values, dtype=float)
    if query.ndim > 1:
        msg = f"{label} must be a scalar or one-dimensional array"
        raise ValueError(msg)
    if not np.all(np.isfinite(query)):
        msg = f"{label} must contain only finite values"
        raise ValueError(msg)
    if np.any((query < 0.0) | (query > 1.0)):
        msg = f"{label} must lie within [0, 1]"
        raise ValueError(msg)
    return query


def repanel_airfoil(
    airfoil: Airfoil,
    *,
    n_upper: int,
    n_lower: int,
    spacing: str | ArrayLike,
) -> Airfoil:
    """Return an airfoil sampled at requested normalized surface positions."""
    upper_xi = spacing_values(n_upper, spacing)
    lower_xi = spacing_values(n_lower, spacing)
    metadata = {
        **airfoil.metadata,
        "repaneled": True,
        "repanel_spacing": spacing if isinstance(spacing, str) else "custom",
    }
    upper_points = surface_at(airfoil.upper, upper_xi)
    lower_points = surface_at(airfoil.lower, lower_xi)
    upper_points[[0, -1]] = airfoil.upper.points[[0, -1]]
    lower_points[[0, -1]] = airfoil.lower.points[[0, -1]]
    return airfoil.copy_with(
        upper=Surface(upper_points, name="upper"),
        lower=Surface(lower_points, name="lower"),
        metadata=metadata,
    )


def contour_at(airfoil: Airfoil, s: ArrayLike) -> FloatArray:
    """Interpolate the upper-TE to LE to lower-TE contour by arc length."""
    query = _unit_interval_query(s, label="s")
    lower_points = airfoil.lower.points
    if np.array_equal(airfoil.upper.leading_edge, airfoil.lower.leading_edge):
        lower_points = lower_points[1:]
    contour = np.vstack((airfoil.upper.points[::-1], lower_points))
    segment_lengths = np.linalg.norm(np.diff(contour, axis=0), axis=1)
    if np.any(segment_lengths == 0.0):
        msg = "airfoil contour contains a zero-length segment"
        raise GeometryError(msg)
    arc_length = np.concatenate(([0.0], np.cumsum(segment_lengths)))
    normalized_arc_length = arc_length / arc_length[-1]
    curve = CubicSpline(normalized_arc_length, contour, axis=0, extrapolate=False)
    return np.asarray(curve(query), dtype=float)


def _interpolation_points(surface: Surface) -> FloatArray:
    points = surface.points
    steps = np.diff(points[:, 0])
    if np.any(steps < -_XI_TOLERANCE):
        msg = f"{surface.name} surface has chordwise backtracking"
        raise GeometryError(msg)

    groups: list[FloatArray] = []
    start = 0
    for index, step in enumerate(steps, start=1):
        if step > _XI_TOLERANCE:
            groups.append(points[start:index])
            start = index
    groups.append(points[start:])

    selected: list[FloatArray] = []
    for index, group in enumerate(groups):
        if index == 0:
            selected.append(group[0])
        elif index == len(groups) - 1:
            selected.append(group[-1])
        elif surface.name == "upper":
            selected.append(group[np.argmax(group[:, 1])])
        else:
            selected.append(group[np.argmin(group[:, 1])])
    result = np.array(selected, dtype=float, copy=True)
    result[0, 0] = 0.0
    result[-1, 0] = 1.0
    if len(result) < 2 or np.any(np.diff(result[:, 0]) <= 0.0):
        msg = f"{surface.name} surface has insufficient unique chordwise positions"
        raise GeometryError(msg)
    return result


def surface_at(surface: Surface, xi: ArrayLike) -> FloatArray:
    """Interpolate points on one normalized surface at chordwise positions."""
    query = _unit_interval_query(xi, label="xi")
    points = _interpolation_points(surface)
    interpolator = PchipInterpolator(points[:, 0], points[:, 1], extrapolate=False)
    eta = interpolator(query)
    return np.stack((query, eta), axis=-1)


def xi_at_thickness(airfoil: Airfoil, thickness: float) -> float:
    """Return the aftmost chordwise position at least ``thickness`` thick."""
    if not (np.isfinite(thickness) and thickness >= 0.0):
        msg = "thickness must be finite and nonnegative"
        raise ValueError(msg)

    # Stations of either surface bracket the answer: search them from the TE
    # forward, because the nose passes through the same thickness.
    stations = np.union1d(
        _interpolation_points(airfoil.upper)[:, 0],
        _interpolation_points(airfoil.lower)[:, 0],
    )
    thick_enough = np.flatnonzero(airfoil.thickness_at(stations) >= thickness)
    if len(thick_enough) == 0:
        msg = f"airfoil does not reach thickness {thickness}"
        raise GeometryError(msg)
    index = thick_enough[-1]
    if index == len(stations) - 1:
        return 1.0
    return float(
        brentq(
            lambda xi: airfoil.thickness_at(xi) - thickness,
            stations[index],
            stations[index + 1],
        )
    )
