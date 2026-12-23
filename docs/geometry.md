# Geometry

This document defines the coordinate conventions and the geometry operations
that FoilGeom guarantees. For file formats and parsing, see
[formats.md](formats.md); for worked examples, see [examples.md](examples.md).

## Surface convention

An `Airfoil` holds two `Surface` objects, each stored from the leading edge (LE)
to its own trailing edge (TE):

- `upper`: LE → upper TE
- `lower`: LE → lower TE

Both surfaces share the same leading-edge point (`upper.points[0]` equals
`lower.points[0]`). This convention holds at every stage — after parsing,
normalization, repaneling, and transforms — so downstream code never has to
re-derive orientation.

```python
af.upper.points[0]      # leading edge
af.upper.points[-1]     # upper trailing edge
af.lower.points[-1]     # lower trailing edge
```

Each `Surface` is an immutable dataclass validated on construction: points must
be a finite `(n, 2)` array with at least two rows, and `name` must be `"upper"`
or `"lower"`. Use `surface.copy_with(...)` for immutable updates.

## Edges

`Airfoil` exposes leading/trailing-edge geometry directly:

| Attribute | Meaning |
|---|---|
| `leading_edge` | Shared LE point, `(2,)` |
| `trailing_edge_upper` | Upper TE point |
| `trailing_edge_lower` | Lower TE point |
| `trailing_edge` | Midpoint of the upper and lower TE |
| `trailing_edge_gap` | Distance between upper and lower TE |
| `chord_length` | Distance from LE to TE midpoint |
| `edges` | Immutable `EdgeData` bundling all of the above |

The leading edge is the midpoint of the two surface start points, which coincide
for a well-formed airfoil.

## Normalization

`normalize()` returns a copy expressed in the unit-chord frame. It is always
explicit — reading a file never normalizes.

Given the continuous leading edge `LE` and trailing-edge midpoint `TE`:

```
e_c = (TE - LE) / ||TE - LE||        # chord direction
e_n = (-e_c.y, e_c.x)                # chord normal
c   = ||TE - LE||                    # chord length

xi  = dot(P - LE, e_c) / c
eta = dot(P - LE, e_n) / c
```

After normalization:

- the leading edge is `(0, 0)`
- the trailing-edge midpoint is `(1, 0)`
- an open TE keeps two distinct endpoints straddling `(1, 0)`

Normalization is invariant to translation, rotation, and positive uniform
scaling: `af.rotate(t).translate(v).scale(s).normalize()` matches
`af.normalize()` within interpolation tolerance. It raises `GeometryError` when
the chord length is effectively zero.

### Continuous leading edge

The true leading edge often lies *between* two sampled points. Normalization
fits a local cumulative-arc-length `CubicSpline` through the LE neighborhood and
maximizes the distance to the TE midpoint within that neighborhood only (a local
bound prevents the optimizer from jumping to a far extremum). The refined LE is
inserted as the shared start of both surfaces, and stored in
`metadata["continuous_leading_edge"]`.

## Surface, camber, and thickness queries

On a normalized airfoil, query by chordwise coordinate `xi ∈ [0, 1]`:

```python
af_n.upper_at(xi)      # (n, 2) point(s) on the upper surface
af_n.lower_at(xi)      # (n, 2) point(s) on the lower surface
af_n.camber_at(xi)     # (n, 2) midpoints at equal xi
af_n.thickness_at(xi)  # (n,) chord-normal upper-to-lower distance
af_n.xi_at_thickness(t)  # aftmost xi where the airfoil is at least t thick
```

- A scalar `xi` returns shape `(2,)` (or a float for `thickness_at`); a 1D array
  of length `n` returns `(n, 2)` (or `(n,)`).
- Definitions: `camber(xi) = (upper(xi) + lower(xi)) / 2` and
  `thickness(xi) = upper_eta(xi) - lower_eta(xi)`. This is the chord-normal
  definition; FoilGeom does not compute camber-normal thickness.
- `xi_at_thickness(t)` takes a scalar thickness in chord units and searches from
  the TE forward. It returns `1.0` if the TE is already that thick and raises
  `GeometryError` if no point of either surface reaches `t`.
