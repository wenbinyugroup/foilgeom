"""Public package interface for foilgeom."""

from foilgeom.core import Airfoil, EdgeData, Surface
from foilgeom.exceptions import (
    AirfoilFormatError,
    AmbiguousFormatError,
    FoilGeomError,
    GeometryError,
    ValidationError,
)
from foilgeom.io import read_airfoil
from foilgeom.validation import ValidationReport, validate_airfoil

__all__ = [
    "Airfoil",
    "AirfoilFormatError",
    "AmbiguousFormatError",
    "EdgeData",
    "FoilGeomError",
    "GeometryError",
    "read_airfoil",
    "Surface",
    "ValidationError",
    "ValidationReport",
    "validate_airfoil",
]
