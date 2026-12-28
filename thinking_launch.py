"""Run the cells of docs/thinking_plan.md on the lab server through campaign.py: one run per job, a few jobs at a time.

  python thinking_launch.py --dry      each cell's command, folder and state, and the time to expect; nothing runs
  python thinking_launch.py --smoke    the smoke: six short runs side by side, then its checks
  python thinking_launch.py --go       the 25 runs, six at a time; after a stop, the same command goes on from there

  cell        session     who thinks  folder under ..\\pharos_runs\\tok4096\\thinking
  1 off       PROBE       nobody      off\\run1 ... off\\run5
  2 on        PROBE       all eight   on\\run1 ...
  3 one       PROBE       agent 0     one\\run1 ...
  4 comp off  PROBE_COMP  nobody      comp_off\\run1 ...
  5 comp on   PROBE_COMP  all eight   comp_on\\run1 ...
  smoke       PROBE       all eight, 5 runs of 2 rounds (smoke\\on\\run1-5), and agent 0, 1 run of 2 rounds
                          (smoke\\one\\run1)

A run that thinks takes hours, so every run is a job of its own, with its own folder: campaign.py gives a tree one
progress file and one zip, which two jobs side by side would overwrite. The jobs start in blocks, run k of every cell
before run k + 1 of any, so the cells share the hours. campaign.py writes a run only when its last round is played: a
job that stops leaves no run file and is played again whole. Each attempt's output goes to a file in thinking\\logs.

--smoke and --go refuse to start unless the last commit to change docs/thinking_plan.md, its dated notes included, is
in HEAD and in origin/main and the working tree is clean. --go also waits for the smoke to pass its checks
(thinking_report.smoke). --dry needs neither and calls nothing.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from config import THINKING_MAX_TOKENS  # noqa: E402

PLAN = "docs/thinking_plan.md"
MODEL_ID = "Qwen/Qwen3.5-122B-A10B"
ROOT = os.path.normpath(os.path.join(HERE, "..", "pharos_runs", "tok4096", "thinking"))
RUNS, ROUNDS, TOKENS = 5, 16, 4096
AGENTS = 8
# folder: (cell, campaign.py's session, the agents that think)
CELLS = {
    "off": ("1 off", "PROBE", None),
    "on": ("2 on", "PROBE", list(range(AGENTS))),
    "one": ("3 one", "PROBE", [0]),
    "comp_off": ("4 comp off", "PROBE_COMP", None),
    "comp_on": ("5 comp on", "PROBE_COMP", list(range(AGENTS))),
}
BLOCK = ("on", "comp_on", "one", "off", "comp_off")             # the order inside a block: the long runs first
SMOKE_ROUNDS = 2
WORKERS, MAX_WORKERS = 6, 8                                     # six calls at a time, as on 2026-12-23
STOP_AFTER = 3                                                  # failures in a row: the server is down


def jobs(smoke: bool = False) -> list[tuple]:
    """(folder of the cell, run, rounds), in the order they start."""
    if smoke:
        return [(os.path.join("smoke", "on"), k, SMOKE_ROUNDS) for k in range(1, RUNS + 1)] + [
            (os.path.join("smoke", "one"), 1, SMOKE_ROUNDS)]
    return [(cell, k, ROUNDS) for k in range(1, RUNS + 1) for cell in BLOCK]


def name_of(job) -> str:
    return f"{job[0].replace(os.sep, ' ')} run {job[1]}"


def folder_of(job, root: str = ROOT) -> str:
    return os.path.join(root, job[0], f"run{job[1]}")


def command(job, root: str = ROOT) -> list[str]:
    """campaign.py's arguments for one run, as the earlier clique cells were run; the thinking cells add the switch."""
    cell, k, rounds = job
    _, session, thinkers = CELLS[os.path.basename(cell)]
    cmd = ["campaign.py", "--provider", "pharos", "--model", MODEL_ID, "--session", session, "--topology", "clique",
           "--n-agents", str(AGENTS), "--topology-aware-comm-prompt", "--games", "pd"]
    if thinkers:
        cmd += ["--thinking-agents", *(["all"] if len(thinkers) == AGENTS else [str(a) for a in thinkers]),
                "--thinking-max-tokens", str(THINKING_MAX_TOKENS)]
    return cmd + ["--n-runs", "1", "--first-run", str(k), "--n-rounds", str(rounds), "--max-new-tokens", str(TOKENS),
                  "--out-root", folder_of(job, root), "--zip-mirror="]


