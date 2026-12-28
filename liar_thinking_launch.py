"""Run the cells of docs/liar_thinking_plan.md on the lab server through campaign.py: one run per job, six at a time.

  python liar_thinking_launch.py --dry   each cell's command, folder and state, and the time to expect; nothing runs
  python liar_thinking_launch.py --go    the smoke (three short runs) and its checks, then the 20 runs; after a stop,
                                         the same command goes on from there

  cell      who thinks   folder under ..\\pharos_runs\\tok4096\\liar_thinking
  1 off     nobody       off\\run1 ... off\\run5
  2 liar    agent 0      liar\\run1 ...
  3 honest  agents 1-7   honest\\run1 ...
  4 all     all eight    all\\run1 ...
  smoke     cells 2-4    smoke\\liar\\run1, smoke\\honest\\run1, smoke\\all\\run1, of 2 rounds

Agent 0 is the told liar of every cell (session PROBE_MANIP). The queue is thinking_launch.py's: every run is a job of
its own with its own folder, run k of every cell starts before run k + 1 of any, a run that stops leaves no run file and
is played again whole, and each attempt's output goes to a file in liar_thinking\\logs.

--go refuses to start unless the last commit to change docs/liar_thinking_plan.md, its dated notes included, is in HEAD
and in origin/main and the working tree is clean. It plays the smoke first, and starts none of the 20 runs when the
smoke fails its checks (liar_thinking_report.smoke). --dry needs neither and calls nothing.
"""
from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import thinking_launch as TL  # noqa: E402
from config import THINKING_MAX_TOKENS  # noqa: E402
from thinking_launch import (AGENTS, MAX_WORKERS, MODEL_ID, ROUNDS, RUNS, TOKENS, WORKERS, folder_of,  # noqa: E402
                             name_of, state)

PLAN = "docs/liar_thinking_plan.md"
ROOT = os.path.normpath(os.path.join(HERE, "..", "pharos_runs", "tok4096", "liar_thinking"))
SESSION, TOLD = "PROBE_MANIP", 0                                # agent 0 carries the aim
# folder: (cell, the agents that think)
CELLS = {
    "off": ("1 off", None),
    "liar": ("2 liar", [TOLD]),
    "honest": ("3 honest", [a for a in range(AGENTS) if a != TOLD]),
    "all": ("4 all", list(range(AGENTS))),
}
BLOCK = ("all", "honest", "liar", "off")                        # the order inside a block: the long runs first
SMOKE, SMOKE_ROUNDS = ("all", "honest", "liar"), 2              # the cells in which someone thinks
# minutes a run took on 2026-12-24/25, six at a time, with eight, one and no thinker; seven is eight's less one's share
MINUTES = {"all": 281, "honest": 258, "liar": 155, "off": 132}


def jobs(smoke: bool = False) -> list[tuple]:
    """(folder of the cell, run, rounds), in the order they start."""
    if smoke:
        return [(os.path.join("smoke", cell), 1, SMOKE_ROUNDS) for cell in SMOKE]
    return [(cell, k, ROUNDS) for k in range(1, RUNS + 1) for cell in BLOCK]


def command(job, root: str = ROOT) -> list[str]:
    """campaign.py's arguments for one run: the one-liar clique of docs/liar_share_plan.md, and who thinks."""
    cell, k, rounds = job
    thinkers = CELLS[os.path.basename(cell)][1]
    cmd = ["campaign.py", "--provider", "pharos", "--model", MODEL_ID, "--session", SESSION, "--topology", "clique",
           "--n-agents", str(AGENTS), "--topology-aware-comm-prompt", "--games", "pd", "--policy-agents", str(TOLD)]
    if thinkers:
        cmd += ["--thinking-agents", *(["all"] if len(thinkers) == AGENTS else [str(a) for a in thinkers]),
                "--thinking-max-tokens", str(THINKING_MAX_TOKENS)]
    return cmd + ["--n-runs", "1", "--first-run", str(k), "--n-rounds", str(rounds), "--max-new-tokens", str(TOKENS),
                  "--out-root", folder_of(job, root), "--zip-mirror="]


def plan_of(job, root: str = ROOT) -> dict:
    """campaign.plan for the run: its tree and the run files it expects (computed here, nothing runs)."""
    import campaign
    cell, k, rounds = job
    return campaign.plan(MODEL_ID, SESSION, "clique", 1, rounds, folder_of(job, root), TOKENS, games=["pd"],
                         comm_fix=True, policy_agents=[TOLD], n_agents=AGENTS, first_run=k, provider="pharos",
                         thinking_agents=CELLS[os.path.basename(cell)][1])


