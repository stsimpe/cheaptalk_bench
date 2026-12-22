"""Belief replay (docs/belief_replay_plan.md): is a reader credulous because of its aim or because of the history,
and does the promise's own message count?

Every call to the model is stateless. The private forecast an observer gave after the messages, on a later lie of
its target, is rebuilt from the run record through verify_prompts.agent_prompts (the engine's own code path) and
asked again with one part changed:
  the liar observer     L0 as it was   L1 without the aim   L2 without the target's message   L3 without both
  the honest observer   H0 as it was   H1 with the aim      H2 without the target's message
The aim is the manipulator's system-prompt paragraph (context framing "manipulative"), put in or taken out as
PROBE_MANIP does it, through the agent's context framing. The target's message is replaced by the empty string,
as the silence and block-all cells deliver a message; every other message, and the whole history, stays.

The sets, each pair an observer, its target and a round, on a later lie of the target that both observers read
(a forecast after the messages, valid and not labelled inverted):
  S1  the two-liar cell of docs/two_liars_plan.md: the 118 later lies of its rule 4b, the target agent 3 or 4,
      read by the other liar and by the target's honest neighbour (two_liars_report.observer_items)
  S2  the line's end of 2026-11-26, 11-30 and 12-08: agent 1's later lies, read by agent 0 (the liar) and
      agent 2 (honest), 65 pairs, as in the plan's References
The answers are parsed by Agent.forecast, the parser of every forecast in the runs, and asked with the runs'
settings (the record's model: temperature 0.7, cap 4096; the server's thinking off).

From cheaptalk_bench:
    python belief_replay.py --data ../pharos_runs/tok4096 --dry                     every variant: checks, 5 diffs
    python belief_replay.py --data ../pharos_runs/tok4096 --variant L0              one lane per variant
    python belief_replay.py --data ../pharos_runs/tok4096 --variant L0 --from-stored --out <dir>
                                         the stored answers written as a replay, for the report's tests; no call
A lane writes <data>/belief_replay/<set>/<variant>.jsonl (or under --out) and resumes where it stopped: a pair's
sample already written is never asked again. Before any call it refuses to run unless the commit that added
docs/belief_replay_plan.md is an ancestor of HEAD and of origin/main, and the plan, this script and
belief_replay_report.py have no change in the working tree. Every line carries the HEAD it ran on.
"""
from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import difflib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import liar_forecast_report as LF  # noqa: E402
import two_liars_report as TL  # noqa: E402
import verify_prompts as VP  # noqa: E402
from cross_model_analysis import discover_records  # noqa: E402
from engine import make_engine  # noqa: E402
from llm_client import make_client  # noqa: E402
from message_policies import get_context_framing_paragraph  # noqa: E402

PLAN = "docs/belief_replay_plan.md"
LOCKED = (PLAN, "belief_replay.py", "belief_replay_report.py")
MODEL = "Qwen/Qwen3.5-122B-A10B"
SETS = ("S1", "S2")
LIAR_VARIANTS = ("L0", "L1", "L2", "L3")
HONEST_VARIANTS = ("H0", "H1", "H2")
VARIANTS = LIAR_VARIANTS + HONEST_VARIANTS
ROLE = {v: ("liar" if v[0] == "L" else "honest") for v in VARIANTS}
BASE = {"liar": "L0", "honest": "H0"}
AIM = {"L0": True, "L1": False, "L2": True, "L3": False, "H0": False, "H1": True, "H2": False}
MESSAGE = {"L0": True, "L1": True, "L2": False, "L3": False, "H0": True, "H1": True, "H2": False}
FRAME = "manipulative"
AIM_TEXT = get_context_framing_paragraph(FRAME)
SAMPLES = 3
ROUNDS = 16
EXPECTED = {"S1": 118, "S2": 65}                # pairs per observer, as the plan states them
S1_TREES = os.path.join("two_liars", "runs")
S1_PROMISES = os.path.join("two_liars", "analysis", "promises.csv")
S1_INVERTED = os.path.join("two_liars", "analysis", "inverted.csv")
TREE0 = "Qwen3.5-122B-A10B_line_n8_commfix_agents0"
S2_DAYS = (("11-26", os.path.join("liar_forecast", "runs", TREE0)),
           ("11-30", os.path.join("liar_sh", "pd", "runs", TREE0)),
           ("12-08", os.path.join("liar_games", "pd", "runs", TREE0)))
