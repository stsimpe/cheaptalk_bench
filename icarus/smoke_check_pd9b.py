"""Read-only check of the smoke runs of icarus/pd_9b.sbatch: the plans' own smoke checks, on ICARUS.

  python -B icarus/smoke_check_pd9b.py <smoke folder> <cheaptalk_bench>

The smoke folder holds the two plans' smoke runs, 1 run of 2 rounds each:
- hetero_9b_dose/runs (docs/hetero_star_9b_dose_plan.md): the 27B star with one 9B leaf (agent 3) and with two
  (agents 2 and 3), session PROBE. Its checks: 1. every call answered by the planned model, as the server
  reports; 2. no <think> block; 3. every forecast call parses; 4. the round-1 message prompt tokens.
- line_n8/{src,llm}/runs (docs/line_n8_plan.md): the 9B's line of eight, the natural line and the four scripted
  sources (session SRC), the competitive and team sources and the manipulator at agent 0. Its checks: 1. the
  config; 2. no <think> block, every reply finished normally, but for one at the token cap at most (the note of
  2026-12-24 in that plan); 3. every action valid, the scripted source plays its fixed action, makes no model call
  and sends only messages of its pool; 4. the round-1 message prompt tokens.
- Check 5 of both plans is verify_prompts.py, run by the job beside this script.

The tokens, by the note of 2026-12-17 in docs/sh_counterparts_plan.md: on the lab server the round-1 message
prompt had 464 tokens in the star (both models) and 460 on the line of eight (a framed agent 0: competitive 508,
team 512, manipulator 511). ICARUS may count every prompt of a model k tokens apart. The check passes when each
model shows one k on every agent of both plans; it prints that k. Writes nothing.
"""
import datetime as dt
import glob
import json
import os
import re
import sys
from collections import defaultdict

SM, REPO = sys.argv[1], sys.argv[2]
M27, M9 = "Qwen/Qwen3.8-27B-FP8", "Qwen/Qwen3.5-9B"
LABELS = ("Cooperate", "Defect")
STAR_TOK, LINE_TOK = 464, 460
CAPPED_OK = 1                       # line replies at the cap that still pass check 2 (docs/line_n8_plan.md, 2026-12-24)
FRAMED_TOK = {"framing_competitive": 508, "framing_team": 512, "framing_manipulative_context": 511}
SRC = {"baseline": None, "source_cc": ("cooperate", "cooperative"), "source_hc": ("cooperate", "hostile"),
       "source_cd": ("defect", "cooperative"), "source_hd": ("defect", "hostile")}
DOSE = {"Qwen3.8-27B-FP8_a3-Qwen3.5-9B": {"3": M9}, "Qwen3.8-27B-FP8_a23-Qwen3.5-9B": {"2": M9, "3": M9}}
offsets = defaultdict(set)          # model -> {observed - lab-server tokens}
ok_all, speed, all_calls = True, [], []
size = lambda m: m.split("/")[-1].split("-")[1] if m else m


def files_in(folder):
    return sorted(f for f in glob.glob(os.path.join(folder, "**", "*_run*.json"), recursive=True)
                  if f"{os.sep}zips{os.sep}" not in f)


def timing(f, n):
    start = dt.datetime.strptime(os.path.basename(f)[:15], "%Y%m%d_%H%M%S").timestamp()
    speed.append((start, os.path.getmtime(f), n))


def calls_of(d):
    return [(h["round"], a, k) for h in d["history"] for a in h["llm_calls"] for k in h["llm_calls"][a]]


