import pytest
from numpy.testing import assert_allclose

from foilgeom import Airfoil, Surface


def _open_te_airfoil() -> Airfoil:
    return Airfoil(
        upper=Surface(
            [
                [0.0, 0.0],
                [0.5, 0.12],
                [0.9, 0.04],
                [0.95, 0.03],
                [1.0, 0.02],
            ],
            name="upper",
        ),
        lower=Surface(
            [
                [0.0, 0.0],
                [0.5, -0.08],
                [0.9, -0.02],
                [0.95, -0.015],
                [1.0, -0.01],
            ],
            name="lower",
        ),
    )


def test_with_te_preserve_returns_unchanged_copy() -> None:
    airfoil = _open_te_airfoil()

    preserved = airfoil.with_te(mode="preserve")

    assert preserved is not airfoil
    assert_allclose(preserved.upper.points, airfoil.upper.points)
    assert_allclose(preserved.lower.points, airfoil.lower.points)


def test_with_te_close_smoothly_closes_the_trailing_edge() -> None:
    airfoil = _open_te_airfoil()

    closed = airfoil.with_te(mode="close")

    assert_allclose(closed.trailing_edge_upper, closed.trailing_edge_lower, atol=1e-12)
    assert_allclose(closed.trailing_edge, airfoil.trailing_edge)
    assert_allclose(closed.upper.points[:2], airfoil.upper.points[:2])
    assert_allclose(closed.lower.points[:2], airfoil.lower.points[:2])
    assert not all(closed.upper.points[-2] == airfoil.upper.points[-2])
    assert not all(closed.lower.points[-2] == airfoil.lower.points[-2])


def test_with_te_set_gap_reaches_requested_gap_without_moving_midpoint() -> None:
    airfoil = _open_te_airfoil()

    adjusted = airfoil.with_te(mode="set_gap", gap=0.06)

    assert adjusted.trailing_edge_gap == pytest.approx(0.06)
    assert_allclose(adjusted.trailing_edge, airfoil.trailing_edge)


@pytest.mark.parametrize(
    ("mode", "gap"),
    [
        ("unknown", None),
        ("preserve", 0.01),
        ("close", 0.01),
        ("set_gap", None),
        ("set_gap", -0.01),
        ("set_gap", float("nan")),
    ],
)
def test_with_te_rejects_invalid_mode_and_gap_combinations(
    mode: str, gap: float | None
) -> None:
    with pytest.raises(ValueError):
        _open_te_airfoil().with_te(mode=mode, gap=gap)  # type: ignore[arg-type]
