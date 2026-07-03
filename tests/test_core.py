import numpy as np
import pytest

from foilgeom import Airfoil, Surface


def test_airfoil_edges_use_surface_endpoints() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [1.0, 0.02]], name="upper"),
        lower=Surface([[0.0, 0.0], [1.0, -0.01]], name="lower"),
    )

    assert airfoil.leading_edge.tolist() == [0.0, 0.0]
    assert airfoil.trailing_edge.tolist() == [1.0, 0.005]
    assert airfoil.trailing_edge_gap == pytest.approx(0.03)
    assert airfoil.chord_length == pytest.approx((1.0**2 + 0.005**2) ** 0.5)


def test_surface_rejects_non_point_array() -> None:
    with pytest.raises(ValueError, match="shape"):
        Surface([0.0, 1.0], name="upper")


@pytest.mark.parametrize(
    ("points", "message"),
    [
        ([[0.0, 0.0]], "at least two"),
        ([[0.0, 0.0], [np.nan, 0.0]], "finite"),
        ([[0.0, 0.0], [np.inf, 0.0]], "finite"),
    ],
)
def test_surface_rejects_insufficient_or_non_finite_points(
    points: list[list[float]], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        Surface(points, name="upper")


def test_surface_rejects_unknown_name() -> None:
    with pytest.raises(ValueError, match="upper.*lower"):
        Surface([[0.0, 0.0], [1.0, 0.0]], name="top")  # type: ignore[arg-type]


def test_surface_owns_a_copy_of_input_points() -> None:
    points = np.array([[0.0, 0.0], [1.0, 0.1]])
    surface = Surface(points, name="upper")

    points[1, 1] = 9.0

    assert surface.trailing_edge.tolist() == [1.0, 0.1]


def test_surface_copy_with_returns_updated_surface_without_mutating_original() -> None:
    surface = Surface([[0.0, 0.0], [1.0, 0.1]], name="upper")

    updated = surface.copy_with(points=[[0.0, 0.0], [2.0, 0.2]])

    assert updated is not surface
    assert updated.name == "upper"
    assert updated.points.tolist() == [[0.0, 0.0], [2.0, 0.2]]
    assert surface.points.tolist() == [[0.0, 0.0], [1.0, 0.1]]


def test_airfoil_preserves_geometry_metadata() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [1.0, 0.1]], name="upper"),
        lower=Surface([[0.0, 0.0], [1.0, -0.1]], name="lower"),
        metadata={"format": "selig"},
    )

    assert airfoil.metadata == {"format": "selig"}


def test_airfoil_owns_a_copy_of_metadata() -> None:
    metadata: dict[str, object] = {"format": "selig"}
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [1.0, 0.1]], name="upper"),
        lower=Surface([[0.0, 0.0], [1.0, -0.1]], name="lower"),
        metadata=metadata,
    )

    metadata["format"] = "lednicer"

    assert airfoil.metadata == {"format": "selig"}


def test_airfoil_copy_with_returns_updated_airfoil_without_mutating_original() -> None:
    airfoil = Airfoil(
        upper=Surface([[0.0, 0.0], [1.0, 0.1]], name="upper"),
        lower=Surface([[0.0, 0.0], [1.0, -0.1]], name="lower"),
        name="original",
    )

    updated = airfoil.copy_with(name="updated", metadata={"derived": True})

    assert updated is not airfoil
    assert updated.name == "updated"
    assert updated.metadata == {"derived": True}
    assert updated.upper is airfoil.upper
    assert updated.lower is airfoil.lower
    assert airfoil.name == "original"
    assert airfoil.metadata == {}


def test_airfoil_rejects_non_surface_inputs() -> None:
    lower = Surface([[0.0, 0.0], [1.0, -0.1]], name="lower")

    with pytest.raises(TypeError, match="upper.*Surface"):
        Airfoil(upper=[[0.0, 0.0], [1.0, 0.1]], lower=lower)  # type: ignore[arg-type]


def test_airfoil_rejects_surfaces_assigned_to_the_wrong_role() -> None:
    lower = Surface([[0.0, 0.0], [1.0, -0.1]], name="lower")

    with pytest.raises(ValueError, match="upper surface.*upper"):
        Airfoil(upper=lower, lower=lower)


def test_airfoil_identifies_invalid_raw_points_in_error() -> None:
    upper = Surface([[0.0, 0.0], [1.0, 0.1]], name="upper")
    lower = Surface([[0.0, 0.0], [1.0, -0.1]], name="lower")

    with pytest.raises(ValueError, match="raw_points.*at least two"):
        Airfoil(upper=upper, lower=lower, raw_points=[[0.0, 0.0]])
