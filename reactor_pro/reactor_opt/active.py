"""Surrogate-assisted optimization with active (sequential) learning."""
import numpy as np
from scipy.stats import norm, qmc

from .de import differential_evolution
from .simulator import run_experiment
from .surrogate import GPRSurrogate


def initial_design(bounds, n, rng):
    """Latin Hypercube Sampling spreads the first experiments evenly."""
    low, high = np.asarray(bounds, dtype=float).T
    return qmc.scale(qmc.LatinHypercube(len(low), seed=rng).random(n), low, high)


def acquisition(model, X, strategy, best_y, kappa):
    mean, std = model.predict(X)
    if strategy == "greedy":     # pure exploitation
        return mean
    if strategy == "explore":    # pure exploration
        return std
    if strategy == "ucb":        # balance, controlled by kappa
        return mean + kappa * std
    if strategy == "ei":         # Expected Improvement
        std = np.maximum(std, 1e-9)
        z = (mean - best_y) / std
        return (mean - best_y) * norm.cdf(z) + std * norm.pdf(z)
    raise ValueError(f"unknown strategy: {strategy}")


def optimize(bounds, strategy, n_initial, n_iterations, noise_std, kappa, seed):
    """Run one campaign. Returns every experiment performed (X, y)."""
    rng = np.random.default_rng(seed)
    X = initial_design(bounds, n_initial, rng)
    y = run_experiment(X, noise_std, rng)
    low, high = np.asarray(bounds, dtype=float).T

    for _ in range(n_iterations):
        if strategy == "random":
            x_next = rng.uniform(low, high)
        else:
            model = GPRSurrogate(seed=seed, restarts=0).fit(X, y)
            # best value the model believes in (robust to noisy measurements)
            best_y = model.predict(X)[0].max()
            x_next, _, _ = differential_evolution(
                lambda P: acquisition(model, P, strategy, best_y, kappa),
                bounds, pop_size=30, generations=40, rng=rng)
        X = np.vstack([X, x_next])
        y = np.append(y, run_experiment(x_next, noise_std, rng))
    return X, y
