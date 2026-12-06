"""Harness vs bare tool loop, v2. Local Qwen3 via llama.cpp (OpenAI-compatible), 24 tasks, 3 fault regimes,
component leave-one-out ablation, 3 sampling seeds. Resumable: skips (model,task,agent,cond,seed) already in the jsonl.
Pre-registered in ../PREREG.md before any non-pilot run."""
import sys, os, re, json, time, hashlib, argparse, threading, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import requests, tools
from tasks_v1 import check_answer
DB = tools.LOOKUP_DATABASE
SYSTEM = ("You are a problem-solving agent with access to tools. Use the tools to get facts and do arithmetic; do not guess. "
          "When you are done, reply with a line that starts with 'Final Answer:' followed by the answer.")
ALL = {'retry', 'dedupe', 'budget', 'repair', 'forced'}
AGENTS = {'bare': (set(), 10), 'bare20': (set(), 20), 'retry_only': ({'retry'}, 10), 'full': (ALL, 10)}
for c in sorted(ALL): AGENTS[f'full_minus_{c}'] = (ALL - {c}, 10)
DISC = {"A": 0.05, "B": 0.10, "C": 0.15}; ALW = {"Robotics": 1500, "InfoSec": 1200, "Operations": 800}
def P(k): return DB[k]["unit_price"]
def W(k): return DB[k]["weight_kg"]
def D(k): return DISC[DB[k]["discount_tier"]]
def STIP(e): return 150 if DB[e]["hire_year"] < 2021 else 100
def A(e): return ALW[DB[e]["department"]]
r6 = lambda x: round(x, 6)
TASKS = [  # h1-h8 are the v1 tasks verbatim; h9-h24 are new. Every expected value is computed from tools.py data.
 ("h1", "What is the sum of the unit prices of sensor_core and battery_pack, in dollars?", P("sensor_core") + P("battery_pack")),
 ("h2", "Look up alice_chen's department, find that department's annual equipment allowance in the handbook, and tell me how many dollars of it remain after she spends 640 dollars.", A("alice_chen") - 640),
 ("h3", "What is the total weight in kilograms of 2 solar_panel and 3 battery_pack?", r6(2 * W("solar_panel") + 3 * W("battery_pack"))),
 ("h4", "How many years apart were alice_chen and clara_novak hired? Give a positive number.", abs(DB["alice_chen"]["hire_year"] - DB["clara_novak"]["hire_year"])),
 ("h5", "Look up the discount tier of widget_basic, find that tier's discount percentage in the handbook, and compute the price in dollars of 4 widget_basic after the discount.", r6(4 * P("widget_basic") * (1 - D("widget_basic")))),
 ("h6", "Look up bob_marcus's hire year, find his monthly remote work stipend in the handbook, and compute his total stipend in dollars over 12 months.", STIP("bob_marcus") * 12),
 ("h7", "An order has 2 battery_pack and 1 widget_basic. Compute the total weight in kilograms and the standard shipping cost in dollars at the handbook's standard rate per kilogram. Give the shipping cost.", r6((2 * W("battery_pack") + W("widget_basic")) * 12)),
 ("h8", "How many dollars larger is the annual equipment allowance for alice_chen's department than for clara_novak's department? Use the handbook.", A("alice_chen") - A("clara_novak")),
 ("h9", "Find widget_pro's discount tier and that tier's discount in the handbook. What do 3 widget_pro cost in dollars after the discount?", r6(3 * P("widget_pro") * (1 - D("widget_pro")))),
 ("h10", "What do 2 solar_panel cost in dollars after their tier discount and after the handbook's sales tax?", r6(2 * P("solar_panel") * (1 - D("solar_panel")) * 1.08)),
 ("h11", "What is the expedited shipping cost in dollars, at the handbook's expedited rate per kilogram, for 1 solar_panel and 2 sensor_core?", r6((W("solar_panel") + 2 * W("sensor_core")) * 25)),
 ("h12", "Add david_kim's remote work stipend over 6 months to his department's annual equipment allowance. What is the total in dollars?", STIP("david_kim") * 6 + A("david_kim")),
 ("h13", "What is the combined remote work stipend in dollars that alice_chen and bob_marcus receive over 12 months?", (STIP("alice_chen") + STIP("bob_marcus")) * 12),
 ("h14", "Using the handbook's travel per diem rates, how many dollars more does a 4 day international trip pay than a 4 day domestic trip?", (125 - 75) * 4),
 ("h15", "An employee with a base rate of 40 dollars per hour works 6 hours of holiday overtime. Using the handbook's overtime policy, what is the overtime pay in dollars?", r6(6 * 40 * 2.0)),
 ("h16", "What is the total price in dollars of 1 widget_pro and 1 sensor_core, each after its own tier discount from the handbook?", r6(P("widget_pro") * (1 - D("widget_pro")) + P("sensor_core") * (1 - D("sensor_core")))),
 ("h17", "Find clara_novak's department allowance and her monthly remote work stipend in the handbook. What is the allowance minus 3 months of her stipend, in dollars?", A("clara_novak") - 3 * STIP("clara_novak")),
 ("h18", "An order has 2 widget_basic. Apply the tier discount, then the sales tax, then add standard shipping by weight. What is the total in dollars?", r6(2 * P("widget_basic") * (1 - D("widget_basic")) * 1.08 + 2 * W("widget_basic") * 12)),
 ("h19", "Among alice_chen, bob_marcus, clara_novak and david_kim, how many years separate the earliest and the latest hire?", max(DB[e]["hire_year"] for e in ["alice_chen", "bob_marcus", "clara_novak", "david_kim"]) - min(DB[e]["hire_year"] for e in ["alice_chen", "bob_marcus", "clara_novak", "david_kim"])),
 ("h20", "How many kilograms heavier is 1 solar_panel than 2 widget_pro?", r6(W("solar_panel") - 2 * W("widget_pro"))),
 ("h21", "How many dollars does the tier discount save on 3 sensor_core? Use the handbook for the discount.", r6(3 * P("sensor_core") * D("sensor_core"))),
 ("h22", "What is bob_marcus's department allowance plus david_kim's department allowance, in dollars?", A("bob_marcus") + A("david_kim")),
 ("h23", "An order has one each of widget_pro, widget_basic, sensor_core, battery_pack and solar_panel. What is the standard shipping cost in dollars by total weight?", r6(sum(W(k) for k in ["widget_pro", "widget_basic", "sensor_core", "battery_pack", "solar_panel"]) * 12)),
 ("h24", "What is the average unit price in dollars of widget_pro, widget_basic and sensor_core?", r6((P("widget_pro") + P("widget_basic") + P("sensor_core")) / 3)),
]
TASKS = [dict(id=i, question=q, expected=e, type="numeric") for i, q, e in TASKS]
TRANSIENT = {"lookup": "Error: temporary database timeout. Service unavailable, please retry.",
             "search_docs": "Error 429: rate limited, please retry later.",
             "calc": "Error: calculator service busy, please retry."}
