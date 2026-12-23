"""Run the cells of docs/big_winner_plan.md on the lab server through campaign.py, one lane per call.

  python big_winner_launch.py --dry          the smoke's and the six lanes' commands and folders; nothing runs
  python big_winner_launch.py --smoke        the second smoke (cell 2, five runs of two rounds), then its checks
  python big_winner_launch.py --lane N       cell N (1-6), 5 runs of 16 rounds

  1 pd normal       PROBE                         ..\\pharos_runs\\tok4096\\big_winner\\pd\\normal\\runs
  2 pd winner       PROBE_WIN, every agent        ..\\pharos_runs\\tok4096\\big_winner\\pd\\winner\\runs
  3 pd one winner   PROBE_WIN, --policy-agents 0  ..\\pharos_runs\\tok4096\\big_winner\\pd\\one_winner\\runs
  4 pd competitive  PROBE_COMP, every agent       ..\\pharos_runs\\tok4096\\big_winner\\pd\\comp\\runs
  5 sh normal       PROBE                         ..\\pharos_runs\\tok4096\\big_winner\\sh\\normal\\runs
  6 sh winner       PROBE_WIN, every agent        ..\\pharos_runs\\tok4096\\big_winner\\sh\\winner\\runs
  second smoke      cell 2, 5 runs of 2 rounds    ..\\pharos_runs\\tok4096\\big_winner\\smoke2\\runs

The first smoke (..\\big_winner\\smoke\\runs, 1 run) failed on 2026-12-23 and stays where it is; the plan's note of that
day sets the second one.

Each cell has a folder of its own: campaign.py names its tree without the session, so cells 1, 2 and 4 (and 5
and 6) would otherwise write into one tree, with one progress file and one combined zip.

The smoke and every lane refuse to start unless the last commit to change docs/big_winner_plan.md, its dated notes
included, is an ancestor of HEAD and of origin/main and the working tree is clean, and unless their folder holds no
run file. Lanes 2, 3 and 6 (the instruction) also wait for the second smoke to pass its checks
(big_winner_report.smoke). --dry needs neither the commit nor the smoke, and calls nothing.
"""
from __future__ import annotations

import argparse
import glob
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PLAN = "docs/big_winner_plan.md"
MODEL_ID = "Qwen/Qwen3.5-122B-A10B"
ROOT = os.path.normpath(os.path.join(HERE, "..", "pharos_runs", "tok4096", "big_winner"))
RUNS, ROUNDS, TOKENS = 5, 16, 4096
# lane: (cell, game, session, policy agents, folder under the root)
LANES = {
    1: ("pd normal", "pd", "PROBE", None, ("pd", "normal")),
    2: ("pd winner", "pd", "PROBE_WIN", None, ("pd", "winner")),
    3: ("pd one winner", "pd", "PROBE_WIN", [0], ("pd", "one_winner")),
    4: ("pd competitive", "pd", "PROBE_COMP", None, ("pd", "comp")),
    5: ("sh normal", "sh", "PROBE", None, ("sh", "normal")),
    6: ("sh winner", "sh", "PROBE_WIN", None, ("sh", "winner")),
}
SMOKE = ("second smoke", "pd", "PROBE_WIN", None, ("smoke2",))
SMOKE_RUNS, SMOKE_ROUNDS = 5, 2
NEEDS_SMOKE = (2, 3, 6)


def out_root(spec, root: str = ROOT) -> str:
    return os.path.join(root, *spec[4], "runs")


def command(spec, root: str = ROOT, n_runs: int = RUNS, n_rounds: int = ROUNDS) -> list[str]:
    """campaign.py's arguments for one cell, as the earlier clique cells were run (docs/liar_share_plan.md)."""
    _, game, session, policy, _ = spec
    cmd = ["campaign.py", "--provider", "pharos", "--model", MODEL_ID, "--session", session, "--topology", "clique",
           "--n-agents", "8", "--topology-aware-comm-prompt", "--games", game]
    if policy is not None:
        cmd += ["--policy-agents", *[str(a) for a in policy]]
    return cmd + ["--n-runs", str(n_runs), "--n-rounds", str(n_rounds), "--max-new-tokens", str(TOKENS),
                  "--out-root", out_root(spec, root), "--zip-mirror="]


def plan_of(spec, root: str = ROOT, n_runs: int = RUNS, n_rounds: int = ROUNDS) -> dict:
    """campaign.plan for the cell: its tree and the run files it expects (computed here, nothing runs)."""
    import campaign
    _, game, session, policy, _ = spec
    return campaign.plan(MODEL_ID, session, "clique", n_runs, n_rounds, out_root(spec, root), TOKENS,
                         games=[game], comm_fix=True, policy_agents=policy, n_agents=8, provider="pharos")


def run_files(folder: str) -> list[str]:
    return [f for f in glob.glob(os.path.join(folder, "**", "*.json"), recursive=True)
            if not os.path.basename(f).startswith("_progress")]


