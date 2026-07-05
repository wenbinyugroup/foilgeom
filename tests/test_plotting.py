import importlib
import sys

import numpy as np
import pytest

from foilgeom import Airfoil, Surface


def _airfoil() -> Airfoil:
    upper = np.array([[0.0, 0.0], [0.25, 0.09], [0.5, 0.1], [0.75, 0.07], [1.0, 0.01]])
    lower = np.array(
        [[0.0, 0.0], [0.25, -0.05], [0.5, -0.06], [0.75, -0.03], [1.0, -0.01]]
    )
    return Airfoil(
        upper=Surface(upper, name="upper"),
        lower=Surface(lower, name="lower"),
    )


def _pyplot():
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    return plt


def test_core_package_imports_without_matplotlib() -> None:
    module = importlib.import_module("foilgeom")

    assert hasattr(module.Airfoil, "plot")


def test_plot_without_matplotlib_raises_clear_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "matplotlib", None)
    monkeypatch.setitem(sys.modules, "matplotlib.pyplot", None)

    with pytest.raises(ImportError, match=r"foilgeom\[plot\]"):
        _airfoil().plot()


def test_plot_returns_axes_and_uses_provided_axes() -> None:
    plt = _pyplot()
    from matplotlib.axes import Axes

    _, ax = plt.subplots()
    result = _airfoil().plot(ax=ax)

    assert isinstance(result, Axes)
    assert result is ax
    plt.close("all")


def test_plot_toggles_control_drawn_artists() -> None:
    plt = _pyplot()

    ax = _airfoil().plot(chord=True, camber=True, edges=True)

    assert len(ax.lines) == 4  # upper, lower, chord, camber
    assert len(ax.collections) == 1  # edge markers
    labels = {line.get_label() for line in ax.lines}
    assert {"upper", "lower", "chord", "camber"} <= labels
    plt.close("all")


def test_plot_can_disable_surfaces() -> None:
    plt = _pyplot()

    _, ax = plt.subplots()
    _airfoil().plot(ax=ax, upper=True, lower=False)

    assert len(ax.lines) == 1
    assert ax.lines[0].get_label() == "upper"
    plt.close("all")


def test_equal_aspect_option() -> None:
    plt = _pyplot()

    equal = _airfoil().plot()
    assert equal.get_aspect() == 1.0
    plt.close("all")

    _, ax = plt.subplots()
    _airfoil().plot(ax=ax, equal_aspect=False)
    assert ax.get_aspect() == "auto"
    plt.close("all")


def test_plot_does_not_call_show(monkeypatch: pytest.MonkeyPatch) -> None:
    plt = _pyplot()
    calls: list[object] = []
    monkeypatch.setattr(plt, "show", lambda *args, **kwargs: calls.append(True))

    _airfoil().plot()

    assert calls == []
    plt.close("all")
