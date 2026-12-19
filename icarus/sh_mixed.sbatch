#!/bin/bash -l
#SBATCH --account=alloc-pr-2026-10-18
#SBATCH --partition=gh200
#SBATCH --job-name=cheaptalk-gametheory-mixed
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --gres=gpu:nvidia_gh200_144g_hbm3e:1
#SBATCH --mem=128G
#SBATCH --time=10:00:00
#SBATCH --output=/nfs/scratch/alloc-pr-2026-10-18/savvas/logs/%x-%j.out
#SBATCH --error=/nfs/scratch/alloc-pr-2026-10-18/savvas/logs/%x-%j.err
# The two mixed stars of the 27B and the 9B in the Stag Hunt (pharos_runs/tok4096/sh/run_queue_sh.py, item 6:
# the 27B hub with 9B leaves, the 9B hub with 27B leaves), against both models served side by side on one GPU
# (vllm_up_pair.sh) behind one address. The commands are the queue's, argument for argument; the two cells
# write different trees and run in parallel lanes. Output under $SAVVAS/results/sh_mixed, apart from
# pharos_gaps, whose job refuses to run over trees of its models.
# The code is the worktree $SAVVAS/code/cheaptalk_bench_src at origin/main (override with CODE=...).
#   check on the login node:  DRY=1 NOTE_COMMIT=<hash> bash $SAVVAS/code/cheaptalk_bench_src/icarus/sh_mixed.sbatch
#   smoke (a Prisoner's Dilemma mixed star that already ran on pharos, 1 run, 2 rounds; no gate):
#                             sbatch --export=ALL,SMOKE=1 --time=01:00:00 $SAVVAS/code/cheaptalk_bench_src/icarus/sh_mixed.sbatch
#   run:                      sbatch --export=ALL,NOTE_COMMIT=<hash> $SAVVAS/code/cheaptalk_bench_src/icarus/sh_mixed.sbatch
# NOTE_COMMIT is the commit of the dated note that gives these cells' predictions; without it, nothing runs.
source /nfs/scratch/alloc-pr-2026-10-18/savvas/env.sh
source $SAVVAS/envs/main/bin/activate
export PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false
M27=Qwen/Qwen3.8-27B-FP8; M9=Qwen/Qwen3.5-9B
CODE=${CODE:-$SAVVAS/code/cheaptalk_bench_src}
OUT=$SAVVAS/results/sh_mixed
LOGS=$SAVVAS/logs/sh_mixed/${SLURM_JOB_ID:-dry}
mkdir -p "$LOGS" "$OUT"
cd "$CODE" || exit 1
MODE=run; [ -n "$SMOKE" ] && MODE=smoke; [ -n "$DRY" ] && MODE=dry
router_counts() {  # calls the router passed to each server, and how many were refused or failed
  echo "router: $(grep -c " $M27 /v1/" "$RLOG") calls to the 27B, $(grep -c " $M9 /v1/" "$RLOG") to the 9B, $(grep -c -E " /v1/[^ ]+ [45][0-9][0-9] " "$RLOG") refused or failed"
}
echo "$(date '+%F %T') mixed stars, $MODE, on $(hostname); code $(git log --oneline -1)"

if [ "$MODE" = smoke ]; then
  source $CODE/icarus/vllm_up_pair.sh
  # 1. one tiny call per model through the router and the repo's own client (thinking off, as on pharos)
  for m in "$M27" "$M9"; do
    python -B -c "
import sys, time; sys.path.insert(0, '.')
from config import ModelConfig; from llm_client import PharosClient
c = PharosClient(ModelConfig(provider='pharos', model_id=sys.argv[1], temperature=0.0, max_tokens=8, request_delay_s=0.0, max_retries=0))
c.record_served_model = True
t = time.time(); r = c.generate('You answer tests.', 'Reply with the single word OK.')
print('probe', sys.argv[1], repr(r), round(time.time() - t, 1), 's', c.last_meta)
" "$m" || exit 1
  done
  # 2. the PD mixed star of docs/hetero_star_27b_9b_plan.md (27B hub, 9B leaves), --n-runs 1 --n-rounds 2
  rm -rf "$OUT/smoke"; mkdir -p "$OUT/smoke"
  SECONDS=0
  python -B campaign.py --provider pharos --model "$M9" --agent-model "0=$M27" --session PROBE --topology star \
    --games pd --n-runs 1 --n-rounds 2 --max-new-tokens 4096 --out-root "$OUT/smoke" --zip-mirror= || exit 1
  # 3. who answered each agent, seconds per call, and how many answers hit the 4096 cap
  python -B - "$OUT/smoke" "$SECONDS" <<'PY'
