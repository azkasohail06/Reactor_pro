"""The 'real plant'. In industry this is a lab experiment or a slow CFD run.
The optimizer may only call it; it never sees the equations.
Reaction: A -> B (wanted) -> C (waste). Numbers are illustrative, not real data."""
import numpy as np

R = 8.314  # J/(mol K)


def true_profit(X):
    """Noise-free profit ($ per m3 of feed) for rows [T, tau, C0, catalyst]."""
    T, tau, c0, cat = np.atleast_2d(X).T
    k1 = 4.0e6 * np.exp(-55_000 / (R * T)) * cat / (1 + 0.25 * cat)
    k2 = 2.0e9 * np.exp(-80_000 / (R * T)) * (1 + 0.05 * cat)
    ca = c0 / (1 + k1 * tau)                 # steady-state CSTR balances
    cb = k1 * tau * ca / (1 + k2 * tau)
    revenue = 100 * cb
    feed = 20 * c0
    heating = 0.15 * (T - 320)
    catalyst = 3.0 * cat
    reactor_time = 0.2 * tau
    return revenue - feed - heating - catalyst - reactor_time


def run_experiment(X, noise_std, rng):
    """One noisy measurement per row, like a real instrument."""
    y = true_profit(X)
    return y + rng.normal(0, noise_std, size=y.shape)