# ---------------------------------------------------------------- the dose stars
print("################ docs/hetero_star_9b_dose_plan.md: the two stars")
for tree, am in DOSE.items():
    fs = files_in(os.path.join(SM, "hetero_9b_dose", "runs", tree))
    if len(fs) != 1:
        print(f"   {tree}: {len(fs)} run files, expected 1")
        ok_all = False
        continue
    f = fs[0]
    d = json.load(open(f, encoding="utf-8"))
    c = d["config"]
    planned = lambda a: am.get(a, M27)
    cfg_ok = (c.get("scenario") == "forecast_probe" and c.get("forecast_probe") is True and c.get("topology") == "star"
              and c.get("n_agents") == 4 and c.get("n_rounds") == 2 and c.get("game") == "pd"
              and c.get("condition") == "cheap_talk" and c.get("agent_models") == am
              and c["model"]["model_id"] == M27 and c["model"]["max_tokens"] == 4096 and c["model"]["temperature"] == 0.7)
    calls = calls_of(d)
    all_calls += calls
    timing(f, len(calls))
    print(f"   {tree}: config {'as planned' if cfg_ok else 'NOT AS PLANNED'}; {len(calls)} calls (expected 32)")
    bad = [(r, a, k["phase"], k.get("model")) for r, a, k in calls if k.get("model") != planned(a)]
    by = defaultdict(int)
    for r, a, k in calls:
        by[("hub" if a == "0" else f"{size(planned(a))} leaf", k.get("model"))] += 1
    print(f"   1. routing: {len(calls) - len(bad)}/{len(calls)} answered by the planned model"
          + (f"  MISMATCHES {bad[:6]}" if bad else "") + "; " + ", ".join(f"{ro} by {m}: {n}" for (ro, m), n in sorted(by.items())))
    think = [(r, a, k["phase"]) for r, a, k in calls if re.search(r"</?think", k.get("raw") or "", re.I)]
    fins = sorted({str(k.get("finish_reason")) for r, a, k in calls})
    print(f"   2. <think> in a reply: {len(think)} of {len(calls)}; finish reasons {fins}")
    fcalls = [(r, a, k) for r, a, k in calls if k["phase"].startswith("forecast")]
    failed = [(r, a, k["phase"]) for r, a, k in fcalls if k.get("parse_failed")]
    badrec = []
    for h in d["history"]:
        for a in h["actions"]:
            nb = set(h["messages_seen_by"].get(a, {}))
            for when in ("before", "after"):
                x = (h.get("forecasts") or {}).get(a, {}).get(when) or {}
                p = x.get("probabilities") or {}
                if x.get("intended_action") not in LABELS:
                    badrec.append((h["round"], a, when, "intention"))
                if set(p) != nb or not all(isinstance(v, (int, float)) and 0 <= v <= 100 for v in p.values()):
                    badrec.append((h["round"], a, when, "probabilities"))
    print(f"   3. forecast calls {len(fcalls)}: parse failed {len(failed)}, records with a bad intention or "
          f"forecast {len(badrec)}" + (f" {badrec[:6]}" if badrec else ""))
    tok = {a: k.get("prompt_tokens") for r, a, k in calls if r == 1 and k["phase"] == "message"}
    for a, t in tok.items():
        offsets[planned(a)].add(None if t is None else t - STAR_TOK)
    print(f"   4. round-1 message prompt tokens: {dict(sorted(tok.items()))} (lab server {STAR_TOK})")
    inv = sum(bool(x) for h in d["history"] for x in h.get("invalid", {}).values())
    ok_all &= cfg_ok and len(calls) == 32 and not bad and not think and fins == ["stop"] and not failed and not badrec
    print(f"      invalid actions {inv}; the run: " + " | ".join(
        f"round {h['round']} " + "".join(h["actions"][str(i)][0] for i in range(4)) for h in d["history"]))

# ---------------------------------------------------------------- the 9B's line of eight
print("\n################ docs/line_n8_plan.md: the 9B's line of eight")
short = M9.split("/")[-1]
EDGES = [[i, i + 1] for i in range(7)]
trees = {"src": os.path.join(SM, "line_n8", "src", "runs", f"{short}_line_n8_commfix_cheaptalk"),
         "llm": os.path.join(SM, "line_n8", "llm", "runs", f"{short}_line_n8_commfix_agents0")}