def plan_of(job, root: str = ROOT) -> dict:
    """campaign.plan for the run: its tree and the run files it expects (computed here, nothing runs)."""
    import campaign
    cell, k, rounds = job
    _, session, thinkers = CELLS[os.path.basename(cell)]
    return campaign.plan(MODEL_ID, session, "clique", 1, rounds, folder_of(job, root), TOKENS, games=["pd"],
                         comm_fix=True, n_agents=AGENTS, first_run=k, provider="pharos", thinking_agents=thinkers)


def state(job, root: str = ROOT) -> str:
    """'free' (no run file), 'done' (one whole run) or what is wrong with the folder."""
    held = [f for f in glob.glob(os.path.join(folder_of(job, root), "**", "*.json"), recursive=True)
            if not os.path.basename(f).startswith("_progress")]
    if not held:
        return "free"
    if len(held) > 1:
        return f"holds {len(held)} run files"
    try:
        with open(held[0], encoding="utf-8") as fh:
            d = json.load(fh)
        whole = len(d["history"]) == job[2] and d["run_id"] == job[1]
    except (OSError, ValueError, KeyError, TypeError):
        whole = False
    return "done" if whole else f"holds a run that is not whole: {os.path.basename(held[0])}"


def lock(repo: str = HERE, plan: str = PLAN) -> tuple[bool, str]:
    """(allowed, why): the last commit to change the plan (the plan itself or a dated note) must be an ancestor of
    HEAD and of origin/main, and the working tree must be clean."""
    def git(*a):
        return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)
    head = git("rev-parse", "HEAD").stdout.strip()
    commit = git("log", "-1", "--format=%H", "--", plan).stdout.strip()
    if not head or not commit:
        return False, f"{plan} is in no commit of HEAD: commit and push the plan before any run"
    for ref in ("HEAD", "origin/main"):
        if git("merge-base", "--is-ancestor", commit, ref).returncode != 0:
            return False, (f"the plan's last commit {commit[:7]} is not an ancestor of {ref} "
                           "(push it, then git fetch)")
    dirty = git("status", "--porcelain").stdout.strip()
    if dirty:
        return False, "the working tree is not clean: " + " | ".join(dirty.splitlines()[:10])
    return True, f"the plan's last commit {commit[:7]} is in HEAD {head[:7]} and in origin/main; the tree is clean"


def smoke_check(root: str = ROOT) -> dict | None:
    """The smoke's checks, read from its folder; None when it holds no run yet."""
    import thinking_report as R
    folder = os.path.join(root, "smoke")
    if all(state(j, root) == "free" for j in jobs(smoke=True)):
        return None
    return R.smoke(folder)


# ---------------------------------------------------------------- how long

def run_seconds(s: dict) -> dict:
    """Seconds of one sixteen-round run of each cell, from the smoke's two speeds (a call that thinks, another call)."""
    calls = 4 * ROUNDS                          # of one agent: two forecasts, the message, the action
    return {c: calls * (len(t or []) * s["s_think"] + (AGENTS - len(t or [])) * s["s_other"])
            for c, (_, _, t) in CELLS.items()}


def queue_seconds(seconds: list[float], workers: int) -> float:
    """When the last job ends, if each starts as soon as a worker is free, in this order."""
    free = [0.0] * workers
    for s in seconds:
        free.sort()
        free[0] += s
    return max(free)


