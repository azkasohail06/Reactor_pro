"""Run:  python main.py            (full study)
         python main.py --quick    (fast smoke run)"""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1")

import argparse
import json
import logging
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split

from reactor_opt.active import initial_design, optimize
from reactor_opt.de import differential_evolution
from reactor_opt.evaluate import metrics
from reactor_opt.features import engineer, raw
from reactor_opt.simulator import run_experiment, true_profit
from reactor_opt.surrogate import GPRSurrogate

log = logging.getLogger("reactor")
STRATEGIES = ["random", "greedy", "explore", "ucb", "ei"]


def model_study(cfg, bounds, out):
    """Supervised regression: train/test, features, metrics, uncertainty."""
    rng = np.random.default_rng(42)
    X = initial_design(bounds, 150, rng)
    y = run_experiment(X, cfg["noise_std"], rng)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.3, random_state=42)

    rows, preds = {}, {}
    lin = LinearRegression().fit(Xtr, ytr)
    rows["Linear (baseline)"] = metrics(yte, lin.predict(Xte))
    for name, fn in [("GPR raw features", raw), ("GPR engineered", engineer)]:
        model = GPRSurrogate(fn).fit(Xtr, ytr)
        mean, std = model.predict(Xte)
        rows[name] = metrics(yte, mean)
        rows[name]["95% interval coverage"] = float(np.mean(np.abs(yte - mean) <= 1.96 * std))
        preds[name] = (mean, std, model)

    table = pd.DataFrame(rows).T
    table.to_csv(out / "model_metrics.csv")
    log.info("Model evaluation on unseen test data:\n%s", table.round(3).to_string())

    mean, std, model = preds["GPR engineered"]
    joblib.dump(model, out / "surrogate.joblib")
    plt.figure(figsize=(6, 5))
    plt.errorbar(yte, mean, yerr=1.96 * std, fmt="o", alpha=0.6)
    lims = [yte.min(), yte.max()]
    plt.plot(lims, lims, "k--")
    plt.xlabel("Measured profit")
    plt.ylabel("Predicted profit (95% interval)")
    plt.title("GPR on test data")
    plt.tight_layout()
    plt.savefig(out / "parity.png", dpi=150)
    plt.close()


def optimization_study(cfg, bounds, out):
    """Compare strategies on an equal experiment budget, over several seeds."""
    # reference optimum: DE on the noise-free truth (impossible in a real plant)
    ref_x, ref, history = differential_evolution(
        true_profit, bounds, pop_size=60, generations=200,
        rng=np.random.default_rng(1))
    budget = cfg["n_initial"] + cfg["n_iterations"]
    log.info("Reference optimum %.2f at %s", ref, np.round(ref_x, 2))

    curves, rows = {}, []
    for strategy in STRATEGIES + ["direct DE"]:
        runs = []
        for seed in range(cfg["seeds"]):
            if strategy == "direct DE":   # no surrogate: every trial is an experiment
                rng = np.random.default_rng(seed)
                tried = []

                def plant(P):
                    tried.extend(P.copy())   # DE edits its population in place
                    return run_experiment(P, cfg["noise_std"], rng)

                differential_evolution(plant, bounds, pop_size=10,
                                       generations=budget // 10 - 1, rng=rng)
                X = np.array(tried)
                y = None
            else:
                X, y = optimize(bounds, strategy, cfg["n_initial"],
                                cfg["n_iterations"], cfg["noise_std"],
                                cfg["kappa"], seed)
                names = list(cfg["bounds"])
                pd.DataFrame(X, columns=names).assign(profit=y).to_csv(
                    out / f"experiments_{strategy}_seed{seed}.csv", index=False)
            # score with the true value of the best point visited so far
            runs.append(np.maximum.accumulate(true_profit(X)))
            log.info("  %-9s seed %d  best %.2f", strategy, seed, runs[-1][-1])
        runs = np.array(runs)
        curves[strategy] = runs.mean(axis=0)
        final = runs[:, -1]
        rows.append({"strategy": strategy, "experiments": runs.shape[1],
                     "mean_best": final.mean(), "worst_seed": final.min(),
                     "pct_of_optimum": 100 * final.mean() / ref})

    table = pd.DataFrame(rows).sort_values("mean_best", ascending=False)
    table.to_csv(out / "strategy_comparison.csv", index=False)
    log.info("Strategy comparison:\n%s", table.round(2).to_string(index=False))

    plt.figure(figsize=(8, 5))
    for name, curve in curves.items():
        plt.plot(np.arange(1, len(curve) + 1), curve, label=name)
    plt.axhline(ref, color="k", ls="--", label="reference optimum")
    plt.xlabel("Number of experiments")
    plt.ylabel("True profit of best point tried (mean over seeds)")
    plt.ylim(bottom=0)
    plt.legend()
    plt.tight_layout()
    plt.savefig(out / "convergence.png", dpi=150)
    plt.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="config.json")
    ap.add_argument("--out", default="results")
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text())
    if args.quick:
        cfg.update(n_iterations=10, seeds=1)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(message)s",
                        handlers=[logging.StreamHandler(),
                                  logging.FileHandler(out / "run.log", mode="w")])
    bounds = list(cfg["bounds"].values())
    model_study(cfg, bounds, out)
    optimization_study(cfg, bounds, out)
    log.info("Done. See %s/", out)


if __name__ == "__main__":
    main()