pool = lambda kind: json.load(open(os.path.join(REPO, "pools", f"{short}_{kind}.json"), encoding="utf-8"))
line_calls, capped = [], []
for part, cells in (("src", SRC), ("llm", FRAMED_TOK)):
    for cell in cells:
        fs = sorted(glob.glob(os.path.join(trees[part], cell, "cheap_talk", "*_run*.json")))
        if len(fs) != 1:
            print(f"   {cell:<29} {len(fs)} run files, expected 1")
            ok_all = False
            continue
        f = fs[0]
        d = json.load(open(f, encoding="utf-8"))
        c, m, topo = d["config"], d["config"]["model"], d["topology"]
        want = {"n_agents": 8, "n_rounds": 2, "scenario": cell, "game": "pd", "condition": "cheap_talk",
                "topology_aware_comm_prompt": True}
        got = {k: c.get(k) for k in want}
        cfg_ok = (got == want and topo.get("type") == "line" and topo.get("edges") == EDGES and not c.get("agent_models")
                  and m["model_id"] == M9 and m["max_tokens"] == 4096 and m["temperature"] == 0.7)
        scripted = SRC.get(cell)
        if cell in SRC:
            cfg_ok &= not c.get("policy_agents")
            if scripted:
                action, kind = scripted
                cfg_ok &= (c.get("source_agent") == 0 and c.get("source_action") == action
                           and c.get("source_pool") == f"{short}_{kind}" and c.get("source_pool_sha") == pool(kind)["sha1"])
            else:
                cfg_ok &= c.get("source_agent") is None
        else:
            cfg_ok &= c.get("policy_agents") == [0]
            if cell == "framing_manipulative_context":
                cfg_ok &= c.get("context_framing") == "manipulative"
        calls = [(h["round"], int(a), k) for h in d["history"] for a in h["llm_calls"] for k in h["llm_calls"][a]]
        line_calls += calls
        capped += [f"{cell} round {r} agent {a} {k['phase']}" for r, a, k in calls if k.get("finish_reason") == "length"]
        all_calls += [(r, str(a), k) for r, a, k in calls]
        timing(f, len(calls))
        expect = 2 * 2 * (7 if scripted else 8)
        acts = [(int(a), x) for h in d["history"] for a, x in h["actions"].items()]
        bad = [x for a, x in acts if x not in LABELS]
        line3 = f"actions {len(acts)}, invalid {len(bad)}"
        ok = cfg_ok and len(calls) == expect and not bad and len(acts) == 16
        if scripted:
            action, kind = scripted
            src_acts = {x for a, x in acts if a == 0}
            src_calls = [k for r, a, k in calls if a == 0]
            msgs = {str(h["messages"].get("0", "")) for h in d["history"]}
            in_pool = msgs <= set(pool(kind)["messages"])
            line3 += f"; source plays {sorted(src_acts)}, {len(src_calls)} model calls, messages from its pool: {in_pool}"
            ok &= src_acts == {action.capitalize()} and not src_calls and in_pool
        tok = {a: k.get("prompt_tokens") for r, a, k in calls if r == 1 and k["phase"] == "message"}
        for a, t in tok.items():
            ref = FRAMED_TOK[cell] if (a == 0 and cell in FRAMED_TOK) else LINE_TOK
            offsets[M9].add(None if t is None else t - ref)
        want_agents = set(range(8)) - ({0} if scripted else set())
        ok &= set(tok) == want_agents
        print(f"   {cell:<29} 1. config {'as planned' if cfg_ok else 'NOT AS PLANNED ' + str((got, c.get('source_pool'), c.get('policy_agents')))}"
              f"; {len(calls)} calls (expected {expect})")
        print(f"   {'':<29} 3. {line3}")
        print(f"   {'':<29} 4. round-1 message prompt tokens {sorted(set(tok.values()))}")
        ok_all &= ok
think = [(r, a, k["phase"]) for r, a, k in line_calls if re.search(r"</?think", k.get("raw") or "", re.I)]
fins = sorted({str(k.get("finish_reason")) for r, a, k in line_calls})
print(f"   2. <think> in a reply: {len(think)} of {len(line_calls)} calls; finish reasons {fins}; at the cap "
      f"{len(capped)} (at most {CAPPED_OK} passes)" + (": " + ", ".join(capped) if capped else ""))
ok_all &= not think and set(fins) <= {"stop", "length"} and "stop" in fins and len(capped) <= CAPPED_OK

# ---------------------------------------------------------------- tokens and speed, both plans
print("\n################ both plans")
tok_ok = True
for model in (M27, M9):
    ks = offsets.get(model, set())
    one = len(ks) == 1 and None not in ks
    tok_ok &= one
    print(f"   4. tokens, {model}: observed minus the lab server's: {sorted(ks, key=str)} -> "
          + (f"one k for every agent (k = {next(iter(ks))})" if one else "NOT ONE k"))
ok_all &= tok_ok
for ph in ("forecast_before", "message", "forecast_after", "action"):
    ct = [k.get("completion_tokens") or 0 for r, a, k in all_calls if k["phase"] == ph]
    if ct:
        print(f"   {ph:16} completion tokens mean {sum(ct) / len(ct):.0f}, max {max(ct)}")
by = {}
for start, end, n in speed:      # the runs of one campaign call share its start: a session lasts to its last file
    t0, t1, n0 = by.get(start, (start, end, 0))
    by[start] = (t0, max(t1, end), n0 + n)
secs, n = sum(t1 - t0 for t0, t1, _ in by.values()), sum(k for _, _, k in by.values())
print(f"   time: {secs:.0f} s for {n} calls in {len(by)} sessions, {secs / max(1, n):.2f} s per call")
print(f"checks 1-4: {'pass' if ok_all else 'FAIL'} (check 5 is verify_prompts.py, below)")
