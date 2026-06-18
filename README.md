# foilgeom

FoilGeom is a lightweight geometry kernel for airfoil coordinate data.

The project focuses on robust 2D airfoil geometry for section and structure
modeling. It intentionally does not include aerodynamic analysis, panel methods,
XFOIL integration, or CAD/mesh generation.

## Scope

The first version targets:

- tolerant Selig and Lednicer coordinate parsing
- robust leading-edge and trailing-edge detection
- upper/lower surface splitting with a stable internal ordering
- open trailing-edge preservation and simple gap adjustment
- mean camber line and thickness from upper/lower surfaces
- interpolation of surface, camber, and contour points
- affine transforms: translate, rotate, scale, mirror
- optional Matplotlib visualization

The internal surface convention is:

- `upper`: leading edge to upper trailing edge
- `lower`: leading edge to lower trailing edge

Keeping this convention everywhere makes interpolation, camber, plotting, and
later structure modeling easier to reason about.

## Install

This repository uses `uv` for Python package management.

```powershell
uv sync
```

For plotting support:

```powershell
uv sync --extra plot
```

For development tools:

```powershell
uv sync --group dev
```

## Basic Commands

```powershell
uv run pytest
uv run ruff check .
uv run ruff format .
```

## Minimal Example

```python
from foilgeom import Airfoil, Surface

af = Airfoil(
    upper=Surface([[0.0, 0.0], [1.0, 0.02]], name="upper"),
    lower=Surface([[0.0, 0.0], [1.0, -0.01]], name="lower"),
    name="demo",
)

print(af.trailing_edge_gap)
```

## Design Notes

The implementation should keep four layers separate:

1. raw file parsing
2. ordered contour topology
3. continuous geometric representation
4. normalized upper/lower functions

The runtime dependency set is intentionally small:

- NumPy for arrays and affine transforms
- SciPy for interpolation and local optimization
- Matplotlib only as an optional plotting dependency
