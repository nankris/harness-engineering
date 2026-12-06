# Harness engineering experiments

Experiments on how agent tool interfaces, fault handling, and test feedback affect task outcomes.

**Write-up:** Harness engineering experiments (not yet published) on [Tech in General](https://nandigamharikrishna.substack.com).

## Question

How much do tool descriptions, error messages, fault handling and test feedback change outcomes when the surrounding task and model are held fixed?

## Setup

The tool-interface ablation uses Qwen3-1.7B Q4_K_M served by llama.cpp b12230 on the same 24 synthetic tool tasks, with seeds 0, 1 and 2. It compares helpful descriptions and errors (`good`), vague descriptions (`vague_desc`), and traceback-style errors (`raw_errors`), using a bare loop with a 10-step budget and no injected faults. Sampling uses temperature 0.7, top-p 0.8, top-k 20 and a 512-token limit. The original hardware is not recorded here. See [PREREG.md](PREREG.md) and [code/tool_ablation.py](code/tool_ablation.py).

The related fault-handling comparison uses the same task family under clean, transient and heavy simulated faults. The feedback comparison uses an MBPP subset with a four-fix budget; it compares detailed test feedback with a minimal failure message. The edit-interface comparison uses oracle-crafted edits, not live model responses. Their saved outputs are in `external_results/`; the original feedback and edit experiment runners and exact hardware are not included.

## Results

The following correctness figures are from [results/post_analysis.json](results/post_analysis.json); confidence intervals are task-cluster bootstrap intervals for the paired percentage-point difference.

| Comparison | Condition | Correct | Difference and interval |
|---|---|---:|---|
| Tool interface | Helpful descriptions and errors | 26/72 (36.1%) | Helpful minus vague: 13.9 points, 95% CI −6.9 to 31.9 |
| Tool interface | Vague descriptions | 16/72 (22.2%) | |
| Tool interface | Traceback errors | 25/72 (34.7%) | Helpful minus traceback: 1.4 points, 95% CI −6.9 to 8.3 |
| Feedback detail | Detailed | 23/30 (76.7%) | Detailed minus minimal: 10.0 points, 95% CI 0.0 to 23.3 |
| Feedback detail | Minimal | 20/30 (66.7%) | |

Both tool-interface intervals include zero, so these data do not establish a clear difference. [results/analysis.json](results/analysis.json) includes the fault and edit comparisons and exact McNemar tests.

## Reproduce

From a fresh clone, create an environment and install the dependency (installation requires access to a package source):

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python code/analyze.py
python code/post_analysis.py
```

The analysis commands are CPU-only, use the included raw records and traces, and rewrite the JSON files in `results/`. They need no model, GPU or paid API. Run them in a separate copy if you want to preserve the original outputs. The first analysis includes unfiltered wall times and the runner's original error counter; the post-analysis recounts errors from traces and excludes suspend-affected rows from latency.

To collect new tool-interface runs, provide an externally installed llama.cpp server and a compatible local model file, start the server with tool calling enabled, and set `LLM_URL` to its chat-completions endpoint. With a local server already running, for example:

```sh
LLM_URL=http://127.0.0.1:8096/v1/chat/completions python code/tool_ablation.py --variant good --out results/new_runs.jsonl
```

Repeat with `vague_desc` and `raw_errors` for the other conditions. The runner also writes traces under `traces/` and can overwrite matching trace names; use a separate clone for new runs. A GPU is optional for local inference, depending on the server configuration; no paid API is required. Exact model setup, server installation, and data acquisition are external prerequisites. The feedback and edit studies cannot be rerun end-to-end from this repository because their runners and input tasks are absent.

## Repository layout

- `code/`: local tool-loop runner, tool definitions and analysis scripts.
- `results/`: experiment records and analysis outputs.
- `traces/`: saved model and tool conversations for the interface ablation.
- `external_results/`: saved records from related experiments used by the analyses.
- `PREREG.md`: hypotheses, design and deviations; `LITERATURE.md`: background notes.

## Licences

Repository code is under the [MIT licence](LICENSE). The [Qwen3-1.7B model card](https://huggingface.co/Qwen/Qwen3-1.7B) states Apache-2.0; check the licence and provenance of the specific quantized model file separately. The MBPP dataset card and exact dataset version used in the feedback experiment are not identified in the available records, so its licence and redistribution rights remain unverified. The synthetic tool tasks are included in the code. Model weights and the MBPP dataset are not redistributed; saved model outputs and task identifiers are included. The licences and provenance of the related edit and feedback experiment artifacts require review before publication.

## Caveats

The tool-interface study covers one small model and a limited synthetic task set. The paired confidence intervals are wide and include zero. The feedback comparison is exploratory, uses only seed 0 and a smaller subset than originally planned, and its runner is absent. The edit comparison uses crafted edits rather than model-generated edits. Four tool-interface runs had sleep-inflated latency; outcomes were retained but those rows were excluded from post-analysis latency. The original runner misses traceback errors in its error counter; use the trace-based post-analysis for that metric. The original analysis's latency averages include affected rows. Results do not establish performance on other models or real-world tasks.