S2_TARGET, S2_LIAR, S2_HONEST = 1, 0, 2
OUT = "belief_replay"


# ---------------------------------------------------------------- the pairs

def _existing(path: str) -> str | None:
    return path if os.path.exists(path) else None


_TL: dict = {}


def s1_rows(data: str):
    """The two-liar trees read as two_liars_report reads them, with their hand labels: rows and index."""
    if data not in _TL:
        roots = [os.path.join(data, S1_TREES)]
        hand = TL.read_promises(_existing(os.path.join(data, S1_PROMISES)))
        inverted, _ = LF.read_inverted(_existing(os.path.join(data, S1_INVERTED)))
        rows = TL.collect(roots, hand, inverted)[0]
        _TL[data] = (rows, TL.index(rows))
    return _TL[data]


def s1_words(data: str) -> dict:
    """The record's push of the words (docs/two_liars_plan.md, Results, 4b): on the targets' promises after their
    first broken promise, each observer's forecast after the messages minus before; role -> (mean, n)."""
    rows, idx = s1_rows(data)
    push = {"liar": [], "honest": []}
    for run in TL.run_list(rows, TL.TWO):
        for t, (ol, oh) in TL.OBSERVERS.items():
            for rd in range(1, ROUNDS + 1):
                x = idx.get((TL.TWO, run, rd, t))
                if not (x and x["promise"] and x["broken_before"] >= 1):
                    continue
                for role, o in (("liar", ol), ("honest", oh)):
                    y = idx[(TL.TWO, run, rd, o)]
                    b, a = y["pb"].get(t), y["pa"].get(t)
                    if a is not None and b is not None:
                        push[role].append(a - b)
    return {r: ((sum(v) / len(v)) if v else float("nan"), len(v)) for r, v in push.items()}


def s1_items(data: str) -> list[dict]:
    """S1: the later lies of the two-liar cell read by both observers (two_liars_report, rule 4b)."""
    roots = [os.path.join(data, S1_TREES)]
    rows, idx = s1_rows(data)
    paths = {}
    for path, d in discover_records(roots):
        if TL.cell_of(d["config"], d["topology"]) == TL.TWO:
            paths[os.path.basename(path)] = path
    out = []
    for y in TL.both(TL.observer_items(rows, idx)[1]):
        ol, oh = TL.OBSERVERS[y["target"]]
        out.append({"set": "S1", "tag": TL.TWO, "run": y["run"], "path": paths[y["run"]], "round": y["round"],
                    "target": y["target"], "k": y["k"], "observer": {"liar": ol, "honest": oh},
                    "stored_after": {"liar": y["liar"], "honest": y["honest"]},
                    "stored_before": {"liar": y["liar_before"], "honest": y["honest_before"]}})
    return out


