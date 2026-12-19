#!/bin/bash -l
#SBATCH --account=alloc-pr-2026-10-18
#SBATCH --partition=gh200
#SBATCH --job-name=cheaptalk-vllm-smoke
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --gres=gpu:nvidia_gh200_144g_hbm3e:1
#SBATCH --mem=96G
#SBATCH --time=01:30:00
#SBATCH --array=0-1
#SBATCH --output=/nfs/scratch/alloc-pr-2026-10-18/savvas/logs/%x-%A_%a.out
#SBATCH --error=/nfs/scratch/alloc-pr-2026-10-18/savvas/logs/%x-%A_%a.err
# Smoke of the local vLLM server: task 0 = the 9B, task 1 = the 27B-FP8. A Prisoner's Dilemma cell that already
# ran on pharos (PROBE star, 1 run, 2 rounds), so no Stag Hunt result is seen.
#   sbatch $SAVVAS/code/cheaptalk_bench_src/icarus/vllm_smoke.sbatch
# Ran on 2026-12-17 as job 27945, from a copy outside the repo whose server script differed from vllm_up.sh
# only in its comments and one error message: both passed (probe 'OK', 401 without the key, campaign [OK],
# 32/32 calls 'stop'; 9B 1.1 s/call, 27B 3.8 s/call).
source /nfs/scratch/alloc-pr-2026-10-18/savvas/env.sh
source $SAVVAS/envs/main/bin/activate
export PYTHONUNBUFFERED=1 TOKENIZERS_PARALLELISM=false
CODE=${CODE:-$SAVVAS/code/cheaptalk_bench_src}
WHICHES=(9b 27b)
WHICH=${WHICHES[$SLURM_ARRAY_TASK_ID]}
echo "job $SLURM_JOB_ID task $SLURM_ARRAY_TASK_ID on $(hostname): $WHICH"
lfs quota -h -p $(lfs project -d $SAVVAS | awk '{print $1}') /nfs | sed -n 3p
source $CODE/icarus/vllm_up.sh
cd $CODE || exit 1
git log --oneline -1
# 1. one tiny call through the repo's own client (thinking off, as on pharos)
python -B -c "
import os, sys, time; sys.path.insert(0, '.')
from config import ModelConfig; from llm_client import PharosClient
c = PharosClient(ModelConfig(provider='pharos', model_id=os.environ['MODEL'], temperature=0.0, max_tokens=8, request_delay_s=0.0, max_retries=0))
t = time.time(); r = c.generate('You answer tests.', 'Reply with the single word OK.')
print('probe:', repr(r), round(time.time() - t, 1), 's', c.last_meta)
" || exit 1
# 2. the smoke cell, the pharos command with --n-runs 1 --n-rounds 2
OUT=$SAVVAS/results/pharos_gaps/smoke
mkdir -p $OUT/$WHICH
SECONDS=0
python -B campaign.py --provider pharos --model "$MODEL" --session PROBE --topology star --games pd \
  --n-runs 1 --n-rounds 2 --max-new-tokens 4096 --out-root "$OUT/$WHICH" --zip-mirror= || exit 1
# 3. calls, seconds per call, and how many answers hit the 4096 cap
python -B - "$OUT/$WHICH" "$SECONDS" <<'PY'
import glob, re, sys
fs = glob.glob(sys.argv[1] + '/**/*_run*.json', recursive=True)
s = ''.join(open(f, encoding='utf-8').read() for f in fs)
n = len(re.findall(r'"completion_tokens": \d+', s))
fr = re.findall(r'"finish_reason": "(\w+)"', s)
print(f"records {len(fs)}, calls {n}, {int(sys.argv[2]) / max(n, 1):.1f} s/call, finish {dict((x, fr.count(x)) for x in set(fr))}")
PY
echo "smoke $WHICH done"
