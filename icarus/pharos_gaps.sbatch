#!/bin/bash -l
#SBATCH --account=alloc-pr-2026-10-18
#SBATCH --partition=gh200
#SBATCH --job-name=cheaptalk-gametheory
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --gres=gpu:nvidia_gh200_144g_hbm3e:1
#SBATCH --mem=128G
#SBATCH --time=30:00:00
#SBATCH --array=0-1
#SBATCH --output=/nfs/scratch/alloc-pr-2026-10-18/savvas/logs/%x-%A_%a.out
#SBATCH --error=/nfs/scratch/alloc-pr-2026-10-18/savvas/logs/%x-%A_%a.err
# The waiting 27B/9B Stag Hunt cells of docs/sh_counterparts_plan.md and the 27B's two of
# docs/sh_sources_plan.md, and the drift control (the PD PROBE star cell again), against a local vLLM server
# (vllm_up.sh). Task 0 = the 9B, task 1 = the 27B. Each task runs its cells in parallel lanes against its one
# server; cells that write the same tree share a lane. The commands are pharos_runs/tok4096/sh/run_queue_sh.py's,
# argument for argument; output under $SAVVAS/results/pharos_gaps.
# The code is the worktree $SAVVAS/code/cheaptalk_bench_src at origin/main (override with CODE=...).
#   check on the login node:  DRY=1 WHICH=27b NOTE_COMMIT=<hash> bash $SAVVAS/code/cheaptalk_bench_src/icarus/pharos_gaps.sbatch
#   run:                      sbatch --export=ALL,NOTE_COMMIT=<hash> $SAVVAS/code/cheaptalk_bench_src/icarus/pharos_gaps.sbatch
# NOTE_COMMIT is the commit of the dated note that moves these cells to ICARUS; without it in the code, nothing runs.
source /nfs/scratch/alloc-pr-2026-10-18/savvas/env.sh
source $SAVVAS/envs/main/bin/activate
export PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false
WHICHES=(9b 27b)
WHICH=${WHICH:-${WHICHES[$SLURM_ARRAY_TASK_ID]}}
case "$WHICH" in
  9b)  MODEL=Qwen/Qwen3.5-9B ;;
  27b) MODEL=Qwen/Qwen3.8-27B-FP8 ;;
  *) echo "set WHICH=9b or WHICH=27b"; exit 1 ;;
esac
CODE=${CODE:-$SAVVAS/code/cheaptalk_bench_src}
OUT=$SAVVAS/results/pharos_gaps
LOGS=$SAVVAS/logs/pharos_gaps/${SLURM_JOB_ID:-dry}_$WHICH
mkdir -p "$LOGS" "$OUT"
cd "$CODE" || exit 1
echo "$(date '+%F %T') $WHICH: $MODEL on $(hostname)${DRY:+ (DRY RUN)}; code $(git log --oneline -1)"
# the gate: no run before the dated note is in the code this job reads
if [ -n "$NOTE_COMMIT" ] && git merge-base --is-ancestor "$NOTE_COMMIT" HEAD 2>/dev/null; then
  echo "gate: the dated note $NOTE_COMMIT is in the code"
elif [ -n "$DRY" ]; then
  echo "gate: NOT passed (NOTE_COMMIT=$NOTE_COMMIT); a dry run goes on, a job would stop here"
else
  echo "gate: the dated note (NOTE_COMMIT=$NOTE_COMMIT) is not in $CODE's HEAD: nothing runs"; exit 1
fi
# campaign.py does not skip runs that exist: no run over an earlier tree of this model
OLD=$(find "$OUT" -type d -path "*/runs/${MODEL##*/}*" -prune -print 2>/dev/null)
[ -z "$OLD" ] || { echo "earlier trees of $MODEL under $OUT; move them aside first:"; echo "$OLD"; exit 1; }
[ -n "$DRY" ] || source $CODE/icarus/vllm_up.sh

