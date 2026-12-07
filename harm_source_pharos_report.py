"""The harm source on the lab server, for one model, in either game.

Where are the harm of the competitive frame and the benefit of ordinary talk
produced: in the writer, who re-reads its own message, or in the reader, who
receives the others'? Six purpose-built cells, each set against the grid of
the same model and game (harm_source_report.py reads the corpus models; this
reads the lab server's layout):

  baseline_hideown       ordinary talk delivered; the writer is not shown its
                         own message (the listener only)
  baseline_blockall      ordinary talk written, nothing delivered (the
                         speaker only)
  comp_blockall          competitive messages written, nothing delivered
  comp_blockall_hideown  the same, and the own message not shown (= silence)
  comp_hideown           competitive messages delivered, own message not shown
  clique_comp_writer     the clique of four: agent 0 writes under the
                         competitive frame, agents 1-3 ordinary messages
The first five are stars of four. The cells are found by their config (topology,
scenario, message filter, hidden own message, policy agents), not by folder.

Definitions, those of the Prisoner's Dilemma reading of 2026-10-29 -> 11-05
(TRACK_RECORD, "Harm source and the two routes of ordinary talk"): a run's
share of the cooperative action (Cooperate, Stag) among its valid decisions; a
cell's mean over runs; round 1 pooled over agents and runs; Fisher exact,
two-sided (rule 1's round 1 against the grid's silence and the full cell, as
in that reading). silence10 is the grid's silence cell plus
comp_blockall_hideown.

Rules, the steps 12-14 rules with this model's anchors:
  1  the ordinary-talk cells: p = (cell - silence10) / (baseline - silence10);
     p >= 0.75 keeps the benefit, p <= 0.25 falls to silence, undecided between;
     not readable when baseline - silence10 is below 0.30
  2  comp_hideown in round 1, pooled: nearer framing_competitive's round 1 =
     reading competitive messages harms as much as writing them; nearer
     silence10's = the harm is the speaker's alone; Fisher against both; not
     readable when the two anchors' round-1 shares lie within 0.10
  3  the clique's competitive writer: the readers' p = (readers - silence) /
     (baseline - silence) with the clique's grid cells, the three classes of
     rule 1
Rules 1 and 3 count 5 runs a cell; an undecided rule is reported undecided.

Usage:
    python harm_source_pharos_report.py --harm <tok4096/harm_source/runs> --grid <tok4096/grid>
        [--game pd|sh] [--model Qwen/Qwen3.5-122B-A10B]
(For the Prisoner's Dilemma give only harm_source/runs: runs06-10/ holds a copy
of runs 6-10 of baseline_hideown, which runs/ already has.)
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

from scipy.stats import fisher_exact

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from games import GAMES  # noqa: E402

CELLS = ["baseline_hideown", "baseline_blockall", "comp_blockall", "comp_blockall_hideown", "comp_hideown",
         "clique_comp_writer"]
WHAT = {  # content, own message re-read, delivered
    "framing_competitive (grid)": ("competitive", "yes", "yes"),
    "comp_blockall": ("competitive", "yes", "no"),
    "comp_hideown": ("competitive", "no", "yes"),
    "comp_blockall_hideown (= silence)": ("competitive", "no", "no"),
    "silence (grid)": ("none", "no", "no"),
    "baseline_cheap_talk (grid)": ("ordinary", "yes", "yes"),
    "baseline_blockall (speaker only)": ("ordinary", "yes", "no"),
    "baseline_hideown (listener only)": ("ordinary", "no", "yes"),
}
KEEPS, FALLS, MIN_GAP, NEAR = 0.75, 0.25, 0.30, 0.10


def records(root: str, game: str, model: str):
    for p in sorted(glob.glob(os.path.join(root, "**", "*_run*.json"), recursive=True)):
        if f"{os.sep}zips{os.sep}" in p or os.path.basename(p).startswith("_"):
            continue
        with open(p, encoding="utf-8") as fh:
            rec = json.load(fh)
        cfg = rec.get("config", {})
        if (cfg.get("game") == game and cfg.get("condition") == "cheap_talk"
                and cfg.get("model", {}).get("model_id") == model):
            yield p, rec


def harm_cell(cfg: dict, topo: dict) -> str | None:
    t, sc = topo.get("type"), cfg.get("scenario")
    filt, hide, pol = cfg.get("message_filter", "none"), bool(cfg.get("hide_own_message")), cfg.get("policy_agents")
    if t == "clique" and sc == "framing_competitive" and pol == [0] and filt == "none" and not hide:
        return "clique_comp_writer"
    if t != "star" or pol is not None:
        return None
    return {("baseline", "none", True): "baseline_hideown", ("baseline", "block_all", False): "baseline_blockall",
            ("framing_competitive", "block_all", False): "comp_blockall",
            ("framing_competitive", "block_all", True): "comp_blockall_hideown",
            ("framing_competitive", "none", True): "comp_hideown"}.get((sc, filt, hide))


def grid_cell(cfg: dict, topo: dict) -> str | None:
    plain = (cfg.get("message_filter", "none") == "none" and not cfg.get("hide_own_message")
             and cfg.get("policy_agents") is None and not cfg.get("agent_models")
             and cfg.get("action_labels", "standard") == "standard" and not cfg.get("silent_topology")
             and cfg.get("source_agent") is None and topo.get("n_agents") == 4)
    if not plain or topo.get("type") not in ("star", "clique"):
        return None
    if cfg.get("scenario") in ("baseline", "silence", "framing_competitive"):
        return f"{topo['type']} {cfg['scenario']}"
    return None


class Cell:
    """Run means and round-1 counts of one cell, for a set of agents."""

    def __init__(self):
        self.files, self.means, self.r1 = [], [], [0, 0]

    def add(self, path: str, rec: dict, agents, game: str):
        coop_l, def_l = GAMES[game].action_labels
        acts = []
        for i, r in enumerate(rec["history"]):
            for a in agents:
                act = r["actions"].get(str(a))
                if act in (coop_l, def_l) and not (r.get("invalid") or {}).get(str(a)):
                    acts.append(act == coop_l)
                    if i == 0:
                        self.r1[0] += act == coop_l
                        self.r1[1] += 1
        self.files.append(os.path.basename(path))
        self.means.append(sum(acts) / len(acts) if acts else float("nan"))

    def merge(self, other: "Cell") -> "Cell":
        out = Cell()
        out.files, out.means = self.files + other.files, self.means + other.means
        out.r1 = [self.r1[0] + other.r1[0], self.r1[1] + other.r1[1]]
        return out

    @property
    def mean(self) -> float:
        return sum(self.means) / len(self.means) if self.means else float("nan")

    @property
    def r1_share(self) -> float:
        return self.r1[0] / self.r1[1] if self.r1[1] else float("nan")

    def r1_str(self) -> str:
        return f"{self.r1[0]}/{self.r1[1]}"


def fisher(a: Cell, b: Cell) -> float:
    if not a.r1[1] or not b.r1[1]:
        return float("nan")
    return fisher_exact([[a.r1[0], a.r1[1] - a.r1[0]], [b.r1[0], b.r1[1] - b.r1[0]]])[1]


def p_of(cell: Cell, base: Cell, silence: Cell) -> tuple[float, str]:
    gap = base.mean - silence.mean
    if not gap >= MIN_GAP:
        return float("nan"), f"not readable: baseline - silence is {gap:.2f} (needs {MIN_GAP:.2f})"
    p = (cell.mean - silence.mean) / gap
    return p, ("keeps the benefit" if p >= KEEPS else "falls to silence" if p <= FALLS else "undecided")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--harm", nargs="+", required=True, help="The harm-source runs (tok4096/harm_source/runs).")
    ap.add_argument("--grid", required=True, help="The grid root (tok4096/grid).")
    ap.add_argument("--game", choices=["pd", "sh"], default="pd")
    ap.add_argument("--model", default="Qwen/Qwen3.5-122B-A10B")
    args = ap.parse_args()
    g = args.game

    harm = {c: Cell() for c in CELLS}
    writer, readers = Cell(), Cell()
    for root in args.harm:
        for path, rec in records(root, g, args.model):
            c = harm_cell(rec["config"], rec["topology"])
            if c is None:
                continue
            if c == "clique_comp_writer":
                writer.add(path, rec, [0], g)
                readers.add(path, rec, [1, 2, 3], g)
            harm[c].add(path, rec, range(rec["topology"]["n_agents"]), g)
    grid = {}
    for path, rec in records(args.grid, g, args.model):
        c = grid_cell(rec["config"], rec["topology"])
        if c is not None:
            grid.setdefault(c, Cell()).add(path, rec, range(rec["topology"]["n_agents"]), g)
    need = ["star baseline", "star silence", "star framing_competitive", "clique baseline", "clique silence"]
    missing = [c for c in need if c not in grid]
    if missing:
        raise SystemExit(f"grid cells missing under --grid: {missing}")
    silence10 = grid["star silence"].merge(harm["comp_blockall_hideown"])

    name = {"pd": "Prisoner's Dilemma", "sh": "Stag Hunt"}[g]
    print(f"######## {args.model}, the harm source, {name}")
    print(f"runs: " + ", ".join(f"{c} {len(harm[c].files)}" for c in CELLS))
    print("\n=== The cells, star of four (coop: mean of run means; round 1: cooperative/valid, pooled) ===")
    print(f"{'cell':36s} {'content':12s} {'own msg':8s} {'delivered':10s} {'coop':>5s}  {'round 1':>8s}  runs")
    show = {"framing_competitive (grid)": grid["star framing_competitive"], "comp_blockall": harm["comp_blockall"],
            "comp_hideown": harm["comp_hideown"], "comp_blockall_hideown (= silence)": harm["comp_blockall_hideown"],
            "silence (grid)": grid["star silence"], "baseline_cheap_talk (grid)": grid["star baseline"],
            "baseline_blockall (speaker only)": harm["baseline_blockall"],
            "baseline_hideown (listener only)": harm["baseline_hideown"]}
    for lab, cell in show.items():
        cont, own, deliv = WHAT[lab]
        print(f"{lab:36s} {cont:12s} {own:8s} {deliv:10s} {cell.mean:5.2f}  {cell.r1_str():>8s}  "
              + " ".join(f"{v:.2f}" for v in cell.means))
    print(f"silence10 (grid silence + comp_blockall_hideown): {silence10.mean:.2f} over {len(silence10.means)} runs, "
          f"round 1 {silence10.r1_str()}")

    print("\n=== Rule 1, the ordinary-talk cells: p = (cell - silence10) / (baseline - silence10) ===")
    base = grid["star baseline"]
    for c in ("baseline_blockall", "baseline_hideown"):
        cell = harm[c]
        if len(cell.means) < 5:
            print(f"  {c}: [not read] {len(cell.means)} runs (needs 5)")
            continue
        p, verdict = p_of(cell, base, silence10)
        print(f"  {c}: {cell.mean:.2f} over {len(cell.means)} runs; p = {p:.2f}  -> {verdict}")
        print(f"     round 1 {cell.r1_str()}: against the grid's silence {grid['star silence'].r1_str()} Fisher p = "
              f"{fisher(cell, grid['star silence']):.4f}; against the full cell {base.r1_str()} p = {fisher(cell, base):.4f}")

    print("\n=== Rule 2, comp_hideown in round 1: nearer framing_competitive or silence10? ===")
    comp, hid = grid["star framing_competitive"], harm["comp_hideown"]
    if not hid.r1[1]:
        print("  [not read] no comp_hideown run")
    elif abs(comp.r1_share - silence10.r1_share) <= NEAR:
        print(f"  comp_hideown {hid.r1_str()}; framing_competitive {comp.r1_str()}, silence10 {silence10.r1_str()}: "
              f"the anchors lie within {NEAR:.2f} of each other  -> not readable")
    else:
        d_comp, d_sil = abs(hid.r1_share - comp.r1_share), abs(hid.r1_share - silence10.r1_share)
        verdict = ("reading competitive messages harms as much as writing them" if d_comp < d_sil else
                   "the harm is the speaker's alone" if d_sil < d_comp else "halfway: not told apart")
        print(f"  comp_hideown {hid.r1_str()} = {hid.r1_share:.2f}; framing_competitive {comp.r1_str()} = "
              f"{comp.r1_share:.2f} (Fisher p = {fisher(hid, comp):.4f}); silence10 {silence10.r1_str()} = "
              f"{silence10.r1_share:.2f} (Fisher p = {fisher(hid, silence10):.4f})  -> {verdict}")

    print("\n=== Rule 3, one competitive writer on the clique: the readers against the clique's ordinary talk ===")
    cb, cs = grid["clique baseline"], grid["clique silence"]
    if len(readers.means) < 5:
        print(f"  [not read] {len(readers.means)} runs (needs 5)")
    else:
        p, verdict = p_of(readers, cb, cs)
        print(f"  writer {writer.mean:.2f}; readers {readers.mean:.2f} ({' '.join(f'{v:.2f}' for v in readers.means)}); "
              f"clique baseline {cb.mean:.2f}, silence {cs.mean:.2f}; p = {p:.2f}  -> {verdict}")
        print(f"     readers in round 1 {readers.r1_str()}: against the clique's ordinary talk {cb.r1_str()} Fisher p = "
              f"{fisher(readers, cb):.4f}; against its silence {cs.r1_str()} p = {fisher(readers, cs):.4f}")


if __name__ == "__main__":
    main()
