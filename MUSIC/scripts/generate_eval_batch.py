#!/usr/bin/env python3
"""
Deterministic Eval Batch Generator for ACE-Step 1.5 Before-vs-After Verification.

Generates WAV files for either the 10 Core Maqamat (fast ~2 min check) or all 50
held-out eval prompts with FIXED per-track seeds so BEFORE (Epoch 0 Base) and
AFTER (Epoch N LoRA) outputs are directly comparable on identical noise & prompts.

Run with ACE-Step-1.5's Python venv:
  "/Users/mortadagzar/Documents/allsahib/ghunn model/ACE-Step-1.5/.venv/bin/python" \
    scripts/generate_eval_batch.py \
    --out-dir acestep_training/eval_outputs/epoch_0_base \
    --core10-only
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

ACESTEP_ROOT = Path("/Users/mortadagzar/Documents/allsahib/ghunn model/ACE-Step-1.5")
MUSIC_ROOT = Path(__file__).resolve().parent.parent
EVAL_PROMPTS_JSON = MUSIC_ROOT / "acestep_training" / "manifests" / "eval_prompts_50.json"

CORE_10_MAQAM_IDS = [
    "maqam_rast",
    "maqam_bayyat",
    "maqam_saba",
    "maqam_hijaz",
    "maqam_husayni",
    "maqam_segah",
    "maqam_nahawand",
    "maqam_lami",
    "maqam_ajam_ushayran",
    "maqam_kurd",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate deterministic ACE-Step 1.5 eval WAVs.")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory for NNN.wav files")
    parser.add_argument("--lora-path", type=str, default=None, help="Optional LoRA/LoKr checkpoint dir (omit for BEFORE/Base)")
    parser.add_argument("--lora-scale", type=float, default=1.0, help="LoRA adapter scale")
    parser.add_argument("--core10-only", action="store_true", help="Generate 1 representative eval clip per core-10 maqam (10 clips)")
    parser.add_argument("--limit", type=int, default=None, help="Optional cap on number of clips to generate")
    parser.add_argument("--prompt-mode", choices=["theory", "concise"], default="theory", help="Which prompt variant to use")
    parser.add_argument("--steps", type=int, default=8, help="Inference steps (8 for turbo)")
    parser.add_argument("--base-seed", type=int, default=1000, help="Base deterministic seed")
    parser.add_argument("--device", type=str, default="auto", help="auto, mps, cuda, cpu")
    args = parser.parse_args()

    sys.path.insert(0, str(ACESTEP_ROOT))
    from acestep.handler import AceStepHandler
    from acestep.inference import GenerationConfig, GenerationParams, generate_music

    prompts_data = json.loads(EVAL_PROMPTS_JSON.read_text(encoding="utf-8"))["prompts"]
    if args.core10_only:
        selected = []
        seen = set()
        for p in prompts_data:
            dids = p.get("diarmaqar_ids") or []
            if len(dids) == 1 and dids[0] in CORE_10_MAQAM_IDS and dids[0] not in seen:
                seen.add(dids[0])
                selected.append(p)
        prompts = selected
    else:
        prompts = prompts_data
    if args.limit:
        prompts = prompts[:args.limit]

    args.out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = args.out_dir / "_tmp_gen"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    print(f"Initializing ACE-Step 1.5 turbo DiT on device={args.device} (low-RAM offload_to_cpu=True)...", flush=True)
    dit_handler = AceStepHandler()
    status_msg, ok = dit_handler.initialize_service(
        project_root=str(ACESTEP_ROOT),
        config_path="acestep-v15-turbo",
        device=args.device,
        offload_to_cpu=True,
        offload_dit_to_cpu=False,
        use_mlx_dit=False,
    )
    if not ok:
        raise RuntimeError(f"DiT init failed: {status_msg}")
    print("DiT ready:", status_msg, flush=True)

    if args.lora_path:
        print(f"Loading LoRA adapter: {args.lora_path} (scale={args.lora_scale})", flush=True)
        msg = dit_handler.add_lora(args.lora_path)
        print("LoRA status:", msg, flush=True)
        if hasattr(dit_handler, "set_lora_scale"):
            dit_handler.set_lora_scale(args.lora_scale)

    for idx, p in enumerate(prompts, 1):
        tid = p["track_id"]
        target_wav = args.out_dir / f"{tid}.wav"
        if target_wav.exists() and target_wav.stat().st_size > 1000:
            print(f"[{idx}/{len(prompts)}] Skipping existing {target_wav.name}", flush=True)
            continue
        seed = args.base_seed + int(tid)
        caption = p["prompt_theory"] if args.prompt_mode == "theory" else p["prompt_concise"]
        duration = float(p.get("duration_sec") or 30)

        print(f"[{idx}/{len(prompts)}] Generating {tid}.wav ({p['maqam']}, seed={seed}, {duration:.0f}s)...", flush=True)
        t0 = time.time()
        params = GenerationParams(
            task_type="text2music",
            thinking=False,
            caption=caption,
            lyrics="[Instrumental]",
            bpm=p.get("bpm"),
            keyscale="",
            timesignature=p.get("timesignature", ""),
            vocal_language="unknown",
            duration=duration,
            inference_steps=args.steps,
            guidance_scale=1.0,
            seed=seed,
        )
        config = GenerationConfig(batch_size=1, audio_format="wav", use_random_seed=False, seeds=[seed])
        result = generate_music(
            dit_handler,
            None,
            params=params,
            config=config,
            save_dir=str(tmp_dir),
        )
        if not result.success or not result.audios:
            print(f"  FAILED {tid}: {result.status_message}")
            continue
        gen_path = Path(result.audios[0]["path"])
        shutil.move(str(gen_path), str(target_wav))
        print(f"  saved {target_wav.name} in {time.time() - t0:.1f}s", flush=True)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"\nDone! Generated {len(prompts)} deterministic eval clips in {args.out_dir}")


if __name__ == "__main__":
    main()
