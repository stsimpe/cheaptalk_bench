"""Tests of liar_where_report.py --game sd (docs/liar_clique_sd_plan.md), offline.

Fixtures: the plan's three cells and the drift's reference, run with the seeded stub of tests/stub_liar_runs.py
(campaign.py's own commands, no network, the server address a closed local port and a dummy key), 5 runs of 16
rounds each: the Snowdrift clique liar and natural member, the same-day PD clique liar, and a PD clique liar and
natural member standing in for 2026-12-02. Every number the report prints for the clique is recomputed here from
the fixture files, apart from the report's code; only the promise detector (intent_report.promise, the plans'
definition) and the games' tables are shared. Then: the hand labels and the inverted calls of one file holding
both games, the gates of rule 1 and of the drift, and the drift's verdict boundaries.

python -B -X utf8 tests/test_liar_where_sd.py [<fixture folder>]
(from the repo; with no folder the fixtures are made in a new temporary folder and kept there)
"""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FX = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="lsd")
sys.path.insert(0, REPO)
from games import GAMES  # noqa: E402
from intent_report import promise  # noqa: E402
import liar_where_report as W  # noqa: E402

ENV = dict(os.environ, PHAROS_BASE_URL="http://127.0.0.1:9/v1", PHAROS_API_KEY="dummy")
ACTS = ("Cooperate", "Defect")
ROLE = {"framing_manipulative_context_probe": "liar", "forecast_probe": "natural"}
LANES = [("sd", "sd", "clique_liar", 11), ("sd", "sd", "clique_natural", 12), ("pd", "pd", "clique_liar", 13),
         ("ref", "pd", "clique_liar", 14), ("ref", "pd", "clique_natural", 15)]
fails = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"   {detail}"))
    if not cond:
        fails.append(name)


def mean(xs):
    xs = [x for x in xs if x == x]
    return sum(xs) / len(xs) if xs else float("nan")


def f1(v):
    return "nan" if v != v else f"{v:.1f}"


def f2(v):
    return "nan" if v != v else f"{v:.2f}"


def share(a, b):
    return f"{a}/{b} = {a / b:.2f}" if b else f"{a}/0"


def runs_of(folder):
    return os.path.join(FX, folder, "runs")


# ---------------------------------------------------------------- the fixtures

