#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════════════
# RunPod ACE-Step 1.5 — Stage 1 PURE INSTRUMENTAL Iraqi Maqam LoRA Runner
#
# Recommended Pod : RTX 4090 (24 GB, ~$0.44/hr) or A100 40/80 GB
# Runtime         : ~15-25 min total (60 epochs + Before/After eval)
# Vocal Status    : STRICTLY LOCKED OUT (0 vocal clips until tashkeel approved)
#
# Upload from Mac (note -L to dereference symlinked tensors, -p for RunPod TCP port):
#   bash /Users/mortadagzar/Documents/allsahib/chun/MUSIC/runpod_stage1_bundle/launch_runpod_and_autostop.sh <POD_IP> <POD_PORT>
#
# Or run manually on RunPod:
#   bash /workspace/maqam_stage1/runpod_acestep_stage1.sh
# ═══════════════════════════════════════════════════════════════════════════

set -euo pipefail

WORK_DIR="/workspace/maqam_stage1"
ACESTEP_DIR="/workspace/ACE-Step-1.5"
TENSOR_DIR="${WORK_DIR}/preprocessed_tensors_stage1"
CKPT_OUT="${WORK_DIR}/checkpoints/stage1_pure_inst_lora"
EVAL_OUT="${WORK_DIR}/eval_outputs"
REPORT_OUT="${WORK_DIR}/reports"

EPOCHS="${EPOCHS:-60}"
SAVE_EVERY="${SAVE_EVERY:-10}"
RANK="${RANK:-32}"
ALPHA="${ALPHA:-64}"
BATCH_SIZE="${BATCH_SIZE:-4}"
GRAD_ACCUM="${GRAD_ACCUM:-2}"
LR="${LR:-1e-4}"

# Safety dead-man's switch: stops GPU billing if pod is ever abandoned/hung.
MAX_POD_MINUTES="${MAX_POD_MINUTES:-90}"
AUTO_STOP_ON_ERROR="${AUTO_STOP_ON_ERROR:-0}"

stop_pod_now() {
  if [[ -n "${RUNPOD_POD_ID:-}" ]] && command -v runpodctl >/dev/null 2>&1; then
    echo "[SAFETY] Stopping RunPod pod ${RUNPOD_POD_ID} to prevent idle billing..."
    runpodctl stop pod "${RUNPOD_POD_ID}" || true
  fi
}

WATCHDOG_PID=""
if [[ "${MAX_POD_MINUTES}" -gt 0 ]] && [[ -n "${RUNPOD_POD_ID:-}" ]] && command -v runpodctl >/dev/null 2>&1; then
  (
    sleep "$((MAX_POD_MINUTES * 60))"
    echo "[SAFETY WATCHDOG] ${MAX_POD_MINUTES} min limit reached — stopping pod ${RUNPOD_POD_ID}!"
    runpodctl stop pod "${RUNPOD_POD_ID}" || true
  ) &
  WATCHDOG_PID=$!
fi

cleanup_on_exit() {
  local rc=$?
  if [[ -n "${WATCHDOG_PID}" ]]; then
    kill "${WATCHDOG_PID}" 2>/dev/null || true
  fi
  if [[ "${rc}" -ne 0 ]] && [[ "${AUTO_STOP_ON_ERROR}" == "1" ]]; then
    echo "[ERROR] Script failed with exit code ${rc}."
    stop_pod_now
  fi
  exit "${rc}"
}
trap cleanup_on_exit EXIT

echo "=================================================================="
echo " ACE-Step 1.5 Stage 1 — PURE INSTRUMENTAL Iraqi Maqam LoRA"
echo " Vocal training: LOCKED (pending Arabic tashkeel approval)"
echo " Start time: $(date)"
echo "=================================================================="

nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader

# ── 1. Verify preprocessed pure-instrumental tensors ────────────────────────
PT_COUNT=$(find "${TENSOR_DIR}" -maxdepth 1 -name '*.pt' ! -name '*.tmp.pt' | wc -l)
echo "[1/6] Verified preprocessed tensors: ${PT_COUNT} (.pt files)"
if [[ "${PT_COUNT}" -lt 160 ]]; then
  echo "ERROR: Expected 328 (or >=160) preprocessed .pt tensors in ${TENSOR_DIR}"
  exit 1
fi

# ── 2. Install ACE-Step-1.5 + eval deps if not already present ──────────────
if [[ ! -d "${ACESTEP_DIR}" ]]; then
  echo "[2/6] Cloning ACE-Step-1.5..."
  git clone --depth 1 https://github.com/ace-step/ACE-Step-1.5.git "${ACESTEP_DIR}"
fi

cd "${ACESTEP_DIR}"
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

echo "[2/6] Syncing ACE-Step-1.5 environment..."
uv sync
PY="${ACESTEP_DIR}/.venv/bin/python"
uv pip install --python "${PY}" soundfile scipy numpy

# Download checkpoints if not present
if [[ ! -d "${ACESTEP_DIR}/checkpoints/acestep-v15-turbo" ]]; then
  echo "[2/6] Downloading ACE-Step-1.5 turbo checkpoints from HuggingFace..."
  "${PY}" -c "
from huggingface_hub import snapshot_download
snapshot_download('ACE-Step/Ace-Step1.5', local_dir='${ACESTEP_DIR}/checkpoints')
"
fi

