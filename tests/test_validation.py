import pytest

from foilgeom import ValidationError, ValidationReport


def test_validation_report_is_ok_without_errors() -> None:
    report = ValidationReport(
        errors=[],
        warnings=["trailing-edge gap is large"],
        metrics={"chord_length": 1.0},
    )

    assert report.ok
    report.raise_for_errors()


def test_validation_report_raises_with_all_errors() -> None:
    report = ValidationReport(
        errors=["chord length is zero", "surfaces cross"],
        warnings=[],
        metrics={},
    )

    with pytest.raises(ValidationError, match="chord length is zero.*surfaces cross"):
        report.raise_for_errors()