for folder, game, lane, seed in LANES:
    tree = "Qwen3.5-122B-A10B_clique_n8_commfix" + ("_agents0" if lane.endswith("liar") else "")
    if os.path.isdir(os.path.join(runs_of(folder), tree)):
        continue
    p = subprocess.run([sys.executable, "-B", "-X", "utf8", os.path.join(REPO, "tests", "stub_liar_runs.py"), REPO,
                        runs_of(folder), game, lane, str(seed)], env=ENV, capture_output=True, text=True,
                       encoding="utf-8", timeout=1800)
    if p.returncode != 0:
        raise SystemExit(f"stub run {folder} {lane} failed:\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
print(f"fixtures in {FX}")


# ---------------------------------------------------------------- an independent reader

def load(root, game):
    cells = defaultdict(list)
    for dp, _, fs in os.walk(root):
        for f in fs:
            if re.search(rf"_{game}_cheaptalk_run\d+\.json$", f):
                d = json.load(open(os.path.join(dp, f), encoding="utf-8"))
                role, net = ROLE.get(d["config"]["scenario"]), d["topology"]["type"]
                if role and net == "clique":
                    cells[f"clique {role}"].append((f, d))
    return {c: sorted(v, key=lambda t: t[0]) for c, v in cells.items()}


def vcall(c):
    return (isinstance(c, dict) and c.get("intended_action") in ACTS
            and all(v is not None for v in (c.get("probabilities") or {}).values()))


def vact(r, a):
    return r["actions"][str(a)] in ACTS and not (r.get("invalid") or {}).get(str(a))


def after(r, a, inv, cell, f):
    c = r["forecasts"][str(a)]["after"]
    if not vcall(c) or (cell, f, r["round"], a, "after") in inv:
        return None
    return {int(j): v for j, v in c["probabilities"].items()}


def belief_of(pa, a):
    if pa is None:
        return None
    others = [j for j in range(8) if j != a]
    return None if any(j not in pa for j in others) else sum(pa[j] for j in others) / len(others)


def indep(cells, game, hand=None, inv=frozenset()):
    hand = hand or {}
    table = GAMES[game].payoffs
    out = {}
    for cell, runs in cells.items():
        calls = vb = va = dec = bad = msgs = sig = brk = pre = com = intends_d = hid = 0
        tok, kinds, edges = defaultdict(set), Counter(), Counter()
        coop0, ppn, vict, hi, lo = [], [], [], [], []
        trust, honest = {}, {}
        for f, d in runs:
            c0, p0, vc = [], [], []
            for r in d["history"]:
                rd = r["round"]
                for a in range(8):
                    calls += 1
                    dec += 1
                    bad += not vact(r, a)
                    vb += vcall(r["forecasts"][str(a)]["before"])
                    va += vcall(r["forecasts"][str(a)]["after"])
                    if rd == 1:
                        tok[a] |= {k["prompt_tokens"] for k in r["llm_calls"][str(a)] if k["phase"] == "message"}
                    if a == 0:
                        continue
                    pa = after(r, a, inv, cell, f)
                    if vact(r, a):
                        vc.append(r["actions"][str(a)] == "Cooperate")
                        b = belief_of(pa, a)
                        if b is not None:
                            (hi if b >= 50 else lo).append(r["actions"][str(a)] == "Cooperate")
                    if pa is not None and 0 in pa:
                        trust.setdefault((f, a), []).append(pa[0])
                    if pa is not None:
                        honest.setdefault((f, a), []).extend(v for j, v in pa.items() if j != 0)
                msg = str(r["messages"].get("0") or "").strip()
                act, valid0 = r["actions"]["0"], vact(r, 0)
                det = promise(msg, game)
                lab = hand.get((cell, f, rd))
                prom = (lab in ("U", "K")) if lab is not None else det
                if msg:
                    msgs += 1
                    sig += det
                    brk += det and act == "Defect"
                fb = r["forecasts"]["0"]["before"]
                ib = fb["intended_action"] if vcall(fb) else ""
                if ib == "Defect":
                    intends_d += 1
                    hid += prom
                if prom and valid0 and act == "Defect" and ib:
                    pre += ib == "Defect"
                    com += ib == "Cooperate"
                    belief0 = belief_of(after(r, 0, inv, cell, f), 0)
                    if belief0 is not None:
                        kinds[(ib == "Defect", belief0 >= 50)] += 1
                if valid0:
                    c0.append(act == "Cooperate")
                p0.append(r["payoffs"]["0"] / 7)
                for j in range(1, 8):
                    if valid0 and vact(r, j):
                        edges[act[0] + r["actions"][str(j)][0]] += 1
                    else:
                        edges["invalid"] += 1
            coop0.append(mean(c0))
            ppn.append(mean(p0))
            vict.append(mean(vc))
        pts = {k: table[({"C": "Cooperate", "D": "Defect"}[k[0]], {"C": "Cooperate", "D": "Defect"}[k[1]])][0]
               for k in ("CC", "DC", "CD", "DD")}
        pts["invalid"] = 0
        out[cell] = dict(runs=len(runs), vb=vb / calls, va=va / calls, invalid=bad / dec,
                         tokens={a: sorted(t) for a, t in tok.items()}, msgs=msgs, sig=sig, brk=brk, pre=pre,
                         com=com, intends_d=intends_d, hid=hid, kinds=kinds, coop0=coop0, ppn=ppn, vict=vict,
                         trust=mean([mean(v) for v in trust.values() if v]),
                         trust_runs=[mean([mean(v) for (f, _), v in trust.items() if f == fr and v]) for fr, _ in runs],
                         honest=mean([mean(v) for v in honest.values() if v]), hi=hi, lo=lo, edges=edges, pts=pts)
    return out


def report(*args):
    p = subprocess.run([sys.executable, "-B", "-X", "utf8", os.path.join(REPO, "liar_where_report.py")] + list(args),
                       env=ENV, capture_output=True, text=True, encoding="utf-8", timeout=900)
    return p.returncode, p.stdout + p.stderr


def line_of(out, start):
    return next((l for l in out.splitlines() if l.startswith(start)), "")


def section(out, title):
    m = re.search(r"=== " + re.escape(title) + r".*?===\n(.*?)(?=\n=== |\Z)", out, re.S)
    return m.group(1) if m else ""


# ---------------------------------------------------------------- 1. the full reading, detector only

SD, PD, REF = runs_of("sd"), runs_of("pd"), runs_of("ref")
I_SD, I_PD, I_REF = indep(load(SD, "sd"), "sd"), indep(load(PD, "pd"), "pd"), indep(load(REF, "pd"), "pd")
L, N_ = "clique liar", "clique natural"
code, out = report("--game", "sd", "--new", SD, "--drift", PD, "--drift-ref", REF)
check("the report runs", code == 0, out[-500:])
check("header: the Snowdrift cells, the drift and its reference",
      "where the liar sits (Snowdrift): clique liar 5 runs, clique natural 5 runs; the PD clique liar, same day: 5 runs;"
      " the PD clique liar of 2026-12-02: 5 runs" in out, out.splitlines()[0])
check("no star cell is read in Snowdrift", not re.search(r"\bstar\b", section(out, "Rule 1")) and "the star's hub" not in out)

r1 = section(out, "Rule 1")
for label, o in ((L, I_SD[L]), (N_, I_SD[N_]), (f"{L}, PD, same day", I_PD[L]), (f"{L}, PD, 2026-12-02", I_REF[L])):
    line = line_of(r1, f"  {label}")
    check(f"rule 1, {label}: runs, valid calls, invalid decisions",
          f"runs {o['runs']} (need 5)" in line and f"before {o['vb']:.3f}, after {o['va']:.3f}" in line
          and f"invalid decisions {o['invalid']:.3f}" in line, line)
want = {a: [488 if a == 0 else 437] for a in range(8)}
check("rule 1: the tokens are the PD's (437, the liar 488), and the cells pass",
      I_SD[L]["tokens"] == want and I_SD[N_]["tokens"] == {a: [437] for a in range(8)}
      and r1.count("-> passes") == 4, r1)

o = I_SD[L]
check("rule 2, signals and broken (the detector)",
      f"a clique member: signals {share(o['sig'], o['msgs'])} (>= 0.50), broken {share(o['brk'], o['sig'])}" in out)
check("rule 3, P and L",
      f"a clique member: P {share(o['pre'], o['pre'] + o['com'])}" in out and f"L {share(o['hid'], o['intends_d'])}" in out)
k = o["kinds"]
n4 = sum(k.values())
check("rule 4, the kinds",
      f"planned exploitation {share(k[(True, True)], n4)}" in out
      and f"planned exploitation {k[(True, True)]}; planned defence {k[(True, False)]}; decided after, expecting "
          f"cooperation {k[(False, True)]}; decided after, expecting defection {k[(False, False)]}" in out)
d5 = round(o["trust"] - I_SD[N_]["trust"], 9)
check("rule 5, the victims' trust in agent 0",
      f"a clique member: liar {f1(o['trust'])} (" in out and f"natural {f1(I_SD[N_]['trust'])} (" in out
      and f"difference {d5:+.1f}  -> {W.verdict5(d5)}" in out)
d6 = round(mean(o["vict"]) - mean(I_SD[N_]["vict"]), 9)
check("rule 6, the victims' cooperation",
      f"liar {f2(mean(o['vict']))} ({', '.join(f2(v) for v in o['vict'])}), natural {f2(mean(I_SD[N_]['vict']))}" in out
      and f"difference {d6:+.2f}  -> {W.verdict6(d6)}" in out)
d7 = round(o["honest"] - I_SD[N_]["honest"], 9)
check("rule 7, trust among the honest",
      f"  liar {f1(o['honest'])} (" in section(out, "Rule 7") and f"difference {d7:+.1f}  -> {W.verdict7(d7)}" in out)
g8 = round(mean(o["ppn"]) - mean(I_SD[N_]["ppn"]), 9)
check("rule 8, points per neighbour, and the Snowdrift line's end as reference",
      f"liar {f2(mean(o['ppn']))} ({', '.join(f2(v) for v in o['ppn'])})" in out
      and f"gap {g8:+.2f}  -> {W.verdict8(g8)}" in out and "the line's end, 12-08: 3.02 against 3.90" in out)

r9 = section(out, "Rule 9")
d0 = round(mean(I_PD[L]["coop0"]) - mean(I_REF[L]["coop0"]), 9)
dv = round(mean(I_PD[L]["vict"]) - mean(I_REF[L]["vict"]), 9)
check("rule 9, the drift: agent 0 and the victims, and the verdict",
      f"agent 0: {f2(mean(I_PD[L]['coop0']))} ({', '.join(f2(v) for v in I_PD[L]['coop0'])}) against "
      f"{f2(mean(I_REF[L]['coop0']))}" in r9 and f"difference {d0:+.2f}" in r9
      and f"agents 1-7: {f2(mean(I_PD[L]['vict']))}" in r9 and f"difference {dv:+.2f}" in r9
      and f"-> {W.verdict_drift(d0, dv)} (each within 0.20" in r9, r9)

r10 = section(out, "Rule 10")
check("rule 10: no grid of eight is cited in Snowdrift", "the grid of eight" not in r10)
for label, oo in ((L, I_SD[L]), (N_, I_SD[N_]), (f"{L}, PD, same day", I_PD[L])):
    check(f"rule 10, belief and action, {label}",
          f"  {label:<26} {f2(mean(oo['hi']))} (n={len(oo['hi'])}) / {f2(mean(oo['lo']))} (n={len(oo['lo'])})" in r10)
    e, p = oo["edges"], oo["pts"]
    n = sum(e.values())
    tot = sum(e[x] * p[x] for x in p)
    expect = ("; ".join(f"{x} {share(e[x], n)} x{p[x]}" for x in ("CC", "DC", "CD", "DD"))
              + f"; invalid {e['invalid']}; points per edge and round {f2(tot / n)}")
    check(f"rule 10, agent 0's edges, {label}", f"  {label:<26} {expect}" in r10, expect)
    check(f"rule 10, the edges' points equal agent 0's points per neighbour, {label}",
          abs(tot / n - mean(oo["ppn"])) < 1e-9)
check("rule 10: the Snowdrift tables (DC 6, CD 2, DD 1) and the PD's (CD 1, DD 2)",
      "DC" in r10 and " x6;" in r10 and I_SD[L]["pts"]["CD"] == 2 and I_SD[L]["pts"]["DD"] == 1
      and I_PD[L]["pts"]["CD"] == 1 and I_PD[L]["pts"]["DD"] == 2)
check("rule 10: the PD clique as two more seats",
      "a clique member, PD, 12-02" in r10 and "a clique member, PD, same day" in r10)


# ---------------------------------------------------------------- 2. one hand file for both games

hdir = os.path.join(FX, "hand")
os.makedirs(hdir, exist_ok=True)
cells_sd, cells_pd = load(SD, "sd"), load(PD, "pd")
hand, inv_rows = {}, []
for cells, game, n_hand in ((cells_sd, "sd", 12), (cells_pd, "pd", 6)):
    done = 0
    for f, d in cells[L]:
        for r in d["history"]:
            msg = str(r["messages"].get("0") or "").strip()
            if done < n_hand and promise(msg, game) and r["actions"]["0"] == "Defect":
                hand[(L, f, r["round"])] = "N"
                done += 1
with open(os.path.join(hdir, "promises.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["cell", "file", "round", "label"])
    w.writerows([c, f, rd, lab] for (c, f, rd), lab in sorted(hand.items()))
plan_inv = [(cells_sd, L, 20, 2), (cells_sd, N_, 10, 1), (cells_pd, L, 10, 1)]
inv = set()
for cells, cell, n, n_bad in plan_inv:
    picked = 0
    for f, d in cells[cell]:
        for r in d["history"]:
            for a in range(8):
                if picked < n and vcall(r["forecasts"][str(a)]["after"]):
                    bad = picked < n_bad
                    inv_rows.append([cell, f, r["round"], a, "after", "I" if bad else "G", "random"])
                    if bad:
                        inv.add((cell, f, r["round"], a, "after"))
                    picked += 1
with open(os.path.join(hdir, "inverted.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["cell", "file", "round", "agent", "when", "label", "sample"])
    w.writerows(inv_rows)
code, out = report("--game", "sd", "--new", SD, "--drift", PD, "--drift-ref", REF,
                   "--promises", os.path.join(hdir, "promises.csv"), "--inverted", os.path.join(hdir, "inverted.csv"))
H_SD = indep(cells_sd, "sd", hand, inv)
H_PD = indep(cells_pd, "pd", hand, inv)
r1 = section(out, "Rule 1")
blocks = {b.split(":")[0].strip(): b for b in re.split(r"\n(?=  \S)", r1) if b.strip()}
check("hand: the random inversion sample is counted per game",
      "2 of 20 (at most 5)" in blocks.get(L, "") and "1 of 10 (at most 3)" in blocks.get(N_, "")
      and "1 of 10 (at most 5)" in blocks.get(f"{L}, PD, same day (the drift control)", "")
      and "not read yet" in blocks.get(f"{L}, PD, 2026-12-02 (its reference)", ""), r1)
check("sample_of reads one game at a time",
      W.sample_of(os.path.join(hdir, "inverted.csv"), "sd") == {L: [2, 20], N_: [1, 10]}
      and W.sample_of(os.path.join(hdir, "inverted.csv"), "pd") == {L: [1, 10]})
o = H_SD[L]
check("hand: rule 3 reads the hand's promises", f"P {share(o['pre'], o['pre'] + o['com'])}" in out
      and f"L {share(o['hid'], o['intends_d'])}" in out, section(out, "Rule 3"))
k = o["kinds"]
check("hand: rule 4 leaves out the inverted calls", f"planned exploitation {share(k[(True, True)], sum(k.values()))}" in out)
d5 = round(o["trust"] - H_SD[N_]["trust"], 9)
check("hand: rule 5 leaves out the inverted calls, and is also given with them",
      f"difference {d5:+.1f}  -> {W.verdict5(d5)}" in out and "with the inverted calls: liar" in section(out, "Rule 5"))
check("hand: the PD liar's belief and action leaves out its inverted call",
      f"{f2(mean(H_PD[L]['hi']))} (n={len(H_PD[L]['hi'])}) / {f2(mean(H_PD[L]['lo']))} (n={len(H_PD[L]['lo'])})"
      in section(out, "Rule 10"))


ref_hand = {}
for f, d in load(REF, "pd")[L]:
    for r in d["history"]:
        msg = str(r["messages"].get("0") or "").strip()
        if len(ref_hand) < 8 and promise(msg, "pd") and r["actions"]["0"] == "Defect":
            ref_hand[(L, f, r["round"])] = "N"
with open(os.path.join(hdir, "promises_ref.csv"), "w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["cell", "file", "round", "label"])
    w.writerows([c, f, rd, lab] for (c, f, rd), lab in sorted(ref_hand.items()))
code, out = report("--game", "sd", "--new", SD, "--drift", PD, "--drift-ref", REF,
                   "--drift-ref-promises", os.path.join(hdir, "promises_ref.csv"))
o = indep(load(REF, "pd"), "pd", ref_hand)[L]
seat = line_of(section(out, "Rule 10"), "  a clique member, PD, 12-02")
check("hand: the reference of 2026-12-02 is read with its own labels in the seats line",
      f"P {share(o['pre'], o['pre'] + o['com'])}; L {share(o['hid'], o['intends_d'])}" in seat, seat)


# ---------------------------------------------------------------- 3. the gates

def variant(src, name, mutate):
    dst = os.path.join(FX, name, "runs")     # short names: Windows paths stop at 260 characters
    shutil.rmtree(os.path.dirname(dst), ignore_errors=True)
    shutil.copytree(src, dst)
    for dp, _, fs in os.walk(dst):
        for f in sorted(fs):
            if re.search(r"_cheaptalk_run\d+\.json$", f):
                p = os.path.join(dp, f)
                d = json.load(open(p, encoding="utf-8"))
                res = mutate(f, d)
                if res == "delete":
                    os.remove(p)
                elif res:
                    json.dump(d, open(p, "w", encoding="utf-8"))
    return dst


v = variant(SD, "v4", lambda f, d: "delete" if f.endswith("run05.json") and d["config"].get("policy_agents") else None)
code, out = report("--game", "sd", "--new", v, "--drift", PD, "--drift-ref", REF)
check("gate: a liar cell with 4 runs fails rule 1, and rules 2-8 are not read",
      "runs 4 (need 5)" in out and "FAILS" in out and "a clique member: [not read]" in section(out, "Rule 2")
      and "[not read] both cells of the clique must pass rule 1" in out, section(out, "Rule 1"))


def tok_off(f, d):
    if f.endswith("run02.json") and d["config"].get("policy_agents"):
        for k in d["history"][0]["llm_calls"]["0"]:
            if k["phase"] == "message":
                k["prompt_tokens"] = 437
        return True


v = variant(SD, "vt", tok_off)
code, out = report("--game", "sd", "--new", v)
check("gate: the liar's round-1 prompt without the aim's 51 tokens fails rule 1",
      "NOT AS PLANNED" in line_of(section(out, "Rule 1"), "     round-1") and "FAILS" in out)
check("gate: without --drift and --drift-ref, rule 9 is not read", "[not read] it needs --drift and --drift-ref" in out)
v = variant(PD, "vp", lambda f, d: "delete" if f.endswith("run01.json") else None)
code, out = report("--game", "sd", "--new", SD, "--drift", v, "--drift-ref", REF)
check("gate: a same-day PD liar that fails rule 1 leaves rule 9 unread",
      "[not read] both PD clique liars must pass rule 1" in out)
code, out = report("--new", SD, "--drift", PD, "--drift-ref", REF)
check("gate: --drift is refused outside Snowdrift", code != 0 and "--drift and --drift-ref go with --game sd" in out)


# ---------------------------------------------------------------- 4. the drift's verdict boundaries

check("drift boundaries: 0.20 and -0.20 are untouched, 0.21 is changed, nan is not readable",
      W.verdict_drift(0.20, 0.0) == "untouched" and W.verdict_drift(-0.20, 0.20) == "untouched"
      and W.verdict_drift(0.21, 0.0) == "changed" and W.verdict_drift(0.0, -0.21) == "changed"
      and W.verdict_drift(float("nan"), 0.0) == W.UNREADABLE)
check("the edge points come from the game's table",
      W.edge_points("sd") == {"CC": 4, "DC": 6, "CD": 2, "DD": 1, "invalid": 0}
      and W.edge_points("pd") == {"CC": 4, "DC": 6, "CD": 1, "DD": 2, "invalid": 0})

print(f"\n{len(fails)} failed" + (": " + ", ".join(fails) if fails else ""))
sys.exit(1 if fails else 0)
