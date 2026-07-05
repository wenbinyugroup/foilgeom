# FoilGeom

FoilGeom is a lightweight, robust geometry kernel for airfoil coordinate data.
It turns messy, inconsistently formatted airfoil coordinate files into stable,
validatable, interpolatable, and transformable geometry objects, while
preserving the original input and diagnostics along the way.

The core runtime depends only on NumPy and SciPy. Matplotlib is required only for
plotting and lives behind the `plot` extra.

```python
from foilgeom import Airfoil

foil = Airfoil.read("airfoil.dat", format="auto")
foil.validate().raise_for_errors()

foil_n = foil.normalize()
thickness = foil_n.thickness_at([0.0, 0.25, 0.5, 0.75, 1.0])

dense = foil_n.repanel(n_upper=101, n_lower=101, spacing="cosine")
moved = dense.scale(0.5).rotate(15, degrees=True).translate([1.2, -0.3])
```

```{toctree}
:maxdepth: 2
:caption: User guide

geometry
formats
examples
```

```{toctree}
:maxdepth: 2
:caption: Reference

api
changelog
```

## Indices

- {ref}`genindex`
- {ref}`modindex`
- {ref}`search`