- Surfaces are modeled with a shape-preserving `PchipInterpolator` (`eta(xi)`),
  which avoids the overshoot of a plain cubic spline. Extrapolation is disabled:
  `xi` outside `[0, 1]` raises `ValueError`.
- Exact and near-duplicate `xi` are handled by keeping one representative per
  chordwise station; a genuine fold-back is a validation issue and is **not**
  silently averaged away.

Two invariants that always hold for a valid normalized airfoil:

```text
# symmetric airfoil: camber eta is ~0
af_n.camber_at(xi)[:, 1] ≈ 0

# open TE thickness equals the normalized gap
af_n.thickness_at(1.0) ≈ af.trailing_edge_gap / af.chord_length
```

## Contour queries

The full contour is not a single-valued `y(x)` near the LE, so `point_at(s)`
uses a cumulative-arc-length `CubicSpline`. The normalized parameter runs upper
TE (`s = 0`) → LE → lower TE (`s = 1`):

```python
af.point_at([0.0, 0.5, 1.0])   # upper TE, ~LE, lower TE
```

## Trailing-edge modes

`with_te(mode=..., gap=...)` returns a copy with the requested TE behavior. Open
trailing edges are preserved by default and never closed implicitly.

| Mode | Effect |
|---|---|
| `preserve` (default) | Leave the gap and surface points unchanged |
| `close` | Smoothly bring the gap to zero |
| `set_gap` | Smoothly adjust to a target `gap` (finite, non-negative) |

`close` and `set_gap` apply a smooth blend weight over the aft region rather than
moving only the last point (which would create a kink):

```
w(xi) = clip((xi - xi0) / (1 - xi0), 0, 1) ** p,    xi0 = 0.9, p = 2
```

Half of the gap correction is applied to each surface.

## Repanel and spacing

`repanel(n_upper, n_lower, spacing)` resamples each surface at new chordwise
positions and rebuilds the airfoil, preserving internal orientation, an open TE,
and the main camber/thickness features within interpolation tolerance.

- `spacing="uniform"` — evenly spaced `xi`.
- `spacing="cosine"` (default) — `xi_j = 0.5 * (1 - cos(j*pi/(N-1)))`, clustering
  points near the LE and TE.
- `spacing=<array>` — a custom, strictly increasing array from 0 to 1.

## Transforms

All transforms reduce to a single affine map `P' = A P + b` and return a **new**
object (the original is never mutated).

| Method | Notes |
|---|---|
| `transform(A, b)` | General affine map; `A` must be invertible |
| `translate(offset)` | Shift all coordinates |
| `rotate(angle, degrees=False, origin=...)` | Rotate about a named or explicit origin |
| `scale(factor, origin=...)` | Uniform or per-axis scale; non-uniform scaling changes the thickness ratio |
| `mirror(axis="chord")` | Reflect across the chord, swap upper/lower, and restore LE → TE orientation |

`origin` accepts `"leading_edge"` (default), `"trailing_edge"`, or an explicit
`(x, y)`. After any transform, `raw_points` is cleared (set to `None`) because
the stored raw input no longer matches the transformed geometry.

A similarity transform (rotation + translation + positive uniform scale) leaves
the normalized geometry unchanged, and mirroring twice restores the original.

## Validation

`validate()` (or `validate_airfoil(af)`) returns a `ValidationReport` with
`errors`, `warnings`, and `metrics`. Parsing performs only minimal structural
checks; full geometric validation is an explicit, separate step.

**Errors** (definitely invalid geometry):

- non-finite points
- fewer than three points on a surface
- negligible chord length relative to the airfoil size
- upper and lower leading edges that do not coincide
- negative sampled thickness (upper and lower surfaces cross)
- a self-intersecting contour

**Warnings** (suspicious but possibly valid):

- an unusually wide trailing-edge gap (> 10% of chord)
- duplicate or near-duplicate points (very short edges)
- chordwise non-monotonicity of a normalized surface

**Metrics** (always reported, as floats): `chord_length`,
`trailing_edge_gap`, `trailing_edge_gap_ratio`, `upper_point_count`,
`lower_point_count`, and — when thickness sampling succeeds — `min_thickness`
and `max_thickness`.

```python
report = af.validate()
report.ok                 # True when there are no errors
report.raise_for_errors() # raises ValidationError only if errors exist
```