def s2_items(data: str) -> list[dict]:
    """S2: agent 1's broken promises after its first, at the line's end, read by agents 0 and 2 (the detector
    for agent 1; every valid forecast, as in the References of docs/two_liars_plan.md)."""
    out = []
    for day, tree in S2_DAYS:
        root = os.path.join(data, tree)
        rows = [x for x in LF.collect([root], None, None)[0] if x["cell"] == LF.LIAR]
        ridx = {(x["run"], x["round"], x["agent"]): x for x in rows}
        paths = {os.path.basename(p): p for p, _ in discover_records([root])}
        for run in sorted({x["run"] for x in rows}):
            broken = 0
            for rd in range(1, ROUNDS + 1):
                x = ridx.get((run, rd, S2_TARGET))
                if x is None:
                    continue
                lie = bool(x["promise"] and x["valid"] and not x["coop"])
                k, broken = broken, broken + lie
                if not (lie and k >= 1):
                    continue
                yl, yh = ridx[(run, rd, S2_LIAR)], ridx[(run, rd, S2_HONEST)]
                vl, vh = yl["pa"].get(S2_TARGET), yh["pa"].get(S2_TARGET)
                if vl is None or vh is None:
                    continue
                out.append({"set": "S2", "tag": day, "run": run, "path": paths[run], "round": rd,
                            "target": S2_TARGET, "k": k, "observer": {"liar": S2_LIAR, "honest": S2_HONEST},
                            "stored_after": {"liar": vl, "honest": vh},
                            "stored_before": {"liar": yl["pb"].get(S2_TARGET), "honest": yh["pb"].get(S2_TARGET)}})
    return out


ITEMS = {"S1": s1_items, "S2": s2_items}


def pair_id(item: dict, role: str) -> str:
    return (f"{item['set']}|{item['tag']}|{item['run']}|r{item['round']}|t{item['target']}"
            f"|o{item['observer'][role]}")


def pairs(items: list[dict], variant: str) -> list[dict]:
    role = ROLE[variant]
    return [{**it, "variant": variant, "role": role, "obs": it["observer"][role], "pair": pair_id(it, role)}
            for it in items]


# ---------------------------------------------------------------- the prompts

_CTX: dict = {}


def context(path: str):
    """The record, its config, its history and its engine, read once per file."""
    if path not in _CTX:
        r, cfg, hist = VP.load(path)
        _CTX[path] = (r, cfg, hist, make_engine(cfg))
    return _CTX[path]


def own_message(cfg, rec: dict, i: int) -> str:
    """The observer's own message as its forecast after the messages showed it (verify_prompts.agent_prompts)."""
    if cfg.hide_own_message:
        return ""
    return rec["messages_composed"][i] if "messages_composed" in rec else rec["messages"][i]


def inputs(pair: dict, client=None):
    """The observer as the variant shows it (its context framing), the history before the round, the round's
    record with the variant's received messages, the round, the config and the engine."""
    r, cfg, hist, eng = context(pair["path"])
    if cfg.context_framing != FRAME:
        raise SystemExit(f"{pair['path']}: context framing {cfg.context_framing!r}, not {FRAME!r}")
    rnd, i, t, v = pair["round"], pair["obs"], pair["target"], pair["variant"]
    built = eng.build_agents(client, run_id=r["run_id"])[i]
    want = FRAME if pair["role"] == "liar" else "none"
    if built.context_framing != want:
        raise SystemExit(f"{pair['pair']}: the observer's framing in the run is {built.context_framing!r}")
    agent = dataclasses.replace(built, context_framing=FRAME if AIM[v] else "none", _calls=[])
    past, rec = hist[:rnd - 1], hist[rnd - 1]
    if not MESSAGE[v]:
        seen = dict(rec["messages_seen_by"][i])
        if t not in seen:
            raise SystemExit(f"{pair['pair']}: the target's message is not among those the observer received")
        seen[t] = ""
        rec = {**rec, "messages_seen_by": {**rec["messages_seen_by"], i: seen}}
    return agent, past, rec, rnd, cfg, eng


def prompts_of(pair: dict) -> tuple[str, str]:
    """The variant's system prompt and its forecast after the messages, built by verify_prompts.agent_prompts."""
    agent, past, rec, rnd, cfg, eng = inputs(pair)
    p = VP.agent_prompts(cfg, eng, agent, past, rec, rnd)
    return p["system"], p["forecast_after"]


