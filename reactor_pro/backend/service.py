"""Business logic, independent of any web framework (so it is easy to test)."""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

from reactor_opt.active import initial_design, optimize
from reactor_opt.evaluate import metrics
from reactor_opt.features import engineer, raw
from reactor_opt.simulator import run_experiment, true_profit
from reactor_opt.surrogate import GPRSurrogate

CFG = json.loads((Path(__file__).parent.parent / "config.json").read_text())
BOUNDS = list(CFG["bounds"].values())


def run_campaign(strategy, iterations, noise, kappa, seed):
    X, y = optimize(BOUNDS, strategy, CFG["n_initial"], iterations, noise, kappa, seed)
    best = int(np.argmax(y))     # chosen from measurements, as in a real lab
    return {"strategy": strategy, "X": X.tolist(), "y": y.tolist(), "best": best,
            "true_best": float(true_profit(X[best])[0]), "initial": CFG["n_initial"]}


def predict(run, x):
    """x holds the 4 settings in the same order as config.json."""
    for value, (name, (low, high)) in zip(x, CFG["bounds"].items()):
        if not low <= value <= high:
            raise ValueError(f"{name} must be between {low} and {high}")
    model = GPRSurrogate().fit(np.array(run["X"]), np.array(run["y"]))
    mean, std = model.predict([x])
    return {"mean": float(mean[0]), "std": float(std[0]),
            "true": float(true_profit(x)[0])}


def summary(run):
    return {"id": run["id"], "strategy": run["strategy"], "experiments": len(run["y"]),
            "best": run["y"][run["best"]], "true_best": run["true_best"]}


@lru_cache(maxsize=1)           # computed once, then reused
def model_report():
    """Train/test study, same data and split as model_study in main.py."""
    rng = np.random.default_rng(42)
    X = initial_design(BOUNDS, 150, rng)
    y = run_experiment(X, CFG["noise_std"], rng)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=42)

    linear = LinearRegression().fit(Xtr, ytr)
    rows = [{"name": "Linear regression (baseline)", **metrics(yte, linear.predict(Xte)),
             "coverage": None}]
    for name, features in [("GPR, raw features", raw), ("GPR, engineered features", engineer)]:
        mean, std = GPRSurrogate(features).fit(Xtr, ytr).predict(Xte)
        rows.append({"name": name, **metrics(yte, mean),
                     "coverage": float(np.mean(np.abs(yte - mean) <= 1.96 * std))})
    # mean/std now belong to the last model: engineered features
    return {"train": len(ytr), "test": len(yte), "noise": CFG["noise_std"], "models": rows,
            "parity": {"measured": yte.tolist(), "predicted": mean.tolist(), "std": std.tolist()}}