def lock() -> tuple[bool, str]:
    return TL.lock(plan=PLAN)


def start(job, root: str = ROOT):
    return TL.start(job, root, command)


def smoke_check(root: str = ROOT) -> dict | None:
    """The smoke's checks, read from its folder; None when it holds no run yet."""
    import liar_thinking_report as R
    if all(state(j, root) == "free" for j in jobs(smoke=True)):
        return None
    return R.smoke(os.path.join(root, "smoke"))


def hours(todo: list[tuple], workers: int) -> float:
    return TL.queue_seconds([MINUTES[j[0]] for j in todo], workers) / 60


def go(workers: int, root: str = ROOT) -> int:
    import liar_thinking_report as R
    ok, why = lock()
    if not ok:
        raise SystemExit(f"refused: {why}")
    print(why, flush=True)
    guard = TL.hold(root)
    if guard is None:
        raise SystemExit("refused: another queue of this experiment is running")
    states = {j: state(j, root) for j in jobs(smoke=True) + jobs()}
    bad = [f"{name_of(j)} {v}" for j, v in states.items() if v not in ("free", "done")]
    if bad:
        raise SystemExit("refused: move these folders aside first: " + "; ".join(bad))
    for smoke in (True, False):
        every = jobs(smoke)
        todo = [j for j in every if states[j] == "free"]
        print(f"{'the smoke' if smoke else 'the runs'}: {len(every) - len(todo)} of {len(every)} in place, {len(todo)} "
              f"to play, {workers} at a time" + (f", about {hours(todo, workers):.1f} h" if todo and not smoke else "")
              + ". Ctrl+C stops; the same command goes on.", flush=True)
        problems = TL.work(todo, workers, root, None if smoke else {c: 60 * m for c, m in MINUTES.items()}, begin=start)
        for p in problems:
            print(f"PROBLEM: {p}")
        if problems:
            print("run the same command again for the runs that are missing")
            return 1
        if smoke:
            s = smoke_check(root)
            R.print_smoke(s)
            if not s["passed"]:
                return 1
    print(f"all {len(every)} runs are in place")
    return 0


def dry(root: str, workers: int) -> int:
    """Print each cell's command and the state of its runs; check that every job expects one run file, in its own
    tree."""
    problems, trees = [], {}
    for part in (jobs(smoke=True), jobs()):
        for cell in dict.fromkeys(j[0] for j in part):
            mine = [j for j in part if j[0] == cell]
            label = ("smoke, " if cell.startswith("smoke") else "") + CELLS[os.path.basename(cell)][0]
            print(f"{label:<16} {' '.join(command(mine[0], root))}")
            print("      " + ", ".join(f"run {j[1]} {state(j, root)}" for j in mine))
            for j in mine:
                p, held = plan_of(j, root), state(j, root)
                tree = os.path.normcase(os.path.normpath(p["result_dir"]))
                if p["expected_runs"] != 1:
                    problems.append(f"{name_of(j)}: {p['expected_runs']} run files expected (need 1)")
                if held not in ("free", "done"):
                    problems.append(f"{name_of(j)} {held}")
                if tree in trees:
                    problems.append(f"{name_of(j)} and {trees[tree]} share the tree {p['result_dir']}")
                trees[tree] = name_of(j)
    ok, why = lock()
    print(f"lock: {'open' if ok else 'closed'}: {why}")
    s = smoke_check(root)
    print("smoke: " + ("not run yet (--go plays it first)" if s is None else "passes its checks" if s["passed"] else
                       "fails its checks: " + "; ".join(s["problems"])))
    todo = [j for j in jobs() if state(j, root) == "free"]
    print(f"{len(todo)} of {len(jobs())} runs to play: about {hours(todo, workers):.1f} h, {workers} at a time")
    for p in problems:
        print(f"PROBLEM: {p}")
    print("dry run: " + ("every job as planned" if not problems else f"{len(problems)} problem(s)"))
    return 0 if not problems else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry", action="store_true")
    g.add_argument("--go", action="store_true")
    ap.add_argument("--workers", type=int, default=WORKERS, choices=range(1, MAX_WORKERS + 1),
                    help=f"runs side by side (default {WORKERS})")
    ap.add_argument("--root", default=ROOT, help=argparse.SUPPRESS)   # for the tests' --dry only
    args = ap.parse_args()
    if args.dry:
        return dry(args.root, args.workers)
    if args.root != ROOT:
        raise SystemExit("refused: --root is for --dry only")
    return go(args.workers)


if __name__ == "__main__":
    sys.exit(main())
