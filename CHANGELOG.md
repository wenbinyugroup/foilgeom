# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project aims to
follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-23

First public release.

### Added

- Reading of Selig and Lednicer files with `Airfoil.read` or `read_airfoil`. The
  format is detected or given with `format`. Titles with numbers, comments, commas,
  Fortran exponents, and repeated points are handled; the original points and the
  parsing diagnostics are kept.
- Immutable data model `Airfoil`, `Surface`, and `EdgeData`, with both surfaces
  stored from the leading to the trailing edge.
- `normalize`: unit-chord frame with a leading edge located between the points of
  the file.
- Queries by chordwise position: `upper_at`, `lower_at`, `camber_at`, and
  `thickness_at`; by arc length: `point_at`.
- `xi_at_thickness`: the aftmost chordwise position with a given thickness.
- `with_te`: preserve, close, or set the trailing-edge gap.
- `repanel` with uniform, cosine, or custom spacing.
- `transform`, `translate`, `rotate`, `scale`, and `mirror`.
- `validate`: a `ValidationReport` with errors, warnings, and metrics.
- `plot`, with the optional `plot` extra (Matplotlib).
- Exceptions derived from `FoilGeomError`.
- [User documentation](https://wenbinyugroup.github.io/foilgeom).

[Unreleased]: https://github.com/wenbinyugroup/foilgeom/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/wenbinyugroup/foilgeom/releases/tag/v0.1.0
