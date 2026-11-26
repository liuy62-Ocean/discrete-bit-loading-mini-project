# Progress log

Update this file honestly as you work. Do not backdate entries.

## Initial plan

- Selected Track D: discrete bit loading for DMT.
- Baseline: scan all eligible tones for the cheapest next bit.
- Modification: maintain current marginal costs in a min-heap.
- Hypothesis: both methods will return the same allocation; the heap will be faster for larger tone counts, but its setup and maintenance may make it less useful for small problems.
- Primary metric: paired allocation runtime difference in milliseconds.
- Correctness conditions: identical allocations, no budget violation, integer non-negative bits, and per-tone cap respected.

## Development checklist

- [ ] Run local checks and record the result.
- [ ] Run the smoke configuration.
- [ ] Inspect all smoke figures and CSV files.
- [ ] Commit the verified baseline before changing it further.
- [ ] Run the final configuration.
- [ ] Record Python, NumPy, Matplotlib, OS, and hardware versions.
- [ ] Replace report placeholders with measured results.
- [ ] Explain at least one failure or weak-result condition.
- [ ] Create `v1.0-submission` only after the submitted snapshot is final.

## Decisions and problems

### 2026-11-23 - course-guide sanity check

The guide's formula gives energy `4` for allocation `[2,1]` when `g=[1,1]` and the gap is one, although its text associates that allocation with budget `3`. The code follows the formula and tests both budget `3 -> [1,1]` and budget `4 -> [2,1]`. This should be confirmed with the lecturer before submission.

Add further dated entries here in your own words. Include what you tried, what failed, and why you made each decision.
