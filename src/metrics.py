"""Metrics and small statistical summaries for paired experiments."""

from __future__ import annotations

import numpy as np


def mean_and_ci95(values):
    """Return mean and normal-approximation 95% CI half-width."""
    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or array.size == 0 or not np.all(np.isfinite(array)):
        raise ValueError("values must be a non-empty finite one-dimensional array")
    mean = float(np.mean(array))
    if array.size == 1:
        return mean, 0.0
    half_width = 1.96 * float(np.std(array, ddof=1)) / np.sqrt(array.size)
    return mean, float(half_width)


def snr_like_channel_error(g_true, g_estimated):
    """Return relative squared calibration error for descriptive diagnostics."""
    true = np.asarray(g_true, dtype=float)
    estimated = np.asarray(g_estimated, dtype=float)
    if true.shape != estimated.shape or true.ndim != 1:
        raise ValueError("channel arrays must be one-dimensional and equal in shape")
    denominator = float(np.sum(true ** 2))
    if denominator == 0:
        return 0.0
    return float(np.sum((estimated - true) ** 2) / denominator)
