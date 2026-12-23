from pathlib import Path

import numpy as np
import pytest
from numpy.testing import assert_allclose

from foilgeom import Airfoil, GeometryError, Surface

FIXTURES = Path(__file__).parent / "fixtures" / "airfoil"
AIRFOIL_FIXTURES = sorted(FIXTURES.glob("*/*.dat"))


def _normalized_airfoil() -> Airfoil:
    return Airfoil(
        upper=Surface(
            [[0.0, 0.0], [0.25, 0.08], [0.5, 0.1], [0.75, 0.06], [1.0, 0.01]],
            name="upper",
        ),
        lower=Surface(
            [
                [0.0, 0.0],
                [0.25, -0.04],
                [0.5, -0.05],
                [0.75, -0.03],
                [1.0, -0.01],
            ],
            name="lower",
        ),
    )


def test_upper_at_scalar_returns_surface_point() -> None:
    point = _normalized_airfoil().upper_at(0.5)

    assert isinstance(point, np.ndarray)
    assert point.shape == (2,)
    assert_allclose(point, [0.5, 0.1])


def test_upper_at_array_preserves_query_shape_and_interpolates_between_samples() -> (
    None
):
    xi = np.array([0.0, 0.375, 1.0])

    points = _normalized_airfoil().upper_at(xi)

    assert points.shape == (3, 2)
    assert_allclose(points[:, 0], xi)
    assert np.all(np.isfinite(points))
    assert 0.08 < points[1, 1] < 0.1


def test_lower_at_returns_lower_surface_points() -> None:
    points = _normalized_airfoil().lower_at([0.25, 0.5, 1.0])

    assert_allclose(points, [[0.25, -0.04], [0.5, -0.05], [1.0, -0.01]])


def test_camber_at_is_equal_chordwise_surface_midpoint() -> None:
    airfoil = _normalized_airfoil()
    xi = np.array([0.125, 0.5, 0.875])

    camber = airfoil.camber_at(xi)

    assert_allclose(camber, 0.5 * (airfoil.upper_at(xi) + airfoil.lower_at(xi)))


def test_thickness_at_scalar_is_chord_normal_surface_distance() -> None:
    airfoil = _normalized_airfoil()

    thickness = airfoil.thickness_at(0.5)

    assert isinstance(thickness, float)
    assert_allclose(thickness, 0.15)
    assert_allclose(airfoil.thickness_at(1.0), 0.02)


def test_thickness_at_array_returns_one_value_per_chordwise_position() -> None:
    thickness = _normalized_airfoil().thickness_at([0.0, 0.5, 1.0])

    assert isinstance(thickness, np.ndarray)
    assert thickness.shape == (3,)
    assert_allclose(thickness, [0.0, 0.15, 0.02])


@pytest.mark.parametrize("xi", [-0.01, 1.01])
def test_surface_query_rejects_chordwise_positions_outside_unit_interval(
    xi: float,
) -> None:
    with pytest.raises(ValueError, match=r"\[0, 1\]"):
        _normalized_airfoil().upper_at(xi)


def test_upper_at_keeps_outer_point_for_duplicate_chordwise_positions() -> None:
    airfoil = Airfoil(
        upper=Surface(
            [[0.0, 0.0], [0.5, 0.08], [0.5, 0.12], [1.0, 0.0]],
            name="upper",
        ),
        lower=Surface([[0.0, 0.0], [0.5, -0.05], [1.0, 0.0]], name="lower"),
    )

    point = airfoil.upper_at(0.5)

    assert_allclose(point, [0.5, 0.12])


def test_lower_at_keeps_outer_point_for_near_duplicate_positions() -> None:
    near_duplicate_xi = 0.5 + 1e-10
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [0.5, 0.1], [1.0, 0.0]], name="upper"),
        lower=Surface(
            [
                [0.0, 0.0],
                [0.5, -0.08],
                [near_duplicate_xi, -0.12],
                [1.0, 0.0],
            ],
            name="lower",
        ),
    )

    point = airfoil.lower_at(near_duplicate_xi)

    assert_allclose(point, [near_duplicate_xi, -0.12])


def test_surface_query_rejects_significant_chordwise_backtracking() -> None:
    airfoil = Airfoil(
        upper=Surface(
            [[0.0, 0.0], [0.6, 0.1], [0.5, 0.12], [1.0, 0.0]],
            name="upper",
        ),
        lower=Surface([[0.0, 0.0], [0.5, -0.1], [1.0, 0.0]], name="lower"),
    )

    with pytest.raises(GeometryError, match="backtracking"):
        airfoil.upper_at(0.5)


def test_symmetric_airfoil_has_zero_camber() -> None:
    upper = np.array([[0.0, 0.0], [0.3, 0.1], [0.7, 0.08], [1.0, 0.0]])
    airfoil = Airfoil(
        upper=Surface(upper, name="upper"),
        lower=Surface(upper * np.array([1.0, -1.0]), name="lower"),
    )

    camber = airfoil.camber_at(np.linspace(0.0, 1.0, 21))

    assert_allclose(camber[:, 1], 0.0, atol=1e-14)


def test_camber_at_scalar_returns_one_point() -> None:
    camber = _normalized_airfoil().camber_at(0.5)

    assert camber.shape == (2,)
    assert_allclose(camber, [0.5, 0.025])


@pytest.mark.parametrize(
    "path",
    AIRFOIL_FIXTURES,
    ids=lambda path: f"{path.parent.name}-{path.stem}",
)
def test_read_normalize_and_query_real_airfoil_end_to_end(path: Path) -> None:
    airfoil = Airfoil.read(path).normalize()
    xi = np.linspace(0.0, 1.0, 51)

    upper = airfoil.upper_at(xi)
    lower = airfoil.lower_at(xi)
    camber = airfoil.camber_at(xi)
    thickness = airfoil.thickness_at(xi)

    assert np.all(np.isfinite(upper))
    assert np.all(np.isfinite(lower))
    assert_allclose(camber, 0.5 * (upper + lower))
    assert np.all(thickness >= -1e-12)


@pytest.mark.parametrize("xi", [np.nan, np.inf, [[0.25, 0.5]]])
def test_surface_query_rejects_non_finite_or_non_vector_input(xi: object) -> None:
    with pytest.raises(ValueError):
        _normalized_airfoil().upper_at(xi)  # type: ignore[arg-type]


def test_xi_at_thickness_returns_the_aft_position_with_that_thickness() -> None:
    airfoil = _normalized_airfoil()

    # The nose passes through the same thickness; the aft position is wanted.
    xi = airfoil.xi_at_thickness(0.05)

    assert 0.75 < xi < 1.0
    assert_allclose(airfoil.thickness_at(xi), 0.05)
    assert np.all(airfoil.thickness_at(np.linspace(xi, 1.0, 50)[1:]) < 0.05)


def test_xi_at_thickness_is_the_trailing_edge_when_it_is_thick_enough() -> None:
    airfoil = _normalized_airfoil()

    assert airfoil.xi_at_thickness(0.0) == 1.0
    assert airfoil.xi_at_thickness(0.02) == 1.0


def test_xi_at_thickness_rejects_a_thickness_the_airfoil_does_not_reach() -> None:
    with pytest.raises(GeometryError, match="does not reach"):
        _normalized_airfoil().xi_at_thickness(0.5)


@pytest.mark.parametrize("thickness", [-0.1, float("nan"), float("inf")])
def test_xi_at_thickness_rejects_an_invalid_thickness(thickness: float) -> None:
    with pytest.raises(ValueError, match="thickness"):
        _normalized_airfoil().xi_at_thickness(thickness)
