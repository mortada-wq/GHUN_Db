#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════════════
# Mac-Side One-Command RunPod Stage 1 Runner WITH AUTO-TERMINATE PROTECTION
#
# Uploads bundle -> trains Stage 1 -> downloads & verifies results ->
# IMMEDIATELY TERMINATES (or stops) the RunPod pod so it NEVER keeps charging!
#
# Usage:
#   bash runpod_stage1_bundle/launch_runpod_and_autostop.sh <POD_IP> <POD_PORT>
#
# Optional flags / env vars:
#   SHUTDOWN_MODE=terminate (default: deletes pod -> $0.00/hr after verified download)
#   SHUTDOWN_MODE=stop      (stops GPU billing; keeps pod disk for ~$0.10/GB/mo)
#   SSH_KEY=~/.ssh/id_runpod_training (auto-detected if present)
#   MAX_POD_MINUTES=90      (pod-side dead-man's switch if Mac loses internet)
# ═══════════════════════════════════════════════════════════════════════════

set -euo pipefail

if [[ $# -lt 2 ]]; then
  echo "Usage: $0 <POD_IP> <POD_PORT> [--stop-only]"
  echo ""
  echo "Get <POD_IP> and <POD_PORT> from RunPod Console -> Connect -> 'SSH over exposed TCP':"
  echo "  e.g. ssh root@194.68.245.12 -p 22143 -i ~/.ssh/id_runpod_training"
  echo "  -->  $0 194.68.245.12 22143"
  exit 1
fi

POD_IP="$1"
POD_PORT="$2"
SHUTDOWN_MODE="${SHUTDOWN_MODE:-terminate}"
if [[ "${3:-}" == "--stop-only" ]]; then
  SHUTDOWN_MODE="stop"
fi

BUNDLE_DIR="/Users/mortadagzar/Documents/allsahib/chun/MUSIC/runpod_stage1_bundle"
LOCAL_RESULTS_DIR="/Users/mortadagzar/Documents/allsahib/chun/MUSIC/acestep_training/runpod_results"
LOCAL_TARBALL="${LOCAL_RESULTS_DIR}/stage1_results.tar.gz"
MAX_POD_MINUTES="${MAX_POD_MINUTES:-90}"

# Auto-detect RunPod SSH key
if [[ -z "${SSH_KEY:-}" ]]; then
  if [[ -f "$HOME/.ssh/id_runpod_training" ]]; then
    SSH_KEY="$HOME/.ssh/id_runpod_training"
  elif [[ -f "$HOME/.ssh/id_ed25519" ]]; then
    SSH_KEY="$HOME/.ssh/id_ed25519"
  else
    SSH_KEY=""
  fi
fi

SSH_OPTS=(-p "${POD_PORT}" -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 -o ServerAliveCountMax=6)
if [[ -n "${SSH_KEY}" ]]; then
  SSH_OPTS+=(-i "${SSH_KEY}")
fi

REMOTE="root@${POD_IP}"
SSH_CONNECTED=0
DOWNLOAD_VERIFIED=0
POD_SHUTDOWN_DONE=0

shutdown_pod() {
  local mode="$1"
  if [[ "${POD_SHUTDOWN_DONE}" == "1" ]]; then
    return 0
  fi
  POD_SHUTDOWN_DONE=1
  echo ""
  echo "=================================================================="
  if [[ "${mode}" == "terminate" ]]; then
    echo " [BILLING GUARD] TERMINATING RunPod pod ($0.00/hr)..."
    if ssh "${SSH_OPTS[@]}" "${REMOTE}" '
      if [[ -n "${RUNPOD_POD_ID:-}" ]] && command -v runpodctl >/dev/null 2>&1; then
        echo "Removing pod ${RUNPOD_POD_ID}..."
        runpodctl remove pod "${RUNPOD_POD_ID}" || runpodctl stop pod "${RUNPOD_POD_ID}"
      else
        echo "NO_RUNPODCTL"
        exit 2
      fi
    '; then
      echo " [OK] Pod terminated! Double-check at https://www.runpod.io/console/pods"
    else
      echo " [URGENT] Could not auto-terminate via runpodctl!"
      echo "          STOP/TERMINATE MANUALLY NOW: https://www.runpod.io/console/pods"
    fi
  else
    echo " [BILLING GUARD] STOPPING RunPod pod (GPU billing off)..."
    if ssh "${SSH_OPTS[@]}" "${REMOTE}" '
      if [[ -n "${RUNPOD_POD_ID:-}" ]] && command -v runpodctl >/dev/null 2>&1; then
        echo "Stopping pod ${RUNPOD_POD_ID}..."
        runpodctl stop pod "${RUNPOD_POD_ID}"
      else
        echo "NO_RUNPODCTL"
        exit 2
      fi
    '; then
      echo " [OK] Pod stopped! Terminate it in console if you do not want idle disk charges."
    else
      echo " [URGENT] Could not auto-stop via runpodctl!"
      echo "          STOP/TERMINATE MANUALLY NOW: https://www.runpod.io/console/pods"
    fi
  fi
  echo "=================================================================="
}

on_exit() {
  local rc=$?
  if [[ "${SSH_CONNECTED}" == "1" ]] && [[ "${POD_SHUTDOWN_DONE}" == "0" ]]; then
    if [[ "${DOWNLOAD_VERIFIED}" == "1" ]]; then
      shutdown_pod "${SHUTDOWN_MODE}"
    else
      echo ""
      echo "[SAFETY] Script exited early (code ${rc}) BEFORE download completed."
      echo "         Stopping pod (not deleting) so GPU stops charging while keeping any partial files."
      shutdown_pod "stop"
    fi
  fi
  exit "${rc}"
}
trap on_exit EXIT

# Prevent Mac from sleeping during the ~20 min GPU run
if command -v caffeinate >/dev/null 2>&1; then
  caffeinate -i -w $$ &
fi

echo "=================================================================="
echo " Stage 1 RunPod Launcher (Auto-Shutdown Enabled)"
echo " Target        : ${REMOTE}:${POD_PORT}"
echo " SSH Key       : ${SSH_KEY:-default}"
echo " Shutdown Mode : ${SHUTDOWN_MODE} (on verified download; stop on error)"
echo " Dead-man cap  : ${MAX_POD_MINUTES} min pod-side watchdog"
echo "=================================================================="

# 0. Verify SSH + check GPU before uploading 1.1 GB
echo "[0/4] Testing SSH connection and checking GPU..."
ssh "${SSH_OPTS[@]}" "${REMOTE}" 'nvidia-smi --query-gpu=name,memory.total --format=csv,noheader && echo "RUNPOD_POD_ID=${RUNPOD_POD_ID:-unset}"'
SSH_CONNECTED=1

# 1. Upload bundle (-L dereferences preprocessed_tensors_stage1 symlink -> 328 .pt files)
echo "[1/4] Uploading Stage 1 bundle (~1.1 GB, 328 tensors)..."
RSYNC_SSH="ssh -p ${POD_PORT} -o StrictHostKeyChecking=accept-new"
if [[ -n "${SSH_KEY}" ]]; then
  RSYNC_SSH+=" -i ${SSH_KEY}"
fi
rsync -avLP --progress -e "${RSYNC_SSH}" \
  "${BUNDLE_DIR}/" \
  "${REMOTE}:/workspace/maqam_stage1/"

# 2. Run training + Before/After evaluation on RunPod
echo "[2/4] Running Stage 1 training + evaluation on RunPod..."
ssh "${SSH_OPTS[@]}" "${REMOTE}" \
  "MAX_POD_MINUTES=${MAX_POD_MINUTES} AUTO_STOP_ON_ERROR=0 bash /workspace/maqam_stage1/runpod_acestep_stage1.sh"

# 3. Download & verify results tarball back on Mac
echo "[3/4] Downloading /workspace/stage1_results.tar.gz to Mac..."
mkdir -p "${LOCAL_RESULTS_DIR}"
SCP_OPTS=(-P "${POD_PORT}" -o StrictHostKeyChecking=accept-new)
if [[ -n "${SSH_KEY}" ]]; then
  SCP_OPTS+=(-i "${SSH_KEY}")
fi
scp "${SCP_OPTS[@]}" "${REMOTE}:/workspace/stage1_results.tar.gz" "${LOCAL_TARBALL}"

echo "[3/4] Verifying and extracting results archive..."
tar -tzf "${LOCAL_TARBALL}" | grep -q "adapter_model.safetensors"
tar -xzf "${LOCAL_TARBALL}" -C "${LOCAL_RESULTS_DIR}"
DOWNLOAD_VERIFIED=1
echo "[OK] Verified LoRA weights & eval results extracted to: ${LOCAL_RESULTS_DIR}"

# 4. Shutdown pod immediately via trap (or explicit call now)
echo "[4/4] Shutting down pod now..."
shutdown_pod "${SHUTDOWN_MODE}"

echo ""
echo "Next step — run Before/After + Blind A/B scorecard locally on Mac:"
echo "  \"/Users/mortadagzar/Documents/allsahib/maqamat/ maqams-instrumental/.venv/bin/python\" \\"
echo "    /Users/mortadagzar/Documents/allsahib/chun/MUSIC/scripts/compare_before_after.py \\"
echo "    --before-dir ${LOCAL_RESULTS_DIR}/eval_outputs/epoch_0_base \\"
echo "    --after-dir ${LOCAL_RESULTS_DIR}/eval_outputs/final \\"
echo "    --out ${LOCAL_RESULTS_DIR}/reports/before_vs_after_final.json \\"
echo "    --make-blind-sheet ${LOCAL_RESULTS_DIR}/reports/blind_ab_final.md"