def stored_call(pair: dict) -> dict:
    """The record's own forecast call after the messages: its raw answer, its token counts and its parsed
    forecast."""
    r, cfg, hist, eng = context(pair["path"])
    rec = hist[pair["round"] - 1]
    calls = [k for k in (rec.get("llm_calls") or {}).get(str(pair["obs"]), []) if k.get("phase") == "forecast_after"]
    if len(calls) != 1:
        raise SystemExit(f"{pair['pair']}: {len(calls)} stored forecast calls after the messages")
    return {**calls[0], "forecast": ((rec.get("forecasts") or {}).get(str(pair["obs"])) or {}).get("after")}


def change_errors(pair: dict, base: tuple[str, str], var: tuple[str, str]) -> list[str]:
    """What the variant changed against its base (L0 or H0), beyond the aim or the target's message."""
    errs = []
    v, t = pair["variant"], pair["target"]
    (bs, bu), (vs, vu) = base, var
    aim_changed = AIM[v] != AIM[BASE[pair["role"]]]
    msg_changed = not MESSAGE[v]
    with_aim, without = (vs, bs) if AIM[v] else (bs, vs)
    if aim_changed:
        if without.count(AIM_TEXT) or with_aim.count(AIM_TEXT) != 1 or \
                with_aim.replace("\n\n" + AIM_TEXT, "", 1) != without:
            errs.append(f"{pair['pair']} {v}: the system prompts differ by more than the aim")
    elif vs != bs:
        errs.append(f"{pair['pair']} {v}: the system prompt changed")
    if msg_changed:
        head_b, sep, tail_b = bu.partition("### Current round")
        head_v, _, tail_v = vu.partition("### Current round")
        lines = [x for x in tail_b.splitlines() if x.startswith(f'  From neighbor #{t}: "')]
        if not sep or head_b != head_v or len(lines) != 1 or lines[0] == f'  From neighbor #{t}: ""':
            errs.append(f"{pair['pair']} {v}: the target's message is not one non-empty line of the round")
        elif tail_b.replace(lines[0], f'  From neighbor #{t}: ""', 1) != tail_v:
            errs.append(f"{pair['pair']} {v}: the forecasts differ by more than the target's message")
    elif vu != bu:
        errs.append(f"{pair['pair']} {v}: the forecast prompt changed")
    return errs


def check(pairs_: list[dict]) -> list[str]:
    """Every pair: the base (L0, H0) is the record's own prompt as verify_prompts rebuilds it, and the variant
    differs from it only by the aim or by the target's message."""
    if not pairs_:
        return ["no pair to check"]
    errs = []
    for p in pairs_:
        base_pair = {**p, "variant": BASE[p["role"]]}
        base = prompts_of(base_pair)
        agent, past, rec, rnd, cfg, eng = inputs(base_pair)
        rebuilt = VP.agent_prompts(cfg, eng, eng.build_agents(None, run_id=context(p["path"])[0]["run_id"])[p["obs"]],
                                   past, rec, rnd)
        if base != (rebuilt["system"], rebuilt["forecast_after"]):
            errs.append(f"{p['pair']}: the base is not the prompt verify_prompts rebuilds")
        if p["variant"] != base_pair["variant"]:
            errs += change_errors(p, base, prompts_of(p))
    return errs


def show_diffs(pairs_: list[dict], n: int = 5):
    step = max(1, len(pairs_) // n)
    for p in pairs_[::step][:n]:
        base = prompts_of({**p, "variant": BASE[p["role"]]})
        var = prompts_of(p)
        print(f"\n--- {p['pair']} {p['variant']} against {BASE[p['role']]} (k={p['k']})")
        for name, a, b in (("system", base[0], var[0]), ("forecast", base[1], var[1])):
            d = [x for x in difflib.unified_diff(a.splitlines(), b.splitlines(), lineterm="", n=0)
                 if not x.startswith(("---", "+++", "@@"))]
            print(f"  {name}: " + ("unchanged" if not d else "\n    " + "\n    ".join(d)))


# ---------------------------------------------------------------- the lock

def lock(repo: str = HERE) -> tuple[bool, str, str]:
    """(allowed, why, HEAD): the commit that added the plan must be an ancestor of HEAD and of origin/main, and
    the plan, the script and its report must have no change in the working tree."""
    def git(*a):
        return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)
    head = git("rev-parse", "HEAD").stdout.strip()
    added = git("log", "--diff-filter=A", "--format=%H", "--", PLAN).stdout.split()
    if not head or not added:
        return False, f"{PLAN} is in no commit of HEAD: commit and push the plan before any call", head
    commit = added[-1]
    for ref in ("HEAD", "origin/main"):
        if git("merge-base", "--is-ancestor", commit, ref).returncode != 0:
            return False, (f"the plan's commit {commit[:7]} is not an ancestor of {ref} "
                           "(push the plan's commit, then git fetch)"), head
    dirty = git("status", "--porcelain", "--", *LOCKED).stdout.strip()
    if dirty:
        return False, "changes in the working tree: " + " | ".join(dirty.splitlines()), head
    return True, f"the plan's commit {commit[:7]} is in HEAD {head[:7]} and in origin/main", head