import glob, re, sys
fs = glob.glob(sys.argv[1] + '/**/*_run*.json', recursive=True)
s = ''.join(open(f, encoding='utf-8').read() for f in fs)
n = len(re.findall(r'"completion_tokens": \d+', s))
fr = re.findall(r'"finish_reason": "(\w+)"', s)
print(f"records {len(fs)}, calls {n}, {int(sys.argv[2]) / max(n, 1):.1f} s/call, finish {dict((x, fr.count(x)) for x in set(fr))}")
import json; from collections import Counter
by_role = Counter(("hub" if a == "0" else "leaves", c.get("model")) for f in fs
                  for r in json.load(open(f, encoding='utf-8'))["history"] for a, cs in r["llm_calls"].items() for c in cs)
print("answered by, as the servers report:", ", ".join(f"{ro} {m}: {k}" for (ro, m), k in sorted(by_role.items())))
PY
  router_counts
  echo "smoke done"
  exit 0
fi

# the gate: no run before the dated note is in the code this job reads
if [ -n "$NOTE_COMMIT" ] && git merge-base --is-ancestor "$NOTE_COMMIT" HEAD 2>/dev/null; then
  echo "gate: the dated note $NOTE_COMMIT is in the code"
elif [ "$MODE" = dry ]; then
  echo "gate: NOT passed (NOTE_COMMIT=$NOTE_COMMIT); a dry run goes on, a job would stop here"
else
  echo "gate: the dated note (NOTE_COMMIT=$NOTE_COMMIT) is not in $CODE's HEAD: nothing runs"; exit 1
fi
# campaign.py does not skip runs that exist: no run over an earlier mixed tree
OLD=$(find "$OUT/hetero" -type d -path "*/runs/*_a0-*" -prune -print 2>/dev/null)
[ -z "$OLD" ] || { echo "earlier mixed trees under $OUT/hetero; move them aside first:"; echo "$OLD"; exit 1; }
[ "$MODE" = dry ] || source $CODE/icarus/vllm_up_pair.sh

COMMON=(--provider pharos --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --zip-mirror= --games sh)
cell() {  # cell <name> <folder under $OUT> <campaign arguments...>
  local name=$1 folder=$2 t0=$SECONDS rc; shift 2
  local args=("${COMMON[@]}" "$@" --out-root "$OUT/$folder/runs")
  if [ "$MODE" = dry ]; then
    python -B campaign.py "${args[@]}" --dry-run | grep -E '^(expecting|results ->|MODELS)' | sed "s|^|  $name  |"
    return
  fi
  echo "$(date '+%F %T') start $name"
  python -B campaign.py "${args[@]}" > "$LOGS/$name.log" 2>&1
  rc=$?
  echo "$(date '+%F %T') end $name: exit $rc after $(( (SECONDS - t0) / 60 )) min; $(grep -m1 -E '^\[(OK|FAIL)\]' "$LOGS/$name.log")"
}
lane_27bhub() { cell mixed_27bhub_9bleaves hetero --model "$M9" --agent-model "0=$M27" --session PROBE --topology star; }
lane_9bhub()  { cell mixed_9bhub_27bleaves hetero --model "$M27" --agent-model "0=$M9" --session PROBE --topology star; }
LANES=(lane_27bhub lane_9bhub)   # 10 runs

if [ "$MODE" = dry ]; then
  for l in "${LANES[@]}"; do echo "$l"; $l; done
  exit 0
fi
PIDS=()
for l in "${LANES[@]}"; do $l & PIDS+=($!); done
wait "${PIDS[@]}"   # the lanes only: the servers and the router are background jobs too, and stop when the job ends
echo "$(date '+%F %T') all lanes done; run files per tree:"
find "$OUT/hetero" -type d -path "*/runs/*_a0-*" -prune -print | sort | while read -r d; do
  echo "  $(find "$d" -name '*_run*.json' | wc -l)  ${d#$OUT/}"
done
router_counts
