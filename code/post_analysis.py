"""Post numbers for ablation A (tool descriptions / error messages) and B (tdd vs tdd_min on the 30-task subset), re-derived
from raw jsonl + traces. Task-cluster bootstrap B=5000. Latency excludes suspend-tainted rows (wall_seconds / completion_tokens > 2.0 s per token)."""
import json, os, random, statistics as S, collections, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = 5000
def boot_rate(rows, key_task, ok):
    d = collections.defaultdict(list)
    for r in rows: d[key_task(r)].append(float(ok(r)))
    tasks = sorted(d); rng = random.Random(777); bs = []
    for _ in range(B):
        s = [x for t in (rng.choice(tasks) for _ in tasks) for x in d[t]]; bs.append(S.mean(s))
    bs.sort(); m = S.mean([x for t in tasks for x in d[t]])
    return round(100*m, 1), [round(100*bs[int(.025*B)], 1), round(100*bs[int(.975*B)-1], 1)]
def boot_diff(A, Bm, okf):
    keys = sorted(set(A) & set(Bm)); d = collections.defaultdict(list)
    for k in keys: d[k[0]].append(float(okf(A[k])) - float(okf(Bm[k])))
    tasks = sorted(d); rng = random.Random(12345); bs = []
    for _ in range(B): bs.append(S.mean([x for t in (rng.choice(tasks) for _ in tasks) for x in d[t]]))
    bs.sort(); m = S.mean([x for t in tasks for x in d[t]])
    ao = sum(okf(A[k]) and not okf(Bm[k]) for k in keys); bo = sum(okf(Bm[k]) and not okf(A[k]) for k in keys)
    return dict(pairs=len(keys), tasks=len(tasks), diff_pp=round(100*m, 1), ci_pp=[round(100*bs[int(.025*B)], 1), round(100*bs[int(.975*B)-1], 1)], a_only=ao, b_only=bo)
tainted = lambda r: r["wall_seconds"] / max(r["completion_tokens"], 1) > 2.0   # s per generated token; clean rows <= 0.71, suspended rows >= 2.17
out = {}
A = [json.loads(l) for l in open(os.path.join(ROOT, "results/tool_ablation.jsonl"))]
byv = collections.defaultdict(dict)
for r in A: byv[r["variant"]][(r["task"], r["seed"])] = r
ERR = re.compile(r"^(Traceback|Error|Key '.*' not found|No matching documentation)", re.S)
cells = {}
for v, R in byv.items():
    rows = list(R.values()); errs = []; wrong_tool = []; docs_used = []
    for r in rows:
        m = json.load(open(os.path.join(ROOT, f"traces/tool_{r['task']}_{v}_{r['seed']}.json")))
        tm = [x.get("content", "") for x in m if x["role"] == "tool"]
        errs.append(sum(bool(ERR.match(c)) for c in tm))
        calls = [tc["function"] for x in m if x["role"] == "assistant" for tc in (x.get("tool_calls") or [])]
        wrong_tool.append(sum(f["name"] == "lookup" and re.search(r"handbook|policy|polic|rate|allowance|stipend|per_diem|guideline|discount_t", f["arguments"], re.I) is not None for f in calls))
        docs_used.append(any(f["name"] == "search_docs" for f in calls))
    pct, ci = boot_rate(rows, lambda r: r["task"], lambda r: r["correct"])
    ok = [r for r in rows if not tainted(r)]
    cells[v] = dict(n=len(rows), tasks=len(set(r["task"] for r in rows)), correct=sum(r["correct"] for r in rows), pct=pct, ci95=ci,
                    no_answer=sum(not r["answered"] for r in rows), answered_wrong=sum(r["answered"] and not r["correct"] for r in rows),
                    mean_model_calls=round(S.mean(r["model_calls"] for r in rows), 2), mean_tool_calls=round(S.mean(r["tool_calls"] for r in rows), 2),
                    mean_tool_errors_seen=round(S.mean(errs), 2), runs_with_tool_error=sum(e > 0 for e in errs),
                    runs_lookup_for_policy=sum(w > 0 for w in wrong_tool), runs_used_search_docs=sum(docs_used),
                    mean_tokens=round(S.mean(r["prompt_tokens"] + r["completion_tokens"] for r in rows)),
                    latency_rows=len(ok), tainted_rows=len(rows) - len(ok),
                    median_wall=round(S.median(r["wall_seconds"] for r in ok), 1), mean_wall=round(S.mean(r["wall_seconds"] for r in ok), 1))
out["A_cells"] = cells
out["A_tests"] = {f"good - {v}": boot_diff(byv["good"], byv[v], lambda r: r["correct"]) for v in byv if v != "good"}
L = [json.loads(l) for l in open(os.environ.get("LOOP_RUNS", os.path.join(ROOT, "external_results/loop_engineering_runs.jsonl")))]
sub = set(map(int, open(os.environ.get("LOOP_SUBSET", os.path.join(ROOT, "external_results/subset30_task_ids.txt"))).read().strip().split(",")))
L = [r for r in L if r["task"] in sub and r["seed"] == 0]
bc = {}
for arm in ("tdd", "tdd_min"):
    rows = [r for r in L if r["arm"] == arm]
    if not rows: continue
    pct, ci = boot_rate(rows, lambda r: r["task"], lambda r: r["success"])
    bc[arm] = dict(n=len(rows), success=sum(r["success"] for r in rows), pct=pct, ci95=ci, visible_pct=round(100*S.mean(r["visible_pass"] for r in rows), 1),
                   mean_calls=round(S.mean(r["model_calls"] for r in rows), 2), mean_tokens=round(S.mean(r["prompt_tokens"] + r["completion_tokens"] for r in rows)),
                   budget_hit=sum(r.get("stop") == "budget" for r in rows), median_wall=round(S.median(r["wall_seconds"] for r in rows if not tainted(r)), 1))
out["B_cells"] = bc
if len(bc) == 2:
    T = {(r["task"], r["seed"]): r for r in L if r["arm"] == "tdd"}; M = {(r["task"], r["seed"]): r for r in L if r["arm"] == "tdd_min"}
    out["B_test"] = boot_diff(T, M, lambda r: r["success"])
    out["B_calls_diff"] = round(S.mean(M[k]["model_calls"] - T[k]["model_calls"] for k in set(T) & set(M)), 2)
json.dump(out, open(os.path.join(ROOT, "results/post_analysis.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
