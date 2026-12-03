# Issue group 01: tool-ablation pilot observations (seed 99, tasks h2, h5, h12, h18; excluded from results)
- Pilot (results/pilot.jsonl): good 2/4 correct, vague_desc 0/4, raw_errors 2/4 (h18 completed only after the issue-03 fix).
- vague_desc runs show more model-visible tool errors (h2: 1, h5: 2) vs 0 for good: the model guesses argument formats.
- No design change needed. 4 tasks x 1 seed is far too small to read anything into; it only checks the plumbing.
- The HTTP-500 problem (issue 03, copied from the loop experiment) applied here too and is fixed the same way.
