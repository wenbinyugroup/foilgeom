import numpy as np
import pytest
from numpy.testing import assert_allclose

from foilgeom import Airfoil, Surface


def _airfoil() -> Airfoil:
    return Airfoil(
        upper=Surface(
            [[0.0, 0.0], [0.3, 0.12], [0.7, 0.08], [1.0, 0.02]],
            name="upper",
        ),
        lower=Surface(
            [[0.0, 0.0], [0.3, -0.08], [0.7, -0.05], [1.0, -0.01]],
            name="lower",
        ),
    )


def test_point_at_scalar_uses_upper_te_to_lower_te_contour_order() -> None:
    airfoil = _airfoil()

    assert_allclose(airfoil.point_at(0.0), airfoil.trailing_edge_upper)
    assert_allclose(airfoil.point_at(1.0), airfoil.trailing_edge_lower)


def test_point_at_array_follows_normalized_cumulative_arc_length() -> None:
    airfoil = _airfoil()
    contour = np.vstack((airfoil.upper.points[::-1], airfoil.lower.points[1:]))
    lengths = np.linalg.norm(np.diff(contour, axis=0), axis=1)
    leading_edge_s = lengths[: len(airfoil.upper.points) - 1].sum() / lengths.sum()

    points = airfoil.point_at([0.0, leading_edge_s, 1.0])

    assert points.shape == (3, 2)
    assert_allclose(points[1], airfoil.leading_edge)


@pytest.mark.parametrize("s", [-0.01, 1.01, np.nan])
def test_point_at_rejects_positions_outside_finite_unit_interval(s: float) -> None:
    with pytest.raises(ValueError, match=r"finite|\[0, 1\]"):
        _airfoil().point_at(s)