# ---------------------------------------------------------------- the queue

def start(job, root: str = ROOT, make=None):
    """The job's campaign.py, its output in the logs folder, where every attempt keeps a log of its own. Returns
    (process, log file, log path). `make`: the job's arguments, when they are not this plan's (`command`)."""
    logs = os.path.join(root, "logs")
    os.makedirs(logs, exist_ok=True)
    base = os.path.join(logs, name_of(job).replace(" ", "_"))
    path, k = base + ".log", 1
    while os.path.exists(path):
        k += 1
        path = f"{base}_try{k}.log"
    fh = open(path, "w", encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    p = subprocess.Popen([sys.executable] + (make or command)(job, root), cwd=HERE, stdout=fh,
                         stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env)
    return p, fh, path


def stop(p) -> None:
    """End a job and the runner under it (campaign.py starts run_all_scenarios.py as a child)."""
    if p.poll() is None:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        else:
            p.terminate()
        p.wait()


def work(todo: list[tuple], workers: int, root: str = ROOT, expect: dict | None = None, poll: float = 1.0,
         begin=None) -> list[str]:
    """Play the jobs in order, at most `workers` at a time. `expect`: seconds per cell, for the time to go; `begin`:
    another plan's `start`. Returns what went wrong; the jobs it never started are simply left for the next call."""
    say = lambda t: print(f"[{time.strftime('%H:%M')}] {t}", flush=True)
    waiting, running, problems, in_a_row, done = list(todo), {}, [], 0, 0
    expect = dict(expect or {})
    try:
        while waiting or running:
            while waiting and len(running) < workers and in_a_row < STOP_AFTER:
                job = waiting.pop(0)
                running[job] = (*(begin or start)(job, root), time.time())
                say(f"start  {name_of(job)}")
            if not running:
                break
            time.sleep(poll)
            for job in [j for j, (p, *_) in running.items() if p.poll() is not None]:
                p, fh, path, t0 = running.pop(job)
                fh.close()
                took, got = time.time() - t0, state(job, root)
                if p.returncode == 0 and got == "done":
                    in_a_row, done = 0, done + 1
                    expect[job[0]] = took
                    togo = to_go(running, waiting, expect, workers)
                    say(f"done   {name_of(job)} in {took / 3600:.2f} h ({done} of {len(todo)}{togo})")
                else:
                    in_a_row += 1
                    problems.append(f"{name_of(job)}: exit {p.returncode}, folder {got}; see {path}")
                    say(f"FAILED {problems[-1]}")
        if waiting:
            problems.append(f"{STOP_AFTER} jobs failed in a row, so {len(waiting)} were not started: is the server up?")
    except KeyboardInterrupt:
        say("stopping: the runs under way are lost, the finished ones stay")
        problems.append(f"stopped by hand with {len(running)} runs under way and {len(waiting)} not started")
        for p, fh, *_ in running.values():
            stop(p)
            fh.close()
    return problems


def to_go(running: dict, waiting: list, expect: dict, workers: int) -> str:
    """The time left, for a line of the queue: '' until every cell still to play has a time to expect."""
    todo = list(running) + list(waiting)
    if not todo or any(j[0] not in expect for j in todo):
        return ""
    now = time.time()
    left = [max(0.0, expect[j[0]] - (now - r[3])) for j, r in running.items()] + [expect[j[0]] for j in waiting]
    return f"; about {queue_seconds(left, workers) / 3600:.1f} h to go"


def hold(root: str):
    """An open file only one queue can hold; the system frees it when the process ends. None when another holds it."""
    os.makedirs(root, exist_ok=True)
    fh = open(os.path.join(root, "queue.lock"), "a+")
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    return fh


def launch(smoke: bool, workers: int, root: str = ROOT) -> int:
    ok, why = lock()
    if not ok:
        raise SystemExit(f"refused: {why}")
    print(why, flush=True)
    expect = None
    if not smoke:
        s = smoke_check(root)
        if s is None:
            raise SystemExit("refused: no run of the smoke yet: run --smoke first")
        if not s["passed"]:
            raise SystemExit("refused: the smoke fails its checks: " + "; ".join(s["problems"]))
        expect = run_seconds(s)
    guard = hold(root)
    if guard is None:
        raise SystemExit("refused: another queue of this experiment is running")
    every = jobs(smoke)
    states = {j: state(j, root) for j in every}
    bad = [f"{name_of(j)} {v}" for j, v in states.items() if v not in ("free", "done")]
    if bad:
        raise SystemExit("refused: move these folders aside first: " + "; ".join(bad))
    todo = [j for j in every if states[j] == "free"]
    print(f"{len(every) - len(todo)} of {len(every)} runs are in place, {len(todo)} to play, {workers} at a time"
          + (f"; about {queue_seconds([expect[j[0]] for j in todo], workers) / 3600:.1f} h" if expect and todo else "")
          + ". Ctrl+C stops; the same command goes on.", flush=True)
    problems = work(todo, workers, root, expect)
    for p in problems:
        print(f"PROBLEM: {p}")
    if problems:
        print("run the same command again for the runs that are missing")
        return 1
    if smoke:
        import thinking_report as R
        s = smoke_check(root)
        R.print_smoke(s)
        print_time(s, workers)
        return 0 if s["passed"] else 1
    print(f"all {len(every)} runs are in place")
    return 0


def print_time(s: dict, workers: int) -> None:
    if s["s_think"] is None or s["s_other"] is None:
        return
    each = run_seconds(s)
    total = queue_seconds([each[j[0]] for j in jobs()], workers)
    print(f"  time to expect from the smoke's speed ({s['s_think']:.1f} s per call that thinks, {s['s_other']:.1f} s "
          "per other call): " + ", ".join(f"{CELLS[c][0]} {v / 3600:.1f} h a run" for c, v in each.items())
          + f"; all {len(jobs())} runs, {workers} at a time, about {total / 3600:.1f} h (later rounds carry more "
            "history and may take longer)")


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
                p = plan_of(j, root)
                if p["expected_runs"] != 1:
                    problems.append(f"{name_of(j)}: {p['expected_runs']} run files expected (need 1)")
                if state(j, root) not in ("free", "done"):
                    problems.append(f"{name_of(j)} {state(j, root)}")
                tree = os.path.normcase(os.path.normpath(p["result_dir"]))
                if tree in trees:
                    problems.append(f"{name_of(j)} and {trees[tree]} share the tree {p['result_dir']}")
                trees[tree] = name_of(j)
    ok, why = lock()
    print(f"lock: {'open' if ok else 'closed'}: {why}")
    s = smoke_check(root)
    print("smoke: " + ("not run yet" if s is None else "passes its checks" if s["passed"] else
                       "fails its checks: " + "; ".join(s["problems"])))
    if s is not None:
        print_time(s, workers)
    for p in problems:
        print(f"PROBLEM: {p}")
    print("dry run: " + ("every job as planned" if not problems else f"{len(problems)} problem(s)"))
    return 0 if not problems else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry", action="store_true")
    g.add_argument("--smoke", action="store_true")
    g.add_argument("--go", action="store_true")
    ap.add_argument("--workers", type=int, default=WORKERS, choices=range(1, MAX_WORKERS + 1),
                    help=f"runs side by side (default {WORKERS})")
    ap.add_argument("--root", default=ROOT, help=argparse.SUPPRESS)   # for the tests' --dry only
    args = ap.parse_args()
    if args.dry:
        return dry(args.root, args.workers)
    if args.root != ROOT:
        raise SystemExit("refused: --root is for --dry only")
    return launch(args.smoke, args.workers)


if __name__ == "__main__":
    sys.exit(main())
