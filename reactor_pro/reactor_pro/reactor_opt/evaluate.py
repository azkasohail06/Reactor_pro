"""MAE, MSE, RMSE, R2, written out so the formulas are visible."""
import numpy as np


def metrics(y_true, y_pred):
    err = np.asarray(y_true) - np.asarray(y_pred)
    mse = np.mean(err ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    return {"MAE": float(np.mean(np.abs(err))), "MSE": float(mse),
            "RMSE": float(np.sqrt(mse)),
            "R2": float(1 - np.sum(err ** 2) / ss_tot)}
