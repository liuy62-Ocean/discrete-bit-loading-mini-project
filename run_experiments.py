"""Run paired scan-versus-heap bit-loading experiments.

Usage:
    python run_experiments.py --config configs/smoke.json
    python run_experiments.py --config configs/final.json
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from src.algorithms import (
    allocation_checks,
    heap_bit_loading,
    initial_cost_heap,
    required_energy,
    scan_bit_loading,
)
from src.data import make_loading_case
from src.metrics import mean_and_ci95, snr_like_channel_error


PROJECT_ROOT = Path(__file__).resolve().parent


def load_config(path):
    """Load and minimally validate a JSON experiment configuration."""
    config_path = Path(path)
    if not config_path.is_absolute():
        config_path = PROJECT_ROOT / config_path
    with config_path.open("r", encoding="utf-8") as stream:
        config = json.load(stream)

    required = {
        "name",
        "tone_counts",
        "cases_per_setting",
        "base_seed",
        "taps",
        "noise_var",
        "pilots",
        "gap",
        "bmax",
        "energy_per_tone",
        "channel_information",
        "timing_repeats",
        "output_directory",
    }
    missing = sorted(required - set(config))
    if missing:
        raise ValueError(f"Missing configuration fields: {missing}")
    if config["channel_information"] not in {"true", "estimated"}:
        raise ValueError("channel_information must be 'true' or 'estimated'")
    if len(config["tone_counts"]) == 0 or config["cases_per_setting"] < 1:
        raise ValueError("At least one tone count and one case are required")
    if config["timing_repeats"] < 1:
        raise ValueError("timing_repeats must be positive")
    return config, config_path


def median_runtime_seconds(function, repeats, *args, **kwargs):
    """Measure median runtime after one untimed warm-up call."""
    function(*args, **kwargs)
    timings = []
    for _ in range(repeats):
        start = time.perf_counter()
        function(*args, **kwargs)
        timings.append(time.perf_counter() - start)
    return float(np.median(timings))


def run_case(config, tones, setting_index, case_index):
    """Generate one channel and compare both methods on identical inputs."""
    seed = int(config["base_seed"] + setting_index * 100_000 + case_index)
    generated = make_loading_case(
        seed=seed,
        tones=tones,
        taps=min(config["taps"], tones),
        noise_var=config["noise_var"],
        pilots=config["pilots"],
    )
    information_key = "g_true" if config["channel_information"] == "true" else "g_estimated"
    gains = generated[information_key]
    budget = float(config["energy_per_tone"] * tones)
    common = (gains, budget, config["gap"], config["bmax"])

    scan = scan_bit_loading(*common)
    heap = heap_bit_loading(*common)
    agreement = bool(np.array_equal(scan["bits"], heap["bits"]))
    checks = allocation_checks(
        heap["bits"], gains, budget, config["gap"], config["bmax"]
    )
    predicted_energy = float(np.sum(required_energy(heap["bits"], gains, config["gap"])))
    true_model_energy = float(
        np.sum(required_energy(heap["bits"], generated["g_true"], config["gap"]))
    )

    repeats = int(config["timing_repeats"])
    scan_time = median_runtime_seconds(scan_bit_loading, repeats, *common)
    heap_time = median_runtime_seconds(heap_bit_loading, repeats, *common)
    heap_setup_time = median_runtime_seconds(
        initial_cost_heap, repeats, gains, config["gap"]
    )

    if not agreement:
        raise AssertionError(f"Allocation mismatch for tones={tones}, seed={seed}")
    if not all((checks["feasible"], checks["non_negative"], checks["within_cap"], checks["integer"])):
        raise AssertionError(f"Invalid allocation for tones={tones}, seed={seed}: {checks}")

    return {
        "tones": int(tones),
        "case": int(case_index),
        "seed": seed,
        "channel_information": config["channel_information"],
        "energy_budget": budget,
        "total_bits": heap["total_bits"],
        "predicted_energy": predicted_energy,
        "true_model_energy": true_model_energy,
        "remaining_energy": heap["remaining_energy"],
        "allocation_agreement": int(agreement),
        "budget_feasible": int(checks["feasible"]),
        "scan_time_ms": scan_time * 1000.0,
        "heap_time_ms": heap_time * 1000.0,
        "heap_setup_time_ms": heap_setup_time * 1000.0,
        "paired_time_difference_ms": (scan_time - heap_time) * 1000.0,
        "speedup_scan_over_heap": scan_time / heap_time if heap_time > 0 else np.inf,
        "channel_estimation_relative_error": snr_like_channel_error(
            generated["g_true"], generated["g_estimated"]
        ),
        "bits": " ".join(str(value) for value in heap["bits"]),
    }


def write_csv(path, rows):
    """Write a list of dictionaries to CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summarize(rows, tone_counts):
    """Create one paired summary row per problem size."""
    summary = []
    for tones in tone_counts:
        group = [row for row in rows if row["tones"] == tones]
        scan_mean, scan_ci = mean_and_ci95([row["scan_time_ms"] for row in group])
        heap_mean, heap_ci = mean_and_ci95([row["heap_time_ms"] for row in group])
        setup_mean, setup_ci = mean_and_ci95(
            [row["heap_setup_time_ms"] for row in group]
        )
        diff_mean, diff_ci = mean_and_ci95(
            [row["paired_time_difference_ms"] for row in group]
        )
        bits_mean, bits_ci = mean_and_ci95([row["total_bits"] for row in group])
        summary.append(
            {
                "tones": int(tones),
                "cases": len(group),
                "mean_total_bits": bits_mean,
                "bits_ci95_half_width": bits_ci,
                "scan_mean_ms": scan_mean,
                "scan_ci95_half_width_ms": scan_ci,
                "heap_mean_ms": heap_mean,
                "heap_ci95_half_width_ms": heap_ci,
                "heap_setup_mean_ms": setup_mean,
                "heap_setup_ci95_half_width_ms": setup_ci,
                "paired_difference_mean_ms": diff_mean,
                "paired_difference_ci95_half_width_ms": diff_ci,
                "mean_speedup": float(np.mean([row["speedup_scan_over_heap"] for row in group])),
                "agreement_rate": float(np.mean([row["allocation_agreement"] for row in group])),
                "feasible_rate": float(np.mean([row["budget_feasible"] for row in group])),
            }
        )
    return summary


