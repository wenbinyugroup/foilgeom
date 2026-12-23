# FoilGeom

FoilGeom reads airfoil coordinate files and turns them into clean geometry. It
finds the leading and trailing edge, separates the upper and lower surface, and
answers questions such as how thick the airfoil is at 30 % chord. It is meant for
building sections and structural models, and does no aerodynamic analysis.

```{eval-rst}
.. plot::
   :filename-prefix: overview
   :alt: A NACA 63(4)-221 airfoil with its chord and camber line

   from foilgeom import Airfoil

   ax = Airfoil.read("naca634221.dat").plot(chord=True, camber=True)
   ax.legend(ncols=4, loc="upper center", bbox_to_anchor=(0.5, -0.15))
```

```console
pip install foilgeom
```

```python
from foilgeom import Airfoil

foil = Airfoil.read("airfoil.dat")        # Selig or Lednicer, detected
foil.validate().raise_for_errors()

unit = foil.normalize()                   # leading edge (0, 0), trailing edge (1, 0)
thickness = unit.thickness_at([0.25, 0.5, 0.75])
section = unit.scale(0.5).rotate(-8, degrees=True)
```

New here? Start with [Getting started](getting_started.md).

```{toctree}
:maxdepth: 2
:caption: User guide

getting_started
formats
geometry
examples
```

```{toctree}
:maxdepth: 2
:caption: Reference

api
changelog
```
