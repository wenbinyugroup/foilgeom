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
