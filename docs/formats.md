# File formats

FoilGeom reads the two common airfoil coordinate conventions, Selig and
Lednicer, plus tolerant variants of each. Reading never normalizes or overwrites
the original data.

```python
from foilgeom import read_airfoil, Airfoil

foil = read_airfoil("airfoil.dat", format="auto")   # or Airfoil.read(...)
```

`format` accepts `"auto"` (default), `"selig"`, or `"lednicer"`. Any other value
raises `ValueError`.

## Tolerant numeric parsing

Both formats share a common text layer (`parse_numeric_rows`) that:

- skips blank lines and unparseable text;
- skips the title: the first non-blank line, unless it starts with numbers, so
  `BOEING 707 .08 SPAN AIRFOIL` does not become a point;
- strips `#`, `!`, and `//` comments;
- accepts comma, space, and tab separators;
- converts Fortran `D`/`d` exponents (e.g. `1.0D-2`);
- uses the first two parseable floats on each coordinate line;
- rejects non-finite values (`NaN`, `Inf`);
- removes adjacent duplicate points.

It returns the points plus an immutable `ParseMetadata` with `total_lines`,
`parsed_lines`, `ignored_lines`, and `removed_duplicates`, so
`len(points) == parsed_lines - removed_duplicates`. This layer only extracts text
structure; it makes no geometric decisions.

## Selig

A Selig file is a single ordered contour, typically upper TE → LE → lower TE, but
the parser does **not** assume the LE or TE sits at a fixed coordinate. Topology
is recovered by:

1. scoring the first and last points as a plausible upper/lower TE pair;
2. using the TE midpoint as the geometric reference;
3. searching for a discrete LE split candidate (not a single `argmin(x)`);
4. validating both branches with a local candidate comparison and chordwise
   projection, so an isolated outlier cannot drive the split;
5. splitting and unifying both surfaces to LE → TE;
6. preserving `raw_points` and topology diagnostics in `metadata`.

Diagnostics recorded include the split index, input branch order, local split
score, TE endpoint score, and each surface's chordwise backtracking ratio.
Definitely invalid input — a zero chord, a non-TE endpoint pair, or
indistinguishable upper/lower branches — raises `GeometryError`. Low-confidence
topology surfaces as warnings rather than silently succeeding.

Selig parsing handles rotated, translated, scaled, and reversed input, or gives a
clear error.

## Lednicer

A Lednicer file declares its upper and lower point counts, then lists the two
surfaces. FoilGeom only treats input as Lednicer when the declared counts are
integers that match the coordinate data that follows. Both variants are
supported: the two counts on one line, or on two adjacent lines.

Because Lednicer already separates the surfaces, parsing:

1. splits the data groups by the declared counts;
2. determines each group's direction;
3. handles duplicated LE/TE points;
4. unifies both surfaces to LE → TE.

Both LE → TE and TE → LE surface orderings in the source are normalized to the
internal LE → TE convention.

## Automatic detection

`looks_like_lednicer` is a constrained heuristic: it requires integer point-count
declarations, a matching subsequent count, and consistent surface structure. It
does **not** decide the format from the first numeric line containing two
integers alone. When the format cannot be determined reliably, `format="auto"`
raises `AmbiguousFormatError` rather than guessing.

All three entry points (`auto`, `selig`, `lednicer`) are supported and tested.

## Reading is not validating

A successful read means the file was parsed and split into a consistent
topology. It does **not** mean the geometry is valid. Always validate explicitly:

```python
foil = Airfoil.read("airfoil.dat")
foil.validate().raise_for_errors()
```

See [geometry.md](geometry.md) for what validation checks.
