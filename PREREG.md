# Pre-registration: new harness ablations (written 2026-11-19 ~15:55 IST, before the pilot and any full run)

## Existing evidence (already finished, re-read from raw files, not re-run)
- E1: harness vs bare loop, 1,152 runs: /workspace/hermes-improve/v2/harness-vs-bare-loop/results/runs.jsonl (its own PREREG).
- E2: edit-tool interface experiment, 11 tasks x 3 interfaces: /workspace/edit-tool-experiment/results/details.csv (oracle-crafted edits, not live model).

## New ablation A: what the model sees from its tools (same 24 tool tasks as E1)
- Code: code/tool_ablation.py reuses E1's tasks, tools, checker and loop unchanged (imports run_v2.py).
- Model/server: Qwen3-1.7B Q4_K_M, llama.cpp b12230 on 127.0.0.1:8096, same sampling settings as E1.
- Agent: bare loop, 10 steps, clean regime (no injected faults).
- Variants: good (original descriptions + original helpful errors; rerun as the baseline on this server),
  vague_desc (one-word tool descriptions, no parameter descriptions/examples), raw_errors (original descriptions; error
  results replaced by bare Python tracebacks with no hint, e.g. no list of valid keys).
- Seeds 0,1,2; 24 tasks; 216 runs. Pilot seed 99 excluded.
- H-A1: good - vague_desc > 0 (CI excludes 0). H-A2: good - raw_errors > 0. Either result is reported.
- Secondary: model calls, tool calls, model-visible errors, no-answer rate.

## New ablation B: feedback detail inside the test-and-fix loop (MBPP tasks of the loop experiment)
- Arms: tdd (failing assert + actual value / traceback, from the loop experiment) vs tdd_min (only "The test failed.").
  Same tasks, seeds and budget (4 fixes). Runs live in /workspace/experiments/loop-engineering-101/results/runs.jsonl (arm tdd_min).
- H-B1: tdd - tdd_min > 0 (Chen et al. 2023 found richer feedback helps).

## Statistics
Paired by (task, seed). Task-cluster bootstrap 95% CI, B = 5000; exact McNemar secondary. No early stopping.
Infrastructure errors are re-run. All numbers re-derived from raw jsonl by code/analyze.py.

## Deviation 1 (logged 2026-11-20 07:05 IST)
- Ablation A ran as planned (24 tasks x 3 seeds x 3 variants = 216 runs). 4 rows (vague_desc h16/h17 seed 2; raw_errors h16/h17 seed 1)
  have suspend-inflated wall times (box slept mid-run). Their outcomes are kept (a pause does not change the model's output);
  they are excluded from latency only (rule: wall_seconds / completion_tokens > 2.0 s per generated token; clean rows <= 0.71, these 4 rows 4.2-19).
- Ablation B (tdd vs tdd_min) inherits the loop experiment's cut: 30 tasks x seed 0 (30 pairs) instead of 100 tasks x 3 seeds.
  Underpowered; reported as exploratory.
- Metric fix: the runner's `model_visible_errors` counter does not recognise Python tracebacks, so it reads 0 for raw_errors.
  code/post_analysis.py re-counts tool-error messages from the saved traces for every variant.
- Extra descriptive metrics added post hoc (not pre-registered): runs that used the database tool for policy questions, runs that used the docs search.
