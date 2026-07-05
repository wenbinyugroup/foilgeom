"""Optional Matplotlib visualization for airfoils.

Matplotlib is imported lazily so that installing foilgeom without the ``plot``
extra keeps the core package fully importable and usable.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import numpy as np

from foilgeom.core import Airfoil
from foilgeom.spacing import spacing_values

if TYPE_CHECKING:
    from matplotlib.axes import Axes

__all__ = ["plot_airfoil"]

CAMBER_SAMPLES = 100


def _import_pyplot() -> Any:
    try:
        import matplotlib.pyplot as plt
    except ImportError as error:
        msg = (
            "plotting requires Matplotlib; install the optional dependency with "
            "pip install 'foilgeom[plot]'"
        )
        raise ImportError(msg) from error
    return plt


def _camber_line(airfoil: Airfoil) -> np.ndarray:
    """Return the chord-normal camber line in the airfoil's own coordinates."""
    xi = spacing_values(CAMBER_SAMPLES, "cosine")
    normalized = airfoil.normalize()
    camber = normalized.camber_at(xi)
    leading_edge = np.asarray(
        normalized.metadata["continuous_leading_edge"], dtype=float
    )
    chord = airfoil.trailing_edge - leading_edge
    normal = np.array([-chord[1], chord[0]])
    return leading_edge + np.outer(camber[:, 0], chord) + np.outer(camber[:, 1], normal)


def plot_airfoil(
    airfoil: Airfoil,
    *,
    ax: Axes | None = None,
    upper: bool = True,
    lower: bool = True,
    chord: bool = False,
    camber: bool = False,
    edges: bool = False,
    equal_aspect: bool = True,
    **kwargs: Any,
) -> Axes:
    """Draw an airfoil onto a Matplotlib ``Axes`` and return it.

    The library never controls the GUI event loop and never calls ``show()``.
    """
    plt = _import_pyplot()
    if ax is None:
        _, ax = plt.subplots()

    if upper:
        points = airfoil.upper.points
        ax.plot(points[:, 0], points[:, 1], label="upper", **kwargs)
    if lower:
        points = airfoil.lower.points
        ax.plot(points[:, 0], points[:, 1], label="lower", **kwargs)
    if chord:
        endpoints = np.vstack((airfoil.leading_edge, airfoil.trailing_edge))
        ax.plot(endpoints[:, 0], endpoints[:, 1], linestyle="--", label="chord")
    if camber:
        line = _camber_line(airfoil)
        ax.plot(line[:, 0], line[:, 1], linestyle="-.", label="camber")
    if edges:
        markers = np.vstack(
            (
                airfoil.leading_edge,
                airfoil.trailing_edge_upper,
                airfoil.trailing_edge_lower,
            )
        )
        ax.scatter(markers[:, 0], markers[:, 1], marker="o", label="edges", zorder=3)

    if equal_aspect:
        ax.set_aspect("equal")
    return ax
