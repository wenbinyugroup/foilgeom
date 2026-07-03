"""Core data structures for airfoil geometry."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray

SurfaceName = Literal["upper", "lower"]
PointArray = NDArray[np.float64]


def _as_points(points: ArrayLike, *, label: str) -> PointArray:
    array = np.array(points, dtype=float, copy=True)
    if array.ndim != 2 or array.shape[1] != 2:
        msg = f"{label} must be a 2D array with shape (n, 2)"
        raise ValueError(msg)
    if len(array) < 2:
        msg = f"{label} must contain at least two points"
        raise ValueError(msg)
    if not np.all(np.isfinite(array)):
        msg = f"{label} must be finite"
        raise ValueError(msg)
    return array


@dataclass(frozen=True)
class Surface:
    """One airfoil surface, ordered from leading edge to trailing edge."""

    points: ArrayLike
    name: SurfaceName

    def __post_init__(self) -> None:
        if self.name not in ("upper", "lower"):
            msg = "surface name must be 'upper' or 'lower'"
            raise ValueError(msg)
        object.__setattr__(self, "points", _as_points(self.points, label="points"))

    @property
    def leading_edge(self) -> PointArray:
        return self.points[0]

    @property
    def trailing_edge(self) -> PointArray:
        return self.points[-1]

    def copy_with(
        self,
        *,
        points: ArrayLike | None = None,
        name: SurfaceName | None = None,
    ) -> Surface:
        """Return a new surface with selected fields replaced."""
        return replace(
            self,
            points=self.points if points is None else points,
            name=self.name if name is None else name,
        )


@dataclass(frozen=True)
class EdgeData:
    """Leading and trailing edge summary for an airfoil."""

    leading_edge: PointArray
    trailing_edge: PointArray
    trailing_edge_upper: PointArray
    trailing_edge_lower: PointArray
    trailing_edge_gap: float


@dataclass(frozen=True)
class Airfoil:
    """Airfoil represented by upper and lower surfaces.

    Surfaces are always stored leading-edge to trailing-edge.
    """

    upper: Surface
    lower: Surface
    name: str | None = None
    raw_points: ArrayLike | None = None
    metadata: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.upper, Surface):
            msg = "upper must be a Surface"
            raise TypeError(msg)
        if not isinstance(self.lower, Surface):
            msg = "lower must be a Surface"
            raise TypeError(msg)
        if self.upper.name != "upper":
            msg = "upper surface must have name='upper'"
            raise ValueError(msg)
        if self.lower.name != "lower":
            msg = "lower surface must have name='lower'"
            raise ValueError(msg)
        if self.raw_points is not None:
            object.__setattr__(
                self,
                "raw_points",
                _as_points(self.raw_points, label="raw_points"),
            )
        object.__setattr__(self, "metadata", dict(self.metadata))

    @property
    def leading_edge(self) -> PointArray:
        return 0.5 * (self.upper.leading_edge + self.lower.leading_edge)

    @property
    def trailing_edge_upper(self) -> PointArray:
        return self.upper.trailing_edge

    @property
    def trailing_edge_lower(self) -> PointArray:
        return self.lower.trailing_edge

    @property
    def trailing_edge(self) -> PointArray:
        return 0.5 * (self.trailing_edge_upper + self.trailing_edge_lower)

    @property
    def trailing_edge_gap(self) -> float:
        gap = self.trailing_edge_upper - self.trailing_edge_lower
        return float(np.linalg.norm(gap))

    @property
    def chord_length(self) -> float:
        return float(np.linalg.norm(self.trailing_edge - self.leading_edge))

    @property
    def edges(self) -> EdgeData:
        return EdgeData(
            leading_edge=self.leading_edge,
            trailing_edge=self.trailing_edge,
            trailing_edge_upper=self.trailing_edge_upper,
            trailing_edge_lower=self.trailing_edge_lower,
            trailing_edge_gap=self.trailing_edge_gap,
        )

    def copy_with(self, **changes: object) -> Airfoil:
        """Return a new airfoil with selected fields replaced and validated."""
        return replace(self, **changes)
