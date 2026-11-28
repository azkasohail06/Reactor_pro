import numpy as np
import pytest

from reactor_opt.active import acquisition, initial_design, optimize
from reactor_opt.de import differential_evolution
from reactor_opt.evaluate import metrics
from reactor_opt.surrogate import GPRSurrogate

BOUNDS = [(320, 420), (1, 60), (0.5, 3.0), (0.1, 5.0)]


def test_de_finds_known_optimum():
    x, score, hist = differential_evolution(
        lambda P: -np.sum((P - 1.5) ** 2, axis=1), [(-5, 5)] * 3,
        rng=np.random.default_rng(0))
    assert np.allclose(x, 1.5, atol=1e-2)
    assert np.all(np.diff(hist) >= 0)      # selection never loses the best


def test_metrics_perfect_prediction():
    y = np.array([1.0, 2.0, 3.0])
    m = metrics(y, y)
    assert m["RMSE"] == 0 and m["R2"] == 1


def test_uncertainty_grows_away_from_data():
    X = initial_design([(320, 350), (1, 10), (0.5, 1.0), (0.1, 1.0)], 30,
                       np.random.default_rng(0))
    model = GPRSurrogate().fit(X, X[:, 0] * 0.1 + X[:, 1])
    _, near = model.predict(X[:1])
    _, far = model.predict([[420, 60, 3.0, 5.0]])
    assert far[0] > near[0]


def test_campaign_respects_budget_and_bounds():
    X, y = optimize(BOUNDS, "ei", 8, 3, 1.0, 2.0, seed=0)
    low, high = np.array(BOUNDS).T
    assert len(X) == len(y) == 11
    assert np.all((X >= low) & (X <= high))


def test_unknown_strategy_rejected():
    class Dummy:
        def predict(self, X):
            return np.zeros(1), np.ones(1)
    with pytest.raises(ValueError):
        acquisition(Dummy(), None, "typo", 0, 1)
