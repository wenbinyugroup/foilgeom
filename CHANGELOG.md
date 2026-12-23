# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project aims to
follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Core data model: immutable `Surface`, `Airfoil`, and `EdgeData`.
- Exception hierarchy: `FoilGeomError`, `AirfoilFormatError`,
  `AmbiguousFormatError`, `GeometryError`, `ValidationError`.
- Tolerant text parsing (`parse_numeric_rows`) with comment, separator, Fortran
  exponent, non-finite, and adjacent-duplicate handling plus parse metadata.
- Selig parser with TE endpoint scoring, discrete LE split search, and chordwise
  projection validation.
- Lednicer parser and constrained automatic format detection;
  `read_airfoil(path, format="auto" | "selig" | "lednicer")` and `Airfoil.read`.
- Continuous leading-edge refinement, unit-chord `normalize()`, and trailing-edge
  modes `with_te(mode="preserve" | "close" | "set_gap")`.
- Surface interpolation with `PchipInterpolator`: `upper_at`, `lower_at`,
  `camber_at`, `thickness_at`, and contour `point_at`.
- `Airfoil.xi_at_thickness`: aftmost chordwise position with a given thickness.
- Repaneling with uniform, cosine, and custom spacing.
- Affine transforms: `transform`, `translate`, `rotate`, `scale`, and chord
  `mirror`.
- Geometry validation (`validate` / `validate_airfoil`) producing a
  `ValidationReport` of errors, warnings, and metrics with `raise_for_errors()`.
- Optional Matplotlib plotting (`Airfoil.plot`) behind the `plot` extra, with a
  lazy import and a clear error when the dependency is absent.
- User documentation: `README`, `docs/geometry.md`, `docs/formats.md`,
  `docs/examples.md`.
- Continuous integration running Ruff and pytest.

## Version plan

- **0.1.0** — First public release covering the scope above: tolerant Selig and
  Lednicer parsing, robust LE/TE detection, normalization, surface/camber/
  thickness queries, repaneling, affine transforms, validation, and optional
  plotting.
- **Later** — Extensions considered only after the core geometry is stable, e.g.
  shape generators, additional smoothing, or export helpers. Out of scope for the
  first version: NACA/CST/PARSEC generators, XFOIL/panel methods, scan smoothing,
  Bezier/NURBS fitting, multi-element airfoils, camber-normal thickness, and
  CAD/mesh generation.
