#!/usr/bin/env bash
set -euo pipefail

# End-to-End Stage 1 (PURE INSTRUMENTAL ONLY — ZERO VOCAL) Local Apple M3 Pro Runner
# Vocal datasets remain LOCKED until Arabic tashkeel (diacritics) is fixed and approved.

ACESTEP_ROOT="/Users/mortadagzar/Documents/allsahib/ghunn model/ACE-Step-1.5"
MUSIC_ROOT="/Users/mortadagzar/Documents/allsahib/chun/MUSIC"
ACESTEP_PY="${ACESTEP_ROOT}/.venv/bin/python"
EVAL_PY="/Users/mortadagzar/Documents/allsahib/maqamat/ maqams-instrumental/.venv/bin/python"

DATASET_JSON="${MUSIC_ROOT}/acestep_training/staged_pure_balanced_true/acestep_dataset.json"
TENSOR_DIR="${MUSIC_ROOT}/acestep_training/preprocessed_tensors_stage1"
OUT_LORA_DIR="${MUSIC_ROOT}/acestep_training/checkpoints/stage1_pure_inst_lora_mps"
BEFORE_DIR="${MUSIC_ROOT}/acestep_training/eval_outputs/epoch_0_base"
AFTER_DIR="${MUSIC_ROOT}/acestep_training/eval_outputs/epoch_final_lora"

DEVICE="${DEVICE:-mps}"
PRECISION="${PRECISION:-bf16}"
EPOCHS="${EPOCHS:-40}"
SAVE_EVERY="${SAVE_EVERY:-10}"

echo "============================================================"
echo " Stage 1: PURE INSTRUMENTAL Iraqi Maqam LoRA (ACE-Step 1.5)"
echo " Vocal training: LOCKED (pending Arabic tashkeel approval)"
echo " Device: ${DEVICE} | Precision: ${PRECISION} | Epochs: ${EPOCHS}"
echo "============================================================"

# Step 1: Preprocess tensors if not already done
if [[ ! -f "${TENSOR_DIR}/manifest.json" ]]; then
  echo "[Step 1/4] Preprocessing 328 balanced pure-instrumental tensors..."
  (cd "${ACESTEP_ROOT}" && "${ACESTEP_PY}" -m acestep.training_v2.cli.train_fixed \
    --preprocess \
    --checkpoint-dir "./checkpoints" \
    --model-variant turbo \
    --device "${DEVICE}" \
    --precision "${PRECISION}" \
    --dataset-json "${DATASET_JSON}" \
    --tensor-output "${TENSOR_DIR}" \
    --dataset-dir "${TENSOR_DIR}" \
    --output-dir "${OUT_LORA_DIR}" \
    --max-duration 30.0)
else
  echo "[Step 1/4] Preprocessed tensors already present in ${TENSOR_DIR} — skipping."
fi

# Step 2: Generate BEFORE (Epoch 0 Base) 10-core-maqam clips with fixed seeds
if [[ ! -d "${BEFORE_DIR}" ]] || [[ "$(ls -1 "${BEFORE_DIR}"/*.wav 2>/dev/null | wc -l)" -lt 10 ]]; then
  echo "[Step 2/4] Generating BEFORE (Epoch 0 Base) 10-core-maqam reference clips..."
  "${ACESTEP_PY}" "${MUSIC_ROOT}/scripts/generate_eval_batch.py" \
    --out-dir "${BEFORE_DIR}" \
    --core10-only \
    --device "${DEVICE}"
else
  echo "[Step 2/4] BEFORE (Epoch 0 Base) clips already generated — skipping."
fi

# Step 3: Train Stage 1 Pure-Instrumental LoRA (Side-Step fixed mode: continuous timesteps + CFG dropout)
# Note: Run from /Users/mortadagzar/Documents/allsahib so ACE-Step's safe_path() root covers both checkpoints & tensors!
echo "[Step 3/4] Launching Stage 1 Pure-Instrumental LoRA training (${EPOCHS} epochs)..."
(cd "/Users/mortadagzar/Documents/allsahib" && yes | "${ACESTEP_PY}" "${ACESTEP_ROOT}/train.py" fixed \
  --checkpoint-dir "${ACESTEP_ROOT}/checkpoints" \
  --model-variant turbo \
  --device "${DEVICE}" \
  --precision "${PRECISION}" \
  --dataset-dir "${TENSOR_DIR}" \
  --output-dir "${OUT_LORA_DIR}" \
  --adapter-type lora \
  --rank 32 \
  --alpha 64 \
  --dropout 0.05 \
  --lr 1e-4 \
  --batch-size 1 \
  --gradient-accumulation 8 \
  --epochs "${EPOCHS}" \
  --save-every "${SAVE_EVERY}" \
  --cfg-ratio 0.15 \
  --gradient-checkpointing \
  --offload-encoder \
  --num-workers 0 \
  --no-pin-memory \
  --seed 42)

# Step 4: Generate AFTER clips & run Before-vs-After Verification Suite
echo "[Step 4/4] Generating AFTER clips & running Before-vs-After verification..."
FINAL_LORA="${OUT_LORA_DIR}/final"
"${ACESTEP_PY}" "${MUSIC_ROOT}/scripts/generate_eval_batch.py" \
  --out-dir "${AFTER_DIR}" \
  --lora-path "${FINAL_LORA}" \
  --core10-only \
  --device "${DEVICE}"

"${EVAL_PY}" "${MUSIC_ROOT}/scripts/compare_before_after.py" \
  --before-dir "${BEFORE_DIR}" \
  --after-dir "${AFTER_DIR}" \
  --out "${MUSIC_ROOT}/acestep_training/manifests/before_vs_after_stage1.json" \
  --make-blind-sheet "${MUSIC_ROOT}/acestep_training/manifests/blind_ab_stage1.md"

echo "DONE! Inspect blind_ab_stage1.md and before_vs_after_stage1.json."
