# STATUS (updated 2026-11-20 07:05 IST)
- Ablation A done (216 runs). Ablation B cut to 30 tasks x seed 0 with the loop experiment (PREREG Deviation 1).
- Post numbers: code/post_analysis.py -> results/post_analysis.json (traces re-counted for tool errors; latency excludes 4 suspend-tainted rows).

# STATUS (updated 2026-11-19 16:05 IST)
- Done: LITERATURE.md, PREREG.md (before pilot), pilot (seed 99, excluded), issues-found/.
- Existing evidence re-read from raw files by code/analyze.py: E1 1,152-run harness study, E2 edit-tool experiment (results/analysis.json).
- New ablation A (tool descriptions good vs vague; helpful errors vs raw tracebacks): 24 tasks x 3 seeds x 3 variants = 216 runs, running now (~20 min).
- New ablation B (feedback detail in the test-and-fix loop: tdd vs tdd_min): runs inside the loop experiment (100 tasks x 3 seeds per arm).
- ETA: A by ~16:30 IST today; B with the loop experiment ~4-6 AM IST Fri Nov 20.
- Next: charts, draft in /workspace/substack-new-posts/harness-engineering/.
