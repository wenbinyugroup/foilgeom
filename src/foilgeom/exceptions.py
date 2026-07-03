"""Public exceptions raised by foilgeom."""


class FoilGeomError(Exception):
    """Base class for all foilgeom errors."""


class AirfoilFormatError(FoilGeomError):
    """Raised when airfoil input cannot be parsed as the requested format."""


class AmbiguousFormatError(AirfoilFormatError):
    """Raised when automatic format detection is inconclusive."""


class GeometryError(FoilGeomError):
    """Raised when an operation cannot produce valid airfoil geometry."""


class ValidationError(FoilGeomError):
    """Raised when a validation report contains errors."""
