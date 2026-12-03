# Issues found (harness experiment pilots)
| # | File | Short | Fixed? |
|---|------|-------|--------|
| 01 | 01_pilot_observations.md | Plumbing check of the three variants; no design change | n/a |
| 03 | 03_malformed_tool_json_http500.md | Broken tool-call JSON -> HTTP 500 -> run dropped; now resampled with a new seed | Yes |
| 04 | 04_error_counter_and_suspend.md | `model_visible_errors` misses tracebacks (raw_errors reads 0); 4 suspend-inflated wall times | Handled in post_analysis.py |