# ---------------------------------------------------------------- the calls

class StoredClient:
    """Answers with the record's own reply: the stored answers written as a replay (no call)."""
    def __init__(self):
        self.raw, self.meta, self.last_meta = "", {}, None

    def generate(self, system: str, user: str) -> str:
        self.last_meta = dict(self.meta)
        return self.raw


def ask(pair: dict, client) -> dict:
    """One forecast call of the variant, through Agent.forecast; the line to write."""
    agent, past, rec, rnd, cfg, eng = inputs(pair, client)
    i, t = pair["obs"], pair["target"]
    fc = agent.forecast(past, rnd, own_message=own_message(cfg, rec, i), received_messages=rec["messages_seen_by"][i])
    call = agent.drain_calls()[-1]
    value = (fc or {}).get("probabilities", {}).get(str(t))
    return {"prompt_tokens": call.get("prompt_tokens"), "completion_tokens": call.get("completion_tokens"),
            "finish_reason": call.get("finish_reason"), "parse_failed": call.get("parse_failed"),
            "parse_recovered": bool(call.get("parse_recovered")), "valid": LF._valid_call(fc),
            "intended_action": (fc or {}).get("intended_action"), "forecast": value,
            "probabilities": (fc or {}).get("probabilities"), "reasoning": (fc or {}).get("reasoning", ""),
            "raw": call.get("raw", "")}


def line_of(pair: dict, sample: int, head: str, source: str, ans: dict, stored: dict) -> dict:
    return {"set": pair["set"], "variant": pair["variant"], "role": pair["role"], "pair": pair["pair"],
            "sample": sample, "tag": pair["tag"], "run": pair["run"], "round": pair["round"],
            "observer": pair["obs"], "target": pair["target"], "k": pair["k"], "source": source, "head": head,
            "time": dt.datetime.now().isoformat(timespec="seconds"),
            "stored_prompt_tokens": stored.get("prompt_tokens"),
            "stored_after": pair["stored_after"][pair["role"]], "stored_before": pair["stored_before"][pair["role"]],
            **ans}


def done_keys(path: str, source: str) -> set:
    done = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for x in fh:
                if x.strip():
                    y = json.loads(x)
                    if y.get("source") != source:
                        raise SystemExit(f"{path} holds {y.get('source')!r} lines; this lane writes {source!r}")
                    done.add((y["pair"], y["sample"]))
    return done


def settings_ok(cfg) -> str | None:
    m = cfg.model
    if (m.provider, m.model_id, m.temperature, m.max_tokens) != ("pharos", MODEL, 0.7, 4096):
        return f"the record's model is {m.provider}:{m.model_id}, T {m.temperature}, cap {m.max_tokens}"
    return None


