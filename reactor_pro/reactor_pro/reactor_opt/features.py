"""Feature engineering: give the model chemistry-aware inputs."""
import numpy as np


def engineer(X):
    T, tau, c0, cat = np.atleast_2d(X).T
    inv_T = 1000.0 / T                      # Arrhenius: rate ~ exp(-E/RT)
    log_tau = np.log(tau)
    severity = log_tau - 6.6 * inv_T        # approx. log(rate * time)
    return np.column_stack([inv_T, log_tau, c0, cat, np.log(cat), severity])


def raw(X):
    return np.atleast_2d(X)
