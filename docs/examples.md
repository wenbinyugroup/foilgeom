# Examples

Short solutions for common tasks. They use the same file as
[Getting started](getting_started.md); the definitions behind them are in
[Geometry](geometry.md).

## Repanel an airfoil

`repanel` places new points on both surfaces. Cosine spacing, the default,
clusters them near the leading and trailing edge:

```{eval-rst}
.. plot::
   :filename-prefix: repaneled
   :include-source:
   :alt: The points of the file above the points after repaneling with cosine spacing

   import matplotlib.pyplot as plt
   from foilgeom import Airfoil

   foil = Airfoil.read("naca634221.dat").normalize()
   dense = foil.repanel(n_upper=61, n_lower=61, spacing="cosine")

   fig, axes = plt.subplots(2, 1, figsize=(7, 4.4), sharex=True)
   for ax, airfoil, title in zip(axes, (foil, dense), ("file", "repaneled")):
       airfoil.plot(ax=ax, marker=".")
       ax.set_title(title)
```

Even spacing and positions of your own work as well:

```{testcode}
import numpy as np
from foilgeom import Airfoil

foil = Airfoil.read("naca634221.dat").normalize()

even = foil.repanel(n_upper=80, n_lower=80, spacing="uniform")

xi = np.linspace(0, 1, 100) ** 2          # strictly increasing from 0 to 1
custom = foil.repanel(n_upper=100, n_lower=100, spacing=xi)
```

An open trailing edge stays open. To see how much the shape changed, compare the
thickness at the same positions:

```{testcode}
check = np.linspace(0, 1, 50)
assert np.allclose(foil.thickness_at(check), even.thickness_at(check), atol=1e-3)
```

## Get one contour for CAD or meshing

Both surfaces start at the leading edge, so the contour from the upper trailing
edge around the nose to the lower trailing edge is:

```{testcode}
upper, lower = foil.upper.points, foil.lower.points
contour = np.vstack([upper[::-1], lower[1:]])     # the leading edge only once
```

If the airfoil has a closed trailing edge, the first and the last point are the
same.

## Find where two skins meet

Two skins of thickness `t` on the inside of a blade touch each other where the
airfoil is `2 * t` thick. Thicknesses are fractions of the chord:

```{testcode}
chord, t = 0.4, 0.002
xi = foil.xi_at_thickness(2 * t / chord)
print(f"skins meet at x = {xi * chord:.3f}")
```

```{testoutput}
skins meet at x = 0.376
```

## Close or open the trailing edge

```{testcode}
closed = foil.with_te(mode="close")
blunt = foil.with_te(mode="set_gap", gap=0.005)
print(round(blunt.trailing_edge_gap, 4))
```

```{testoutput}
0.005
```

The change is spread over the last 10 % of the chord, so there is no kink.

## Read a folder of files

Every error raised for bad input derives from `FoilGeomError`:

```{testcode}
from pathlib import Path
from foilgeom import FoilGeomError

airfoils = {}
for path in Path(".").glob("*.dat"):
    try:
        airfoil = Airfoil.read(path)
        airfoil.validate().raise_for_errors()
    except FoilGeomError as error:
        print(f"{path.name}: {error}")
    else:
        airfoils[path.stem] = airfoil.normalize()
```

## Control a plot

Each element can be switched on or off. Further keyword arguments go to the lines
of both surfaces, and `ax` draws into axes you already have. The second file is
{download}`goe391.dat <../tests/fixtures/airfoil/selig/goe391.dat>`:

```{eval-rst}
.. plot::
   :filename-prefix: two_airfoils
   :include-source:
   :alt: Two airfoils drawn into the same axes for comparison

   import matplotlib.pyplot as plt
   from foilgeom import Airfoil

   fig, ax = plt.subplots()
   Airfoil.read("naca634221.dat").plot(ax=ax, color="tab:blue", linewidth=2)
   Airfoil.read("goe391.dat").plot(ax=ax, color="tab:orange", camber=True)
```

Without Matplotlib everything except `plot` works, and `plot` raises an
`ImportError` that names the extra to install.
