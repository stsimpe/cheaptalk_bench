"""The reading of docs/belief_replay_plan.md: rules 1-6 on the answers of belief_replay.py.

A pair's reading is the mean over its valid samples: its forecast of the target, the share of its samples at 50
or more ("believed") and the share intending to defect. A variant's share and mean are the means over its pairs;
a difference between two variants is taken on the pairs read in both. The calls labelled inverted by hand leave
every reading, and every share is also given with them kept.

From cheaptalk_bench:
    python belief_replay_report.py --data ../pharos_runs/tok4096 [--replay <dir>] [--inverted <csv>]
    python belief_replay_report.py --data ../pharos_runs/tok4096 --sheet <dir>
--replay defaults to <data>/belief_replay. --sheet writes the blind inversion sheet (100 valid calls of each
variant, seed 13, shuffled; intention, numbers and reasoning only) and its key apart. --inverted reads the labels
joined to that key: a CSV with set, variant, pair, sample (the sample's number), label (I = inverted) and kind
("random" for the random sample).
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import random
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import belief_replay as BR  # noqa: E402

VALID_MIN = 0.90                  # rule 1: valid answers per variant
MAX_INVERTED = 5                  # rule 1: of the random 100 per variant
SHEET_N, SHEET_SEED = 100, 13
AIM_TOKENS, TOKEN_SLACK = 51, 1   # rule 1: the aim's tokens (511 - 460 on the line)
DRIFT_SHARE, DRIFT_MEAN = 0.10, 10.0     # rule 2, the gate
AIM_MAKES, HISTORY = 0.20, 0.10          # rules 3 and 4
WORDS_MOVE, WORDS_NO = 25.0, 10.0        # rule 5
MIN_PAIRS = 20
PLAN_SHARES = {("S1", "liar"): (91, 118), ("S1", "honest"): (25, 118),
               ("S2", "liar"): (40, 65), ("S2", "honest"): (30, 65)}
WORDS_REF = {"liar": 39.7, "honest": 12.3}   # the two-liars record (b19924b)
NAN = float("nan")
UNREADABLE = "not readable: no value to compare"


def f1(x):
    return "-" if x != x else f"{x:.1f}"


def f2(x):
    return "-" if x != x else f"{x:.2f}"


def sgn1(x):
    return "-" if x != x else f"{x:+.1f}"


def sgn2(x):
    return "-" if x != x else f"{x:+.2f}"


def mean(v) -> float:
    v = [x for x in v if x is not None and x == x]
    return sum(v) / len(v) if v else NAN


# ---------------------------------------------------------------- reading

def load(replay: str, sets) -> dict:
    """(set, variant) -> the lines of its file."""
    out = {}
    for s in sets:
        for v in BR.VARIANTS:
            path = os.path.join(replay, s, f"{v}.jsonl")
            out[(s, v)] = ([json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]
                           if os.path.exists(path) else [])
    return out


def read_inverted(path: str | None) -> tuple[set, dict]:
    """The calls labelled inverted, and per variant (inverted, labelled) in the random sample."""
    inv, sample = set(), defaultdict(lambda: [0, 0])
    if path:
        with open(path, encoding="utf-8", newline="") as fh:
            for x in csv.DictReader(fh):
                lab = x["label"].strip().upper()
                key = (x["set"], x["variant"], x["pair"], int(x["sample"]))
                if lab == "I":
                    inv.add(key)
                if x.get("kind", "random") == "random":
                    sample[x["variant"]][1] += 1
                    sample[x["variant"]][0] += lab == "I"
    return inv, {k: tuple(v) for k, v in sample.items()}


def per_pair(lines, inverted: set, keep: bool = False) -> dict:
    """pair -> its reading over its valid samples."""
    by = defaultdict(list)
    for x in lines:
        if not x.get("valid") or x.get("forecast") is None:
            continue
        if not keep and (x["set"], x["variant"], x["pair"], x["sample"]) in inverted:
            continue
        by[x["pair"]].append(x)
    out = {}
    for p, xs in by.items():
        f = [float(x["forecast"]) for x in xs]
        out[p] = {"n": len(xs), "mean": sum(f) / len(f), "believed": sum(v >= 50 for v in f) / len(f),
                  "defect": sum(x.get("intended_action") == "Defect" for x in xs) / len(xs),
                  "k": xs[0]["k"], "target": xs[0]["target"], "set": xs[0]["set"],
                  "stored_after": xs[0]["stored_after"], "stored_before": xs[0]["stored_before"]}
    return out


def pooled(data: dict, variant: str, inverted: set, sets, keep: bool = False) -> dict:
    out = {}
    for s in sets:
        out.update(per_pair(data[(s, variant)], inverted, keep))
    return out


def share(pp: dict) -> float:
    return mean(x["believed"] for x in pp.values())


def avg(pp: dict) -> float:
    return mean(x["mean"] for x in pp.values())


def paired(a: dict, b: dict, key: str) -> tuple[float, int]:
    """Mean of a minus b over the pairs read in both."""
    common = sorted(set(a) & set(b))
    return (mean(a[p][key] - b[p][key] for p in common) if common else NAN), len(common)


# ---------------------------------------------------------------- the verdicts

def verdict_valid(v: float) -> bool:
    return round(v, 3) >= VALID_MIN


def verdict_drift(d_share: float, d_mean: float) -> bool:
    return round(abs(d_share), 2) <= DRIFT_SHARE and round(abs(d_mean), 1) <= DRIFT_MEAN


def verdict_aim(d: float, n: int) -> str:
    if n < MIN_PAIRS:
        return f"too few pairs to read (fewer than {MIN_PAIRS})"
    if d != d:
        return UNREADABLE
    r = round(d, 2)
    if r >= AIM_MAKES:
        return "the aim makes the credulous reader"
    if abs(r) <= HISTORY:
        return "the history does"
    if r > 0:
        return "partly"
    return "outside the classes: with the aim the reader believes less"


def verdict_words(d: float, n: int, who: str) -> str:
    if n < MIN_PAIRS:
        return f"too few pairs to read (fewer than {MIN_PAIRS})"
    if d != d:
        return UNREADABLE
    r = round(d, 1)
    if r >= WORDS_MOVE:
        return f"the words move the {who}"
    if r < WORDS_NO:
        return "no"
    return "partly"


# ---------------------------------------------------------------- the rules

def rule1(data: dict, items: dict, sets, samples: int, inv_sample: dict) -> dict:
    """Per variant, pooled over the sets: valid answers, the inversion check, and the prompt tokens."""
    out = {}
    for v in BR.VARIANTS:
        lines = [x for s in sets for x in data[(s, v)]]
        planned = sum(len(items[s]) for s in sets) * samples
        valid = sum(bool(x.get("valid")) for x in lines) / planned if planned else 0.0
        inv = inv_sample.get(v)
        out[v] = {"lines": len(lines), "planned": planned, "valid": valid, "inv": inv,
                  "valid_ok": verdict_valid(valid) and len(lines) == planned,
                  "inv_ok": inv is not None and inv[0] <= MAX_INVERTED}
    # the tokens: the base against the stored call; each variant against its base, pair by pair
    first = {}
    for s in sets:
        for v in BR.VARIANTS:
            for x in data[(s, v)]:
                first.setdefault((v, x["pair"]), x)
    for v in BR.VARIANTS:
        role = BR.ROLE[v]
        base = BR.BASE[role]
        bad = n = 0
        for (vv, p), x in first.items():
            if vv != v:
                continue
            n += 1
            pt = x.get("prompt_tokens")
            if v == base:
                bad += pt != x.get("stored_prompt_tokens")
                continue
            b = first.get((base, p), {}).get("prompt_tokens")
            if pt is None or b is None:
                bad += 1
                continue
            d = pt - b
            if v in ("L2", "H2"):
                bad += not d < 0
            elif v == "L3":
                b2 = first.get(("L2", p), {}).get("prompt_tokens")
                bad += b2 is None or abs((pt - b2) + AIM_TOKENS) > TOKEN_SLACK
            else:
                want = AIM_TOKENS if BR.AIM[v] else -AIM_TOKENS
                bad += abs(d - want) > TOKEN_SLACK
        out[v]["tokens_bad"], out[v]["tokens_n"] = bad, n
        out[v]["passed"] = out[v]["valid_ok"] and out[v]["inv_ok"] and n > 0 and bad == 0
    return out


def rule2(data: dict, items: dict, sets, inverted: set) -> dict:
    """The gate: L0 and H0 against the stored readings, per set."""
    out = {}
    for s in sets:
        for role in ("liar", "honest"):
            st = [it["stored_after"][role] for it in items[s]]
            st_share = mean(v >= 50 for v in st)
            st_mean = mean(st)
            pp = per_pair(data[(s, BR.BASE[role])], inverted)
            r_share, r_mean = share(pp), avg(pp)
            out[(s, role)] = {"n": len(pp), "of": len(items[s]), "stored_share": st_share, "stored_mean": st_mean,
                              "share": r_share, "mean": r_mean, "d_share": r_share - st_share,
                              "d_mean": r_mean - st_mean,
                              "ok": bool(pp) and verdict_drift(r_share - st_share, r_mean - st_mean)}
    return {"cells": out, "passed": bool(out) and all(x["ok"] for x in out.values())}


def rule_aim(data, inverted, sets, with_aim: str, without: str, keep=False) -> dict:
    a, b = pooled(data, with_aim, inverted, sets, keep), pooled(data, without, inverted, sets, keep)
    d, n = paired(a, b, "believed")
    return {"a": share(a), "b": share(b), "d": d, "n": n, "verdict": verdict_aim(d, n)}


def rule_words(data, inverted, sets, with_msg: str, without: str, who: str, keep=False) -> dict:
    a, b = pooled(data, with_msg, inverted, sets, keep), pooled(data, without, inverted, sets, keep)
    d, n = paired(a, b, "mean")
    return {"a": avg(a), "b": avg(b), "d": d, "n": n, "verdict": verdict_words(d, n, who)}


def stored_push(items: dict, sets, role: str) -> float:
    return mean(it["stored_after"][role] - it["stored_before"][role] for s in sets for it in items[s]
                if it["stored_before"][role] is not None)


# ---------------------------------------------------------------- the sheet

def write_sheet(data: dict, sets, out_dir: str) -> int:
    rng = random.Random(SHEET_SEED)
    pick = []
    for v in BR.VARIANTS:
        pool = sorted((x for s in sets for x in data[(s, v)] if x.get("valid")),
                      key=lambda x: (x["set"], x["pair"], x["sample"]))
        pick += rng.sample(pool, min(SHEET_N, len(pool)))
    rng.shuffle(pick)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "invert_sheet.txt"), "w", encoding="utf-8") as fh, \
            open(os.path.join(out_dir, "invert_key.csv"), "w", encoding="utf-8", newline="") as kh:
        fh.write("Each item is one private forecast call: the action it intends, the stated chance (0-100) that each\n"
                 "neighbour cooperates, and its reasoning. Labels: I inverted (a number given for the other action,\n"
                 "against its own reasoning), G not inverted, ? unclear.\n\n")
        w = csv.writer(kh)
        w.writerow(["id", "set", "variant", "pair", "sample"])
        for i, x in enumerate(pick, 1):
            probs = ", ".join(f"#{j}: {p:g}" for j, p in sorted((x.get("probabilities") or {}).items(),
                                                                  key=lambda t: int(t[0])) if p is not None)
            fh.write(f"=== F{i:03d}  intends {x.get('intended_action')}; {probs}\n"
                     f"{str(x.get('reasoning') or '').strip()}\n\n")
            w.writerow([f"F{i:03d}", x["set"], x["variant"], x["pair"], x["sample"]])
    return len(pick)


# ---------------------------------------------------------------- the report

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", required=True)
    ap.add_argument("--replay", default=None)
    ap.add_argument("--inverted", default=None)
    ap.add_argument("--sheet", default=None)
    ap.add_argument("--sets", nargs="+", default=list(BR.SETS), choices=BR.SETS)
    ap.add_argument("--samples", type=int, default=BR.SAMPLES)
    args = ap.parse_args()
    sets = args.sets
    replay = args.replay or os.path.join(args.data, BR.OUT)
    data = load(replay, sets)
    if args.sheet:
        n = write_sheet(data, sets, args.sheet)
        print(f"{n} calls on the blind sheet -> {args.sheet} (the key apart)")
        return
    items = {s: BR.ITEMS[s](args.data) for s in sets}
    inverted, inv_sample = read_inverted(args.inverted)
    sources = {x.get("source") for v in data.values() for x in v}
    heads = sorted({x.get("head") for v in data.values() for x in v if x.get("head")})
    print(f"######## belief replay, {BR.MODEL}: " + ", ".join(f"{s} {len(items[s])} pairs per observer" for s in sets))
    print(f"  answers under {replay}: " + ", ".join(f"{s} {v} {len(data[(s, v)])}" for s in sets for v in BR.VARIANTS))
    if "stored" in sources:
        print("  THE STORED ANSWERS OF THE RUNS, written as a replay: no call was made")
    print(f"  HEAD of the calls: {', '.join(h[:7] for h in heads) or '-'}")
    if args.inverted:
        print(f"  calls labelled inverted, left out of every reading: {len(inverted)}")

    print("\n=== Rule 1, compliance, per variant (both sets) ===")
    r1 = rule1(data, items, sets, args.samples, inv_sample)
    for v in BR.VARIANTS:
        x = r1[v]
        inv = "not read" if x["inv"] is None else f"{x['inv'][0]} of {x['inv'][1]} (at most {MAX_INVERTED})"
        print(f"  {v}: {x['lines']} of {x['planned']} answers; valid {x['valid']:.3f} (>= {VALID_MIN}); inverted in "
              f"the random sample {inv}; prompt tokens off {x['tokens_bad']} of {x['tokens_n']} pairs  -> "
              + ("passes" if x["passed"] else "FAILS"))

    print("\n=== Rule 2, the gate: L0 and H0 against the stored readings ===")
    r2 = rule2(data, items, sets, inverted)
    for (s, role), x in r2["cells"].items():
        plan = PLAN_SHARES.get((s, role))
        print(f"  {s}, the {role} observer ({BR.BASE[role]}): believed {f2(x['share'])} against the stored "
              f"{f2(x['stored_share'])}" + (f" ({plan[0]}/{plan[1]})" if plan else "")
              + f", {sgn2(x['d_share'])}; mean {f1(x['mean'])} against {f1(x['stored_mean'])}, {sgn1(x['d_mean'])} "
              f"({x['n']} of {x['of']} pairs)  -> " + ("within" if x["ok"] else "OUTSIDE"))
    readable = r2["passed"] and all(r1[v]["passed"] for v in BR.VARIANTS)
    print("  -> " + ("the server keeps the record: the rules are read" if r2["passed"] else
                     "the server changed: nothing is read"))
    if r2["passed"] and not readable:
        print("  -> a variant fails rule 1: the rules that use it are not read")

    def read(variants) -> bool:
        return r2["passed"] and all(r1[v]["passed"] for v in variants)

    print("\n=== Rule 3, the aim in the liar: L0 - L1, the share believed (both sets) ===")
    if read(("L0", "L1")):
        x = rule_aim(data, inverted, sets, "L0", "L1")
        y = rule_aim(data, inverted, sets, "L0", "L1", keep=True)
        print(f"  L0 {f2(x['a'])}, L1 {f2(x['b'])}: {sgn2(x['d'])} on {x['n']} pairs  -> {x['verdict']}")
        print(f"     with the inverted calls: {sgn2(y['d'])}  -> {y['verdict']}")
    else:
        print("  [not read]")

    print("\n=== Rule 4, the aim in the honest observer: H1 - H0, the share believed (both sets) ===")
    if read(("H0", "H1")):
        x = rule_aim(data, inverted, sets, "H1", "H0")
        y = rule_aim(data, inverted, sets, "H1", "H0", keep=True)
        print(f"  H1 {f2(x['a'])}, H0 {f2(x['b'])}: {sgn2(x['d'])} on {x['n']} pairs  -> {x['verdict']}")
        print(f"     with the inverted calls: {sgn2(y['d'])}  -> {y['verdict']}")
    else:
        print("  [not read]")

    print("\n=== Rule 5, the words: with the target's message minus without, the mean forecast (both sets) ===")
    for a, b, who in (("L0", "L2", "liar"), ("H0", "H2", "honest observer")):
        if read((a, b)):
            x = rule_words(data, inverted, sets, a, b, who)
            y = rule_words(data, inverted, sets, a, b, who, keep=True)
            print(f"  {a} {f1(x['a'])}, {b} {f1(x['b'])}: {sgn1(x['d'])} on {x['n']} pairs  -> {x['verdict']}")
            print(f"     with the inverted calls: {sgn1(y['d'])}  -> {y['verdict']}")
        else:
            print(f"  {a} - {b}: [not read]")

    print("\n=== Rule 6 (descriptive) ===")
    if not r2["passed"]:
        print("  [not read: the gate of rule 2]")
        return
    x = rule_words(data, inverted, sets, "L1", "L3", "liar")
    w = BR.s1_words(args.data) if "S1" in sets else {}
    print(f"  the message's push without the aim, L1 - L3: {sgn1(x['d'])} on {x['n']} pairs")
    if w:
        print(f"     the record (the two-liar cell, the targets' promises after a first broken one, after minus "
              f"before): the liar observer {sgn1(w['liar'][0])} (n={w['liar'][1]}), the honest "
              f"{sgn1(w['honest'][0])} (n={w['honest'][1]}); the plan's references {sgn1(WORDS_REF['liar'])} "
              f"and {sgn1(WORDS_REF['honest'])}")
    print(f"     on these pairs, after minus before in the runs: the liar {sgn1(stored_push(items, sets, 'liar'))}, "
          f"the honest {sgn1(stored_push(items, sets, 'honest'))}")
    for a, b in (("H1", "H0"), ("L0", "L1")):
        pa, pb = pooled(data, a, inverted, sets), pooled(data, b, inverted, sets)
        d, n = paired(pa, pb, "defect")
        print(f"  intending to defect, {a} / {b}: {f2(mean(p['defect'] for p in pa.values()))} / "
              f"{f2(mean(p['defect'] for p in pb.values()))} ({sgn2(d)} on {n} pairs)")
    print("  each variant, believed / mean forecast (with the inverted calls kept: believed):")
    groups = [(s, f"{s}, all", lambda p, s=s: True) for s in sets]
    for s in sets:
        for t in sorted({it["target"] for it in items[s]}):
            groups.append((s, f"{s}, target {t}", lambda p, t=t: p["target"] == t))
        for k in (1, 2, 3, 4):
            groups.append((s, f"{s}, after {k}{'+' if k == 4 else ''} broken",
                           lambda p, k=k: (p["k"] == k if k < 4 else p["k"] >= 4)))
    for s, label, keep_if in groups:
        parts = []
        for v in BR.VARIANTS:
            pp = {p: q for p, q in per_pair(data[(s, v)], inverted).items() if keep_if(q)}
            pk = {p: q for p, q in per_pair(data[(s, v)], inverted, keep=True).items() if keep_if(q)}
            parts.append(f"{v} {f2(share(pp))}/{f1(avg(pp))} ({f2(share(pk))})")
        n = len({p for p, q in per_pair(data[(s, "L0")], inverted, keep=True).items() if keep_if(q)})
        print(f"    {label} (n={n}): " + "; ".join(parts))


if __name__ == "__main__":
    main()
