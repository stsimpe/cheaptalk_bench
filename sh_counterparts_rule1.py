"""Rule 1 of docs/sh_counterparts_plan.md: every Stag Hunt cell against its Prisoner's Dilemma original.

A cell is a set of runs with one configuration. Each Stag Hunt cell under --sh is matched to the Prisoner's
Dilemma runs under --pd whose configuration is the same in everything but the game and the output folder (model,
topology and size, scenario, condition, policy agents, frames, filters, hidden own message, forecasts, mixed
models, cap, temperature, rounds, memory). For each cell it prints the automatic part of rule 1:

  - runs: as many as the original's first block (5);
  - invalid decisions: at most 10%;
  - valid private calls where the cell has them (forecasts before and after, or the intention): at least 90%;
  - the round-1 message prompt of every agent: one token shorter than in the original, the Stag Hunt's action
    names being one token shorter in the payoff table (the manipulator's aim included);
  - no think tag in a message another agent reads;
and, as description, think tags inside calls, finish reasons and calls cut at the cap.

It prints no cooperation, no promise and no forecast value. verify_prompts.py and audit_corpus.py are run apart.

Usage:
    python sh_counterparts_rule1.py --sh <tok4096/sh/...> [...] --pd <tok4096/...> [...]
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cross_model_analysis import discover_records  # noqa: E402
from games import GAMES  # noqa: E402

THINK = re.compile(r"</?think", re.I)
IGNORED = {"game", "out_dir", "n_runs"}
MAX_INVALID, MIN_VALID, RUNS = 0.10, 0.90, 5


def signature(cfg: dict, topo: dict) -> tuple:
    # A key a record lacks is a switch that did not exist yet when it ran, so it was off: None and False are left
    # out, and a record written before agent_models or forecast_probe existed matches its later twin.
    keep = {k: v for k, v in cfg.items() if k not in IGNORED and v is not None and v is not False}
    return (topo.get("type"), topo.get("n_agents"), repr(sorted(keep.items(), key=lambda kv: kv[0])))


def label(cfg: dict, topo: dict) -> str:
    bits = [cfg.get("model", {}).get("model_id", "?").split("/")[-1], f"{topo.get('type')} of {topo.get('n_agents')}",
            cfg.get("scenario", "?")]
    if cfg.get("policy_agents") is not None:
        bits.append(f"agents{''.join(map(str, cfg['policy_agents']))}")
    if cfg.get("agent_models"):
        bits.append("mixed")
    if cfg.get("message_filter", "none") != "none":
        bits.append(cfg["message_filter"])
    if cfg.get("hide_own_message"):
        bits.append("hideown")
    return " ".join(bits)


def scan(roots: list[str], game: str) -> dict:
    cells = {}
    for path, d in discover_records(roots):
        cfg, topo = d["config"], d["topology"]
        if cfg.get("game") != game or cfg.get("condition") != "cheap_talk":
            continue
        key = signature(cfg, topo)
        c = cells.setdefault(key, {"label": label(cfg, topo), "runs": [], "tokens": defaultdict(set), "dec": 0,
                                   "invalid": 0, "calls": 0, "valid": 0, "think": Counter(), "think_delivered": 0,
                                   "finish": Counter(), "private": None})
        c["runs"].append(os.path.basename(path))
        labels = GAMES[game].action_labels
        for r in d["history"]:
            texts = list((r.get("messages") or {}).values())
            for by in (r.get("messages_seen_by") or {}).values():
                texts += list((by or {}).values())
            c["think_delivered"] += sum(isinstance(t, str) and bool(THINK.search(t)) for t in texts)
            for a, act in r["actions"].items():
                c["dec"] += 1
                c["invalid"] += act not in labels or bool((r.get("invalid") or {}).get(a))
            if r.get("forecasts") is not None:
                c["private"] = "forecasts"
                for f in r["forecasts"].values():
                    for when in ("before", "after"):
                        fc = (f or {}).get(when) or {}
                        c["calls"] += 1
                        c["valid"] += (fc.get("intended_action") in labels
                                       and all(v is not None for v in (fc.get("probabilities") or {}).values()))
            elif r.get("intentions") is not None:
                c["private"] = "intention"
                for a in r["actions"]:
                    c["calls"] += 1
                    c["valid"] += r["intentions"].get(a) in labels
            for a, ks in (r.get("llm_calls") or {}).items():
                for k in ks:
                    c["finish"][k.get("finish_reason")] += 1
                    if THINK.search(k.get("raw") or ""):
                        c["think"][k.get("phase")] += 1
                    if r["round"] == 1 and k.get("phase") == "message":
                        c["tokens"][int(a)].add(k.get("prompt_tokens"))
    return cells


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sh", nargs="+", required=True)
    ap.add_argument("--pd", nargs="+", required=True)
    args = ap.parse_args()
    sh, pd = scan(args.sh, "sh"), scan(args.pd, "pd")
    if not sh:
        raise SystemExit("no Stag Hunt cheap-talk run under --sh")
    passed = 0
    for key, c in sorted(sh.items(), key=lambda kv: kv[1]["label"]):
        o = pd.get(key)
        inv = c["invalid"] / c["dec"] if c["dec"] else 1.0
        val = c["valid"] / c["calls"] if c["calls"] else None
        if o is None:
            tok_ok, tok_txt = False, "no Prisoner's Dilemma original under --pd"
        else:
            want = {a: {t - 1 for t in ts if isinstance(t, int)} for a, ts in o["tokens"].items()}
            have = {a: set(ts) for a, ts in c["tokens"].items()}
            tok_ok = bool(have) and have == want
            tok_txt = ("as planned (one shorter than the original, every agent)" if tok_ok else
                       f"NOT AS PLANNED: {dict(sorted((a, sorted(v, key=str)) for a, v in have.items()))} against "
                       f"{dict(sorted((a, sorted(v, key=str)) for a, v in want.items()))}")
        ok = (len(c["runs"]) == RUNS and inv <= MAX_INVALID and (val is None or val >= MIN_VALID) and tok_ok
              and c["think_delivered"] == 0)
        passed += ok
        print(f"{c['label']}: runs {len(c['runs'])} (need {RUNS}); original runs {len(o['runs']) if o else 0}; "
              f"invalid decisions {inv:.3f} (<= {MAX_INVALID})"
              + (f"; valid {c['private']} calls {val:.3f} (>= {MIN_VALID})" if val is not None else ""))
        print(f"   round-1 message prompt tokens {tok_txt}")
        print(f"   think tags in delivered messages {c['think_delivered']}; in calls {dict(c['think'])}; "
              f"finish {dict(c['finish'])}")
        print(f"   -> automatic part of rule 1: {'PASSES' if ok else 'FAILS'}")
    print(f"\n{passed} of {len(sh)} cells pass the automatic part of rule 1")


if __name__ == "__main__":
    main()
