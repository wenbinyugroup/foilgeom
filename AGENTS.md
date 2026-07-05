# Agent Notes

This repository is `foilgeom`, a small Python package for robust airfoil
coordinate geometry. Treat it as a pure geometry kernel, not as an aerodynamic
analysis package.

## Project Intent

Build a lightweight tool for:

- reading tolerant Selig and Lednicer airfoil coordinate files
- finding leading and trailing edges robustly
- splitting contours into upper/lower surfaces
- preserving and adjusting open trailing edges
- computing chord-normal mean camber and thickness
- interpolating surface, camber, and contour points
- applying simple affine transforms
- optionally plotting with Matplotlib

Do not add aerodynamic polar analysis, XFOIL integration, panel methods, NACA
generators, CAD kernels, or mesh generation unless explicitly requested.

## Core Invariants

The internal representation must use:

- `upper`: leading edge to upper trailing edge
- `lower`: leading edge to lower trailing edge

Parsing may be tolerant, but geometry should validate assumptions explicitly.
Keep raw input data separate from cleaned and normalized data whenever possible.

Prefer this pipeline:

1. raw file
2. ordered contour topology
3. continuous geometric representation
4. normalized upper/lower functions

Do not let a single `argmin(x)` or fixed threshold stand in for all four
layers.

## Dependencies

Runtime dependencies should stay minimal:

- `numpy`
- `scipy`

Optional dependencies:

- `matplotlib` under the `plot` extra

Development dependencies are managed through `uv` dependency groups (`dev` for
tests and linting, `docs` for the documentation build).

## Commands

Use `uv` for package and environment management.

```powershell
uv sync
uv sync --group dev
uv run pytest
uv run ruff check .
uv run ruff format .
```

## Documentation

User docs live in `docs/` as a Sphinx site written in MyST Markdown
(`myst-parser`); the API reference is generated from docstrings with `autodoc`.
Build the HTML locally with:

```powershell
uv run --group docs sphinx-build -b html -W docs docs/_build/html
```

`-W` treats warnings as errors, matching CI. Keep the Markdown sources
GitHub-renderable, and add new pages to a `{toctree}` in `docs/index.md`.

## Code Style

- Prefer small dataclasses and functions over early heavy class hierarchies.
- Keep transforms immutable by default: return new objects.
- Add validation reports for questionable geometry instead of silently guessing.
- Keep plotting optional and return Matplotlib `Axes`; do not call `plt.show()`.
- Add focused tests for geometry invariants and edge cases.
- Do not over-engineering.
- Discourage defensive programming; Encourage fail fast.
