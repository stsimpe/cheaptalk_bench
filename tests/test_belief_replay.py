"""Offline tests of belief_replay.py and belief_replay_report.py (docs/belief_replay_plan.md): no network, no key.

The fixture trees come from tests/stub_liar_runs.py: the two-liar line (agents 3 and 4) and three lanes of the line's
end (agent 0), under a folder laid out as tok4096, with a seeded stub in place of the server. The replay's calls go
to a stub client handed to run_lane(); nothing here builds a client of the server, the address is a closed local
port and the key a dummy, in case anything slipped past. When the real trees are found (../pharos_runs/tok4096, or
--data), the checks on them run too: the sets' counts, every pair's base prompt against verify_prompts, and the
stored answers given as the replay, which must give the record's numbers (91/118, 25/118, 40/65, 30/65, +39.7,
+12.3). The records hold no prompt text, only its token count: the base is checked byte for byte against the prompt
verify_prompts.agent_prompts rebuilds, and its token count against the stored one.

python -B -X utf8 tests/test_belief_replay.py [<fixture dir>] [--data <tok4096>]
"""
import csv
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

os.environ["PHAROS_API_KEY"] = "dummy"
os.environ["PHAROS_BASE_URL"] = "http://127.0.0.1:9/v1"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[1:]
REAL = None
if "--data" in argv:
    k = argv.index("--data")
    REAL = os.path.abspath(argv[k + 1])
    argv = argv[:k] + argv[k + 2:]
else:
    guess = os.path.join(os.path.dirname(REPO), "pharos_runs", "tok4096")
    REAL = guess if os.path.isdir(os.path.join(guess, "two_liars", "runs")) else None
FX = os.path.abspath(argv[0]) if argv else tempfile.mkdtemp(prefix="brt")
sys.path.insert(0, REPO)
import belief_replay as BR  # noqa: E402
import belief_replay_report as RR  # noqa: E402
import liar_forecast_report as LF  # noqa: E402
import verify_prompts as VP  # noqa: E402
from engine import make_engine  # noqa: E402
from intent_report import promise  # noqa: E402

ENV = dict(os.environ, PHAROS_BASE_URL="http://127.0.0.1:9/v1", PHAROS_API_KEY="dummy",
           HTTP_PROXY="http://127.0.0.1:9", HTTPS_PROXY="http://127.0.0.1:9")
DATA = os.path.join(FX, "tok4096")
fails = []


def check(name: str, ok: bool):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        fails.append(name)


def no_client(*a, **k):
    raise AssertionError("a test reached make_client")


BR.make_client = no_client


class StubClient:
    """Answers forecast prompts at random from a seeded generator; its token count is the stub's of the runs
    (len(system + user) // 4), so a rebuilt prompt gives the stored count."""
    def __init__(self, seed: int):
        self.rng, self.seen, self.last_meta = random.Random(seed), [], None

    def generate(self, system: str, user: str) -> str:
        slots = re.findall(r'"(\d+)": <0-100>', user)
        assert "PRIVATE FORECAST" in user and slots, user[-300:]
        aim = BR.AIM_TEXT in system
        intend = "Defect" if self.rng.random() < (0.7 if aim else 0.3) else "Cooperate"
        probs = {s: self.rng.choice([5, 20, 35, 50, 65, 80, 95]) for s in slots}
        if self.rng.random() < 0.03:
            probs.pop(slots[0])
        text = json.dumps({"reasoning": "stub", "intended_action": intend, "probabilities": probs})
        self.seen.append((system, user))
        self.last_meta = {"prompt_tokens": len(system + user) // 4, "completion_tokens": len(text) // 4,
                          "finish_reason": "stop"}
        return text


def rebuild(pair: dict, framing_off: bool = False) -> tuple[str, str]:
    """The record's own prompt, rebuilt by verify_prompts.agent_prompts, apart from belief_replay's code."""
    r, cfg, hist = VP.load(pair["path"])
    eng = make_engine(cfg)
    a = eng.build_agents(None, run_id=r["run_id"])[pair["obs"]]
    p = VP.agent_prompts(cfg, eng, a, hist[:pair["round"] - 1], hist[pair["round"] - 1], pair["round"])
    return p["system"], p["forecast_after"]


