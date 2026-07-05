from pathlib import Path

import numpy as np
import pytest
from numpy.testing import assert_allclose

from foilgeom import Airfoil, Surface

FIXTURES = Path(__file__).parent / "fixtures" / "airfoil"
AIRFOIL_FIXTURES = sorted(FIXTURES.glob("*/*.dat"))


def _airfoil() -> Airfoil:
    return Airfoil(
        upper=Surface(
            [[0.0, 0.0], [0.2, 0.09], [0.5, 0.12], [0.8, 0.06], [1.0, 0.02]],
            name="upper",
        ),
        lower=Surface(
            [
                [0.0, 0.0],
                [0.2, -0.05],
                [0.5, -0.07],
                [0.8, -0.04],
                [1.0, -0.01],
            ],
            name="lower",
        ),
    )


def test_repanel_uniform_sets_surface_counts_and_preserves_edges() -> None:
    airfoil = _airfoil()

    repaneled = airfoil.repanel(n_upper=7, n_lower=5, spacing="uniform")

    assert repaneled is not airfoil
    assert len(repaneled.upper.points) == 7
    assert len(repaneled.lower.points) == 5
    assert_allclose(repaneled.upper.leading_edge, repaneled.lower.leading_edge)
    assert_allclose(repaneled.trailing_edge_upper, airfoil.trailing_edge_upper)
    assert_allclose(repaneled.trailing_edge_lower, airfoil.trailing_edge_lower)


def test_repanel_cosine_clusters_points_near_leading_and_trailing_edges() -> None:
    repaneled = _airfoil().repanel(
        n_upper=9,
        n_lower=9,
        spacing="cosine",
    )

    steps = np.diff(repaneled.upper.points[:, 0])
    assert steps[0] < steps[len(steps) // 2]
    assert steps[-1] < steps[len(steps) // 2]


def test_repanel_accepts_custom_chordwise_spacing() -> None:
    spacing = np.array([0.0, 0.05, 0.3, 0.8, 1.0])

    repaneled = _airfoil().repanel(
        n_upper=5,
        n_lower=5,
        spacing=spacing,
    )

    assert_allclose(repaneled.upper.points[:, 0], spacing)
    assert_allclose(repaneled.lower.points[:, 0], spacing)


@pytest.mark.parametrize(
    ("n_upper", "n_lower", "spacing"),
    [
        (1, 5, "uniform"),
        (5, 2.5, "uniform"),
        (5, 5, "unknown"),
        (5, 5, [0.0, 0.5, 1.0]),
        (5, 5, [0.1, 0.2, 0.4, 0.8, 1.0]),
        (5, 5, [0.0, 0.3, 0.2, 0.8, 1.0]),
        (5, 5, [0.0, 0.2, np.nan, 0.8, 1.0]),
    ],
)
def test_repanel_rejects_invalid_counts_and_spacing(
    n_upper: object,
    n_lower: object,
    spacing: object,
) -> None:
    with pytest.raises(ValueError):
        _airfoil().repanel(
            n_upper=n_upper,  # type: ignore[arg-type]
            n_lower=n_lower,  # type: ignore[arg-type]
            spacing=spacing,  # type: ignore[arg-type]
        )


def test_repanel_preserves_camber_and_thickness_on_common_grid() -> None:
    airfoil = _airfoil()
    repaneled = airfoil.repanel(
        n_upper=81,
        n_lower=81,
        spacing="cosine",
    )
    xi = np.linspace(0.0, 1.0, 201)

    assert_allclose(repaneled.camber_at(xi), airfoil.camber_at(xi), atol=2e-5)
    assert_allclose(
        repaneled.thickness_at(xi),
        airfoil.thickness_at(xi),
        atol=6e-5,
    )


@pytest.mark.parametrize(
    "path",
    AIRFOIL_FIXTURES,
    ids=lambda path: f"{path.parent.name}-{path.stem}",
)
def test_read_normalize_repanel_real_airfoil_end_to_end(path: Path) -> None:
    normalized = Airfoil.read(path).normalize()

    repaneled = normalized.repanel(
        n_upper=31,
        n_lower=29,
        spacing="cosine",
    )

    assert len(repaneled.upper.points) == 31
    assert len(repaneled.lower.points) == 29
    assert_allclose(repaneled.trailing_edge_upper, normalized.trailing_edge_upper)
    assert_allclose(repaneled.trailing_edge_lower, normalized.trailing_edge_lower)
    assert np.all(np.isfinite(repaneled.point_at(np.linspace(0.0, 1.0, 51))))
