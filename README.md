# Scan versus Priority-Queue Discrete Bit Loading

Mini project for **EEP55C36 Computational Methods and Algorithms**, Track D.

This project reproduces the discrete marginal-energy allocation core of Campello's DMT bit-loading method. It compares:

- **Baseline:** scan every eligible tone to find the cheapest next bit.
- **Modification:** keep current marginal costs in a priority queue (Python min-heap).

The modification is intended to reduce allocation time while preserving exactly the same integer allocation and energy-budget feasibility.

## Engineering problem

A DMT communication system contains `N` independent tones. Tone `i` has channel-to-noise ratio per unit energy `g[i]`. If `b[i]` integer bits are assigned to that tone, the normalized energy model is

```text
e_i(b_i) = gap / g_i * (2**b_i - 1).
```

The project maximizes the total allocated bits while respecting a total energy budget and a per-tone bit cap. The cost of adding the next bit is

```text
delta_i(b_i) = gap / g_i * 2**b_i.
```

Each tone therefore has an increasing sequence of marginal costs. Buying the globally cheapest currently available increment is optimal for this stated separable model.

## What changed?

The baseline calls `np.argmin` after constructing the eligible costs at every bit increment. If `B` bits are allocated, its selection work is approximately `O(BN)`.

The modified version builds a min-heap in `O(N)` and performs one pop and at most one push per allocated bit, giving approximately `O(N + B log N)` selection work. It stores `(cost, tone_index)` tuples, so an equal-cost tie is resolved by the lower tone index, exactly like the baseline's first-index rule.

Hypothesis:

> The two methods will produce identical allocations. The heap will become faster as `N` grows, but for small `N` its setup and maintenance overhead may remove the advantage.

## Repository layout

```text
.
|-- README.md
|-- requirements.txt
|-- run_experiments.py
|-- configs/
|   |-- development.json
|   |-- validation.json
|   |-- smoke.json
|   `-- final.json
|-- src/
|   |-- algorithms.py      # baseline, heap modification, energy checks
|   |-- data.py            # reproducible synthetic channels
|   `-- metrics.py         # confidence-interval helpers
|-- tests/
|   `-- test_algorithms.py # hand checks, edge cases and properties
|-- results/               # generated CSV files and figures
|-- report/
|   `-- report_draft.md
|-- docs/
|   `-- progress.md
`-- ASSISTANCE.md
```

## Tested environment

The initial scaffold was tested on Windows with:

- Python 3.14.7
- NumPy 2.4.6
- Matplotlib 3.11.2

The exact dependencies are recorded in `requirements.txt`.

## Installation

From the project directory in Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS or Linux activation:

```bash
source .venv/bin/activate
```

Do not commit `.venv`; it is excluded by `.gitignore`.

## Local checks

Run all checks from the repository root:

```powershell
python -m unittest discover -s tests -v
```

The checks include:

- hand-computable equal-gain cases at budgets `3` and `4`;
- zero-budget behaviour;
- scan/heap agreement across random cases;
- energy feasibility and the per-tone cap;
- brute-force optimality on a tiny problem;
- input arrays are not mutated;
- deterministic synthetic data.

## Quick smoke run

```powershell
python run_experiments.py --config configs/smoke.json
```

This is a small installation and behaviour check, not the final scientific experiment. It writes to `results/smoke/`:

- `case_results.csv`
- `summary.csv`
- `used_config.json`
- `runtime_comparison.png`
- `speedup.png`
- `representative_allocation.png`

Development and validation configurations use separate seed ranges:

```powershell
python run_experiments.py --config configs/development.json
python run_experiments.py --config configs/validation.json
```

## Final experiment

```powershell
python run_experiments.py --config configs/final.json
```

The final configuration uses:

- tone counts `64`, `256`, and `1024`;
- 20 independent paired channel cases per size;
- the same estimated channel information, budget, gap, and cap for both methods;
- five timed repeats after a warm-up call;
- median runtime within each case;
- a mean and normal-approximation 95% confidence interval across independent cases.

It writes the equivalent files to `results/final/`. Inspect them before making claims in the report. Runtime results are machine-dependent.

## Synthetic channel data

`src/data.py` follows the course guide:

1. Generate delayed complex channel taps with decreasing expected power.
2. Apply an FFT to obtain a frequency-dependent channel.
3. Add complex noise to known unit-pilot observations.
4. Estimate the channel by averaging pilots.
5. Estimate noise variance from independent noise-only observations.

The final experiment allocates with `g_estimated`. `g_true` is retained only for diagnostics and is not given to either allocation method. Development, validation, smoke, and final-test configurations use distinct base-seed ranges. Do not use final-test results to change settings.

## Results and interpretation

Do not manually edit generated numerical results. Generate figures from the CSV data. The primary metric is the **paired allocation-time difference**:

```text
scan time - heap time
```

Positive values favour the modification. Required correctness evidence is:

- allocation agreement rate = 1;
- feasible rate = 1;
- identical permitted inputs;
- no negative or non-integer allocations;
- no tone exceeding `bmax`.

A slower heap at small `N` is an informative result, not a project failure.

## Limitations

- The proof and implementation assume independent tones and a separable energy model.
- The gap model is an engineering approximation, not a universal bit-error guarantee.
- Estimated channel quality can make predicted energy optimistic.
- The experiment does not simulate modulation, coding, coupled interference, synchronization, or physical bit-error rates.
- A faster implementation does not change the optimum or increase throughput under the same model.

## Course-guide sanity-check discrepancy

The mathematical guide states that `g=[1,1]`, `gap=1`, and budget `3` produces `[2,1]` with energy `3`. This conflicts with the guide's own model `e_i(b_i)=gap/g_i*(2**b_i-1)`: allocation `[2,1]` uses `3+1=4` energy. The implementation follows the printed equation and marginal-cost rule, so budget `3` gives `[1,1]`, while budget `4` gives `[2,1]`. This is recorded in an automated test. Confirm the intended convention with the lecturer before submission and document any instructed change.

## Reference

J. Campello, “Practical Bit Loading for DMT,” *IEEE International Conference on Communications*, vol. 2, pp. 801-805, 1999. DOI: [10.1109/ICC.1999.765384](https://doi.org/10.1109/ICC.1999.765384).

## Academic integrity and assistance

See `ASSISTANCE.md`. Review and understand every submitted line, verify every result yourself, and update the declaration to match the assistance actually used. Do not include copyrighted paper PDFs, virtual environments, credentials, or fabricated Git history in the repository.

## Submission reminder

Before submission:

1. Run the checks, smoke run, and final experiment from a clean environment.
2. Replace all report placeholders with verified outputs.
3. Record hardware, software versions, runtimes, limitations, repository URL, and full commit hash.
4. Confirm the teaching team can access the repository.
5. Tag the final assessed snapshot only when ready:

```powershell
git tag v1.0-submission
git rev-parse HEAD
```