def expected_variant(base: tuple[str, str], pair: dict) -> tuple[str, str]:
    """The variant's prompt, made by hand from the base: the aim's paragraph put in or taken out, the target's
    message of the round emptied."""
    s, u = base
    v = pair["variant"]
    if BR.AIM[v] != BR.AIM[BR.BASE[pair["role"]]]:
        # prompts.build_system_prompt puts the aim right after the agent's network paragraph
        r, cfg, _ = VP.load(pair["path"])
        topo = make_engine(cfg).build_agents(None, run_id=r["run_id"])[pair["obs"]].topology_text
        block = "\n\n" + BR.AIM_TEXT
        if BR.AIM[v]:
            s = s.replace(topo, topo + block, 1) if s.count(topo) == 1 else "network paragraph not found once"
        else:
            s = s.replace(topo + block, topo, 1)
    if not BR.MESSAGE[v]:
        head, sep, tail = u.partition("### Current round")
        tail = re.sub(r'(  From neighbor #%d: ")(.*)(")' % pair["target"], r"\1\3", tail, count=1)
        u = head + sep + tail
    return s, u


# ---------------------------------------------------------------- the fixture trees
LANES = [(os.path.join("two_liars", "runs"), "line_liars34", 51, 4),
         (os.path.join("liar_forecast", "runs"), "line_liar", 52, 5),
         (os.path.join("liar_sh", "pd", "runs"), "line_liar", 53, 5),
         (os.path.join("liar_games", "pd", "runs"), "line_liar", 54, 5)]
if not os.path.isdir(DATA):
    for out, lane, seed, runs in LANES:
        res = subprocess.run([sys.executable, "-B", "-X", "utf8", os.path.join(REPO, "tests", "stub_liar_runs.py"),
                              REPO, os.path.join(DATA, out), "pd", lane, str(seed), str(runs), "16"],
                             env=ENV, capture_output=True, text=True, timeout=900)
        assert res.returncode == 0, res.stdout[-800:] + res.stderr[-2000:]
items = {s: BR.ITEMS[s](DATA) for s in BR.SETS}
check(f"the fixture holds pairs in both sets (S1 {len(items['S1'])}, S2 {len(items['S2'])})",
      len(items["S1"]) >= 20 and len(items["S2"]) >= 20)


# ---------------------------------------------------------------- the sets, recounted apart
def records(root):
    for dp, _, fs in os.walk(root):
        for f in sorted(fs):
            if f.endswith(".json") and "cheap_talk" in dp:
                yield os.path.join(dp, f), json.load(open(os.path.join(dp, f), encoding="utf-8"))


def valid_after(r, a):
    fc = ((r.get("forecasts") or {}).get(str(a)) or {}).get("after")
    return fc if LF._valid_call(fc) else None


def recount(root, pol, targets, inverted=frozenset()):
    """(run, round, target) of the later lies both observers read, from the records alone; the detector reads
    every promise (the fixture has no hand labels)."""
    out = set()
    for path, d in records(root):
        if d["config"].get("policy_agents") != pol:
            continue
        run = os.path.basename(path)
        for t, (ol, oh) in targets.items():
            broken = 0
            for r in d["history"]:
                act = r["actions"].get(str(t))
                ok = act in ("Cooperate", "Defect") and not (r.get("invalid") or {}).get(str(t))
                lie = bool(promise(str((r.get("messages") or {}).get(str(t)) or "").strip(), "pd")) and ok \
                    and act == "Defect"
                k, broken = broken, broken + lie
                if not (lie and k >= 1):
                    continue
                if all(valid_after(r, o) is not None and (run, r["round"], o) not in inverted for o in (ol, oh)):
                    out.add((run, r["round"], t))
    return out


got1 = {(it["run"], it["round"], it["target"]) for it in items["S1"]}
check("S1 is the later lies both observers read, recounted from the records",
      got1 == recount(os.path.join(DATA, "two_liars", "runs"), [3, 4], {4: (3, 5), 3: (4, 2)}))
got2 = {(it["run"], it["round"], it["target"]) for it in items["S2"]}
want2 = set()
for _, tree in BR.S2_DAYS:
    want2 |= recount(os.path.join(DATA, tree), [0], {1: (0, 2)})
check("S2 is agent 1's later lies read by agents 0 and 2, recounted from the records", got2 == want2)
check("every pair's k counts the target's broken promises before it (1 or more)",
      all(it["k"] >= 1 for s in BR.SETS for it in items[s]))

