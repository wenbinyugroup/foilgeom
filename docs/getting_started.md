# Getting started

This page takes one airfoil file from reading to a scaled and rotated section.
It uses {download}`naca634221.dat <../tests/fixtures/airfoil/selig/naca634221.dat>`,
a NACA 63(4)-221 airfoil in the Selig format. Download it to follow along, or
use a file of your own.

## Install

FoilGeom needs Python 3.11 or later.

```console
pip install foilgeom
```

Plots need Matplotlib, which the `plot` extra installs:

```console
pip install "foilgeom[plot]"
```

## Read and check a file

```{doctest}
>>> from foilgeom import Airfoil
>>> foil = Airfoil.read("naca634221.dat")
>>> foil.name
'naca634221'
>>> foil.metadata["format"]
'selig'
```

The format is detected; Selig and Lednicer files are supported. Reading keeps
the coordinates as they are in the file. Whether they describe a sound airfoil
is a separate question:

```{doctest}
>>> report = foil.validate()
>>> report.ok
True
>>> round(report.metrics["max_thickness"], 4)
0.21
```

If the report has errors, `report.errors` lists them, and
`report.raise_for_errors()` turns them into an exception.

## Upper and lower surface

An airfoil has two surfaces. Both run from the leading edge to the trailing edge,
whatever the order in the file was:

```{doctest}
>>> foil.upper.points.shape
(26, 2)
>>> print(foil.lower.points[:3])
[[ 0.       0.     ]
 [ 0.00633 -0.01527]
 [ 0.009   -0.01861]]
```

## Look at it

```{eval-rst}
.. plot::
   :filename-prefix: first_plot
   :include-source:
   :alt: NACA 63(4)-221 with its chord line, camber line and edge points

   from foilgeom import Airfoil

   foil = Airfoil.read("naca634221.dat")
   ax = foil.plot(chord=True, camber=True, edges=True)
   ax.legend(ncols=5, loc="upper center", bbox_to_anchor=(0.5, -0.15))
```

`plot` returns the Matplotlib axes and never opens a window. Call `plt.show()` or
`ax.figure.savefig("airfoil.png")` yourself.

## Ask for thickness and camber

Queries work on a normalized airfoil: leading edge at (0, 0), middle of the
trailing edge at (1, 0). The position `xi` runs from 0 to 1 along the chord, and
all lengths are fractions of the chord.

```{doctest}
>>> unit = foil.normalize()
>>> print(unit.thickness_at([0.25, 0.5, 0.75]).round(4))
[0.2011 0.1841 0.0832]
>>> print(unit.camber_at(0.4).round(4))
[0.4    0.0093]
```

The reverse question is where the airfoil has a given thickness. This is the
aftmost position where it is still 2 % of the chord thick:

```{doctest}
>>> round(unit.xi_at_thickness(0.02), 3)
0.907
```

## Scale, rotate and move

Every operation returns a new airfoil and leaves the original alone, so calls can
be chained. Here the section gets a chord of 0.5 and is pitched nose-up by 8
degrees about its leading edge:

```{eval-rst}
.. plot::
   :filename-prefix: transformed
   :include-source:
   :alt: The airfoil at unit chord and a copy at half the chord, pitched nose-up

   from foilgeom import Airfoil

   unit = Airfoil.read("naca634221.dat").normalize()
   section = unit.scale(0.5).rotate(-8, degrees=True).translate([0.25, 0.3])

   ax = unit.plot(color="0.6")
   section.plot(ax=ax, color="tab:blue")
```

## Next steps

- [File formats](formats.md): what the reader accepts and how it tells formats
  apart.
- [Geometry](geometry.md): exact definitions of normalization, thickness,
  trailing-edge modes and validation.
- [Examples](examples.md): repaneling, closed contours, skins and more plots.