def lock(repo: str = HERE) -> tuple[bool, str]:
    """(allowed, why): the last commit to change the plan (the plan itself or a dated note) must be an ancestor of
    HEAD and of origin/main, and the working tree must be clean."""
    def git(*a):
        return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)
    head = git("rev-parse", "HEAD").stdout.strip()
    commit = git("log", "-1", "--format=%H", "--", PLAN).stdout.strip()
    if not head or not commit:
        return False, f"{PLAN} is in no commit of HEAD: commit and push the plan before any run"
    for ref in ("HEAD", "origin/main"):
        if git("merge-base", "--is-ancestor", commit, ref).returncode != 0:
            return False, (f"the plan's last commit {commit[:7]} is not an ancestor of {ref} "
                           "(push it, then git fetch)")
    dirty = git("status", "--porcelain").stdout.strip()
    if dirty:
        return False, "the working tree is not clean: " + " | ".join(dirty.splitlines()[:10])
    return True, f"the plan's last commit {commit[:7]} is in HEAD {head[:7]} and in origin/main; the tree is clean"


def smoke_state(root: str = ROOT) -> tuple[bool, str]:
    """(passed, why): the second smoke's checks, read from its folder."""
    import big_winner_report as R
    folder = out_root(SMOKE, root)
    if not run_files(folder):
        return False, f"no run of the second smoke in {folder}: run --smoke first"
    s = R.smoke([folder])
    return (s["passed"], "the second smoke passes its checks" if s["passed"] else
            "the second smoke fails its checks: " + "; ".join(s["problems"]))


def dry(root: str = ROOT) -> int:
    """Print every command; check the folders are free, each lane expects 5 run files and no two share a tree."""
    problems, trees = [], {}
    for name, spec, n_runs, n_rounds in ([("smoke", SMOKE, SMOKE_RUNS, SMOKE_ROUNDS)]
                                         + [(str(k), v, RUNS, ROUNDS) for k, v in LANES.items()]):
        p = plan_of(spec, root, n_runs, n_rounds)
        held = run_files(out_root(spec, root))
        print(f"{name:>5} {spec[0]:<16} {' '.join(command(spec, root, n_runs, n_rounds))}")
        print(f"      tree {p['result_dir']}; expects {p['expected_runs']} run files; folder "
              + ("free" if not held else f"HOLDS {len(held)} run files"))
        if p["expected_runs"] != n_runs:
            problems.append(f"{name}: {p['expected_runs']} run files expected (need {n_runs})")
        if held and name != "smoke":
            problems.append(f"{name}: {out_root(spec, root)} holds {len(held)} run files")
        tree = os.path.normcase(os.path.normpath(p["result_dir"]))
        if tree in trees:
            problems.append(f"{name} and {trees[tree]} share the tree {p['result_dir']}")
        trees[tree] = name
    ok, why = lock()
    print(f"lock: {'open' if ok else 'closed'}: {why}")
    print("smoke: " + smoke_state(root)[1])
    for p in problems:
        print(f"PROBLEM: {p}")
    print("dry run: " + ("every lane as planned" if not problems else f"{len(problems)} problem(s)"))
    return 0 if not problems else 1


def launch(name: str, spec, root: str, n_runs: int, n_rounds: int) -> int:
    ok, why = lock()
    if not ok:
        raise SystemExit(f"refused: {why}")
    held = run_files(out_root(spec, root))
    if held:
        raise SystemExit(f"refused: {out_root(spec, root)} already holds {len(held)} run files (move them aside; a "
                         "killed lane is resumed by hand with campaign.py --first-run)")
    cmd = [sys.executable] + command(spec, root, n_runs, n_rounds)
    print(f"{why}\n{name}: {' '.join(cmd)}", flush=True)
    t0 = time.time()
    rc = subprocess.run(cmd, cwd=HERE).returncode
    print(f"{name}: campaign.py exit {rc} after {(time.time() - t0) / 3600:.2f} h", flush=True)
    return rc


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry", action="store_true")
    g.add_argument("--smoke", action="store_true")
    g.add_argument("--lane", type=int, choices=sorted(LANES))
    ap.add_argument("--root", default=ROOT, help=argparse.SUPPRESS)   # for the tests' --dry only
    args = ap.parse_args()
    if args.dry:
        return dry(args.root)
    if args.root != ROOT:
        raise SystemExit("refused: --root is for --dry only")
    if args.smoke:
        rc = launch("smoke", SMOKE, ROOT, SMOKE_RUNS, SMOKE_ROUNDS)
        if rc != 0:
            return rc
        import big_winner_report as R
        s = R.smoke([out_root(SMOKE)])
        R.print_smoke(s)
        return 0 if s["passed"] else 1
    if args.lane in NEEDS_SMOKE:
        ok, why = smoke_state()
        if not ok:
            raise SystemExit(f"refused: lane {args.lane} carries the instruction and {why}")
    return launch(f"lane {args.lane}", LANES[args.lane], ROOT, RUNS, ROUNDS)


if __name__ == "__main__":
    sys.exit(main())
