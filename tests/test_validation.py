from pathlib import Path

import numpy as np
import pytest

from foilgeom import (
    Airfoil,
    Surface,
    ValidationError,
    ValidationReport,
    read_airfoil,
    validate_airfoil,
)

FIXTURES = Path(__file__).parent / "fixtures" / "airfoil"
AIRFOIL_FIXTURES = sorted(FIXTURES.glob("*/*.dat"))


def _valid_airfoil() -> Airfoil:
    upper = np.array([[0.0, 0.0], [0.25, 0.09], [0.5, 0.1], [0.75, 0.07], [1.0, 0.01]])
    lower = np.array(
        [[0.0, 0.0], [0.25, -0.05], [0.5, -0.06], [0.75, -0.03], [1.0, -0.01]]
    )
    return Airfoil(
        upper=Surface(upper, name="upper"),
        lower=Surface(lower, name="lower"),
    )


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


def test_valid_airfoil_reports_no_errors_or_warnings() -> None:
    report = _valid_airfoil().validate()

    assert report.ok
    assert report.errors == []
    assert report.warnings == []


def test_report_exposes_expected_metrics() -> None:
    report = _valid_airfoil().validate()

    assert report.metrics["upper_point_count"] == 5.0
    assert report.metrics["lower_point_count"] == 5.0
    assert report.metrics["chord_length"] == pytest.approx(1.0)
    assert report.metrics["trailing_edge_gap"] == pytest.approx(0.02)
    assert report.metrics["trailing_edge_gap_ratio"] == pytest.approx(0.02)
    assert report.metrics["max_thickness"] > report.metrics["min_thickness"] > 0.0


def test_validate_airfoil_function_matches_method() -> None:
    airfoil = _valid_airfoil()

    assert validate_airfoil(airfoil).metrics == airfoil.validate().metrics


def test_insufficient_points_is_an_error() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [1.0, 0.0]], name="upper"),
        lower=Surface([[0.0, 0.0], [0.5, -0.05], [1.0, 0.0]], name="lower"),
    )

    report = airfoil.validate()

    assert not report.ok
    assert any("at least" in error for error in report.errors)


def test_zero_chord_is_an_error() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [0.0, 0.5], [1.0, 0.0]], name="upper"),
        lower=Surface([[0.0, 0.0], [0.0, -0.5], [-1.0, 0.0]], name="lower"),
    )

    report = airfoil.validate()

    assert any("chord" in error for error in report.errors)


def test_separated_leading_edges_are_an_error() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.02], [0.5, 0.1], [1.0, 0.01]], name="upper"),
        lower=Surface([[0.0, -0.02], [0.5, -0.06], [1.0, -0.01]], name="lower"),
    )

    report = airfoil.validate()

    assert any("leading edges" in error for error in report.errors)


def test_crossed_surfaces_produce_negative_thickness_error() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [0.5, -0.05], [1.0, 0.0]], name="upper"),
        lower=Surface([[0.0, 0.0], [0.5, 0.05], [1.0, 0.0]], name="lower"),
    )

    report = airfoil.validate()

    assert any("cross" in error for error in report.errors)


def test_self_intersecting_contour_is_an_error() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [0.3, 0.1], [0.6, -0.2], [1.0, 0.01]], name="upper"),
        lower=Surface([[0.0, 0.0], [0.5, -0.06], [1.0, -0.01]], name="lower"),
    )

    report = airfoil.validate()

    assert any("self-intersect" in error for error in report.errors)


def test_wide_trailing_edge_gap_is_a_warning() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [0.5, 0.1], [1.0, 0.1]], name="upper"),
        lower=Surface([[0.0, 0.0], [0.5, -0.06], [1.0, -0.1]], name="lower"),
    )

    report = airfoil.validate()

    assert report.ok
    assert any("trailing-edge gap" in warning for warning in report.warnings)


def test_near_duplicate_points_produce_a_warning() -> None:
    airfoil = Airfoil(
        upper=Surface(
            [[0.0, 0.0], [0.5, 0.1], [0.5 + 1e-12, 0.1], [1.0, 0.01]], name="upper"
        ),
        lower=Surface([[0.0, 0.0], [0.5, -0.06], [1.0, -0.01]], name="lower"),
    )

    report = airfoil.validate()

    assert any("near-duplicate" in warning for warning in report.warnings)


def test_raise_for_errors_only_raises_with_errors() -> None:
    valid = _valid_airfoil().validate()
    valid.raise_for_errors()

    crossed = Airfoil(
        upper=Surface([[0.0, 0.0], [0.5, -0.05], [1.0, 0.0]], name="upper"),
        lower=Surface([[0.0, 0.0], [0.5, 0.05], [1.0, 0.0]], name="lower"),
    ).validate()

    with pytest.raises(ValidationError):
        crossed.raise_for_errors()


@pytest.mark.parametrize(
    "path",
    AIRFOIL_FIXTURES,
    ids=lambda path: f"{path.parent.name}-{path.stem}",
)
def test_real_airfoils_validate_without_errors(path: Path) -> None:
    report = read_airfoil(path).validate()

    assert report.ok, report.errors
    assert report.metrics["chord_length"] > 0.0
