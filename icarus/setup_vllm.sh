#!/bin/bash
# One-time setup on an ICARUS login node (NTUA, GH200; the login nodes have internet, the compute nodes do not):
# a vLLM venv of its own and the two pharos models at pinned revisions, all under $SAVVAS. Done on 2026-12-17
# by hand, step by step; kept here as the record of what was installed.
#   source /nfs/scratch/alloc-pr-2026-10-18/savvas/env.sh
#   bash $SAVVAS/code/cheaptalk_bench_src/icarus/setup_vllm.sh
# Needs $SAVVAS/envs/main, the campaign's venv, whose `hf` downloads. The system python3 has no ensurepip on
# one of the two login nodes, so the venv is made without pip and main's pip installs pip into it.
set -e
: "${SAVVAS:?source savvas/env.sh first}"
VENV=$SAVVAS/envs/vllm
if [ ! -x "$VENV/bin/pip" ]; then
  rm -rf "$VENV"
  python3 -m venv --without-pip "$VENV"
  "$SAVVAS/envs/main/bin/pip" --python "$VENV/bin/python" install -q --no-cache-dir pip
fi
"$VENV/bin/pip" install --no-cache-dir vllm==0.34.0 > "$SAVVAS/logs/pip_vllm.log" 2>&1
tail -1 "$SAVVAS/logs/pip_vllm.log"
"$VENV/bin/python" -c "import vllm, torch; print('vllm', vllm.__version__, 'torch', torch.__version__, 'cuda', torch.version.cuda)"
# The revisions vllm_up.sh serves. Qwen3.8-27B-FP8: weights unchanged since 2026-08-14; its 2026-11-07 commit
# only changes how assistant turns are rendered, which the benchmark's one-turn calls never contain.
"$SAVVAS/envs/main/bin/hf" download Qwen/Qwen3.5-9B --revision c202236235762e1c871ad0ccb60c8ee5ba337b9a \
  > "$SAVVAS/logs/dl_qwen35_9b.log" 2>&1
"$SAVVAS/envs/main/bin/hf" download Qwen/Qwen3.8-27B-FP8 --revision c3a462cc3d38cf351f3b26cbd763469eeb74ef81 \
  > "$SAVVAS/logs/dl_qwen38_27b.log" 2>&1
du -shL "$HF_HOME"/hub/models--Qwen--Qwen3.5-9B/snapshots/* "$HF_HOME"/hub/models--Qwen--Qwen3.8-27B-FP8/snapshots/* "$VENV"
