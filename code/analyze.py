"""Re-derive numbers for the harness post: E1 (1,152-run study), E2 (edit-tool), new ablation A (tool_ablation.jsonl), B (tdd vs tdd_min)."""
import json, os, csv, random, math, statistics as S, collections, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = 5000
def mcnemar(a, b):
    n = a + b
    return 1.0 if n == 0 else min(1.0, sum(math.comb(n, i) for i in range(min(a, b) + 1)) / 2**n * 2)
def paired(da, db, keyf, okf):
    A = {keyf(r): r for r in da}; Bm = {keyf(r): r for r in db}; keys = sorted(set(A) & set(Bm)); tasks = sorted(set(k[0] for k in keys))
    d = collections.defaultdict(list)
    for k in keys: d[k[0]].append(float(okf(A[k])) - float(okf(Bm[k])))
    diff = S.mean([x for t in tasks for x in d[t]]); rng = random.Random(12345); bs = []
    for _ in range(B): bs.append(S.mean([x for t in (rng.choice(tasks) for _ in tasks) for x in d[t]]))
    bs.sort(); ao = sum(okf(A[k]) and not okf(Bm[k]) for k in keys); bo = sum(okf(Bm[k]) and not okf(A[k]) for k in keys)
    return dict(pairs=len(keys), diff_pp=round(100*diff, 1), ci_pp=[round(100*bs[int(.025*B)], 1), round(100*bs[int(.975*B)-1], 1)], a_only=ao, b_only=bo, p=mcnemar(ao, bo))
out = {}
# E1
e1 = [json.loads(l) for l in open(os.environ.get("E1_RUNS", os.path.join(ROOT, "external_results/harness_vs_bare_loop_runs.jsonl")))]
cell = collections.defaultdict(list)
for r in e1: cell[(r["condition"], r["agent"])].append(r)
out["E1_cells"] = {f"{c}|{a}": dict(n=len(v), correct=sum(r["correct"] for r in v), pct=round(100*sum(r["correct"] for r in v)/len(v), 1),
                   calls=round(S.mean(r["model_calls"] for r in v), 2), no_answer=sum(not r["answered"] for r in v),
                   silent_wrong=sum(r["answered"] and not r["correct"] for r in v)) for (c, a), v in sorted(cell.items())}
k1 = lambda r: (r["task"], r["seed"]); ok1 = lambda r: r["correct"]
out["E1_tests"] = {f"{c}: {a} vs {b}": paired(cell[(c, a)], cell[(c, b)], k1, ok1) for c, a, b in
                   [("clean", "full", "bare"), ("transient", "full", "bare"), ("transient", "retry_only", "bare"), ("heavy", "full", "bare"),
                    ("heavy", "retry_only", "bare"), ("heavy", "full", "full_minus_retry"), ("heavy", "full", "full_minus_dedupe"),
                    ("heavy", "full", "full_minus_budget"), ("heavy", "full", "full_minus_repair"), ("heavy", "full", "full_minus_forced"),
                    ("transient", "bare20", "bare"), ("heavy", "bare20", "bare")]}
# E2
rows = list(csv.DictReader(open(os.environ.get("E2_DETAILS", os.path.join(ROOT, "external_results/edit_tool_details.csv")))))
e2 = collections.defaultdict(lambda: collections.Counter())
for r in rows:
    e2[r["interface"]]["n"] += 1; e2[r["interface"]]["functional_ok"] += r["functional_ok"] == "True"; e2[r["interface"]][r["status"]] += 1
out["E2"] = {k: dict(v) for k, v in e2.items()}
# A
fa = os.path.join(ROOT, sys.argv[1] if len(sys.argv) > 1 else "results/tool_ablation.jsonl")
if os.path.exists(fa):
    A = [json.loads(l) for l in open(fa)]; byv = collections.defaultdict(list)
    for r in A: byv[r["variant"]].append(r)
    out["A_cells"] = {v: dict(n=len(x), correct=sum(r["correct"] for r in x), pct=round(100*sum(r["correct"] for r in x)/len(x), 1),
                      calls=round(S.mean(r["model_calls"] for r in x), 2), tool_calls=round(S.mean(r["tool_calls"] for r in x), 2),
                      visible_errors=round(S.mean(r["model_visible_errors"] for r in x), 2), no_answer=sum(not r["answered"] for r in x),
                      hit_limit=sum(r["hit_limit"] for r in x), tokens=round(S.mean(r["prompt_tokens"] + r["completion_tokens"] for r in x)),
                      wall=round(S.mean(r["wall_seconds"] for r in x), 1)) for v, x in byv.items()}
    out["A_tests"] = {f"good vs {v}": paired(byv["good"], byv[v], k1, ok1) for v in byv if v != "good" and "good" in byv}
# B
fb = os.environ.get("LOOP_RUNS", os.path.join(ROOT, "external_results/loop_engineering_runs.jsonl"))
if os.path.exists(fb):
    L = [json.loads(l) for l in open(fb)]
    sub = set(map(int, open(os.environ.get("LOOP_SUBSET", os.path.join(ROOT, "external_results/subset30_task_ids.txt"))).read().strip().split(",")))
    L = [r for r in L if r["task"] in sub and r["seed"] == 0]
    t = [r for r in L if r["arm"] == "tdd"]; m = [r for r in L if r["arm"] == "tdd_min"]
    if t and m:
        out["B_cells"] = {n: dict(n=len(x), success=sum(r["success"] for r in x), pct=round(100*sum(r["success"] for r in x)/len(x), 1),
                          calls=round(S.mean(r["model_calls"] for r in x), 2), tokens=round(S.mean(r["prompt_tokens"] + r["completion_tokens"] for r in x)),
                          budget_hit=sum(r.get("stop") == "budget" for r in x)) for n, x in (("tdd", t), ("tdd_min", m))}
        out["B_test"] = paired(t, m, lambda r: (r["task"], r["seed"]), lambda r: r["success"])
json.dump(out, open(os.path.join(ROOT, "results/analysis.json"), "w"), indent=1)
print(json.dumps(out, indent=1)[:6000])