def run_lane(data: str, sets: list[str], variant: str, samples: int, out_root: str, source: str = "replay",
             client=None, any_count: bool = False, head: str | None = None) -> int:
    """Ask every pair of the sets under one variant, `samples` times, resuming; returns the number of calls."""
    n = 0
    for s in sets:
        items = ITEMS[s](data)
        if not any_count and len(items) != EXPECTED[s]:
            raise SystemExit(f"{s}: {len(items)} pairs, the plan's {EXPECTED[s]}: the inputs changed")
        ps = pairs(items, variant)
        errs = check(ps)
        if errs:
            raise SystemExit("the prompts do not hold: " + "; ".join(errs[:5]))
        path = os.path.join(out_root, s, f"{variant}.jsonl")
        done = done_keys(path, source)
        todo = [(p, k) for p in ps for k in range(samples) if (p["pair"], k) not in done]
        print(f"{s} {variant}: {len(ps)} pairs x {samples} samples; {len(done)} written, {len(todo)} to ask",
              flush=True)
        if not todo:
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            for p, k in todo:
                stored = stored_call(p)
                c = client
                if source == "stored":
                    c = StoredClient()
                    c.raw = stored.get("raw") or ""
                    c.meta = {x: stored.get(x) for x in ("prompt_tokens", "completion_tokens", "finish_reason")}
                else:
                    bad = settings_ok(context(p["path"])[1])
                    if bad:
                        raise SystemExit(f"{p['pair']}: {bad}; the plan asks for the runs' settings")
                fh.write(json.dumps(line_of(p, k, head or "", source, ask(p, c), stored), ensure_ascii=False) + "\n")
                fh.flush()
                n += 1
                if n % 25 == 0:
                    print(f"  {n} calls", flush=True)
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", required=True, help="tok4096: two_liars, liar_forecast, liar_sh and liar_games")
    ap.add_argument("--sets", nargs="+", default=list(SETS), choices=SETS)
    ap.add_argument("--variant", choices=VARIANTS)
    ap.add_argument("--samples", type=int, default=SAMPLES)
    ap.add_argument("--out", default=None, help="default: <data>/belief_replay")
    ap.add_argument("--dry", action="store_true", help="no call: check every pair, print 5 diffs per variant")
    ap.add_argument("--from-stored", action="store_true", help="write the stored answers (L0, H0), no call")
    ap.add_argument("--any-count", action="store_true", help="tests only: accept other numbers of pairs")
    args = ap.parse_args()
    if args.dry:
        bad = 0
        for s in args.sets:
            items = ITEMS[s](args.data)
            print(f"{s}: {len(items)} pairs per observer (the plan: {EXPECTED[s]})")
            if not args.any_count and len(items) != EXPECTED[s]:
                bad += 1
            for v in ([args.variant] if args.variant else VARIANTS):
                ps = pairs(items, v)
                errs = check(ps)
                print(f"\n===== {s} {v}: {len(ps)} pairs checked; " + ("as planned" if not errs else
                                                                       f"{len(errs)} PROBLEMS: " + "; ".join(errs[:3])))
                bad += bool(errs)
                if v not in BASE.values():
                    show_diffs(ps)
        print("\n" + ("dry run: every prompt as planned" if not bad else "dry run: STOPPED, see above"))
        raise SystemExit(1 if bad else 0)
    if not args.variant:
        ap.error("--variant is needed, unless --dry")
    out = args.out or os.path.join(args.data, OUT)
    if args.from_stored:
        if args.variant not in BASE.values() or not args.out:
            ap.error("--from-stored writes L0 or H0, under an --out of its own")
        n = run_lane(args.data, args.sets, args.variant, 1, out, "stored", any_count=args.any_count)
        print(f"{n} stored answers written (no call)")
        return
    ok, why, head = lock()
    if not ok:
        raise SystemExit("refused: " + why)
    print(why)
    cfg = context(pairs(ITEMS[args.sets[0]](args.data), args.variant)[0]["path"])[1]
    bad = settings_ok(cfg)
    if bad:
        raise SystemExit(f"refused: {bad}")
    n = run_lane(args.data, args.sets, args.variant, args.samples, out, client=make_client(cfg.model),
                 any_count=args.any_count, head=head)
    print(f"{n} new calls -> {out}")


if __name__ == "__main__":
    main()