TRANSIENT_RE = re.compile(r"temporar|timeout|rate limit|429|busy|unavailable|retry", re.I)
def h(s): return int(hashlib.md5(s.encode()).hexdigest(), 16)
class Runner:
    """clean: never fails. transient: v1 rule (first call per signature fails; 1 in 5 signatures fail twice).
    heavy: each signature fails k times before succeeding, k in {1,2,3,4} w.p. {.4,.3,.2,.1}, so a 2-retry policy cannot absorb all faults.
    Faults depend only on (task, seed, signature) so every agent meets the same rule."""
    def __init__(self, task_id, seed, cond): self.t, self.s, self.cond = task_id, seed, cond; self.seen = {}; self.faults = 0
    def need(self, sig):
        u = h(f"{self.t}|{self.s}|{sig}") % 100
        if self.cond == "transient": return 2 if u % 5 == 0 else 1
        if self.cond == "heavy": return 1 if u < 40 else 2 if u < 70 else 3 if u < 90 else 4
        return 0
    def raw(self, name, args):
        n = name.strip().lower(); sig = f"{n}:{json.dumps(args, sort_keys=True)}"
        if n in TRANSIENT:
            k = self.seen.get(sig, 0); self.seen[sig] = k + 1
            if k < self.need(sig): self.faults += 1; return TRANSIENT[n]
        if n == "calc": return tools.calc(str(args.get("expr", "")))
        if n == "lookup": return tools.lookup(str(args.get("key", "")))
        if n == "search_docs": return tools.search_docs(str(args.get("query", "")))
        return f"Error: unknown tool '{name}'."
URL = os.environ.get("LLM_URL", "http://127.0.0.1:8090/v1/chat/completions")
def call_model(messages, seed, use_tools=True, model="local"):
    payload = dict(model=model, temperature=0.7, top_p=0.8, top_k=20, seed=seed, max_tokens=512, messages=messages,
                   chat_template_kwargs={"enable_thinking": False})
    if use_tools: payload["tools"] = tools.TOOL_DEFINITIONS
    for a in range(4):
        try:
            r = requests.post(URL, json=payload, timeout=600); r.raise_for_status(); d = r.json(); u = d.get("usage", {})
            return d["choices"][0]["message"], u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
        except Exception as e: err = str(e)[:200]; time.sleep(2 ** a)
    raise RuntimeError("model call failed: " + err)
def clean_msg(m):
    o = {"role": "assistant", "content": m.get("content") or ""}
    if m.get("tool_calls"): o["tool_calls"] = m["tool_calls"]
    return o
