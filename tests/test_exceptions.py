from foilgeom import (
    AirfoilFormatError,
    AmbiguousFormatError,
    FoilGeomError,
    GeometryError,
    ValidationError,
)


def test_public_exceptions_share_the_package_base_exception() -> None:
    assert issubclass(AirfoilFormatError, FoilGeomError)
    assert issubclass(AmbiguousFormatError, AirfoilFormatError)
    assert issubclass(GeometryError, FoilGeomError)
    assert issubclass(ValidationError, FoilGeomError)