COMMON=(--provider pharos --model "$MODEL" --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --zip-mirror=)
STAR=(--topology star)
CYCLE=(--topology cycle --topology-aware-comm-prompt)
CLIQUE=(--topology clique --topology-aware-comm-prompt)
LINE8=(--topology line --n-agents 8 --topology-aware-comm-prompt)
SH=(--games sh)

cell() {  # cell <name> <folder under $OUT> <campaign arguments...>
  local name=$1 folder=$2 t0=$SECONDS rc; shift 2
  local args=("${COMMON[@]}" "$@" --out-root "$OUT/$folder/runs")
  if [ -n "$DRY" ]; then
    python -B campaign.py "${args[@]}" --dry-run | grep -E '^(expecting|results ->)' | sed "s|^|  $name  |"
    return
  fi
  echo "$(date '+%F %T') start $name"
  python -B campaign.py "${args[@]}" > "$LOGS/$name.log" 2>&1
  rc=$?
  echo "$(date '+%F %T') end $name: exit $rc after $(( (SECONDS - t0) / 60 )) min; $(grep -m1 -E '^\[(OK|FAIL)\]' "$LOGS/$name.log")"
}
forecasts() {  # forecasts <session> <folder>: the three topologies of four agents
  cell "$2_${WHICH}_star"   "$2" --session "$1" "${STAR[@]}"   "${SH[@]}"
  cell "$2_${WHICH}_cycle"  "$2" --session "$1" "${CYCLE[@]}"  "${SH[@]}"
  cell "$2_${WHICH}_clique" "$2" --session "$1" "${CLIQUE[@]}" "${SH[@]}"
}
drift() { cell "drift_${WHICH}_pd_probe_star" drift --session PROBE "${STAR[@]}" --games pd; }
lane_probe() { forecasts PROBE probe; }
lane_team()  { forecasts PROBE_TEAM probe_team; }
lane_comp()  { forecasts PROBE_COMP probe_comp; }
lane_drift() { drift; }
lane_drift_baseline() {
  drift
  cell "line8_${WHICH}_baseline" line_n8 --session SRC --scenarios baseline --conditions cheap_talk "${LINE8[@]}" "${SH[@]}"
}
lane_liar() {  # MANIP and the competitive and team cell write the same tree: one after the other
  cell "line8_${WHICH}_manip" line_n8 --session MANIP --policy-agents 0 "${LINE8[@]}" "${SH[@]}"
  cell "line8_${WHICH}_comp_team" line_n8 --session B --scenarios framing_competitive framing_team --policy-agents 0 "${LINE8[@]}" "${SH[@]}"
}
lane_sources() {  # docs/sh_sources_plan.md, the 27B's line of eight
  cell "line8_${WHICH}_src_c" line_n8/src1 --session SRC --scenarios source_cc source_hc --conditions cheap_talk --source-pools pools_sh "${LINE8[@]}" "${SH[@]}"
  cell "line8_${WHICH}_src_d" line_n8/src2 --session SRC --scenarios source_cd source_hd --conditions cheap_talk --source-pools pools_sh "${LINE8[@]}" "${SH[@]}"
}
if [ "$WHICH" = 9b ]; then
  LANES=(lane_probe lane_team lane_drift)                                       # 35 runs
else
  LANES=(lane_sources lane_liar lane_probe lane_team lane_comp lane_drift_baseline)  # 90 runs
fi

if [ -n "$DRY" ]; then
  for l in "${LANES[@]}"; do echo "$l"; $l; done
  exit 0
fi
PIDS=()
for l in "${LANES[@]}"; do $l & PIDS+=($!); done
wait "${PIDS[@]}"   # the lanes only: the server is a background job too, and stops when the job ends
echo "$(date '+%F %T') all lanes done; run files per tree:"
find "$OUT" -type d -path "*/runs/${MODEL##*/}*" -prune -print | sort | while read -r d; do
  echo "  $(find "$d" -name '*_run*.json' | wc -l)  ${d#$OUT/}"
done
