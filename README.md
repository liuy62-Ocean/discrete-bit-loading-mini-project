# DMT bit loading: scan vs. min-heap

This is my Track D mini project for EEP55C36. The aim is to fit as many bits as possible into a fixed energy budget across several DMT tones, each with a bit limit.

## How it works

If a tone has channel quality `g[i]` and already carries `b[i]` bits, adding one more bit costs `gap / g[i] * 2**b[i]`. Both versions pick the cheapest available increment until the remaining budget is too small. When costs tie, both pick the lower tone index.

The [scan version](src/algorithms.py) uses `np.argmin` each round. The heap version keeps the next cost of each tone in a priority queue. After assigning a bit, it updates only that tone's entry. For `N` tones and `B` assigned bits, the work is roughly `O(BN)` for the scan and `O(N + B log N)` for the heap.

## Run it

Tested on Windows with Python 3.14.7, NumPy 2.4.6 and Matplotlib 3.11.2. Run these commands from the repository folder in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe run_experiments.py --config configs/smoke.json
```

The smoke run takes a few seconds on the test machine. It prints a timing table and saves CSV files and plots in `results/smoke`. The tests cover equal-cost ties, a zero budget, invalid input and a small case checked by exhaustive search.

To reproduce the two reported runs, use the same environment.

```powershell
.\.venv\Scripts\python.exe run_experiments.py --config configs/final.json
.\.venv\Scripts\python.exe run_experiments.py --config configs/true_channel.json
```

Each run took under ten seconds on the test machine. The development and validation configs use separate seed ranges from the reported runs.

## What the runs showed

The simulator generates multipath channels and estimates their quality from noisy pilot observations. Each run uses 20 cases at each size: 64, 256 and 1024 tones. The two runs use the same seeds and budgets. The only experimental change is whether the allocators receive the estimated or simulated true channel quality. Each method is timed five times after a warm-up, and the median is used for each case. Heap setup is included in its total time and recorded separately.

| Channel quality used to allocate bits | Scan and heap gave the same allocation | Cases over budget when checked with the simulated true channel |
|---|---:|---:|
| Estimated | 60/60 | 60/60 |
| Simulated true | 60/60 | 0/60 |

On the estimated-channel run, the heap was about 6–7 times faster on the test machine. All 60 allocations fit the estimated budget, but the result changes when energy is recalculated with the simulated true channel. The speed-up depends on the implementation and machine, and budget feasibility depends on the quality of the channel estimate.

- Estimated channel results: [case data](results/final/case_results.csv) and [summary](results/final/summary.csv).
- True channel results: [case data](results/true_channel/case_results.csv) and [summary](results/true_channel/summary.csv).

The model assumes independent tones and additive energy costs. It measures allocation and runtime with synthetic channels, so the results do not establish a physical bit-error rate.

One example in the course guide gives `[2,1]` for equal gains of 1, a gap of 1 and a budget of 3. With the guide's formula, that allocation costs `(2**2 - 1) + (2**1 - 1) = 4`. The tests use `[1,1]` at budget 3 and `[2,1]` at budget 4.

## Reference and assistance

J. Campello, “Practical Bit Loading for DMT,” *IEEE International Conference on Communications*, 1999, pp. 801–805. [DOI](https://doi.org/10.1109/ICC.1999.765384)

AI helped generate the initial project structure, Python code, tests, and documentation. It also helped answer questions, spot problems, and revise the report.

[Final report (PDF)](report/Yang%20Liu_DMT_Bit_Loading_Report.pdf) · [Report source (Word)](report/Yang%20Liu_DMT_Bit_Loading_Report.docx) · [Development notes](docs/progress.md)
