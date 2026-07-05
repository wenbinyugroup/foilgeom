# Examples

Worked examples for repaneling and plotting. See [geometry.md](geometry.md) for
the underlying definitions and [formats.md](formats.md) for reading files.

## Repanel to a cosine distribution

Resample an airfoil onto a denser, LE/TE-clustered grid while preserving the
geometry:

```python
from foilgeom import Airfoil

foil = Airfoil.read("airfoil.dat").normalize()

dense = foil.repanel(n_upper=121, n_lower=121, spacing="cosine")

# Point counts and orientation are preserved; the shared LE still matches.
assert len(dense.upper.points) == 121
assert (dense.upper.points[0] == dense.lower.points[0]).all()
```

Compare camber and thickness on a shared grid to confirm fidelity:

```python
import numpy as np

xi = np.linspace(0.0, 1.0, 50)
before = foil.thickness_at(xi)
after = dense.thickness_at(xi)
assert np.allclose(before, after, atol=1e-3)
```

### Uniform and custom spacing

```python
foil.repanel(n_upper=80, n_lower=80, spacing="uniform")

# A custom, strictly increasing array from 0 to 1
xi = 0.5 * (1 - np.cos(np.linspace(0, np.pi, 100)))
foil.repanel(n_upper=100, n_lower=100, spacing=xi)
```

An open trailing edge stays open through repaneling.

## Plotting

Plotting requires the optional `plot` extra:

```powershell
uv sync --extra plot
```

`plot(...)` draws onto a Matplotlib `Axes` and returns it. The library never
calls `plt.show()` and never controls the GUI event loop, so you stay in charge
of display and saving.

```python
import matplotlib.pyplot as plt
from foilgeom import Airfoil

foil = Airfoil.read("airfoil.dat").normalize()

ax = foil.plot(
    upper=True,
    lower=True,
    chord=True,
    camber=True,
    edges=True,
    equal_aspect=True,
)
ax.legend()
ax.figure.savefig("airfoil.png", dpi=150)
```

Toggle any element independently, and pass your own `Axes` to compose subplots:

```python
fig, (ax_left, ax_right) = plt.subplots(1, 2)

foil.plot(ax=ax_left, camber=True)
foil.repanel(n_upper=60, n_lower=60, spacing="cosine").plot(ax=ax_right, edges=True)
```

Extra keyword arguments are forwarded to the upper/lower surface line plots, e.g.
`foil.plot(lower=False, color="tab:blue", linewidth=2)`.

### Without the plot extra

If Matplotlib is not installed, importing `foilgeom` and using all geometry
features still works. Only calling `plot()` raises a clear error:

```python
foil.plot()
# ImportError: plotting requires Matplotlib; install the optional dependency
# with pip install 'foilgeom[plot]'
```
