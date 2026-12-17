# vllm_up.sh: inside a Slurm job on ICARUS, start a local vLLM server for one model on the job's GPU and point
# the repo's pharos client at it (PharosClient reads PHAROS_BASE_URL), so a pharos command runs unchanged.
#   WHICH=9b source $CODE/icarus/vllm_up.sh        (WHICH=9b or 27b)
# Afterwards MODEL, PHAROS_BASE_URL and PHAROS_API_KEY are set; the server stops when the job ends.
# Served as on pharos: the model's own id, thinking off by the client, T and the cap set by each call; the
# server adds its defaults (the model's generation_config.json, where it has one).
case "${WHICH:?set WHICH=9b or WHICH=27b}" in
  9b)  MODEL=Qwen/Qwen3.5-9B;      REV=c202236235762e1c871ad0ccb60c8ee5ba337b9a ;;
  27b) MODEL=Qwen/Qwen3.8-27B-FP8; REV=c3a462cc3d38cf351f3b26cbd763469eeb74ef81 ;;
  *) echo "unknown WHICH=$WHICH"; exit 1 ;;
esac
export MODEL
SNAP=$HF_HOME/hub/models--${MODEL/\//--}/snapshots/$REV
[ -f "$SNAP/config.json" ] || { echo "no snapshot $SNAP: download it first (icarus/setup_vllm.sh)"; exit 1; }
# everything vLLM, torch and flashinfer write goes under savvas, never to ~
export HOME=$SAVVAS/home VLLM_CACHE_ROOT=$SAVVAS/cache/vllm FLASHINFER_WORKSPACE_BASE=$SAVVAS/cache TORCHINDUCTOR_CACHE_DIR=$SAVVAS/cache/inductor
mkdir -p "$HOME" "$VLLM_CACHE_ROOT" "$TORCHINDUCTOR_CACHE_DIR"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
PORT=$((20000 + SLURM_JOB_ID % 20000))
export VLLM_API_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(16))')
export PHAROS_API_KEY=$VLLM_API_KEY PHAROS_BASE_URL=http://127.0.0.1:$PORT/v1
VLOG=$SAVVAS/logs/vllm-$SLURM_JOB_ID.log
echo "vLLM: $MODEL @ $REV, port $PORT, log $VLOG"
$SAVVAS/envs/vllm/bin/python -c "import vllm, torch; print('vllm', vllm.__version__, 'torch', torch.__version__, 'cuda', torch.version.cuda)"
$SAVVAS/envs/vllm/bin/vllm serve "$SNAP" --served-model-name "$MODEL" \
  --host 127.0.0.1 --port $PORT --max-model-len 32768 --gpu-memory-utilization 0.85 \
  --limit-mm-per-prompt '{"image": 0, "video": 0}' > "$VLOG" 2>&1 &
VLLM_PID=$!
trap 'kill $VLLM_PID 2>/dev/null; wait $VLLM_PID 2>/dev/null' EXIT
for i in $(seq 1 180); do
  curl -sf -o /dev/null http://127.0.0.1:$PORT/health && break
  kill -0 $VLLM_PID 2>/dev/null || { echo "vLLM exited during start-up:"; tail -40 "$VLOG"; exit 1; }
  sleep 10
done
curl -sf -o /dev/null http://127.0.0.1:$PORT/health || { echo "vLLM not up after 30 min:"; tail -40 "$VLOG"; exit 1; }
echo "vLLM up after ~$((i*10)) s; /version $(curl -s http://127.0.0.1:$PORT/version)"
echo "a call without the key gets HTTP $(curl -s -o /dev/null -w '%{http_code}' $PHAROS_BASE_URL/models) (401 = the key is required)"
nvidia-smi --query-gpu=name,memory.used,memory.total --format=csv,noheader
