"""Tests for correctness, edge cases, and reproducibility."""

from __future__ import annotations

import itertools
import unittest

import numpy as np

from src.algorithms import (
    allocation_checks,
    heap_bit_loading,
    required_energy,
    scan_bit_loading,
)
from src.data import make_loading_case


def brute_force_maximum_bits(g, budget, gap, bmax):
    """Return the maximum feasible total bits for a tiny test problem."""
    best = -1
    for candidate in itertools.product(range(bmax + 1), repeat=len(g)):
        energy = float(np.sum(required_energy(np.array(candidate), g, gap)))
        if energy <= budget + 1e-12:
            best = max(best, sum(candidate))
    return best


class BitLoadingTests(unittest.TestCase):
    def test_hand_computable_tie_case(self):
        g = np.array([1.0, 1.0])
        # With equal gains, [2, 1] costs 3 + 1 = 4 energy units.
        expected_budget_3 = np.array([1, 1])
        expected_budget_4 = np.array([2, 1])
        for method in (scan_bit_loading, heap_bit_loading):
            bits_at_3 = method(g, 3.0, 1.0, 3)["bits"]
            bits_at_4 = method(g, 4.0, 1.0, 3)["bits"]
            np.testing.assert_array_equal(bits_at_3, expected_budget_3)
            np.testing.assert_array_equal(bits_at_4, expected_budget_4)

    def test_zero_budget_produces_zero_allocation(self):
        g = np.array([0.5, 2.0, 4.0])
        for method in (scan_bit_loading, heap_bit_loading):
            result = method(g, 0.0, gap=1.0, bmax=4)
            self.assertEqual(result["total_bits"], 0)
            self.assertTrue(np.array_equal(result["bits"], np.zeros(3, dtype=int)))

    def test_heap_matches_scan_on_random_cases(self):
        for seed in range(10):
            g = make_loading_case(seed, tones=32)["g_estimated"]
            scan = scan_bit_loading(g, 128.0, gap=1.0, bmax=8)
            heap = heap_bit_loading(g, 128.0, gap=1.0, bmax=8)
            self.assertTrue(np.array_equal(scan["bits"], heap["bits"]))

    def test_allocation_is_feasible_and_capped(self):
        g = np.array([0.8, 1.2, 3.0])
        result = heap_bit_loading(g, 20.0, gap=1.0, bmax=2)
        checks = allocation_checks(result["bits"], g, 20.0, gap=1.0, bmax=2)
        self.assertTrue(checks["feasible"])
        self.assertTrue(checks["within_cap"])
        self.assertTrue(checks["integer"])

    def test_greedy_total_is_optimal_on_tiny_problem(self):
        g = np.array([0.75, 1.25, 2.5])
        budget, gap, bmax = 7.0, 1.0, 3
        greedy = scan_bit_loading(g, budget, gap, bmax)
        self.assertEqual(
            greedy["total_bits"],
            brute_force_maximum_bits(g, budget, gap, bmax),
        )

    def test_inputs_are_not_mutated(self):
        g = np.array([1.0, 2.0, 3.0])
        original = g.copy()
        scan_bit_loading(g, 10.0)
        heap_bit_loading(g, 10.0)
        self.assertTrue(np.array_equal(g, original))

    def test_invalid_gain_is_rejected(self):
        for method in (scan_bit_loading, heap_bit_loading):
            with self.assertRaises(ValueError):
                method(np.array([1.0, 0.0]), 10.0)


class DataTests(unittest.TestCase):
    def test_generator_is_reproducible(self):
        first = make_loading_case(42, tones=16)
        second = make_loading_case(42, tones=16)
        self.assertTrue(np.array_equal(first["g_true"], second["g_true"]))
        self.assertTrue(np.array_equal(first["g_estimated"], second["g_estimated"]))

    def test_generator_shapes_and_finite_values(self):
        case = make_loading_case(5, tones=24, taps=6, pilots=10)
        self.assertEqual(case["g_true"].shape, (24,))
        self.assertEqual(case["g_estimated"].shape, (24,))
        self.assertTrue(np.all(np.isfinite(case["g_estimated"])))
        self.assertTrue(np.all(case["g_estimated"] > 0))


if __name__ == "__main__":
    unittest.main()
