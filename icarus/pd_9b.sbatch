#!/bin/bash -l
#SBATCH --account=alloc-pr-2026-10-18
#SBATCH --partition=gh200
#SBATCH --job-name=cheaptalk-gametheory-pd9b
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --gres=gpu:nvidia_gh200_144g_hbm3e:1
#SBATCH --mem=128G
#SBATCH --time=10:00:00
#SBATCH --output=/nfs/scratch/alloc-pr-2026-10-18/savvas/logs/%x-%j.out
#SBATCH --error=/nfs/scratch/alloc-pr-2026-10-18/savvas/logs/%x-%j.err
# Two Prisoner's Dilemma plans that waited for the 9B on the lab server, run on ICARUS against the 27B and the
# 9B served side by side on one GPU (vllm_up_pair.sh) behind one address:
#  - docs/hetero_star_9b_dose_plan.md: the 27B star with one or two 9B leaves, and its three references in the
#    same job (the 27B alone, the 27B hub with three 9B leaves, the 9B alone);
#  - docs/line_n8_plan.md: the 9B's line of eight (the natural line, four scripted sources, three LLM sources).
# The commands are the plans', argument for argument, but for the model ids and the output roots; the cells run
# in parallel lanes, cells that write the same tree in one lane. Output under $SAVVAS/results/pd_9b.
# The code is the worktree $SAVVAS/code/cheaptalk_bench_src at origin/main (override with CODE=...).
#   check on the login node:  DRY=1 NOTE_COMMIT=<hash> bash $SAVVAS/code/cheaptalk_bench_src/icarus/pd_9b.sbatch
#   smoke (the plans' smoke runs and their checks):
#                             sbatch --export=ALL,SMOKE=1,NOTE_COMMIT=<hash> --time=01:30:00 $SAVVAS/code/cheaptalk_bench_src/icarus/pd_9b.sbatch
#   run:                      sbatch --export=ALL,NOTE_COMMIT=<hash> $SAVVAS/code/cheaptalk_bench_src/icarus/pd_9b.sbatch
#   or chained after a smoke: sbatch --dependency=afterok:<smoke job> --export=ALL,NOTE_COMMIT=<hash> ...
# NOTE_COMMIT is the commit of the two dated notes that move these runs to ICARUS; without it, nothing runs,
# the smoke included. Nor does the run start unless the smoke in $OUT/smoke passed: the job reads the smoke's
# checks again from its records (the smoke gate below; the note of 2026-12-22 in docs/line_n8_plan.md).
source /nfs/scratch/alloc-pr-2026-10-18/savvas/env.sh
source $SAVVAS/envs/main/bin/activate
export PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false
M27=Qwen/Qwen3.8-27B-FP8; M9=Qwen/Qwen3.5-9B
CODE=${CODE:-$SAVVAS/code/cheaptalk_bench_src}
OUT=$SAVVAS/results/pd_9b
LOGS=$SAVVAS/logs/pd_9b/${SLURM_JOB_ID:-dry}
mkdir -p "$LOGS" "$OUT"
cd "$CODE" || exit 1
MODE=run; [ -n "$SMOKE" ] && MODE=smoke; [ -n "$DRY" ] && MODE=dry
router_counts() {  # calls the router passed to each server, and how many were refused or failed
  echo "router: $(grep -c " $M27 /v1/" "$RLOG") calls to the 27B, $(grep -c " $M9 /v1/" "$RLOG") to the 9B, $(grep -c -E " /v1/[^ ]+ [45][0-9][0-9] " "$RLOG") refused or failed"
}
echo "$(date '+%F %T') the dose stars and the 9B's line of eight, $MODE, on $(hostname); code $(git log --oneline -1)"

# the gate: nothing runs, not even the smoke, before the dated notes are in the code this job reads
if [ -n "$NOTE_COMMIT" ] && git merge-base --is-ancestor "$NOTE_COMMIT" HEAD 2>/dev/null; then
  echo "gate: the dated notes $NOTE_COMMIT are in the code"
elif [ "$MODE" = dry ]; then
  echo "gate: NOT passed (NOTE_COMMIT=$NOTE_COMMIT); a dry run goes on, a job would stop here"
else
  echo "gate: the dated notes (NOTE_COMMIT=$NOTE_COMMIT) are not in $CODE's HEAD: nothing runs"; exit 1
fi

COMMON=(--provider pharos --n-runs 5 --n-rounds 16 --max-new-tokens 4096 --zip-mirror=)
PROBE_STAR=(--session PROBE --topology star --games pd)
LINE8=(--topology line --n-agents 8 --topology-aware-comm-prompt --games pd)
SRC=(--session SRC --conditions cheap_talk --source-pools pools)

