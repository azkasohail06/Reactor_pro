"""Gaussian Process Regression surrogate with uncertainty estimates."""
import warnings
import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel, Matern, WhiteKernel
from sklearn.preprocessing import StandardScaler

from .features import engineer


class GPRSurrogate:
    def __init__(self, feature_fn=engineer, seed=0, restarts=2):
        self.feature_fn, self.seed, self.restarts = feature_fn, seed, restarts

    def fit(self, X, y):
        F = self.feature_fn(X)
        self.scaler = StandardScaler().fit(F)
        kernel = (ConstantKernel(1.0, (1e-2, 1e3))
                  * Matern(np.ones(F.shape[1]), (1e-1, 1e3), nu=2.5)
                  + WhiteKernel(1e-2, (1e-6, 1.0)))
        self.gp = GaussianProcessRegressor(
            kernel, normalize_y=True, n_restarts_optimizer=self.restarts,
            random_state=self.seed)
        with warnings.catch_warnings():     # irrelevant features hit length bounds
            warnings.simplefilter("ignore", ConvergenceWarning)
            self.gp.fit(self.scaler.transform(F), y)
        return self

    def predict(self, X):
        """Return (mean, standard deviation). The std includes measurement noise."""
        F = self.scaler.transform(self.feature_fn(X))
        mean, std = self.gp.predict(F, return_std=True)
        return mean, np.asarray(std)