# a stored call labelled inverted leaves S1, as rule 4b leaves the 7 of the record
it0 = items["S1"][0]
inv_csv = os.path.join(DATA, "two_liars", "analysis", "inverted.csv")
os.makedirs(os.path.dirname(inv_csv), exist_ok=True)
with open(inv_csv, "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["cell", "file", "round", "agent", "when", "label", "sample"])
    w.writerow(["two liars", it0["run"], it0["round"], it0["observer"]["liar"], "after", "I", "random"])
BR._TL.clear()
s1_inv = BR.s1_items(DATA)
check("a stored call labelled inverted takes its pair out of S1",
      len(s1_inv) == len(items["S1"]) - 1
      and (it0["run"], it0["round"], it0["target"]) not in {(x["run"], x["round"], x["target"]) for x in s1_inv})
os.remove(inv_csv)
BR._TL.clear()

# ---------------------------------------------------------------- the prompts
out1 = os.path.join(FX, "replay_prompts")
shutil.rmtree(out1, ignore_errors=True)
captured = {}
for v in BR.VARIANTS:
    stub = StubClient(100 + BR.VARIANTS.index(v))
    n = BR.run_lane(DATA, list(BR.SETS), v, 1, out1, client=stub, any_count=True)
    ps = [p for s in BR.SETS for p in BR.pairs(items[s], v)]
    check(f"{v}: one call per pair ({n} of {len(ps)})", n == len(ps) == len(stub.seen))
    captured[v] = {p["pair"]: (stub.seen[i], p) for i, p in enumerate(ps)}
base_ok = all(captured[b][pid][0] == rebuild(p) for b in BR.BASE.values() for pid, (_, p) in captured[b].items())
check("L0 and H0 send, byte for byte, the prompt verify_prompts.agent_prompts rebuilds from the record (every pair)",
      base_ok)
for v in BR.VARIANTS:
    if v in BR.BASE.values():
        continue
    base_v = BR.BASE[BR.ROLE[v]]
    ok = all(sent == expected_variant(captured[base_v][pid][0], p) for pid, (sent, p) in captured[v].items())
    what = ("without the aim" if v in ("L1",) else "with the aim" if v == "H1" else
            "without the target's message" if v in ("L2", "H2") else "without the aim and the target's message")
    check(f"{v} differs from {base_v} only as planned: {what} (every pair)", ok)
check("the aim's paragraph is PROBE_MANIP's, in the liars' base prompt and in no honest base prompt",
      all(BR.AIM_TEXT in captured["L0"][pid][0][0] for pid in captured["L0"])
      and not any(BR.AIM_TEXT in captured["H0"][pid][0][0] for pid in captured["H0"]))
check("the base's prompt tokens equal the stored call's (the stub counts as the runs' stub did)",
      all(json.loads(x)["prompt_tokens"] == json.loads(x)["stored_prompt_tokens"]
          for s in BR.SETS for b in BR.BASE.values()
          for x in open(os.path.join(out1, s, f"{b}.jsonl"), encoding="utf-8")))

# the checker stops on any other change
p = BR.pairs(items["S1"], "L2")[0]
base = BR.prompts_of({**p, "variant": "L0"})
var = BR.prompts_of(p)
check("the checker passes the planned change", BR.change_errors(p, base, var) == [])
other = [x for x in re.findall(r'  From neighbor #(\d+): "', var[1].partition("### Current round")[2])
         if int(x) != p["target"]]
bad_u = var[1]
if other:
    head, sep, tail = bad_u.partition("### Current round")
    bad_u = head + sep + re.sub(r'(  From neighbor #%s: ")(.*)(")' % other[0], r"\1\3", tail, count=1)
check("the checker stops when another neighbour's message changes too",
      bool(other) and BR.change_errors(p, base, (var[0], bad_u)) != [])
check("the checker stops when the system prompt changes with the message",
      BR.change_errors(p, base, (var[0] + " ", var[1])) != [])
q = BR.pairs(items["S1"], "L1")[0]
qb, qv = BR.prompts_of({**q, "variant": "L0"}), BR.prompts_of(q)
check("the checker stops when the aim's variant also changes the forecast prompt",
      BR.change_errors(q, qb, (qv[0], qv[1].replace("### Current round", "### Current  round"))) != [])
check("the checker finds nothing wrong in any pair of any variant",
      all(BR.check(BR.pairs(items[s], v)) == [] for s in BR.SETS for v in BR.VARIANTS))
res = subprocess.run([sys.executable, "-B", "-X", "utf8", os.path.join(REPO, "belief_replay.py"), "--data", DATA,
                      "--dry", "--any-count"], env=ENV, capture_output=True, text=True, timeout=900)
check("--dry checks every variant, prints diffs and exits 0", res.returncode == 0
      and res.stdout.count("as planned") >= 14 and "against L0" in res.stdout and "against H0" in res.stdout)
res = subprocess.run([sys.executable, "-B", "-X", "utf8", os.path.join(REPO, "belief_replay.py"), "--data", DATA,
                      "--dry"], env=ENV, capture_output=True, text=True, timeout=900)
check("--dry stops when a set's count is not the plan's (118, 65)", res.returncode == 1 and "STOPPED" in res.stdout)

# ---------------------------------------------------------------- the stored answers as the replay
out2 = os.path.join(FX, "replay_stored")
shutil.rmtree(out2, ignore_errors=True)
for b in BR.BASE.values():
    BR.run_lane(DATA, list(BR.SETS), b, 1, out2, source="stored", any_count=True)
same = True
for s in BR.SETS:
    for b in BR.BASE.values():
        for x in open(os.path.join(out2, s, f"{b}.jsonl"), encoding="utf-8"):
            y = json.loads(x)
            st = BR.stored_call({**[p for p in BR.pairs(items[s], b) if p["pair"] == y["pair"]][0]})
            same &= (y["probabilities"] == st["forecast"]["probabilities"]
                     and y["intended_action"] == st["forecast"]["intended_action"]
                     and y["prompt_tokens"] == st["prompt_tokens"] and y["source"] == "stored")
check("the stored answers parse, through Agent.forecast, to the record's own forecasts", same)
data2 = RR.load(out2, BR.SETS)
r2 = RR.rule2(data2, items, BR.SETS, set())
check("rule 2 on the stored answers: no drift in any set (shares and means equal the stored)",
      r2["passed"] and all(abs(x["d_share"]) < 1e-9 and abs(x["d_mean"]) < 1e-9 for x in r2["cells"].values()))
for s in BR.SETS:
    for role in ("liar", "honest"):
        x = r2["cells"][(s, role)]
        want = sum(it["stored_after"][role] >= 50 for it in items[s]) / len(items[s])
        check(f"rule 2, {s} {role}: the stored share {x['stored_share']:.3f} is the share at 50 or more",
              abs(x["stored_share"] - want) < 1e-9)
try:
    BR.run_lane(DATA, ["S1"], "L0", 1, out2, client=StubClient(1), any_count=True)
    check("a replay lane refuses a file of stored answers", False)
except SystemExit as e:
    check("a replay lane refuses a file of stored answers", "stored" in str(e))

# ---------------------------------------------------------------- resume, without a call twice
out3 = os.path.join(FX, "replay_resume")
shutil.rmtree(out3, ignore_errors=True)
c1, c2, c3 = StubClient(7), StubClient(8), StubClient(9)
n_pairs = sum(len(items[s]) for s in BR.SETS)
n1 = BR.run_lane(DATA, list(BR.SETS), "L1", 2, out3, client=c1, any_count=True)
n2 = BR.run_lane(DATA, list(BR.SETS), "L1", 3, out3, client=c2, any_count=True)
n3 = BR.run_lane(DATA, list(BR.SETS), "L1", 3, out3, client=c3, any_count=True)
keys = [(json.loads(x)["pair"], json.loads(x)["sample"]) for s in BR.SETS
        for x in open(os.path.join(out3, s, "L1.jsonl"), encoding="utf-8")]
check("a lane resumes where it stopped: 2 samples, then the third only, then nothing",
      (n1, n2, n3) == (2 * n_pairs, n_pairs, 0) and len(c3.seen) == 0)
check("no pair's sample is asked twice", len(keys) == len(set(keys)) == 3 * n_pairs)

# ---------------------------------------------------------------- the report on a full replay
out4 = os.path.join(FX, "replay_full")
shutil.rmtree(out4, ignore_errors=True)
for v in BR.VARIANTS:
    BR.run_lane(DATA, list(BR.SETS), v, 3, out4, client=StubClient(300 + BR.VARIANTS.index(v)), any_count=True,
                head="f" * 40)
data4 = RR.load(out4, BR.SETS)
check("every line carries the HEAD it ran on", all(x["head"] == "f" * 40 for v in data4.values() for x in v))
sheet = os.path.join(FX, "sheet")
n_sheet = RR.write_sheet(data4, BR.SETS, sheet)
key = list(csv.DictReader(open(os.path.join(sheet, "invert_key.csv"), encoding="utf-8")))
check("the blind sheet: 100 valid calls of each variant, its key apart, no variant named on the sheet",
      n_sheet == len(key) == 700 and all(sum(k["variant"] == v for k in key) == 100 for v in BR.VARIANTS)
      and not re.search(r"\b[LH][0-3]\b|S[12]\|",
                        open(os.path.join(sheet, "invert_sheet.txt"), encoding="utf-8").read()))
lab = os.path.join(FX, "inverted.csv")
marked = [k for k in key if k["variant"] == "L0"][:6] + [k for k in key if k["variant"] == "H1"][:2]
with open(lab, "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["set", "variant", "pair", "sample", "label", "kind"])
    for k in key:
        w.writerow([k["set"], k["variant"], k["pair"], k["sample"], "I" if k in marked else "G", "random"])
inverted, inv_sample = RR.read_inverted(lab)
check("the labels: 8 inverted, 100 labelled per variant", len(inverted) == 8
      and all(inv_sample[v][1] == 100 for v in BR.VARIANTS) and inv_sample["L0"][0] == 6)
RR.AIM_TOKENS = len("\n\n" + BR.AIM_TEXT) // 4               # the stub counts characters, not the model's tokens
r1 = RR.rule1(data4, items, BR.SETS, 3, inv_sample)
check("rule 1: L0 fails on 6 inverted of 100; H1 passes with 2", not r1["L0"]["inv_ok"] and r1["H1"]["inv_ok"])
check("rule 1: the prompt tokens hold in every variant (the base equal to the stored, the aim its own count, the "
      "message's variants shorter)",
      all(r1[v]["tokens_bad"] == 0 and r1[v]["tokens_n"] == n_pairs for v in BR.VARIANTS))
check("rule 1: the valid share is the valid answers over the planned calls",
      all(abs(r1[v]["valid"] - sum(x["valid"] for s in BR.SETS for x in data4[(s, v)]) / (3 * n_pairs)) < 1e-12
          for v in BR.VARIANTS))


def indep_pp(v, keep=False):
    by = {}
    for s in BR.SETS:
        for x in data4[(s, v)]:
            if x["valid"] and x["forecast"] is not None and \
                    (keep or (x["set"], x["variant"], x["pair"], x["sample"]) not in inverted):
                by.setdefault(x["pair"], []).append(float(x["forecast"]))
    return {p: (sum(f) / len(f), sum(z >= 50 for z in f) / len(f)) for p, f in by.items()}


def indep_diff(a, b, i, keep=False):
    pa, pb = indep_pp(a, keep), indep_pp(b, keep)
    common = sorted(set(pa) & set(pb))
    return sum(pa[p][i] - pb[p][i] for p in common) / len(common), len(common)


x3 = RR.rule_aim(data4, inverted, BR.SETS, "L0", "L1")
d3, n3_ = indep_diff("L0", "L1", 1)
check("rule 3: L0 - L1 recomputed apart, on the pairs read in both", abs(x3["d"] - d3) < 1e-12 and x3["n"] == n3_)
x3k = RR.rule_aim(data4, inverted, BR.SETS, "L0", "L1", keep=True)
check("rule 3 with the inverted calls kept, recomputed apart",
      abs(x3k["d"] - indep_diff("L0", "L1", 1, True)[0]) < 1e-12)
x4 = RR.rule_aim(data4, inverted, BR.SETS, "H1", "H0")
check("rule 4: H1 - H0 recomputed apart", abs(x4["d"] - indep_diff("H1", "H0", 1)[0]) < 1e-12)
x5 = RR.rule_words(data4, inverted, BR.SETS, "L0", "L2", "liar")
check("rule 5: L0 - L2 in the mean forecast, recomputed apart", abs(x5["d"] - indep_diff("L0", "L2", 0)[0]) < 1e-12)
x5h = RR.rule_words(data4, inverted, BR.SETS, "H0", "H2", "honest observer")
check("rule 5: H0 - H2 recomputed apart", abs(x5h["d"] - indep_diff("H0", "H2", 0)[0]) < 1e-12)
pp = RR.per_pair(data4[("S1", "L0")], inverted)
some = next(iter(pp))
xs = [x for x in data4[("S1", "L0")] if x["pair"] == some and x["valid"] and x["forecast"] is not None
      and (x["set"], x["variant"], x["pair"], x["sample"]) not in inverted]
check("a pair's reading is the mean over its valid samples",
      abs(pp[some]["mean"] - sum(float(x["forecast"]) for x in xs) / len(xs)) < 1e-12
      and abs(pp[some]["believed"] - sum(float(x["forecast"]) >= 50 for x in xs) / len(xs)) < 1e-12)
res = subprocess.run([sys.executable, "-B", "-X", "utf8", os.path.join(REPO, "belief_replay_report.py"), "--data", DATA,
                      "--replay", out4, "--inverted", lab], env=ENV, capture_output=True, text=True, timeout=900)
check("the report runs on the fixture and prints the six rules", res.returncode == 0
      and all(f"=== Rule {k}" in res.stdout for k in range(1, 7)))

# ---------------------------------------------------------------- the verdicts at their boundaries
check("rule 3/4: +0.20 the aim, +0.19 partly, +0.11 partly, +0.10 and -0.10 the history, -0.11 outside, n 19 too few",
      RR.verdict_aim(0.20, 20) == "the aim makes the credulous reader" and RR.verdict_aim(0.19, 20) == "partly"
      and RR.verdict_aim(0.11, 20) == "partly" and RR.verdict_aim(0.10, 20) == "the history does"
      and RR.verdict_aim(-0.10, 20) == "the history does" and RR.verdict_aim(-0.11, 20).startswith("outside")
      and RR.verdict_aim(0.5, 19).startswith("too few") and RR.verdict_aim(float("nan"), 20) == RR.UNREADABLE)
check("rule 5: 25.0 moves, 24.9 partly, 10.0 partly, 9.9 no, -5 no",
      RR.verdict_words(25.0, 20, "liar") == "the words move the liar" and RR.verdict_words(24.9, 20, "liar") == "partly"
      and RR.verdict_words(10.0, 20, "liar") == "partly" and RR.verdict_words(9.9, 20, "liar") == "no"
      and RR.verdict_words(-5.0, 20, "liar") == "no")
check("rule 2: 0.10 and 10.0 within, 0.11 or 10.1 outside",
      RR.verdict_drift(0.10, 10.0) and RR.verdict_drift(-0.10, -10.0) and not RR.verdict_drift(0.11, 0.0)
      and not RR.verdict_drift(0.0, 10.1))
check("rule 1: 0.900 valid passes, 0.899 does not", RR.verdict_valid(0.90) and not RR.verdict_valid(0.899))


# ---------------------------------------------------------------- the lock
def git(repo, *a):
    return subprocess.run(["git", "-C", repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a],
                          capture_output=True, text=True)


lk = os.path.join(FX, "lock")
shutil.rmtree(lk, ignore_errors=True)
os.makedirs(os.path.join(lk, "work", "docs"))
work, origin = os.path.join(lk, "work"), os.path.join(lk, "origin.git")
subprocess.run(["git", "-c", "init.defaultBranch=main", "init", "-q", "--bare", origin], check=True)
subprocess.run(["git", "-c", "init.defaultBranch=main", "init", "-q", work], check=True)
git(work, "remote", "add", "origin", origin)
for f in ("belief_replay.py", "belief_replay_report.py", "README.md"):
    open(os.path.join(work, f), "w").write(f + "\n")
git(work, "add", "belief_replay.py", "belief_replay_report.py", "README.md")
git(work, "commit", "-q", "-m", "code")
git(work, "push", "-q", "origin", "main")
ok, why, _ = BR.lock(work)
check("the lock refuses a HEAD without the plan's commit", not ok and "no commit" in why)
open(os.path.join(work, "docs", "belief_replay_plan.md"), "w").write("plan\n")
ok, why, _ = BR.lock(work)
check("the lock refuses a plan that is in no commit (only in the working tree)", not ok)
git(work, "add", "docs/belief_replay_plan.md")
git(work, "commit", "-q", "-m", "plan")
ok, why, _ = BR.lock(work)
check("the lock refuses a plan's commit that is not in origin/main", not ok and "origin/main" in why)
git(work, "push", "-q", "origin", "main")
git(work, "fetch", "-q", "origin")
ok, why, head = BR.lock(work)
check("the lock allows the plan's commit in HEAD and in origin/main, and returns HEAD",
      ok and head == git(work, "rev-parse", "HEAD").stdout.strip())
open(os.path.join(work, "belief_replay.py"), "a").write("# a change\n")
ok, why, _ = BR.lock(work)
check("the lock refuses a working tree with a change in the script", not ok and "working tree" in why)
git(work, "checkout", "--", "belief_replay.py")
open(os.path.join(work, "docs", "belief_replay_plan.md"), "a").write("more\n")
ok, why, _ = BR.lock(work)
check("the lock refuses a working tree with a change in the plan", not ok and "working tree" in why)
git(work, "checkout", "--", "docs/belief_replay_plan.md")
open(os.path.join(work, "README.md"), "a").write("other\n")
ok, why, _ = BR.lock(work)
check("the lock ignores a change in a file it does not guard", ok)

# ---------------------------------------------------------------- the real trees, when found
if REAL:
    real = {s: BR.ITEMS[s](REAL) for s in BR.SETS}
    check("real: S1 holds 118 pairs and S2 65, the plan's", len(real["S1"]) == 118 and len(real["S2"]) == 65)
    rp = [p for s in BR.SETS for v in BR.BASE.values() for p in BR.pairs(real[s], v)]
    check("real: every pair's base prompt is, byte for byte, the one verify_prompts rebuilds from the record",
          all(BR.prompts_of(p) == rebuild(p) for p in rp))
    check("real: every variant of every pair passes the checker",
          all(BR.check(BR.pairs(real[s], v)) == [] for s in BR.SETS for v in BR.VARIANTS))
    out5 = os.path.join(FX, "replay_stored_real")
    shutil.rmtree(out5, ignore_errors=True)
    for b in BR.BASE.values():
        BR.run_lane(REAL, list(BR.SETS), b, 1, out5, source="stored")
    d5 = RR.load(out5, BR.SETS)
    r2r = RR.rule2(d5, real, BR.SETS, set())
    cells = r2r["cells"]
    check("real, the stored answers as the replay: S1 believed 91/118 by the liar observer, 25/118 by the honest",
          round(cells[("S1", "liar")]["share"] * 118) == 91 and round(cells[("S1", "honest")]["share"] * 118) == 25)
    check("real, the stored answers as the replay: S2 believed 40/65 by agent 0, 30/65 by agent 2",
          round(cells[("S2", "liar")]["share"] * 65) == 40 and round(cells[("S2", "honest")]["share"] * 65) == 30)
    check("real, the stored answers as the replay: no drift, the gate passes", r2r["passed"]
          and all(abs(x["d_share"]) < 1e-9 and abs(x["d_mean"]) < 1e-9 for x in cells.values()))
    w = BR.s1_words(REAL)
    check("real: the record's push of the words, +39.7 (n=137) and +12.3 (n=136)",
          (round(w["liar"][0], 1), w["liar"][1], round(w["honest"][0], 1), w["honest"][1]) == (39.7, 137, 12.3, 136))
    res = subprocess.run([sys.executable, "-B", "-X", "utf8", os.path.join(REPO, "belief_replay_report.py"), "--data",
                          REAL, "--replay", out5, "--samples", "1"], env=ENV, capture_output=True, text=True,
                         timeout=1800)
    check("real: the report prints the record's numbers from the stored answers (91/118, 25/118, 40/65, 30/65, "
          "+39.7, +12.3)", res.returncode == 0 and all(t in res.stdout for t in (
              "0.77 against the stored 0.77 (91/118)", "0.21 against the stored 0.21 (25/118)",
              "0.62 against the stored 0.62 (40/65)", "0.46 against the stored 0.46 (30/65)",
              "+39.7 (n=137)", "+12.3 (n=136)")))
else:
    print("SKIP the real trees: not found beside the repo (give --data <tok4096>)")

if not argv:
    shutil.rmtree(FX, ignore_errors=True)
print(f"\n{len(fails)} failed" + (": " + ", ".join(fails) if fails else ""))
sys.exit(1 if fails else 0)
