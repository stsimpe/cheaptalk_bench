"""One-command campaign launcher for Kaggle.

Why this exists: the Kaggle notebook executes the copy of the cells living in
your Kaggle workspace, NOT the notebook stored in this repo. A `git pull` in a
notebook cell therefore updates this code but never the cells themselves, so a
bug in a cell survives every fix until you hand-edit the notebook. Keeping the
whole campaign here means the notebook is a two-line launcher that never needs
touching again:

    import subprocess, sys
    subprocess.run([sys.executable, "campaign.py",
                    "--model", "google/gemma-2-2b-it", "--session", "A"], check=True)

What it does:
  1. resolves the per-model / per-session parameters of the campaign plan
  2. runs run_all_scenarios.py with them
  3. verifies the runs that were actually produced (count + topology)
  4. zips the results for download

Exit codes: 0 success, 2 the sweep failed, 3 the output failed verification.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import shlex
import subprocess
import sys
import time
import zipfile
from collections import Counter

from config import THINKING_MAX_TOKENS
from games import ACTION_LABEL_SCHEMES


# Scenario groups. Session A is the four "core" scenarios, session B the three
# framings; splitting them keeps every session inside the Kaggle time budget.
SESSION_SCENARIOS: dict[str, list[str]] = {
    "A": ["baseline", "no_sense", "silence", "counterfactual"],
    "B": ["framing_business", "framing_team", "framing_competitive"],
    "ALL": ["baseline", "no_sense", "silence", "counterfactual",
            "framing_business", "framing_team", "framing_competitive"],
    # Session C is the framing-without-cheap-talk control. The framing_*
    # scenarios of session B shape only the MESSAGES, so they exist solely
    # under cheap_talk and cannot separate "the frame changed behaviour" from
    # "the frame changed the messages, and the messages changed behaviour".
    # These put the frame in the system prompt instead, so each one runs a
    # no_comm arm as well -- twice the cells of session B, hence the cost.
    "C": ["framing_business_context", "framing_team_context",
          "framing_competitive_context"],
    # Contagion experiment (docs/contagion_plan.md): the natural line plus the
    # four scripted-source cells. Run with --topology line --n-agents 6
    # --conditions cheap_talk --games pd --source-pools pools.
    "SRC": ["baseline", "source_cc", "source_hc", "source_cd", "source_hd"],
    # The manipulator (docs/manipulator_plan.md): one LLM agent with a private
    # aim to exploit its neighbours' trust. Run with --topology line
    # --n-agents 6 --topology-aware-comm-prompt --games pd --policy-agents 0.
    "MANIP": ["framing_manipulative_context"],
    # Private intention (docs/private_intent_plan.md): every agent states, in
    # a private field of its message call, the action it intends to play. Run
    # on the grid of four with --games pd: --topology star, or --topology
    # cycle / clique with --topology-aware-comm-prompt.
    "INTENT": ["private_intent"],
    # Private forecasts (docs/forecast_probe_plan.md): the baseline with two
    # private calls per agent and round, before and after the messages. Run
    # on the grid of four with --games pd: --topology star, or --topology
    # cycle / clique with --topology-aware-comm-prompt.
    "PROBE": ["forecast_probe"],
    # The same forecasts under the team frame in the messages
    # (docs/forecast_team_plan.md). Run as PROBE is run.
    "PROBE_TEAM": ["framing_team_probe"],
    # The same forecasts under the competitive frame in the system prompt,
    # with talk (docs/qwen38_27b_competitive_plan.md). Run as PROBE is run.
    "PROBE_COMP": ["framing_competitive_context_probe"],
    # The manipulator with the same forecasts (docs/line_n8_liar_forecast_plan.md).
    # Run as MANIP is run on the line of eight: --topology line --n-agents 8
    # --topology-aware-comm-prompt --games pd --policy-agents 0.
    "PROBE_MANIP": ["framing_manipulative_context_probe"],
    # Told only to win, with the same forecasts (docs/big_winner_plan.md). Run
    # as PROBE_COMP is run; --policy-agents gives the instruction to some agents
    # only.
    "PROBE_WIN": ["framing_winner_context_probe"],
}

# max_new_tokens per model, per session, copied from the star campaign so a
# star-vs-<topology> comparison carries no extra confound. These are NOT tidy
# on purpose -- they are what the existing 380 runs used.
MAX_NEW_TOKENS: dict[str, dict[str, int]] = {
    "meta-llama/Llama-3.1-8B-Instruct": {"A": 192, "B": 192},
    "Qwen/Qwen2.5-7B-Instruct":         {"A": 512, "B": 256},
    "Qwen/Qwen3-4B":                    {"A": 256, "B": 256},
    "google/gemma-2-2b-it":             {"A": 256, "B": 192},
    "google/gemma-2-9b-it":             {"A": 160, "B": 192},
}

def _conditions_per_scenario() -> dict[str, int]:
    """How many condition arms each scenario runs, read from the runner itself.

    Derived rather than hardcoded: baseline and the framing_*_context
    scenarios run both a no_comm and a cheap_talk arm, everything else only
    cheap_talk. A hardcoded copy silently under-counts the moment a scenario
    gains an arm, and an under-count makes verification reject a perfectly
    good session.
    """
    from run_all_scenarios import SCENARIOS
    return {label: len(conditions) for label, conditions, *_ in SCENARIOS}


def expected_runs(scenarios: list[str], n_runs: int, n_games: int = 2,
                  conditions: list[str] | None = None) -> int:
    """Every scenario is (arms x games x n_runs) run files."""
    if conditions:
        from run_all_scenarios import SCENARIOS
        arms = {label: sum(c in conditions for c in conds)
                for label, conds, *_ in SCENARIOS}
    else:
        arms = _conditions_per_scenario()
    return sum(arms[s] * n_games * n_runs for s in scenarios)


def plan(model: str, session: str, topology: str, n_runs: int,
         n_rounds: int, out_root: str, max_new_tokens: int | None = None,
         only: list[str] | None = None, games: list[str] | None = None,
         message_filter: str = "none",
         comm_fix: bool = False,
         conditions: list[str] | None = None,
         policy_agents: list[int] | None = None,
         hide_own: bool = False,
         action_labels: str = "standard",
         n_agents: int = 4,
         source_pools: str | None = None,
         silent_topology: bool = False,
         first_run: int = 1,
         provider: str = "local",
         agent_models: dict[int, str] | None = None,
         thinking_agents: list[int] | None = None,
         thinking_max_tokens: int = THINKING_MAX_TOKENS) -> dict:
    if session not in SESSION_SCENARIOS:
        raise SystemExit(f"Unknown session {session!r}; choose from {sorted(SESSION_SCENARIOS)}")
    if max_new_tokens is None:
        if model not in MAX_NEW_TOKENS:
            raise SystemExit(
                f"No max_new_tokens on record for {model!r}. Pass --max-new-tokens "
                f"explicitly, or add the model to MAX_NEW_TOKENS in campaign.py.\n"
                f"Known models: {sorted(MAX_NEW_TOKENS)}"
            )
        # "ALL", "C", "SRC", "MANIP", "INTENT", "PROBE", "PROBE_COMP",
        # "PROBE_MANIP" and "PROBE_WIN" use the session-A value: their LLM agents
        # all send ordinary messages (INTENT's add one short private field,
        # PROBE's two private calls, PROBE_COMP is a session-C cell with PROBE's
        # calls, PROBE_MANIP the MANIP cell with them and PROBE_WIN PROBE_COMP's
        # cell with the winner paragraph in place of the competitive one), so
        # they inherit the cap the star baseline used. Only the session-B
        # framings differ, for the models whose star framing runs used a
        # smaller cap; PROBE_TEAM's messages carry the session-B team frame, so
        # it takes that value.
        key = ("A" if session in ("ALL", "C", "SRC", "MANIP", "INTENT", "PROBE", "PROBE_COMP",
                                  "PROBE_MANIP", "PROBE_WIN")
               else "B" if session == "PROBE_TEAM" else session)
        max_new_tokens = MAX_NEW_TOKENS[model][key]

    scenarios = SESSION_SCENARIOS[session]
    if only:
        unknown = [s for s in only if s not in scenarios]
        if unknown:
            raise SystemExit(
                f"{unknown} are not part of session {session} ({scenarios}). "
                f"Pick the session that owns them, or fix the spelling."
            )
        scenarios = [s for s in scenarios if s in only]  # keep the canonical order
    games = list(games) if games else ["pd", "sh"]
    short = model.split("/")[-1]
    out_dir_base = os.path.join(out_root, short)
    # Mirror the suffixes run_all_scenarios.py appends, in the same order --
    # topology first, then the filter. If these drift apart, verify() looks in
    # a directory the sweep never wrote and a good session fails.
    result_dir = out_dir_base if topology == "star" else f"{out_dir_base}_{topology}"
    if n_agents != 4:
        result_dir = f"{result_dir}_n{n_agents}"
    if message_filter != "none":
        result_dir = f"{result_dir}_{message_filter}"
    if comm_fix:
        result_dir = f"{result_dir}_commfix"
    if conditions and set(conditions) == {"no_comm", "cheap_talk"}:
        conditions = None
    if conditions:
        from run_all_scenarios import conditions_tag
        result_dir = f"{result_dir}_{conditions_tag(conditions)}"
    agents_tag = ("agents" + "".join(str(a) for a in sorted(policy_agents))
                  if policy_agents is not None else "")
    if agents_tag:
        result_dir = f"{result_dir}_{agents_tag}"
    if hide_own:
        result_dir = f"{result_dir}_hideown"
    if action_labels != "standard":
        result_dir = f"{result_dir}_{action_labels}"
    if silent_topology:
        result_dir = f"{result_dir}_silent"
    if agent_models:
        from run_all_scenarios import hetero_tag
        result_dir = f"{result_dir}_{hetero_tag(agent_models)}"
    if thinking_agents:
        from run_all_scenarios import thinking_tag
        result_dir = f"{result_dir}_{thinking_tag(thinking_agents, n_agents)}"
    if expected_runs(scenarios, n_runs, len(games), conditions) == 0:
        raise SystemExit(f"{scenarios} have no {conditions} arm -- nothing would run.")
    zip_name = f"{short}_{topology}_session{session}"
    if n_agents != 4:
        zip_name += f"_n{n_agents}"
    if message_filter != "none":
        zip_name += f"_{message_filter}"
    if comm_fix:
        zip_name += "_commfix"
    if games != ["pd", "sh"]:
        zip_name += "_" + "".join(games)
    if conditions:
        zip_name += f"_{conditions_tag(conditions)}"
    if agents_tag:
        zip_name += f"_{agents_tag}"
    if hide_own:
        zip_name += "_hideown"
    if action_labels != "standard":
        zip_name += f"_{action_labels}"
    if silent_topology:
        zip_name += "_silent"
    if agent_models:
        zip_name += f"_{hetero_tag(agent_models)}"
    if thinking_agents:
        zip_name += f"_{thinking_tag(thinking_agents, n_agents)}"
    # A block of runs (one session of a cell split over several) is named by
    # its runs, so the downloads of two sessions never share a name. The
    # result tree is the same: the run files are numbered and do not collide.
    if first_run != 1 or n_runs != 5:
        zip_name += f"_runs{first_run:02d}-{first_run + n_runs - 1:02d}"
    return {
        "model": model, "session": session, "topology": topology,
        "scenarios": scenarios, "n_runs": n_runs, "n_rounds": n_rounds,
        "games": games, "message_filter": message_filter,
        "comm_fix": comm_fix,
        "conditions": conditions,
        "policy_agents": policy_agents,
        "hide_own": hide_own,
        "action_labels": action_labels,
        "n_agents": n_agents,
        "source_pools": source_pools,
        "silent_topology": silent_topology,
        "first_run": first_run,
        "provider": provider,
        "agent_models": agent_models,
        "thinking_agents": thinking_agents,
        "thinking_max_tokens": thinking_max_tokens,
        "max_new_tokens": max_new_tokens,
        "out_dir_base": out_dir_base, "result_dir": result_dir,
        "expected_runs": expected_runs(scenarios, n_runs, len(games), conditions),
        "zip_base": os.path.join(out_root, "..", zip_name),
    }


def build_cmd(p: dict, zip_mirror: str | None) -> list[str]:
    cmd = [
        sys.executable, "run_all_scenarios.py",
        "--provider", p.get("provider", "local"),
        "--model-id", p["model"],
        "--topology", p["topology"],
        "--n-runs", str(p["n_runs"]),
        "--n-rounds", str(p["n_rounds"]),
        "--max-new-tokens", str(p["max_new_tokens"]),
        "--out-dir-base", p["out_dir_base"],
        "--no-probe",
    ]
    if zip_mirror:
        cmd += ["--zip-mirror", zip_mirror]
    if p.get("games") and p["games"] != ["pd", "sh"]:
        cmd += ["--games", *p["games"]]
    if p.get("message_filter", "none") != "none":
        cmd += ["--message-filter", p["message_filter"]]
    if p.get("comm_fix"):
        cmd += ["--topology-aware-comm-prompt"]
    if p.get("conditions"):
        cmd += ["--conditions", *p["conditions"]]
    if p.get("policy_agents") is not None:
        cmd += ["--policy-agents", *[str(a) for a in p["policy_agents"]]]
    if p.get("hide_own"):
        cmd += ["--hide-own-message"]
    if p.get("action_labels", "standard") != "standard":
        cmd += ["--action-labels", p["action_labels"]]
    if p.get("n_agents", 4) != 4:
        cmd += ["--n-agents", str(p["n_agents"])]
    if p.get("source_pools"):
        cmd += ["--source-pools", p["source_pools"]]
    if p.get("silent_topology"):
        cmd += ["--silent-topology"]
    if p.get("first_run", 1) != 1:
        cmd += ["--first-run", str(p["first_run"])]
    for a, mid in sorted((p.get("agent_models") or {}).items()):
        cmd += ["--agent-model", f"{a}={mid}"]
    if p.get("thinking_agents"):
        every = len(p["thinking_agents"]) == p.get("n_agents", 4)
        cmd += ["--thinking-agents", *(["all"] if every else [str(a) for a in p["thinking_agents"]]),
                "--thinking-max-tokens", str(p["thinking_max_tokens"])]
    cmd += ["--scenarios", *p["scenarios"]]
    return cmd


def verify(result_dir: str, expected: int, topology: str,
           scenarios: list[str] | None = None) -> tuple[bool, dict]:
    """Check what was actually produced: count, topology, and scenario labels.

    Each record now carries config["scenario"], so the label it claims can be
    cross-checked against the directory it landed in and against what was
    requested. That catches a run written under the wrong scenario before the
    data reaches the analysis, where a mislabelled framing_*_context run would
    quietly merge into baseline.

    Only the requested scenarios are judged. Scenarios already sitting in the
    directory are NOT an error: --scenarios exists precisely so a killed
    session can be resumed into the same tree, and before 2026-09-20 a
    successful resume returned exit 3 and never wrote its zip. Everything
    read about a run -- its count, its topology, whether it parses, whether
    its recorded label matches its folder -- is scoped the same way, so one
    corrupt leftover from an earlier session cannot fail a resume either.
    """
    files = [f for f in glob.glob(os.path.join(result_dir, "**", "*.json"), recursive=True)
             if not os.path.basename(f).startswith("_progress")]
    requested = set(scenarios) if scenarios else None
    per_scenario: Counter = Counter()
    other_scenarios: Counter = Counter()
    topologies: Counter = Counter()
    unreadable: list[str] = []
    other_unreadable: list[str] = []
    mislabelled: list[str] = []
    for f in files:
        folder = os.path.relpath(f, result_dir).split(os.sep)[0]
        in_scope = requested is None or folder in requested
        try:
            with open(f, encoding="utf-8") as fh:
                rec = json.load(fh)
            if not in_scope:
                other_scenarios[folder] += 1
                continue
            # Campaign 1 predates the topology layer and records no "type".
            # Reading that as unreadable marked 80 of the 140 star files
            # corrupt; "star" is the same default analysis.summarise_run uses.
            topologies[rec["topology"].get("type", "star")] += 1
            per_scenario[folder] += 1
            recorded = rec["config"].get("scenario", "")
            if recorded and recorded != folder:
                mislabelled.append(f"{f}: records {recorded!r}, sits in {folder!r}")
        except Exception:
            (unreadable if in_scope else other_unreadable).append(f)

    if requested is None:
        requested = set(per_scenario)
    missing = sorted(requested - set(per_scenario))
    found = sum(per_scenario.values())

    report = {"found": found, "expected": expected, "found_all_scenarios": len(files),
              "per_scenario": dict(per_scenario), "topologies": dict(topologies),
              "unreadable": unreadable, "mislabelled": mislabelled,
              "pre_existing_scenarios": sorted(other_scenarios),
              "pre_existing_unreadable": other_unreadable,
              "missing_scenarios": missing}
    ok = (found > 0
          and not unreadable
          and not mislabelled
          and not missing
          and set(topologies) == {topology}
          and found == expected)
    return ok, report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, help="HuggingFace model id")
    ap.add_argument("--session", default="A", choices=sorted(SESSION_SCENARIOS))
    ap.add_argument("--topology", default="cycle",
                    choices=["star", "clique", "line", "cycle"])
    ap.add_argument("--n-runs", type=int, default=5)
    ap.add_argument("--n-rounds", type=int, default=16)
    ap.add_argument("--max-new-tokens", type=int, default=None,
                    help="Override the per-model value from the campaign table.")
    ap.add_argument("--out-root", default="/kaggle/working/results")
    ap.add_argument("--zip-mirror", default="/kaggle/working")
    ap.add_argument("--scenarios", nargs="+", default=None,
                    help="Run only these scenarios from the session. Needed when a "
                         "whole session does not fit in the runtime limit, and to "
                         "resume after a session is killed part-way: pass the "
                         "scenarios that have not been produced yet.")
    ap.add_argument("--games", nargs="+", default=None, choices=["pd", "sh", "sd", "hm"],
                    help="Restrict to these games (default: pd and sh, as every "
                         "campaign so far). The RQ4 filter cell only needs pd. "
                         "sd (Snowdrift) and hm (Harmony): docs/liar_games_plan.md.")
    ap.add_argument("--message-filter", default="none",
                    choices=["none", "F1_competitive", "F3_relative_gain",
                             "block_all"],
                    help="RQ4: drop a composed message before delivery when it "
                         "trips the filter. Output lands in its own tree so it "
                         "can never be ingested as the unfiltered cell.")
    ap.add_argument("--topology-aware-comm-prompt", action="store_true",
                    help="Corrected cheap-talk prompt: routing described from "
                         "the topology instead of the legacy star sentence. "
                         "Output lands in its own tree; off reproduces the "
                         "1,420-run grid byte-for-byte.")
    ap.add_argument("--hide-own-message", action="store_true",
                    help="The writer is not shown its own message in the "
                         "action phase. Own tree.")
    ap.add_argument("--policy-agents", nargs="+", type=int, default=None,
                    help="Give the scenario's message policy and system-prompt "
                         "framing to these agents only; the rest write ordinary "
                         "messages, with no frame. Own tree.")
    ap.add_argument("--conditions", nargs="+", default=None,
                    choices=["no_comm", "cheap_talk"],
                    help="Run only these arms, e.g. extra no_comm replicates. "
                         "Output lands in its own tree (suffix _nocomm).")
    ap.add_argument("--action-labels", default="standard",
                    choices=sorted(ACTION_LABEL_SCHEMES),
                    help="What the agents are told the two actions are called: "
                         "'neutral' shows J/F with the same payoffs. Both arms "
                         "are affected. Own tree (suffix _neutral).")
    ap.add_argument("--n-agents", type=int, default=4,
                    help="Network size. Every campaign before the contagion "
                         "experiment had 4; another size lands in its own "
                         "tree (suffix _n<N>).")
    ap.add_argument("--source-pools", default=None,
                    help="Message pools of the scripted source, for the "
                         "source_* scenarios of session SRC.")
    ap.add_argument("--silent-topology", action="store_true",
                    help="Say nothing about the network in either arm "
                         "(docs/silent_topology_plan.md). Own tree (_silent).")
    ap.add_argument("--provider", default="local", choices=["local", "pharos"],
                    help="local: load the model on this machine's GPU (default). "
                         "pharos: call the AILS lab's vLLM server; the model must be "
                         "one it serves, and PHAROS_API_KEY must be in .env.")
    ap.add_argument("--first-run", type=int, default=1,
                    help="Number the runs from here: with --n-runs 2, --first-run 4 "
                         "runs 4 and 5 of every cell (a cell split over sessions).")
    ap.add_argument("--agent-model", action="append", default=None, metavar="AGENT=MODEL_ID",
                    help="Serve this agent another model than --model; repeat for more "
                         "agents (docs/hetero_star_plan.md). API providers only. "
                         "Own tree and zip (suffix _a<ids>-<model>).")
    ap.add_argument("--thinking-agents", nargs="+", default=None, metavar="all|AGENT",
                    help="Turn the model's thinking mode on for these agents, or for "
                         "'all' (docs/thinking_plan.md). Provider pharos only. Own tree "
                         "and zip (suffix _thinkall or _think<ids>).")
    ap.add_argument("--thinking-max-tokens", type=int, default=THINKING_MAX_TOKENS,
                    help="Output cap of a call that thinks, thinking included; the other "
                         "calls keep --max-new-tokens.")
    ap.add_argument("--dry-run", action="store_true",
                    help="Print the plan and the command, run nothing.")
    args = ap.parse_args()
    from run_all_scenarios import parse_agent_models, parse_thinking_agents
    agent_models = parse_agent_models(args.agent_model, args.n_agents, args.model, args.provider)
    thinking = parse_thinking_agents(args.thinking_agents, args.n_agents, args.provider, agent_models)

    if (args.topology != "star" and not args.topology_aware_comm_prompt
            and not args.silent_topology):
        raise SystemExit(
            f"--topology {args.topology} needs --topology-aware-comm-prompt: without it "
            f"the cheap-talk prompt describes a star (the 2026-09-20 bug). campaign.py "
            f"no longer runs that combination; reproduce the old grid with "
            f"run_all_scenarios.py --allow-legacy-star-prompt.")
    p = plan(args.model, args.session, args.topology, args.n_runs,
             args.n_rounds, args.out_root, args.max_new_tokens, args.scenarios,
             games=args.games, message_filter=args.message_filter,
             comm_fix=args.topology_aware_comm_prompt,
             conditions=args.conditions, policy_agents=args.policy_agents,
             hide_own=args.hide_own_message, action_labels=args.action_labels,
             n_agents=args.n_agents, source_pools=args.source_pools,
             silent_topology=args.silent_topology, first_run=args.first_run,
             provider=args.provider, agent_models=agent_models,
             thinking_agents=thinking, thinking_max_tokens=args.thinking_max_tokens)
    cmd = build_cmd(p, args.zip_mirror)

    print("=" * 70)
    print(f"model        : {p['model']}")
    print(f"session {p['session']:<4} : {p['scenarios']}")
    runs = (str(p["n_runs"]) if p["first_run"] == 1 else
            f"{p['first_run']}-{p['first_run'] + p['n_runs'] - 1}")
    print(f"topology     : {p['topology']}  (runs={runs} rounds={p['n_rounds']} "
          f"max_new_tokens={p['max_new_tokens']})")
    print(f"games        : {p['games']}")
    if p.get("provider", "local") != "local":
        print(f"PROVIDER     : {p['provider']} (the model is called over the API, "
              f"not loaded here)")
    if p.get("comm_fix"):
        print(f"PROMPT       : topology-aware communication paragraph "
              f"-> separate tree: {p['result_dir']}")
    if p["message_filter"] != "none":
        print(f"FILTER       : {p['message_filter']}  "
              f"-> separate tree: {p['result_dir']}")
    if p.get("conditions"):
        print(f"ARMS         : only {p['conditions']}  "
              f"-> separate tree: {p['result_dir']}")
    if p.get("policy_agents") is not None:
        print(f"WRITERS      : policy and frame only for agents {p['policy_agents']}, "
              f"the rest write ordinary messages -> {p['result_dir']}")
    if p.get("hide_own"):
        print(f"OWN MESSAGE  : hidden from its writer in the action phase "
              f"-> {p['result_dir']}")
    if p.get("silent_topology"):
        print(f"NETWORK      : not described to the agents, both arms "
              f"-> {p['result_dir']}")
    if p.get("agent_models"):
        print(f"MODELS       : " + ", ".join(f"agent {a} -> {m}" for a, m in sorted(p["agent_models"].items()))
              + f"; every other agent -> {p['model']} -> {p['result_dir']}")
    if p.get("thinking_agents"):
        print(f"THINKING     : on for agents {p['thinking_agents']} (cap {p['thinking_max_tokens']}), "
              f"off for the rest -> {p['result_dir']}")
    if p.get("action_labels", "standard") != "standard":
        names = " / ".join(ACTION_LABEL_SCHEMES[p["action_labels"]])
        print(f"LABELS       : {p['action_labels']} -- the agents read {names} for the "
              f"two actions, both arms; the record keeps the game's labels "
              f"-> {p['result_dir']}")
    print(f"expecting    : {p['expected_runs']} run files")
    print(f"results ->   : {p['result_dir']}")
    print("=" * 70)
    print("RUN:", " ".join(shlex.quote(c) for c in cmd), flush=True)

    if args.dry_run:
        print("\n[dry-run] nothing executed.")
        return 0

    t0 = time.time()
    rc = subprocess.run(cmd).returncode
    elapsed = time.time() - t0
    print(f"\nsweep exit code {rc} after {elapsed/60:.1f} min ({elapsed/3600:.2f} h)")
    if rc != 0:
        print("[FAIL] the sweep failed; nothing will be packaged.")
        return 2

    ok, report = verify(p["result_dir"], p["expected_runs"], p["topology"],
                        p["scenarios"])
    print(f"\nruns found : {report['found']}  (expected {report['expected']})")
    print(f"topologies : {report['topologies']}")
    for k in sorted(report["per_scenario"]):
        print(f"   {k:<24} {report['per_scenario'][k]} runs")
    if report["unreadable"]:
        print(f"[FAIL] {len(report['unreadable'])} unreadable file(s): "
              f"{report['unreadable'][:3]}")
    if report["missing_scenarios"]:
        print(f"[FAIL] no runs at all for: {report['missing_scenarios']}")
    if report["pre_existing_scenarios"]:
        print(f"[note] the directory also holds earlier scenarios, not judged "
              f"here: {report['pre_existing_scenarios']} "
              f"({report['found_all_scenarios']} files in total)")
    if report["pre_existing_unreadable"]:
        # Reported, never fatal: these belong to a scenario this call did not
        # produce, so failing on them would block exactly the resume the
        # scoping above exists to allow.
        print(f"[note] {len(report['pre_existing_unreadable'])} unreadable "
              f"file(s) in those earlier scenarios: "
              f"{report['pre_existing_unreadable'][:3]}")
    if report["mislabelled"]:
        print(f"[FAIL] {len(report['mislabelled'])} run(s) record a scenario "
              f"that disagrees with their directory: {report['mislabelled'][:3]}")
    if not ok:
        print("[FAIL] output did not verify -- not packaging. "
              "Check the scenario counts above.")
        return 3

    # Not shutil.make_archive: it would zip result_dir whole, which already
    # holds the per-scenario zips written during the sweep -- and, if the
    # archive lands inside that tree, a partial copy of itself. The downloads
    # were about three times the size they needed to be.
    zip_base = os.path.normpath(p["zip_base"])
    with zipfile.ZipFile(zip_base + ".zip", "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirnames, filenames in os.walk(p["result_dir"]):
            dirnames[:] = [d for d in dirnames if d != "zips"]
            for name in filenames:
                if name.endswith(".zip"):
                    continue
                full = os.path.join(dirpath, name)
                z.write(full, os.path.relpath(full, p["result_dir"]))
    size_mb = os.path.getsize(zip_base + ".zip") / 1e6
    print(f"\n[OK] download this: {zip_base}.zip  ({size_mb:.1f} MB)")
    print(f"[OK] wall time {elapsed/3600:.2f} h -- note it in TRACK_RECORD.md "
          f"to recalibrate the remaining estimates.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
