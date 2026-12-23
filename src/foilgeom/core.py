"""Core data structures for airfoil geometry."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from os import PathLike
from typing import TYPE_CHECKING, Literal

import numpy as np
from numpy.typing import ArrayLike, NDArray

if TYPE_CHECKING:
    from matplotlib.axes import Axes

    from foilgeom.validation import ValidationReport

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
        """First point of the surface."""
        return self.points[0]

    @property
    def trailing_edge(self) -> PointArray:
        """Last point of the surface."""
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
        """Leading-edge point, shared by both surfaces."""
        return 0.5 * (self.upper.leading_edge + self.lower.leading_edge)

    @property
    def trailing_edge_upper(self) -> PointArray:
        """Trailing-edge point of the upper surface."""
        return self.upper.trailing_edge

    @property
    def trailing_edge_lower(self) -> PointArray:
        """Trailing-edge point of the lower surface."""
        return self.lower.trailing_edge

    @property
    def trailing_edge(self) -> PointArray:
        """Midpoint of the upper and lower trailing edge."""
        return 0.5 * (self.trailing_edge_upper + self.trailing_edge_lower)

    @property
    def trailing_edge_gap(self) -> float:
        """Distance between the upper and lower trailing edge."""
        gap = self.trailing_edge_upper - self.trailing_edge_lower
        return float(np.linalg.norm(gap))

    @property
    def chord_length(self) -> float:
        """Distance from the leading edge to the trailing-edge midpoint."""
        return float(np.linalg.norm(self.trailing_edge - self.leading_edge))

    @property
    def edges(self) -> EdgeData:
        """All edge points and the trailing-edge gap in one object."""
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

    @classmethod
    def read(
        cls,
        path: str | PathLike[str],
        *,
        format: Literal["auto", "selig", "lednicer"] = "auto",
    ) -> Airfoil:
        """Read an airfoil coordinate file."""
        from foilgeom.io import read_airfoil

        return read_airfoil(path, format=format)

    def normalize(self) -> Airfoil:
        """Return this airfoil in its unit chord coordinate frame."""
        from foilgeom.geometry import normalize_airfoil

        return normalize_airfoil(self)

    def validate(self) -> ValidationReport:
        """Return a report of geometric errors, warnings, and metrics."""
        from foilgeom.validation import validate_airfoil

        return validate_airfoil(self)

    def with_te(
        self,
        *,
        mode: Literal["preserve", "close", "set_gap"] = "preserve",
        gap: float | None = None,
    ) -> Airfoil:
        """Return a copy with preserved, closed, or explicitly sized TE gap."""
        from foilgeom.geometry import adjust_trailing_edge

        return adjust_trailing_edge(self, mode=mode, gap=gap)

    def upper_at(self, xi: ArrayLike) -> PointArray:
        """Return upper-surface points at normalized chordwise positions."""
        from foilgeom.interpolation import surface_at

        return surface_at(self.upper, xi)

    def lower_at(self, xi: ArrayLike) -> PointArray:
        """Return lower-surface points at normalized chordwise positions."""
        from foilgeom.interpolation import surface_at

        return surface_at(self.lower, xi)

    def camber_at(self, xi: ArrayLike) -> PointArray:
        """Return equal-chordwise-coordinate surface midpoints."""
        return 0.5 * (self.upper_at(xi) + self.lower_at(xi))

    def thickness_at(self, xi: ArrayLike) -> float | NDArray[np.float64]:
        """Return chord-normal upper-to-lower distance."""
        thickness = self.upper_at(xi)[..., 1] - self.lower_at(xi)[..., 1]
        if np.ndim(thickness) == 0:
            return float(thickness)
        return thickness

    def xi_at_thickness(self, thickness: float) -> float:
        """Return the aftmost chordwise position at least this thick.

        Behind it the airfoil is thinner than ``thickness``. The result is 1.0
        when the trailing edge itself is thick enough.
        """
        from foilgeom.interpolation import xi_at_thickness

        return xi_at_thickness(self, thickness)

    def point_at(self, s: ArrayLike) -> PointArray:
        """Return contour points at normalized cumulative arc length."""
        from foilgeom.interpolation import contour_at

        return contour_at(self, s)

    def repanel(
        self,
        *,
        n_upper: int = 100,
        n_lower: int = 100,
        spacing: Literal["uniform", "cosine"] | ArrayLike = "cosine",
    ) -> Airfoil:
        """Return a copy sampled at new upper and lower chordwise positions."""
        from foilgeom.interpolation import repanel_airfoil

        return repanel_airfoil(
            self,
            n_upper=n_upper,
            n_lower=n_lower,
            spacing=spacing,
        )

    def transform(self, matrix: ArrayLike, offset: ArrayLike) -> Airfoil:
        """Return a copy transformed by ``P' = A P + b``."""
        from foilgeom.transform import affine_transform

        return affine_transform(self, matrix, offset)

    def translate(self, offset: ArrayLike) -> Airfoil:
        """Return a translated copy."""
        return self.transform(np.eye(2), offset)

    def rotate(
        self,
        angle: float,
        *,
        degrees: bool = False,
        origin: Literal["leading_edge", "trailing_edge"] | ArrayLike = "leading_edge",
    ) -> Airfoil:
        """Return a copy rotated around a named or explicit origin."""
        from foilgeom.transform import rotate_airfoil

        return rotate_airfoil(self, angle, degrees=degrees, origin=origin)

    def scale(
        self,
        factor: float | ArrayLike,
        *,
        origin: Literal["leading_edge", "trailing_edge"] | ArrayLike = "leading_edge",
    ) -> Airfoil:
        """Return a uniformly or nonuniformly scaled copy."""
        from foilgeom.transform import scale_airfoil

        return scale_airfoil(self, factor, origin=origin)

    def mirror(self, *, axis: Literal["chord"] = "chord") -> Airfoil:
        """Return a chord-mirrored copy with restored surface roles."""
        from foilgeom.transform import mirror_airfoil

        return mirror_airfoil(self, axis=axis)

    def plot(
        self,
        *,
        ax: Axes | None = None,
        upper: bool = True,
        lower: bool = True,
        chord: bool = False,
        camber: bool = False,
        edges: bool = False,
        equal_aspect: bool = True,
        **kwargs: object,
    ) -> Axes:
        """Draw this airfoil onto a Matplotlib ``Axes`` (requires ``plot`` extra)."""
        from foilgeom.plotting import plot_airfoil

        return plot_airfoil(
            self,
            ax=ax,
            upper=upper,
            lower=lower,
            chord=chord,
            camber=camber,
            edges=edges,
            equal_aspect=equal_aspect,
            **kwargs,
        )
