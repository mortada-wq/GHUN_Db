#!/usr/bin/env bash
set -euo pipefail
echo "=== Maqam Stage1 LoRA job start: $(date -u) ==="
nvidia-smi || true

export UV_CACHE_DIR=/workspace/uv-cache
mkdir -p /workspace/out

cd /workspace

# 1) ACE-Step 1.5 upstream code (no git in image -> fetch tarball with Python)
python3 - <<'PY'
import io, os, shutil, tarfile, urllib.request
if not os.path.isdir("/workspace/ace/acestep"):
    url = "https://github.com/ACE-Step/ACE-Step-1.5/archive/refs/heads/main.tar.gz"
    data = urllib.request.urlopen(url, timeout=300).read()
    tmp = "/workspace/_ace_extract"
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
        tf.extractall(tmp)
    root = os.path.join(tmp, os.listdir(tmp)[0])
    if os.path.exists("/workspace/ace"):
        shutil.rmtree("/workspace/ace")
    shutil.move(root, "/workspace/ace")
print("code fetched:", sorted(os.listdir("/workspace/ace"))[:12])
PY

# 2) install uv (PEP 668-safe) + deps
pip install --break-system-packages -q uv
cd /workspace/ace
uv sync || uv sync --frozen

# 3) download base model weights
uv run python - <<'PY'
from huggingface_hub import snapshot_download
snapshot_download("ACE-Step/Ace-Step1.5", local_dir="/workspace/ace/checkpoints")
PY

# 4) train pure-instrumental Stage 1 LoRA
cd /workspace
printf 'y\n' | uv run --project /workspace/ace python /workspace/ace/train.py fixed \
  --checkpoint-dir /workspace/ace/checkpoints \
  --model-variant turbo \
  --device cuda --precision bf16 \
  --dataset-dir /workspace/data/preprocessed_tensors_stage1 \
  --output-dir /workspace/out \
  --adapter-type lora --rank 32 --alpha 64 --dropout 0.05 --lr 1e-4 \
  --batch-size 4 --gradient-accumulation 2 \
  --epochs 60 --save-every 10 --cfg-ratio 0.15 \
  --gradient-checkpointing --offload-encoder \
  --num-workers 0 --no-pin-memory --seed 42

# 5) upload results to HF model repo
uv run --project /workspace/ace python - <<'PY'
import os
from huggingface_hub import HfApi
api = HfApi()
repo = "mortadagzar/maqam-acestep-stage1-lora"
api.create_repo(repo, repo_type="model", private=True, exist_ok=True)
api.upload_folder(folder_path="/workspace/out", repo_id=repo, repo_type="model")
for log in ("/workspace/sidestep.log", "/workspace/ace/sidestep.log"):
    if os.path.exists(log):
        api.upload_file(path_or_fileobj=log, path_in_repo="sidestep.log", repo_id=repo, repo_type="model")
        break
print("uploaded results to", repo)
PY
echo "=== Maqam Stage1 LoRA job done: $(date -u) ==="