def make_figures(summary, rows, output_directory):
    """Save runtime, speedup, and representative-allocation figures."""
    tones = np.array([row["tones"] for row in summary])
    scan = np.array([row["scan_mean_ms"] for row in summary])
    heap = np.array([row["heap_mean_ms"] for row in summary])
    scan_ci = np.array([row["scan_ci95_half_width_ms"] for row in summary])
    heap_ci = np.array([row["heap_ci95_half_width_ms"] for row in summary])

    fig, ax = plt.subplots(figsize=(7.2, 4.5))
    ax.errorbar(tones, scan, yerr=scan_ci, marker="o", capsize=4, label="Scan baseline")
    ax.errorbar(tones, heap, yerr=heap_ci, marker="s", capsize=4, label="Heap modification")
    ax.set_xlabel("Number of tones, N")
    ax.set_ylabel("Median allocation time per case (ms)")
    ax.set_title("Runtime comparison (mean with 95% CI across cases)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output_directory / "runtime_comparison.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7.2, 4.5))
    speedups = [row["mean_speedup"] for row in summary]
    ax.bar([str(value) for value in tones], speedups, color="C2")
    ax.axhline(1.0, color="black", linestyle="--", linewidth=1.0)
    ax.set_xlabel("Number of tones, N")
    ax.set_ylabel("Scan time / heap time")
    ax.set_title("Mean speedup of priority-queue modification")
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(output_directory / "speedup.png", dpi=180)
    plt.close(fig)

    representative = max(rows, key=lambda row: row["tones"])
    allocation = np.fromstring(representative["bits"], sep=" ", dtype=int)
    fig, ax = plt.subplots(figsize=(8.0, 3.8))
    ax.step(np.arange(allocation.size), allocation, where="mid")
    ax.set_xlabel("Tone index")
    ax.set_ylabel("Allocated bits")
    ax.set_title(
        f"Representative allocation: N={representative['tones']}, seed={representative['seed']}"
    )
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(output_directory / "representative_allocation.png", dpi=180)
    plt.close(fig)


def print_summary(summary):
    print("\nPaired experiment summary")
    print("tones | cases | scan ms | heap ms | speedup | agreement | feasible")
    for row in summary:
        print(
            f"{row['tones']:5d} | {row['cases']:5d} | "
            f"{row['scan_mean_ms']:7.3f} | {row['heap_mean_ms']:7.3f} | "
            f"{row['mean_speedup']:7.3f} | {row['agreement_rate']:9.3f} | "
            f"{row['feasible_rate']:8.3f}"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Path to a JSON configuration")
    args = parser.parse_args()

    config, config_path = load_config(args.config)
    output_directory = PROJECT_ROOT / config["output_directory"]
    output_directory.mkdir(parents=True, exist_ok=True)

    rows = []
    for setting_index, tones in enumerate(config["tone_counts"]):
        for case_index in range(config["cases_per_setting"]):
            rows.append(run_case(config, int(tones), setting_index, case_index))

    summary = summarize(rows, [int(value) for value in config["tone_counts"]])
    write_csv(output_directory / "case_results.csv", rows)
    write_csv(output_directory / "summary.csv", summary)
    make_figures(summary, rows, output_directory)
    with (output_directory / "used_config.json").open("w", encoding="utf-8") as stream:
        json.dump(config, stream, indent=2)

    print(f"Configuration: {config_path}")
    print(f"Outputs: {output_directory}")
    print_summary(summary)


if __name__ == "__main__":
    main()
