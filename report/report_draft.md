# Scan-Based versus Priority-Queue Discrete Bit Loading

**Student:** [YOUR NAME AND ID]  
**Repository:** [GITHUB URL]  
**Submitted version:** `v1.0-submission`, commit `[FULL HASH]`

> This is a structured draft, not a finished report. Replace every bracketed item using results produced by your submitted code. Keep the final technical report to 2-3 pages excluding references and optional appendices.

## 1. Problem and baseline method

Discrete multitone modulation divides a communication band into `N` narrow tones. Tone `i` has a channel-to-noise ratio per unit energy `g_i > 0`. Assigning integer `b_i` bits to this tone requires normalized energy

```text
e_i(b_i) = Gamma / g_i * (2**b_i - 1),
```

where `Gamma` is the gap factor. The objective is to maximize `sum(b_i)` subject to `sum(e_i) <= E_max` and `0 <= b_i <= b_max`.

The additional cost of assigning one more bit is

```text
Delta_i(b_i) = Gamma / g_i * 2**b_i.
```

Because every tone has an increasing marginal-cost sequence, the baseline repeatedly buys the cheapest currently available increment. It scans all tones with `np.argmin`, uses the first tone index to break ties, stops when the next cheapest increment is unaffordable, and doubles that tone's next cost after an assignment. With `B` allocated bits, the selection work is approximately `O(BN)`.

I verified the baseline using hand-computable equal-gain examples, a zero budget, the bit cap, finite outputs, energy feasibility, input mutation, and comparison with exhaustive enumeration on a tiny problem. The course guide's statement that `g=[1,1]`, `Gamma=1`, and `E_max=3` returns `[2,1]` conflicts with its printed energy formula: `[2,1]` requires energy `4`. The implementation follows the equation, giving `[1,1]` at budget `3` and `[2,1]` at budget `4`. [STATE WHETHER THE LECTURER CONFIRMED A DIFFERENT CONVENTION.]

An important assumption is that tones are independent and energy is separable. The optimality argument does not automatically hold when tones create coupled interference.

## 2. Modification and hypothesis

The modification replaces repeated full scans with a priority queue. The heap initially contains `(Gamma/g_i, i)` for every tone. Each iteration pops the smallest `(cost, index)` tuple, assigns a bit if affordable, and pushes the doubled next cost unless the tone reached `b_max`. Including the tone index preserves the baseline's deterministic tie rule.

Heap construction costs `O(N)` and each pop/push costs `O(log N)`, giving approximately `O(N + B log N)` work and `O(N)` extra storage. My hypothesis was that both methods would return identical allocations, while the heap would reduce runtime at large `N`. I expected its overhead to provide little or no benefit on small problems.

This is an implementation-speed modification: it should not change task quality or the mathematical optimum.

## 3. Experimental protocol

Synthetic multipath channels were generated with reproducible NumPy seeds. Complex taps had exponentially decreasing expected power and were transformed with an FFT. Noisy unit pilots estimated the channel, while independent noise-only observations estimated noise variance. Both algorithms received the same estimated `g`, energy budget, gap and cap; neither received clean information unavailable to the other.

Development, validation, smoke, and final-test configurations used disjoint seed ranges. Development cases were used for debugging, validation cases for checking the fixed experimental settings, and final cases only for the reported comparison. The modification is a data-structure change and therefore required no accuracy-parameter tuning. The final test used `N in {64, 256, 1024}` and 20 independent paired cases at each size. Runtime was measured on an AMD64 Family 25 Model 97 machine with 32 logical processors, Windows NT 10.0.26300.0, Python 3.14.7 and NumPy 2.4.6. Five repeated calls followed a warm-up and the within-case median was retained. Reusable heap setup was measured separately and remained included in total heap runtime.

The primary metric was the paired difference `scan_time - heap_time`, where a positive value favours the modification. I report the mean paired difference with a 95% confidence interval across independent channel cases. I also report allocation agreement, total bits, energy-budget feasibility and speedup. The ablation is the scan baseline with all other choices fixed. The largest problem size acts as the computational stress case.

## 4. Results and interpretation

Insert the table generated from `results/final/summary.csv`.

| Tones | Scan time (ms) | Heap time (ms) | Paired difference (ms) | Speedup | Agreement |
|---:|---:|---:|---:|---:|---:|
| 64 | 1.018 | 0.170 | 0.848 +/- 0.065 | 5.98 | 1.00 |
| 256 | 4.317 | 0.695 | 3.622 +/- 0.251 | 6.20 | 1.00 |
| 1024 | 21.253 | 2.997 | 18.256 +/- 1.606 | 7.06 | 1.00 |

![Runtime comparison](../results/final/runtime_comparison.png)

These measurements support the hypothesis on this machine. The heap was faster at every tested final size, and the advantage increased from approximately 5.98 times at 64 tones to 7.06 times at 1024 tones. The mean heap setup times were approximately 0.017, 0.050 and 0.197 ms respectively, and setup remained included in the total heap times above. All 60 paired cases had identical allocations and respected the predicted energy budget. The paired-difference confidence intervals remained above zero, although this timing evidence is specific to the tested Python implementation and machine.

The representative allocation illustrates that stronger estimated tones tend to receive more bits, but the allocation is a prediction based on estimated channel information. Calibration error can make physical energy requirements optimistic. The heap provides no additional throughput under the same model because it is designed to reproduce the baseline optimum more efficiently.

## 5. Reproduction and limitations

From a clean clone, install `requirements.txt`, run `python -m unittest discover -s tests -v`, then run the smoke and final configurations documented in the README. The scripts save machine-readable case results, summaries, configuration copies and figures without manual numerical editing.

The work omits modulation/error-rate simulation, coding, synchronization, coupled interference and the full set of accelerations in Campello's paper. Runtime depends on hardware and Python/library versions. Results based on synthetic independent tones should not be presented as a guarantee for a physical system.

## References

1. J. Campello, “Practical Bit Loading for DMT,” *IEEE International Conference on Communications*, vol. 2, pp. 801-805, 1999, doi: 10.1109/ICC.1999.765384.
2. D. Ramsook, *Computational Methods and Algorithms: Final-project mathematical guide*, Track D, 2026.

## Assistance statement

[REPLACE WITH AN ACCURATE DECLARATION CONSISTENT WITH ASSISTANCE.md AND INSTITUTION POLICY.]
