# Issue 04: error counter blind to tracebacks; suspend-inflated wall times (found during analysis, 2026-11-20)
- `model_visible_errors` (from the reused runner) counts only the runner's own error strings, so the raw_errors variant (tracebacks) showed 0.
  Re-counted from traces with a pattern that matches tracebacks and the friendly errors alike: good 0.06, vague 0.67, raw 0.11 errors per run.
- Errors were rare in the clean regime (raw_errors: 7 of 72 runs saw any error), so the raw-vs-friendly ablation had little to act on.
  This is a design limit, not a bug: the result says little about error wording when errors are common.
- 4 rows have wall times of 400-2,200 s for 1-3 model calls (box suspend). Outcomes kept, latency excluded.
