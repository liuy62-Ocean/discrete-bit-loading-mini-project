"""Reproducible synthetic DMT channel cases."""

from __future__ import annotations

import numpy as np


def make_loading_case(seed, tones=64, taps=8, noise_var=0.1, pilots=20):
    """Generate true and pilot-estimated channel-to-noise ratios.

    Parameters follow the course mathematical guide.  A multipath impulse
    response is transformed to the frequency domain, while noisy pilot and
    noise-only observations produce a calibrated estimate.
    """
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)):
        raise ValueError("seed must be an integer")
    for name, value in (("tones", tones), ("taps", taps), ("pilots", pilots)):
        if isinstance(value, bool) or not isinstance(value, (int, np.integer)) or value < 1:
            raise ValueError(f"{name} must be a positive integer")
    if taps > tones:
        raise ValueError("taps must not exceed tones")
    if not np.isscalar(noise_var) or not np.isfinite(noise_var) or noise_var <= 0:
        raise ValueError("noise_var must be positive and finite")

    rng = np.random.default_rng(int(seed))
    power = np.exp(-np.arange(taps, dtype=float) / 2.0)
    power /= np.sum(power)
    channel_taps = np.sqrt(power / 2.0) * (
        rng.normal(size=taps) + 1j * rng.normal(size=taps)
    )
    channel = np.fft.fft(channel_taps, n=tones)

    pilot_noise = np.sqrt(noise_var / 2.0) * (
        rng.normal(size=(pilots, tones))
        + 1j * rng.normal(size=(pilots, tones))
    )
    channel_estimate = (channel[None, :] + pilot_noise).mean(axis=0)

    calibration_noise = np.sqrt(noise_var / 2.0) * (
        rng.normal(size=(pilots, tones))
        + 1j * rng.normal(size=(pilots, tones))
    )
    variance_estimate = np.mean(np.abs(calibration_noise) ** 2, axis=0)

    floor = 1e-12
    g_true = np.abs(channel) ** 2 / float(noise_var)
    g_estimated = np.abs(channel_estimate) ** 2 / np.maximum(variance_estimate, floor)
    return {
        "g_true": np.maximum(g_true, floor),
        "g_estimated": np.maximum(g_estimated, floor),
        "channel": channel,
        "noise_variance": float(noise_var),
        "seed": int(seed),
    }
