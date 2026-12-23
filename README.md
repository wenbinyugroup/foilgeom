# foilgeom

FoilGeom is a lightweight, robust geometry kernel for airfoil coordinate data.

It turns messy, inconsistently formatted airfoil coordinate files into stable,
validatable, interpolatable, and transformable geometry objects, while
preserving the original input and diagnostics along the way. It focuses on 2D
airfoil geometry for section and structure modeling, and intentionally does not
include aerodynamic analysis, panel methods, XFOIL integration, or CAD/mesh
generation.

## Install

```console
pip install foilgeom            # core install (NumPy + SciPy only)
pip install "foilgeom[plot]"    # add optional Matplotlib plotting
```

The core runtime depends only on NumPy and SciPy. Matplotlib is required only
for plotting and lives behind the `plot` extra.

## Quick start

```python
from foilgeom import Airfoil

# 1. Read (tolerant Selig/Lednicer parsing; never normalizes on read)
foil = Airfoil.read("airfoil.dat", format="auto")

# 2. Validate geometry explicitly (parsing success != valid geometry)
report = foil.validate()
report.raise_for_errors()          # raises ValidationError only if errors exist

# 3. Normalize into the unit-chord frame: LE at (0, 0), TE mid at (1, 0)
foil_n = foil.normalize()

# 4. Query surfaces, camber, and thickness at chordwise positions xi in [0, 1]
xi = [0.0, 0.25, 0.5, 0.75, 1.0]
upper = foil_n.upper_at(xi)        # shape (5, 2)
lower = foil_n.lower_at(xi)        # shape (5, 2)
camber = foil_n.camber_at(xi)      # shape (5, 2)
thickness = foil_n.thickness_at(xi)  # shape (5,)

# 5. Repanel and transform (immutable; each call returns a new Airfoil)
dense = foil_n.repanel(n_upper=101, n_lower=101, spacing="cosine")
moved = dense.scale(0.5).rotate(15, degrees=True).translate([1.2, -0.3])

# 6. Plot (requires the `plot` extra); returns a Matplotlib Axes, never shows
ax = moved.plot(chord=True, camber=True, edges=True)
```

A scalar `xi` returns a shape `(2,)` point; a 1D array of length `n` returns
shape `(n, 2)` (or `(n,)` for `thickness_at`).

## Documentation

The user documentation is at <https://wenbinyugroup.github.io/foilgeom>:

- [Getting started](https://wenbinyugroup.github.io/foilgeom/getting_started.html)
- [File formats](https://wenbinyugroup.github.io/foilgeom/formats.html)
- [Geometry](https://wenbinyugroup.github.io/foilgeom/geometry.html): definitions
  of normalization, thickness, trailing-edge modes, and validation
- [Examples](https://wenbinyugroup.github.io/foilgeom/examples.html)
- [API reference](https://wenbinyugroup.github.io/foilgeom/api.html)
- [Changelog](https://wenbinyugroup.github.io/foilgeom/changelog.html)

## Public API

Exported from the top-level `foilgeom` package:

| Symbol | Purpose |
|---|---|
| `Airfoil` | Main entry point: upper/lower surfaces plus geometry operations |
| `Surface` | One surface, stored leading edge to trailing edge |
| `EdgeData` | Immutable LE/TE summary (`Airfoil.edges`) |
| `read_airfoil` | Read a coordinate file (also `Airfoil.read`) |
| `validate_airfoil` | Validate geometry (also `Airfoil.validate`) |
| `ValidationReport` | Errors, warnings, and metrics with `raise_for_errors()` |
| `FoilGeomError` | Base exception |
| `AirfoilFormatError` | Input cannot be parsed as the requested format |
| `AmbiguousFormatError` | Automatic format detection is inconclusive |
| `GeometryError` | An operation cannot produce valid geometry |
| `ValidationError` | Raised by `raise_for_errors()` |

Key `Airfoil` operations: `read`, `validate`, `normalize`, `with_te`,
`upper_at`, `lower_at`, `camber_at`, `thickness_at`, `xi_at_thickness`,
`point_at`, `repanel`, `transform`, `translate`, `rotate`, `scale`, `mirror`,
`plot`.

## Conventions

Surfaces are always stored leading edge to trailing edge:

- `upper`: leading edge → upper trailing edge
- `lower`: leading edge → lower trailing edge

Both surfaces share the same leading-edge point. Keeping this convention
everywhere makes interpolation, camber, plotting, and later structure modeling
easier to reason about. See [Geometry](https://wenbinyugroup.github.io/foilgeom/geometry.html) for the
full coordinate definitions.

## Scope

The first version targets:

- tolerant Selig and Lednicer coordinate parsing
- robust leading-edge and trailing-edge detection
- upper/lower surface splitting with a stable internal ordering
- open trailing-edge preservation and simple gap adjustment
- mean camber line and thickness from upper/lower surfaces
- interpolation of surface, camber, and contour points
- affine transforms: translate, rotate, scale, mirror
- geometry validation with errors, warnings, and metrics
- optional Matplotlib visualization

It intentionally does **not** include NACA/CST/PARSEC generators, XFOIL or panel
methods, scan smoothing, Bezier/NURBS fitting, multi-element airfoils,
camber-normal thickness, or CAD/mesh generation.

## Development

This repository uses [`uv`](https://docs.astral.sh/uv/) for package management.

```powershell
uv sync --group dev
uv run pytest
uv run ruff check .
uv run ruff format .
```

Plotting tests skip automatically unless the `plot` extra is installed; run them
with `uv run --extra plot pytest tests/test_plotting.py`.

The documentation is written in MyST Markdown under `docs/`. CI runs its examples
and publishes it to GitHub Pages from `main`. Build it locally with:

```powershell
uv run --group docs sphinx-build -b html -W docs docs/_build/html
uv run --group docs sphinx-build -b doctest docs docs/_build/doctest
```

### Releasing

Set the version in `pyproject.toml`, move the `[Unreleased]` entries of
`CHANGELOG.md` under that version, and push a matching tag such as `v0.1.0`. The
release workflow then tests, builds, and publishes the package to PyPI.

## Design notes

The implementation keeps four layers separate:

1. raw file parsing
2. ordered contour topology
3. continuous geometric representation
4. normalized upper/lower functions

No single `argmin(x)`, fixed threshold, or implicit cleanup step is allowed to
stand in for format parsing, topology classification, continuous geometry
estimation, and function interpolation at once.
