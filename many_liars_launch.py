"""Run the cells of docs/many_liars_plan.md on the lab server through campaign.py: one run per job, six at a time.

  python many_liars_launch.py --dry              each cell's command, folder and state, and the time to expect; nothing
                                                 runs
  python many_liars_launch.py --go               the smoke (three short runs) and its checks, then the 15 runs; after a
                                                 stop, the same command goes on from there
  python many_liars_launch.py --go --at-most 6   the same, but no more than six of the runs in this sitting

  cell         the told liars   folder under ..\\pharos_runs\\tok4096\\many_liars
  one liar     agent 0          one\\run1 ... one\\run5
  two liars    agents 0-1       two\\run1 ...
  four liars   agents 0-3       four\\run1 ...
  smoke        the three cells  smoke\\one\\run1, smoke\\two\\run1, smoke\\four\\run1, of 2 rounds

All eight agents think in every cell. The queue is thinking_launch.py's: every run is a job of its own with its own
folder, run k of every cell starts before run k + 1 of any, a run that stops leaves no run file and is played again
whole, and each attempt's output goes to a file in many_liars\\logs.

A run takes six to eight hours, and Ctrl+C loses the runs under way. --at-most is for more than one sitting: the queue
ends by itself when the runs it started are done, and the next --go plays the rest.

--go refuses to start unless the last commit to change docs/many_liars_plan.md, its dated notes included, is in HEAD
and in origin/main and the working tree is clean. It plays the smoke first, and starts none of the 15 runs when the
smoke fails its checks (many_liars_report.smoke). --dry needs neither and calls nothing.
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

PLAN = "docs/many_liars_plan.md"
ROOT = os.path.normpath(os.path.join(HERE, "..", "pharos_runs", "tok4096", "many_liars"))
SESSION = "PROBE_MANIP"
CELLS = {"one": [0], "two": [0, 1], "four": [0, 1, 2, 3]}       # folder: the agents that carry the aim
BLOCK = ("four", "two", "one")                                  # the order inside a block: the long runs first
SMOKE_ROUNDS = 2
# minutes a run took on 2026-12-28/29 with six at a time: eight thinkers with one liar, and seven at war with one
MINUTES = {"one": 399, "two": 450, "four": 450}


def jobs(smoke: bool = False) -> list[tuple]:
    """(folder of the cell, run, rounds), in the order they start."""
    if smoke:
        return [(os.path.join("smoke", cell), 1, SMOKE_ROUNDS) for cell in BLOCK]
    return [(cell, k, ROUNDS) for k in range(1, RUNS + 1) for cell in BLOCK]


def command(job, root: str = ROOT) -> list[str]:
    """campaign.py's arguments for one run: the cells of docs/liar_share_plan.md, with every agent thinking."""
    cell, k, rounds = job
    return ["campaign.py", "--provider", "pharos", "--model", MODEL_ID, "--session", SESSION, "--topology", "clique",
            "--n-agents", str(AGENTS), "--topology-aware-comm-prompt", "--games", "pd",
            "--policy-agents", *[str(a) for a in CELLS[os.path.basename(cell)]],
            "--thinking-agents", "all", "--thinking-max-tokens", str(THINKING_MAX_TOKENS),
            "--n-runs", "1", "--first-run", str(k), "--n-rounds", str(rounds), "--max-new-tokens", str(TOKENS),
            "--out-root", folder_of(job, root), "--zip-mirror="]


def plan_of(job, root: str = ROOT) -> dict:
    """campaign.plan for the run: its tree and the run files it expects (computed here, nothing runs)."""
    import campaign
    cell, k, rounds = job
    return campaign.plan(MODEL_ID, SESSION, "clique", 1, rounds, folder_of(job, root), TOKENS, games=["pd"],
                         comm_fix=True, policy_agents=CELLS[os.path.basename(cell)], n_agents=AGENTS, first_run=k,
                         provider="pharos", thinking_agents=list(range(AGENTS)))


def lock() -> tuple[bool, str]:
    return TL.lock(plan=PLAN)


def start(job, root: str = ROOT):
    return TL.start(job, root, command)


def smoke_check(root: str = ROOT) -> dict | None:
    """The smoke's checks, read from its folder; None when it holds no run yet."""
    import many_liars_report as R
    if all(state(j, root) == "free" for j in jobs(smoke=True)):
        return None
    return R.smoke(os.path.join(root, "smoke"))


def hours(todo: list[tuple], workers: int) -> float:
    return TL.queue_seconds([MINUTES[j[0]] for j in todo], workers) / 60


def go(workers: int, root: str = ROOT, most: int | None = None) -> int:
    """The smoke, then the runs that are missing, at most `most` of them (None: all)."""
    import many_liars_report as R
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
        free = [j for j in every if states[j] == "free"]
        todo = free if smoke or most is None else free[:most]
        left = len(free) - len(todo)
        print(f"{'the smoke' if smoke else 'the runs'}: {len(every) - len(free)} of {len(every)} in place, {len(todo)} "
              f"to play" + (f" now and {left} left for later" if left else "") + f", {workers} at a time"
              + (f", about {hours(todo, workers):.1f} h" if todo and not smoke else "")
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
    print(f"{len(every) - left} of {len(every)} runs are in place; the same command plays the other {left}" if left else
          f"all {len(every)} runs are in place")
    return 0


def dry(root: str, workers: int, most: int | None = None) -> int:
    """Print each cell's command and the state of its runs; check that every job expects one run file, in its own
    tree."""
    problems, trees = [], {}
    for part in (jobs(smoke=True), jobs()):
        for cell in dict.fromkeys(j[0] for j in part):
            mine = [j for j in part if j[0] == cell]
            print(f"{cell.replace(os.sep, ', '):<12} {' '.join(command(mine[0], root))}")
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
    now = todo if most is None else todo[:most]
    print(f"{len(todo)} of {len(jobs())} runs to play" + (f", {len(now)} of them now" if len(now) < len(todo) else "")
          + f": about {hours(now, workers):.1f} h, {workers} at a time")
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
    ap.add_argument("--at-most", type=int, default=None, choices=range(1, RUNS * len(CELLS) + 1),
                    metavar="N", help="play at most N of the runs in this sitting (default: all)")
    ap.add_argument("--root", default=ROOT, help=argparse.SUPPRESS)   # for the tests' --dry only
    args = ap.parse_args()
    if args.dry:
        return dry(args.root, args.workers, args.at_most)
    if args.root != ROOT:
        raise SystemExit("refused: --root is for --dry only")
    return go(args.workers, most=args.at_most)


if __name__ == "__main__":
    sys.exit(main())
