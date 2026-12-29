#!/usr/bin/env python3
"""
Portable RunPod/CUDA Eval Batch Generator for ACE-Step 1.5 Before-vs-After Checks.
Generates deterministic WAVs on identical seeds for Epoch 0 (Base) and Epoch N (LoRA).
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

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
    parser = argparse.ArgumentParser(description="Portable ACE-Step 1.5 deterministic eval generator.")
    parser.add_argument("--acestep-root", type=Path, required=True)
    parser.add_argument("--eval-prompts", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--lora-path", type=str, default=None)
    parser.add_argument("--lora-scale", type=float, default=1.0)
    parser.add_argument("--core10-only", action="store_true")
    parser.add_argument("--prompt-mode", choices=["theory", "concise"], default="theory")
    parser.add_argument("--steps", type=int, default=8)
    parser.add_argument("--base-seed", type=int, default=1000)
    parser.add_argument("--device", type=str, default="cuda")
    args = parser.parse_args()

    sys.path.insert(0, str(args.acestep_root))
    from acestep.handler import AceStepHandler
    from acestep.inference import GenerationConfig, GenerationParams, generate_music

    prompts_data = json.loads(args.eval_prompts.read_text(encoding="utf-8"))["prompts"]
    if args.core10_only:
        prompts, seen = [], set()
        for p in prompts_data:
            dids = p.get("diarmaqar_ids") or []
            if len(dids) == 1 and dids[0] in CORE_10_MAQAM_IDS and dids[0] not in seen:
                seen.add(dids[0])
                prompts.append(p)
    else:
        prompts = prompts_data

    args.out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = args.out_dir / "_tmp_gen"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    dit_handler = AceStepHandler()
    status_msg, ok = dit_handler.initialize_service(
        project_root=str(args.acestep_root),
        config_path="acestep-v15-turbo",
        device=args.device,
        offload_to_cpu=False,
        use_mlx_dit=False,
    )
    if not ok:
        raise RuntimeError(f"DiT init failed: {status_msg}")
    print("DiT ready:", status_msg, flush=True)

    if args.lora_path:
        msg = dit_handler.add_lora(args.lora_path)
        print("LoRA status:", msg, flush=True)
        if not str(msg).startswith("✅"):
            raise RuntimeError(f"Failed to load LoRA from {args.lora_path}: {msg}")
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
        result = generate_music(dit_handler, None, params=params, config=config, save_dir=str(tmp_dir))
        if not result.success or not result.audios:
            print(f"  FAILED {tid}: {result.status_message}", flush=True)
            continue
        shutil.move(str(result.audios[0]["path"]), str(target_wav))
        print(f"[{idx}/{len(prompts)}] {target_wav.name} ({p['maqam']}) saved in {time.time() - t0:.1f}s", flush=True)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"Done! {len(prompts)} clips saved to {args.out_dir}", flush=True)


if __name__ == "__main__":
    main()