if [ "$MODE" = smoke ]; then
  source $CODE/icarus/vllm_up_pair.sh
  # 1. one tiny call per model through the router and the repo's own client (thinking off, as on the lab server)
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
  # 2. the plans' smoke runs, one after another: each 1 run of 2 rounds
  SM=$OUT/smoke; rm -rf "$SM"; mkdir -p "$SM"
  S=(--provider pharos --n-runs 1 --n-rounds 2 --max-new-tokens 4096 --zip-mirror=)
  smoke() {  # smoke <name> <campaign arguments...>
    local name=$1 t0=$SECONDS rc; shift
    python -B campaign.py "${S[@]}" "$@" > "$LOGS/smoke_$name.log" 2>&1
    rc=$?
    echo "$(date '+%F %T') smoke $name: exit $rc after $((SECONDS - t0)) s; $(grep -m1 -E '^\[(OK|FAIL)\]' "$LOGS/smoke_$name.log")"
  }
  smoke dose_star1 --model "$M27" --agent-model "3=$M9" "${PROBE_STAR[@]}" --out-root "$SM/hetero_9b_dose/runs"
  smoke dose_star2 --model "$M27" --agent-model "2=$M9" --agent-model "3=$M9" "${PROBE_STAR[@]}" --out-root "$SM/hetero_9b_dose/runs"
  smoke line8_src  --model "$M9" "${SRC[@]}" "${LINE8[@]}" --out-root "$SM/line_n8/src/runs"
  smoke line8_b    --model "$M9" --session B --scenarios framing_competitive framing_team --policy-agents 0 "${LINE8[@]}" --out-root "$SM/line_n8/llm/runs"
  smoke line8_manip --model "$M9" --session MANIP --policy-agents 0 "${LINE8[@]}" --out-root "$SM/line_n8/llm/runs"
  # 3. the plans' smoke checks (1-4 by the checker, 5 by verify_prompts.py)
  python -B icarus/smoke_check_pd9b.py "$SM" "$CODE"
  python -B verify_prompts.py "$SM/hetero_9b_dose/runs" "$SM/line_n8/src/runs" "$SM/line_n8/llm/runs" 2>&1 | tail -n 15
  router_counts
  echo "smoke done"
  exit 0
fi

# campaign.py does not skip runs that exist: no run over an earlier tree of this job (the smoke's aside)
OLD=$(find "$OUT" -path "$OUT/smoke" -prune -o -type d -path "*/runs/*" -prune -print 2>/dev/null)
[ -z "$OLD" ] || { echo "earlier trees under $OUT; move them aside first:"; echo "$OLD"; exit 1; }

# the smoke gate: no run unless the smoke in $OUT/smoke passed the plans' checks 1-5, read again here from the
# smoke's records (a smoke job ends with exit 0 whatever its checks say, so a run chained after it with
# --dependency=afterok would otherwise start on a smoke that failed)
smoke_gate() {
  local c v
  [ -d "$OUT/smoke" ] || { echo "smoke gate: no smoke in $OUT/smoke"; return 1; }
  c=$(python -B icarus/smoke_check_pd9b.py "$OUT/smoke" "$CODE" 2>&1 | tee "$LOGS/smoke_gate_checks.log" | grep -m1 '^checks 1-4:')
  v=$(python -B verify_prompts.py "$OUT/smoke/hetero_9b_dose/runs" "$OUT/smoke/line_n8/src/runs" "$OUT/smoke/line_n8/llm/runs" 2>&1 \
      | tee "$LOGS/smoke_gate_verify.log" | grep -m1 'runs with a problem:')
  echo "smoke gate: ${c:-no verdict from the checker}; verify_prompts: ${v:-no verdict}"
  [[ "$c" == "checks 1-4: pass"* && "$v" == "10 runs, "*"runs with a problem: 0" ]]
}
if smoke_gate; then
  echo "smoke gate: passed (logs $LOGS/smoke_gate_*.log)"
elif [ "$MODE" = dry ]; then
  echo "smoke gate: NOT passed; a dry run goes on, a job would stop here"
else
  echo "smoke gate: the smoke in $OUT/smoke did not pass (logs $LOGS/smoke_gate_*.log): nothing runs"; exit 1
fi
[ "$MODE" = dry ] || source $CODE/icarus/vllm_up_pair.sh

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
# docs/hetero_star_9b_dose_plan.md: the two stars, and the three references (the note of 2026-12-19)
lane_star1() { cell dose_star1 hetero_9b_dose --model "$M27" --agent-model "3=$M9" "${PROBE_STAR[@]}"; }
lane_star2() { cell dose_star2 hetero_9b_dose --model "$M27" --agent-model "2=$M9" --agent-model "3=$M9" "${PROBE_STAR[@]}"; }
lane_home()  { cell ref_27b_alone hetero_9b_dose/refs --model "$M27" "${PROBE_STAR[@]}"; }
lane_three() { cell ref_27b_hub_three_9b hetero_9b_dose/refs --model "$M9" --agent-model "0=$M27" "${PROBE_STAR[@]}"; }
lane_nine()  { cell ref_9b_alone hetero_9b_dose/refs --model "$M9" "${PROBE_STAR[@]}"; }
# docs/line_n8_plan.md: the 9B's three lanes; the llm lane runs session B, then MANIP (one tree)
lane_src1()  { cell line8_9b_src1 line_n8/src1 --model "$M9" "${SRC[@]}" --scenarios baseline source_cc source_hc "${LINE8[@]}"; }
lane_src2()  { cell line8_9b_src2 line_n8/src2 --model "$M9" "${SRC[@]}" --scenarios source_cd source_hd "${LINE8[@]}"; }
lane_llm() {
  cell line8_9b_b line_n8/llm --model "$M9" --session B --scenarios framing_competitive framing_team --policy-agents 0 "${LINE8[@]}"
  cell line8_9b_manip line_n8/llm --model "$M9" --session MANIP --policy-agents 0 "${LINE8[@]}"
}
LANES=(lane_star1 lane_star2 lane_home lane_three lane_nine lane_src1 lane_src2 lane_llm)   # 25 + 40 runs

if [ "$MODE" = dry ]; then
  for l in "${LANES[@]}"; do echo "$l"; $l; done
  exit 0
fi
PIDS=()
for l in "${LANES[@]}"; do $l & PIDS+=($!); done
wait "${PIDS[@]}"   # the lanes only: the servers and the router are background jobs too, and stop when the job ends
echo "$(date '+%F %T') all lanes done; run files per tree:"
find "$OUT" -path "$OUT/smoke" -prune -o -type d -path "*/runs/*" -prune -print | sort | while read -r d; do
  echo "  $(find "$d" -name '*_run*.json' -not -path '*/zips/*' | wc -l)  ${d#$OUT/}"
done
router_counts
