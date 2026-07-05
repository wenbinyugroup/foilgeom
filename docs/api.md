# API reference

Generated from the package docstrings. All symbols listed here are exported from
the top-level `foilgeom` package.

## Core data model

```{eval-rst}
.. autoclass:: foilgeom.Airfoil
   :members:

.. autoclass:: foilgeom.Surface
   :members:

.. autoclass:: foilgeom.EdgeData
   :members:
```

## Reading files

```{eval-rst}
.. autofunction:: foilgeom.read_airfoil
```

## Validation

```{eval-rst}
.. autofunction:: foilgeom.validate_airfoil

.. autoclass:: foilgeom.ValidationReport
   :members:
```

## Exceptions

```{eval-rst}
.. autoexception:: foilgeom.FoilGeomError
.. autoexception:: foilgeom.AirfoilFormatError
.. autoexception:: foilgeom.AmbiguousFormatError
.. autoexception:: foilgeom.GeometryError
.. autoexception:: foilgeom.ValidationError
```
