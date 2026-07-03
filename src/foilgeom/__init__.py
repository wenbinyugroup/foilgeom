"""Public package interface for foilgeom."""

from foilgeom.core import Airfoil, EdgeData, Surface
from foilgeom.exceptions import (
    AirfoilFormatError,
    AmbiguousFormatError,
    FoilGeomError,
    GeometryError,
    ValidationError,
)
from foilgeom.validation import ValidationReport

__all__ = [
    "Airfoil",
    "AirfoilFormatError",
    "AmbiguousFormatError",
    "EdgeData",
    "FoilGeomError",
    "GeometryError",
    "Surface",
    "ValidationError",
    "ValidationReport",
]
