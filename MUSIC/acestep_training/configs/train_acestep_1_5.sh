#!/usr/bin/env bash
set -euo pipefail

# ACE-Step 1.5 Stage 1 LoRA Launcher
# Stages a clean pure-instrumental directory (with optional balanced repeats) and
# prints/runs the official ACE-Step-1.5 training command.
#
# Usage:
#   ./acestep_training/configs/train_acestep_1_5.sh --profile 24gb --dry-run
#   ./acestep_training/configs/train_acestep_1_5.sh --profile a100 --acestep-repo /path/to/ACE-Step-1.5

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"

PROFILE="24gb"
ACESTEP_REPO="${ACESTEP_REPO:-}"
SPLIT_MODE="pure"   # "pure" (168 clips) or "all" (173 clips incl. 5 vocal-chanting)
BALANCED="true"     # Repeat underrepresented maqamat up to 3x via symlinks
DRY_RUN="false"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --profile) PROFILE="$2"; shift 2 ;;
    --acestep-repo) ACESTEP_REPO="$2"; shift 2 ;;
    --split) SPLIT_MODE="$2"; shift 2 ;;
    --no-balance) BALANCED="false"; shift ;;
    --dry-run) DRY_RUN="true"; shift ;;
    *) echo "Unknown arg: $1"; exit 1 ;;
  esac
done

CONFIG_FILE="${SCRIPT_DIR}/acestep_1_5_lora_${PROFILE}.yaml"
if [[ ! -f "${CONFIG_FILE}" ]]; then
  echo "ERROR: Config not found: ${CONFIG_FILE} (expected --profile 24gb or a100)"
  exit 1
fi

MANIFEST="${ROOT_DIR}/acestep_training/manifests/train_pure_instrumental.json"
if [[ "${SPLIT_MODE}" == "all" ]]; then
  echo "ERROR: Vocal clips are LOCKED out of Stage 1 until Arabic tashkeel (diacritics) is fixed."
  echo "Use default --split pure (168 pure-instrumental clips only)."
  exit 1
fi

STAGED_DIR="${ROOT_DIR}/acestep_training/staged_${SPLIT_MODE}_balanced_${BALANCED}"
echo "[1/3] Staging ACE-Step 1.5 training folder -> ${STAGED_DIR}"
python3 - "${MANIFEST}" "${STAGED_DIR}" "${BALANCED}" "${ROOT_DIR}" <<'PY'
import json, shutil, sys
from datetime import datetime, timezone
from pathlib import Path

manifest = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
staged = Path(sys.argv[2])
balanced = sys.argv[3].lower() == "true"

if staged.exists():
    shutil.rmtree(staged)
staged.mkdir(parents=True, exist_ok=True)

samples = []
for item in manifest["items"]:
    tid = item["track_id"]
    src_wav = Path(item["source_wav_abs"])
    rep = int(item.get("repeat_factor", 1)) if balanced else 1
    for r in range(rep):
        stem = f"{tid}" if r == 0 else f"{tid}_r{r}"
        wav_path = staged / f"{stem}.wav"
        wav_path.symlink_to(src_wav)
        # Alternate theory-enriched (r=0,2) and concise (r=1) across repeats
        cap = item["caption_concise"] if (r % 2 == 1) else item["caption_theory_enriched"]

        # Official ACE-Step 1.5 scannable sidecars (NO .lyrics.txt — would flip is_instrumental=False!)
        (staged / f"{stem}.caption.txt").write_text(cap + "\n", encoding="utf-8")
        (staged / f"{stem}.json").write_text(json.dumps({
            "caption": cap,
            "bpm": item.get("bpm"),
            "keyscale": "",
            "timesignature": item.get("timesignature", ""),
            "language": "instrumental",
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        samples.append({
            "id": stem,
            "audio_path": str(wav_path),
            "filename": f"{stem}.wav",
            "caption": cap,
            "genre": item["genre"],
            "lyrics": "[Instrumental]",
            "raw_lyrics": "",
            "formatted_lyrics": "",
            "bpm": item.get("bpm"),
            "keyscale": "",
            "timesignature": item.get("timesignature", ""),
            "duration": int(item["duration_sec"]),
            "language": "unknown",
            "is_instrumental": True,
            "custom_tag": "iraqi maqam",
            "labeled": True,
            "prompt_override": None,
        })

# Also write official ACE-Step 1.5 Dataset JSON (loadable directly via DatasetBuilder.load_dataset)
dataset_json = {
    "metadata": {
        "name": f"iraqi_maqamat_stage1_staged_{len(samples)}",
        "custom_tag": "iraqi maqam",
        "tag_position": "prepend",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "num_samples": len(samples),
        "all_instrumental": True,
        "genre_ratio": 30,
    },
    "samples": samples,
}
(staged / "acestep_dataset.json").write_text(
    json.dumps(dataset_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
)
print(f"  staged {len(samples)} ACE-Step 1.5 compliant entries from {len(manifest['items'])} unique clips (balanced={balanced}).")
PY

echo "[2/3] Preflight summary:"
echo "  Config   : ${CONFIG_FILE}"
echo "  Manifest : ${MANIFEST}"
echo "  Staged   : ${STAGED_DIR}"
echo "  Eval set : ${ROOT_DIR}/acestep_training/manifests/eval_prompts_50.json"

if [[ "${DRY_RUN}" == "true" ]]; then
  echo "[3/3] Dry run complete. On your GPU machine with ACE-Step-1.5 installed:"
  echo "  1. git clone https://github.com/ace-step/ACE-Step-1.5.git && cd ACE-Step-1.5 && uv sync"
  echo "  2. Point ACE-Step 1.5's LoRA Dataset Builder / Trainer at: ${STAGED_DIR}"
  echo "  3. Use hyperparameters from: ${CONFIG_FILE}"
  echo "  4. After every 10 epochs, evaluate generated eval WAVs with:"
  echo "     python3 ${ROOT_DIR}/scripts/eval_microtonal_accuracy.py --audio-dir <generated_wavs> --eval-manifest ${ROOT_DIR}/acestep_training/manifests/eval_prompts_50.json"
  exit 0
fi

if [[ -z "${ACESTEP_REPO}" || ! -d "${ACESTEP_REPO}" ]]; then
  echo "ERROR: Pass --acestep-repo /path/to/ACE-Step-1.5 (or run with --dry-run)."
  exit 1
fi

echo "[3/3] Checking CUDA GPU availability..."
python3 -c "import torch; assert torch.cuda.is_available(), 'No CUDA GPU detected!'; print('GPU:', torch.cuda.get_device_name(0))"
echo "Ready to launch ACE-Step 1.5 LoRA trainer inside ${ACESTEP_REPO} using staged dataset ${STAGED_DIR} and ${CONFIG_FILE}."
