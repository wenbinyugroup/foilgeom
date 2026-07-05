"""Chordwise spacing generation and validation."""

from __future__ import annotations

import operator

import numpy as np
from numpy.typing import ArrayLike, NDArray

FloatArray = NDArray[np.float64]

__all__ = ["spacing_values"]


def spacing_values(n: int, spacing: str | ArrayLike) -> FloatArray:
    """Return normalized chordwise positions for one surface."""
    try:
        count = operator.index(n)
    except TypeError as error:
        msg = "surface point count must be an integer of at least two"
        raise ValueError(msg) from error
    if isinstance(n, bool) or count < 2:
        msg = "surface point count must be an integer of at least two"
        raise ValueError(msg)
    if isinstance(spacing, str):
        if spacing == "uniform":
            return np.linspace(0.0, 1.0, count)
        if spacing == "cosine":
            angles = np.linspace(0.0, np.pi, count)
            return 0.5 * (1.0 - np.cos(angles))
        msg = "spacing must be 'uniform', 'cosine', or a custom array"
        raise ValueError(msg)

    values = np.array(spacing, dtype=float, copy=True)
    if (
        values.ndim != 1
        or len(values) != count
        or not np.all(np.isfinite(values))
        or values[0] != 0.0
        or values[-1] != 1.0
        or np.any(np.diff(values) <= 0.0)
    ):
        msg = "custom spacing must contain n finite, increasing values from 0 to 1"
        raise ValueError(msg)
    return values