mkdir -p "${CKPT_OUT}" "${EVAL_OUT}" "${REPORT_OUT}"

# ── 3. Generate BEFORE (Epoch 0 Base) 10-core-maqam clips (fixed seeds) ─────
echo "[3/6] Generating BEFORE (Epoch 0 Base) 10-core-maqam reference WAVs..."
ACESTEP_ROOT="${ACESTEP_DIR}" "${PY}" "${WORK_DIR}/scripts/generate_eval_batch_runpod.py" \
  --acestep-root "${ACESTEP_DIR}" \
  --eval-prompts "${WORK_DIR}/manifests/eval_prompts_50.json" \
  --out-dir "${EVAL_OUT}/epoch_0_base" \
  --core10-only \
  --device cuda

# ── 4. Train Stage 1 Pure-Instrumental LoRA (Side-Step fixed) ───────────────
# Run from /workspace so ACE-Step's safe_path() root covers both /workspace/ACE-Step-1.5 and /workspace/maqam_stage1
echo "[4/6] Training Stage 1 Pure-Instrumental LoRA (${EPOCHS} epochs, r=${RANK}, alpha=${ALPHA})..."
cd /workspace
yes | "${PY}" "${ACESTEP_DIR}/train.py" fixed \
  --checkpoint-dir "${ACESTEP_DIR}/checkpoints" \
  --model-variant turbo \
  --device cuda \
  --precision bf16 \
  --dataset-dir "${TENSOR_DIR}" \
  --output-dir "${CKPT_OUT}" \
  --adapter-type lora \
  --rank "${RANK}" \
  --alpha "${ALPHA}" \
  --dropout 0.05 \
  --lr "${LR}" \
  --batch-size "${BATCH_SIZE}" \
  --gradient-accumulation "${GRAD_ACCUM}" \
  --epochs "${EPOCHS}" \
  --save-every "${SAVE_EVERY}" \
  --cfg-ratio 0.15 \
  --num-workers 4 \
  --seed 42 \
  2>&1 | tee "${REPORT_OUT}/training_stage1.log"

# ── 5. Generate AFTER clips at key checkpoints + Run DiArMaqAr Comparison ───
echo "[5/6] Generating AFTER clips & running DiArMaqAr Before-vs-After checks..."
resolve_ckpt_path() {
  local label="$1"
  if [[ "${label}" == "final" ]] && [[ -d "${CKPT_OUT}/final" ]]; then
    echo "${CKPT_OUT}/final"
    return 0
  fi
  # FixedLoRATrainer writes checkpoints to ${CKPT_OUT}/checkpoints/epoch_N_loss_X.XXXX
  local match
  match=$(find "${CKPT_OUT}/checkpoints" -maxdepth 1 -type d -name "${label}_loss_*" 2>/dev/null | sort | tail -n 1 || true)
  if [[ -n "${match}" ]] && [[ -d "${match}" ]]; then
    echo "${match}"
    return 0
  fi
  if [[ -d "${CKPT_OUT}/${label}" ]]; then
    echo "${CKPT_OUT}/${label}"
    return 0
  fi
  return 1
}

for CKPT_NAME in "epoch_20" "epoch_40" "final"; do
  CKPT_PATH="$(resolve_ckpt_path "${CKPT_NAME}" || true)"
  if [[ -n "${CKPT_PATH}" ]] && [[ -d "${CKPT_PATH}" ]]; then
    echo "  -> Evaluating ${CKPT_NAME} (${CKPT_PATH})..."
    "${PY}" "${WORK_DIR}/scripts/generate_eval_batch_runpod.py" \
      --acestep-root "${ACESTEP_DIR}" \
      --eval-prompts "${WORK_DIR}/manifests/eval_prompts_50.json" \
      --lora-path "${CKPT_PATH}" \
      --out-dir "${EVAL_OUT}/${CKPT_NAME}" \
      --core10-only \
      --device cuda

    "${PY}" "${WORK_DIR}/scripts/eval_microtonal_accuracy.py" \
      --eval-manifest "${WORK_DIR}/manifests/eval_prompts_50.json" \
      --audio-dir "${EVAL_OUT}/${CKPT_NAME}" \
      --out "${REPORT_OUT}/microtonal_${CKPT_NAME}.json"
  else
    echo "  -> Skipping ${CKPT_NAME} (directory not found under ${CKPT_OUT})"
  fi
done

# Also evaluate BEFORE (Epoch 0 Base) with the exact same microtonal metric
"${PY}" "${WORK_DIR}/scripts/eval_microtonal_accuracy.py" \
  --eval-manifest "${WORK_DIR}/manifests/eval_prompts_50.json" \
  --audio-dir "${EVAL_OUT}/epoch_0_base" \
  --out "${REPORT_OUT}/microtonal_epoch_0_base.json"

# ── 6. Bundle results for fast single-file download back to Mac ─────────────
echo "[6/6] Archiving checkpoints, Before/After WAVs, and reports..."
tar -czf /workspace/stage1_results.tar.gz \
  -C "${WORK_DIR}" checkpoints eval_outputs reports

echo "=================================================================="
echo " DONE! Download your Stage 1 results back to your Mac with:"
echo "   scp root@<POD_IP>:/workspace/stage1_results.tar.gz ./"
echo "=================================================================="