def run(task, runner, feats, max_iter, seed):
    st = dict(model_calls=0, tool_calls=0, model_visible_errors=0, model_retries=0, absorbed_retries=0, dup_calls=0,
              repair_turns=0, forced_final=False, prompt_tokens=0, completion_tokens=0, budget_warning=False)
    t0 = time.time(); msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task["question"]}]
    err_sigs = set(); ok_cache = {}; final = None; error = None; k = 0
    def mc(use_tools=True):
        nonlocal k; k += 1
        m, p, c = call_model(msgs, seed * 1000 + k, use_tools); st["model_calls"] += 1; st["prompt_tokens"] += p; st["completion_tokens"] += c; return m
    try:
        for it in range(max_iter):
            if 'budget' in feats and it == max_iter - 2 and not st["budget_warning"]:
                st["budget_warning"] = True; msgs.append({"role": "user", "content": "Step budget nearly used. Give your best Final Answer now using what you already have."})
            m = mc(); msgs.append(clean_msg(m)); tcs = m.get("tool_calls")
            if not tcs:
                text = m.get("content") or ""
                if 'repair' in feats and not re.search(r"final answer\s*:", text, re.I) and st["repair_turns"] < 1:
                    st["repair_turns"] += 1; msgs.append({"role": "user", "content": "Reply again and end with exactly one line 'Final Answer: <answer>'."}); continue
                final = text; break
            for tc in tcs:
                st["tool_calls"] += 1; name = tc["function"]["name"]
                try: args = json.loads(tc["function"]["arguments"] or "{}")
                except Exception: args = None
                sig = f"{name}:{json.dumps(args, sort_keys=True)}"
                if args is None or not isinstance(args, dict): res = "Error: arguments were not valid JSON."; st["model_visible_errors"] += 1
                elif 'dedupe' in feats and sig in ok_cache: st["dup_calls"] += 1; res = "(repeat call, result already known) " + ok_cache[sig]
                else:
                    if sig in err_sigs: st["model_retries"] += 1
                    res = runner.raw(name, args)
                    if 'retry' in feats:
                        tries = 0
                        while TRANSIENT_RE.search(res) and res.startswith("Error") and tries < 2:
                            tries += 1; st["absorbed_retries"] += 1; res = runner.raw(name, args)
                    if res.startswith("Error") or "not found" in res[:40].lower(): st["model_visible_errors"] += 1; err_sigs.add(sig)
                    elif 'dedupe' in feats: ok_cache[sig] = res
                msgs.append({"role": "tool", "tool_call_id": tc.get("id") or f"c{st['tool_calls']}", "content": str(res)})
        if final is None:
            error = "iteration limit"
            if 'forced' in feats:
                st["forced_final"] = True; msgs.append({"role": "user", "content": "Stop using tools. Give your best Final Answer now."})
                m = mc(False); final = m.get("content") or ""; msgs.append(clean_msg(m))
            else: final = ""   # v1 issue fix: a limit hit without a forced final never produced an answer
    except Exception as e: error = str(e)[:200]; final = final or ""
    st.update(final_answer=final, error=error, wall_seconds=round(time.time() - t0, 2), correct=bool(final and check_answer(task, final)),
              answered=bool(final and re.search(r"final answer\s*:", final, re.I)), faults_injected=runner.faults, hit_limit=error == "iteration limit")
    return st, msgs
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--seeds", default="0,1,2"); ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--tasks", default=""); ap.add_argument("--agents", default="bare,full"); ap.add_argument("--conds", default="clean")
    ap.add_argument("--model", default="qwen3-1.7b-q4km"); ap.add_argument("--out", default=os.path.join(ROOT, "results/runs.jsonl")); a = ap.parse_args()
    done = set()
    if os.path.exists(a.out):
        for l in open(a.out): r = json.loads(l); done.add((r["model"], r["task"], r["agent"], r["condition"], r["seed"]))
    jobs = [(t, ag, cond, s) for s in map(int, a.seeds.split(",")) for cond in a.conds.split(",") for t in TASKS for ag in a.agents.split(",")
            if (a.model, t["id"], ag, cond, s) not in done and (not a.tasks or t["id"] in a.tasks.split(","))]
    lock = threading.Lock(); n = [0]; os.makedirs(os.path.join(ROOT, "traces"), exist_ok=True)
    def work(j):
        t, ag, cond, s = j
        st, msgs = run(t, Runner(t["id"], s, cond), AGENTS[ag][0], AGENTS[ag][1], s)
        row = dict(model=a.model, task=t["id"], agent=ag, condition=cond, seed=s, expected=t["expected"], **st)
        with lock:
            if row["error"] and row["error"] != "iteration limit": print("INFRA ERROR", row["error"], flush=True); return
            open(a.out, "a").write(json.dumps(row) + "\n")
            json.dump(msgs, open(os.path.join(ROOT, f"traces/{a.model}_{t['id']}_{ag}_{cond}_{s}.json"), "w"))
            n[0] += 1; print(n[0], "/", len(jobs), t["id"], ag, cond, s, "OK" if row["correct"] else "WRONG", row["model_calls"], "calls", row["wall_seconds"], "s", flush=True)
    with cf.ThreadPoolExecutor(a.workers) as ex: list(ex.map(work, jobs))
