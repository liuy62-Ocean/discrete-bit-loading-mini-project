"""Greedy bit loading with a scan or a min-heap."""

from __future__ import annotations

import heapq

import numpy as np


def _validated_inputs(g, energy_budget, gap, bmax):
    """Check the inputs and copy the gain array."""
    gains = np.asarray(g, dtype=float)
    if gains.ndim != 1 or gains.size == 0:
        raise ValueError("g must be a non-empty one-dimensional array")
    if not np.all(np.isfinite(gains)) or np.any(gains <= 0):
        raise ValueError("all channel-to-noise values must be finite and positive")
    if not np.isscalar(energy_budget) or not np.isfinite(energy_budget):
        raise ValueError("energy_budget must be a finite scalar")
    if energy_budget < 0:
        raise ValueError("energy_budget must be non-negative")
    if not np.isscalar(gap) or not np.isfinite(gap) or gap <= 0:
        raise ValueError("gap must be a finite positive scalar")
    if isinstance(bmax, bool) or not isinstance(bmax, (int, np.integer)) or bmax < 0:
        raise ValueError("bmax must be a non-negative integer")
    return gains.copy(), float(energy_budget), float(gap), int(bmax)


def required_energy(bits, g, gap=1.0):
    """Return per-tone energy for an integer allocation.

    The model is e_i(b_i) = gap / g_i * (2**b_i - 1).
    """
    gains = np.asarray(g, dtype=float)
    allocation = np.asarray(bits)
    if gains.ndim != 1 or allocation.shape != gains.shape:
        raise ValueError("bits and g must be one-dimensional arrays of equal shape")
    if not np.all(np.isfinite(gains)) or np.any(gains <= 0):
        raise ValueError("g must contain finite positive values")
    if not np.all(np.equal(allocation, np.floor(allocation))) or np.any(allocation < 0):
        raise ValueError("bits must contain non-negative integers")
    if not np.isscalar(gap) or not np.isfinite(gap) or gap <= 0:
        raise ValueError("gap must be positive and finite")
    return float(gap) / gains * (np.exp2(allocation.astype(float)) - 1.0)


def _result(bits, budget, remaining, increments, algorithm):
    energy_used = float(budget - remaining)
    if abs(energy_used) < 1e-15:
        energy_used = 0.0
    return {
        "bits": bits,
        "total_bits": int(np.sum(bits)),
        "energy_used": energy_used,
        "remaining_energy": float(max(remaining, 0.0)),
        "increments": int(increments),
        "algorithm": algorithm,
    }


def scan_bit_loading(g, energy_budget, gap=1.0, bmax=12):
    """Find the cheapest tone by scanning all tones each round."""
    gains, budget, gap, bmax = _validated_inputs(g, energy_budget, gap, bmax)
    bits = np.zeros(gains.size, dtype=int)
    next_bit_costs = gap / gains
    remaining = budget
    increments = 0

    while True:
        # A tone at the bit limit is no longer eligible.
        eligible_costs = np.where(bits < bmax, next_bit_costs, np.inf)
        tone = int(np.argmin(eligible_costs))
        next_cost = float(eligible_costs[tone])
        if not np.isfinite(next_cost) or next_cost > remaining:
            break
        remaining -= next_cost
        bits[tone] += 1
        next_bit_costs[tone] *= 2.0
        increments += 1

    return _result(bits, budget, remaining, increments, "scan")


def initial_cost_heap(g, gap=1.0):
    """Build a min-heap of (first-bit cost, tone index) pairs."""
    gains = np.asarray(g, dtype=float)
    if gains.ndim != 1 or gains.size == 0 or np.any(gains <= 0):
        raise ValueError("g must be a non-empty positive one-dimensional array")
    if not np.all(np.isfinite(gains)) or not np.isfinite(gap) or gap <= 0:
        raise ValueError("g and gap must be finite and positive")
    heap = [(float(gap / gains[i]), int(i)) for i in range(gains.size)]
    heapq.heapify(heap)
    return heap


def heap_bit_loading(g, energy_budget, gap=1.0, bmax=12):
    """Take the cheapest tone from the heap each round."""
    gains, budget, gap, bmax = _validated_inputs(g, energy_budget, gap, bmax)
    bits = np.zeros(gains.size, dtype=int)
    remaining = budget
    increments = 0
    heap = initial_cost_heap(gains, gap) if bmax > 0 else []

    while heap:
        # Equal costs are ordered by tone index, just like np.argmin.
        next_cost, tone = heapq.heappop(heap)
        if next_cost > remaining:
            break
        remaining -= next_cost
        bits[tone] += 1
        increments += 1
        if bits[tone] < bmax:
            heapq.heappush(heap, (next_cost * 2.0, tone))

    return _result(bits, budget, remaining, increments, "heap")


def allocation_checks(bits, g, energy_budget, gap=1.0, bmax=12, atol=1e-9):
    """Return simple correctness checks for a proposed allocation."""
    allocation = np.asarray(bits)
    energy = float(np.sum(required_energy(allocation, g, gap)))
    return {
        "energy": energy,
        "feasible": bool(energy <= energy_budget + atol),
        "non_negative": bool(np.all(allocation >= 0)),
        "within_cap": bool(np.all(allocation <= bmax)),
        "integer": bool(np.all(np.equal(allocation, np.floor(allocation)))),
    }
