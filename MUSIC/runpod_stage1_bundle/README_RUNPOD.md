# RunPod Stage 1 — Pure Instrumental Iraqi Maqām LoRA (ACE-Step 1.5)

> **Vocal training is strictly locked out** (`0` vocal clips — 328 class-balanced tensors from 168 pure-instrumental 48 kHz WAVs).

## Pod Setup Checklist (Before You Click Deploy)
- **GPU:** RTX 4090 (24 GB, ~$0.44/hr) or A100 40/80 GB
- **Template:** Official RunPod PyTorch image (includes `runpodctl` for auto-shutdown)
- **Disk:** At least **40 GB** Container/Volume disk (for ACE-Step 1.5 turbo weights + tensors + checkpoints)
- **SSH Public Key:** Make sure `~/.ssh/id_runpod_training.pub` is added in RunPod Settings → SSH Public Keys
- **Connection type:** Use **SSH over exposed TCP** (gives you `<POD_IP>` and `<POD_PORT>`) — required for `rsync`/`scp`.

## One-Command Run + Auto-Shutdown (Never Left Charging)

From your Mac, pass the Pod's exposed TCP `<POD_IP>` and `<POD_PORT>`:

```bash
bash /Users/mortadagzar/Documents/allsahib/chun/MUSIC/runpod_stage1_bundle/launch_runpod_and_autostop.sh <POD_IP> <POD_PORT>
```

What this automatically does (~15–25 min total):
1. Keeps your Mac awake (`caffeinate`) and tests GPU + SSH first
2. Uploads the **1.1 GB** bundle (`rsync -avLP`, dereferencing all 328 `.pt` tensors)
3. Runs `runpod_acestep_stage1.sh` on the Pod (Epoch 0 Base eval → 60-epoch LoRA training → Epoch 20 / Epoch 40 / Final eval → DiArMaqAr microtonal scoring → archives `/workspace/stage1_results.tar.gz`)
4. Downloads and verifies `adapter_model.safetensors` into `acestep_training/runpod_results/`
5. **Immediately terminates the Pod** (`runpodctl remove pod`) once the download is verified (**$0.00/hr**).
   - Pass `--stop-only` as a 3rd arg if you want to **stop** (pause GPU billing) instead of terminating.
   - If anything errors or your Mac loses internet, both the Mac exit trap and a **90-minute pod-side watchdog** automatically stop the Pod so it can never sit idle charging.

## After Download: Local Before/After + Blind A/B Scorecard

```bash
"/Users/mortadagzar/Documents/allsahib/maqamat/ maqams-instrumental/.venv/bin/python" \
  /Users/mortadagzar/Documents/allsahib/chun/MUSIC/scripts/compare_before_after.py \
  --before-dir /Users/mortadagzar/Documents/allsahib/chun/MUSIC/acestep_training/runpod_results/eval_outputs/epoch_0_base \
  --after-dir /Users/mortadagzar/Documents/allsahib/chun/MUSIC/acestep_training/runpod_results/eval_outputs/final \
  --out /Users/mortadagzar/Documents/allsahib/chun/MUSIC/acestep_training/runpod_results/reports/before_vs_after_final.json \
  --make-blind-sheet /Users/mortadagzar/Documents/allsahib/chun/MUSIC/acestep_training/runpod_results/reports/blind_ab_final.md
```
