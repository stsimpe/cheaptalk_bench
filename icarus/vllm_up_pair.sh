# vllm_up_pair.sh: inside a Slurm job on ICARUS, start the 27B and the 9B side by side on the job's one GPU,
# each served as vllm_up.sh serves it, and a router in front (model_router.py) that sends each call to the
# server of the model it names, so a mixed population (campaign.py --agent-model) runs unchanged through the
# one PHAROS_BASE_URL the repo's pharos client reads.
#   source $CODE/icarus/vllm_up_pair.sh
# Afterwards PHAROS_BASE_URL and PHAROS_API_KEY are set; the servers and the router stop when the job ends.
# The differences from vllm_up.sh: each server's share of the GPU's memory (27B 0.50, 9B 0.30, instead of
# 0.85 each), so that both fit. The 9B starts after the 27B is up, since vLLM sizes its cache from the memory
# that is free when it starts. And each server holds at most 64 sequences at once (--max-num-seqs; vLLM's
# default is 1024): these models keep one recurrent-state block per sequence, and at 0.50 the 27B has room for
# 805 of them, so with the default it refuses to start (the smoke of 2026-12-19). The jobs send a few calls at
# once, each lane one at a time; see the note of 2026-12-20 in docs/sh_counterparts_plan.md.
M27=Qwen/Qwen3.8-27B-FP8; R27=c3a462cc3d38cf351f3b26cbd763469eeb74ef81
M9=Qwen/Qwen3.5-9B;       R9=c202236235762e1c871ad0ccb60c8ee5ba337b9a
SNAP27=$HF_HOME/hub/models--${M27/\//--}/snapshots/$R27
SNAP9=$HF_HOME/hub/models--${M9/\//--}/snapshots/$R9
for s in "$SNAP27" "$SNAP9"; do
  [ -f "$s/config.json" ] || { echo "no snapshot $s: download it first (icarus/setup_vllm.sh)"; exit 1; }
done
# everything vLLM, torch and flashinfer write goes under savvas, never to ~
export HOME=$SAVVAS/home VLLM_CACHE_ROOT=$SAVVAS/cache/vllm FLASHINFER_WORKSPACE_BASE=$SAVVAS/cache TORCHINDUCTOR_CACHE_DIR=$SAVVAS/cache/inductor
mkdir -p "$HOME" "$VLLM_CACHE_ROOT" "$TORCHINDUCTOR_CACHE_DIR"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
P27=$((20000 + (SLURM_JOB_ID % 6000) * 3)); P9=$((P27 + 1)); PR=$((P27 + 2))
export VLLM_API_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(16))')
export PHAROS_API_KEY=$VLLM_API_KEY PHAROS_BASE_URL=http://127.0.0.1:$PR/v1
VLOG27=$SAVVAS/logs/vllm-$SLURM_JOB_ID-27b.log VLOG9=$SAVVAS/logs/vllm-$SLURM_JOB_ID-9b.log
RLOG=$SAVVAS/logs/router-$SLURM_JOB_ID.log
echo "vLLM pair: $M27 @ $R27 on port $P27 (0.50), $M9 @ $R9 on port $P9 (0.30), at most 64 sequences each, router on $PR"
echo "logs: $VLOG27 $VLOG9 $RLOG"
$SAVVAS/envs/vllm/bin/python -c "import vllm, torch; print('vllm', vllm.__version__, 'torch', torch.__version__, 'cuda', torch.version.cuda)"
PAIR_PIDS=()
trap 'kill "${PAIR_PIDS[@]}" 2>/dev/null; wait "${PAIR_PIDS[@]}" 2>/dev/null' EXIT
_pair_wait() {  # _pair_wait <what> <health url> <pid> <log>: up to 30 min
  local i
  for i in $(seq 1 180); do
    curl -sf -o /dev/null "$2" && { echo "$1 up after ~$((i * 10)) s"; return 0; }
    kill -0 "$3" 2>/dev/null || { echo "$1 exited during start-up:"; tail -40 "$4"; exit 1; }
    sleep 10
  done
  echo "$1 not up after 30 min:"; tail -40 "$4"; exit 1
}
$SAVVAS/envs/vllm/bin/vllm serve "$SNAP27" --served-model-name "$M27" \
  --host 127.0.0.1 --port $P27 --max-model-len 32768 --gpu-memory-utilization 0.50 --max-num-seqs 64 \
  --limit-mm-per-prompt '{"image": 0, "video": 0}' > "$VLOG27" 2>&1 &
PAIR_PIDS+=($!)
_pair_wait "vLLM 27B" http://127.0.0.1:$P27/health "${PAIR_PIDS[-1]}" "$VLOG27"
$SAVVAS/envs/vllm/bin/vllm serve "$SNAP9" --served-model-name "$M9" \
  --host 127.0.0.1 --port $P9 --max-model-len 32768 --gpu-memory-utilization 0.30 --max-num-seqs 64 \
  --limit-mm-per-prompt '{"image": 0, "video": 0}' > "$VLOG9" 2>&1 &
PAIR_PIDS+=($!)
_pair_wait "vLLM 9B" http://127.0.0.1:$P9/health "${PAIR_PIDS[-1]}" "$VLOG9"
python -B "$(dirname "${BASH_SOURCE[0]}")/model_router.py" --port $PR \
  --route "$M27=http://127.0.0.1:$P27" --route "$M9=http://127.0.0.1:$P9" > "$RLOG" 2>&1 &
PAIR_PIDS+=($!)
_pair_wait "router" http://127.0.0.1:$PR/health "${PAIR_PIDS[-1]}" "$RLOG"
echo "/version 27B $(curl -s http://127.0.0.1:$P27/version), 9B $(curl -s http://127.0.0.1:$P9/version)"
echo "a call without the key gets HTTP $(curl -s -o /dev/null -w '%{http_code}' $PHAROS_BASE_URL/models) (401 = the key is required)"
echo "served: $(curl -s -H "Authorization: Bearer $PHAROS_API_KEY" $PHAROS_BASE_URL/models | python3 -c 'import json, sys; print(*[m["id"] for m in json.load(sys.stdin)["data"]])')"
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader
