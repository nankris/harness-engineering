"""New harness ablation on the SAME 24 tool tasks as the 1,152-run harness study (code reused unchanged from
the harness-vs-bare-loop study, vendored here as tools.py, run_v2.py, tasks_v1.py). Varies only what the model sees from the tools:
  good       : original tool descriptions + original helpful error messages (baseline, rerun on this server)
  vague_desc : one-word tool descriptions, no parameter descriptions or examples
  raw_errors : original descriptions, but tool errors come back as bare Python tracebacks with no hint
Agent = bare loop (10 steps), clean regime (no injected faults). Pre-registered in ../PREREG.md."""
import sys, os, json, argparse, threading, copy, concurrent.futures as cf, time
SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC)
os.environ.setdefault("LLM_URL", "http://127.0.0.1:8096/v1/chat/completions")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import tools, run_v2
GOOD = copy.deepcopy(tools.TOOL_DEFINITIONS)
VAGUE = copy.deepcopy(GOOD)
for d in VAGUE:
    f = d["function"]; f["description"] = {"calc": "Calculator.", "lookup": "Database.", "search_docs": "Docs."}[f["name"]]
    for p in f["parameters"]["properties"].values(): p.pop("description", None)
ORIG_RAW = run_v2.Runner.raw
import requests, time as _t
RESAMPLES = [0]
def call_model(messages, seed, use_tools=True, model="local"):
    """Same as run_v2.call_model, but each retry uses a new seed (pilot issue 03: malformed tool-call JSON -> HTTP 500 that a
    same-seed retry repeats forever). Applied identically to every variant."""
    err = ""
    for a in range(4):
        payload = dict(model=model, temperature=0.7, top_p=0.8, top_k=20, seed=seed + 100000 * a, max_tokens=512, messages=messages,
                       chat_template_kwargs={"enable_thinking": False})
        if use_tools: payload["tools"] = tools.TOOL_DEFINITIONS
        try:
            r = requests.post(run_v2.URL, json=payload, timeout=600); r.raise_for_status(); d = r.json(); u = d.get("usage", {})
            if a: RESAMPLES[0] += a
            return d["choices"][0]["message"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
        except Exception as e: err = str(e)[:200]; _t.sleep(1)
    raise RuntimeError("model call failed: " + err)
run_v2.call_model = call_model
def raw_errors(self, name, args):
    res = ORIG_RAW(self, name, args)
    if res.startswith("Key '") and "not found" in res:
        k = str(args.get("key", ""))
        return f"Traceback (most recent call last):\n  File \"/srv/app/db.py\", line 41, in get\n    return TABLE[key]\nKeyError: '{k}'"
    if res.startswith("Error evaluating expression"):
        return "Traceback (most recent call last):\n  File \"/srv/app/calc.py\", line 23, in evaluate\n    return _eval(tree.body)\nValueError: unsupported node"
    if res.startswith("Error: empty lookup key"):
        return "Traceback (most recent call last):\n  File \"/srv/app/db.py\", line 38, in get\n    raise KeyError(key)\nKeyError: ''"
    if res == "No matching documentation found.":
        return "Traceback (most recent call last):\n  File \"/srv/app/search.py\", line 57, in search\n    return hits[0]\nIndexError: list index out of range"
    if res.startswith("Error: unknown tool"):
        return f"Traceback (most recent call last):\n  File \"/srv/app/router.py\", line 12, in dispatch\n    fn = TOOLS[name]\nKeyError: '{name}'"
    return res
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--variant", required=True, choices=("good", "vague_desc", "raw_errors")); ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--workers", type=int, default=2); ap.add_argument("--tasks", default=""); ap.add_argument("--out", default=os.path.join(ROOT, "results/tool_ablation.jsonl")); a = ap.parse_args()
    if a.variant == "vague_desc": tools.TOOL_DEFINITIONS[:] = VAGUE
    if a.variant == "raw_errors": run_v2.Runner.raw = raw_errors
    done = set()
    if os.path.exists(a.out):
        for l in open(a.out): r = json.loads(l); done.add((r["task"], r["variant"], r["seed"]))
    jobs = [(t, s) for s in map(int, a.seeds.split(",")) for t in run_v2.TASKS if (t["id"], a.variant, s) not in done and (not a.tasks or t["id"] in a.tasks.split(","))]
    lock = threading.Lock(); n = [0]; os.makedirs(os.path.join(ROOT, "traces"), exist_ok=True); t0 = time.time()
    def work(j):
        t, s = j
        st, msgs = run_v2.run(t, run_v2.Runner(t["id"], s, "clean"), set(), 10, s)
        row = dict(task=t["id"], variant=a.variant, agent="bare", condition="clean", seed=s, expected=t["expected"], **st)
        with lock:
            if row["error"] and row["error"] != "iteration limit": print("INFRA ERROR", row["error"], flush=True); return
            open(a.out, "a").write(json.dumps(row) + "\n")
            json.dump(msgs, open(os.path.join(ROOT, f"traces/tool_{t['id']}_{a.variant}_{s}.json"), "w"))
            n[0] += 1; print(n[0], "/", len(jobs), t["id"], a.variant, s, "OK" if row["correct"] else "WRONG", row["model_calls"], "calls", row["wall_seconds"], "s", f"elapsed {time.time()-t0:.0f}s", flush=True)
    with cf.ThreadPoolExecutor(a.workers) as ex: list(ex.map(work, jobs))
    print("DONE", flush=True)
