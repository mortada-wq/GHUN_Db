#!/usr/bin/env bash
# Run on a dedicated Runpod pod with persistent /workspace and an activated
# ACE-Step 1.5 environment. Supply ACE_ROOT and a prepared dataset.json.
set -euo pipefail
: "${RUNPOD_POD_ID:?Dedicated Runpod required}"
command -v runpodctl >/dev/null || { echo 'Missing runpodctl. Stop this pod immediately.' >&2; exit 1; }
stop_gpu() {
    for attempt in 1 2 3; do
        timeout 20 runpodctl pod stop "$RUNPOD_POD_ID" && return 0
        timeout 20 runpodctl stop pod "$RUNPOD_POD_ID" && return 0
        sleep 2
    done
    echo 'STOP FAILED. Check Runpod immediately.' >&2
    return 1
}
cleanup() {
    if [[ -n "${guard:-}" ]]; then kill "$guard" 2>/dev/null || true; fi
    stop_gpu
}
trap cleanup EXIT
trap 'exit 1' INT TERM HUP
(
    deadline=$((SECONDS + 5400))
    idle=0
    while (( SECONDS < deadline && idle < 10 )); do
        sleep 30
        usage=$(timeout 10 nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1) || usage=0
        if [[ "$usage" =~ ^[0-9]+$ ]] && (( usage > 0 )); then idle=0; else idle=$((idle+1)); fi
    done
    stop_gpu
) &
guard=$!
dataset=$(realpath "${1:?Pass dataset.json}")
cd "${ACE_ROOT:?Set ACE_ROOT to the ACE-Step-1.5 checkout}"
work=/workspace/maqam_full
mkdir -p "$work"
common=(--checkpoint-dir "$PWD/checkpoints" --model-variant turbo --device cuda --precision bf16
        --dataset-dir "$work/tensors" --output-dir "$work/lora" --yes --plain)
python -m acestep.training_v2.cli.train_fixed "${common[@]}" --preprocess \
    --dataset-json "$dataset" --tensor-output "$work/tensors" --max-duration 31
python - "$dataset" "$work/tensors" <<'PY'
import json, sys
from pathlib import Path
samples = json.loads(Path(sys.argv[1]).read_text())["samples"]
expected = {s["id"] for s in samples}
actual = {p.stem for p in Path(sys.argv[2]).glob("*.pt") if p.stat().st_size}
if not expected or expected != actual or len(expected) != len(samples):
    raise SystemExit("Incomplete or stale tensors. Training cancelled.")
PY
python -m acestep.training_v2.cli.train_fixed "${common[@]}" --adapter-type lora \
    --rank 32 --alpha 64 --dropout 0.05 --lr 1e-4 --batch-size 4 --gradient-accumulation 2 \
    --epochs 60 --save-every 1 --gradient-checkpointing --offload-encoder --num-workers 0 --seed 42
