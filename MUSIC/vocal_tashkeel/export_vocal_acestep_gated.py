#!/usr/bin/env python3
"""
Approval-Gated ACE-Step 1.5 Vocal Dataset Exporter (Stage 2 — LOCKED UNTIL TASHKEEL APPROVED).

Refuses to export ANY vocal clip unless ALL of the following pass:
  1. tashkeel_status == "approved" (explicit human approval after reading/listening)
  2. tashkeel_validator.validate_arabic_tashkeel() returns PASS (0 critical errors, >=70% harakat)
  3. language == "ar" (exact ACE-Step 1.5 ISO language code)
  4. duration is an int in [15, 60] seconds (phrase-aligned vocal window)
  5. keyscale == "" (never forces Western 12-TET major/minor on microtonal maqam)
  6. Audio WAV/FLAC file exists on disk
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from tashkeel_validator import validate_arabic_tashkeel


def main() -> None:
    parser = argparse.ArgumentParser(description="Approval-gated ACE-Step 1.5 vocal dataset exporter.")
    parser.add_argument("--approved-manifest", type=Path, required=True, help="JSON list of candidate vocal clips")
    parser.add_argument("--out-json", type=Path, required=True, help="Output official ACE-Step 1.5 dataset JSON")
    parser.add_argument("--min-clips", type=int, default=60, help="Minimum approved clips required to unlock export")
    args = parser.parse_args()

    items: list[dict[str, Any]] = json.loads(args.approved_manifest.read_text(encoding="utf-8"))
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []

    for item in items:
        cid = item.get("id", "unknown")
        reasons: list[str] = []

        if item.get("tashkeel_status") != "approved":
            reasons.append(f"tashkeel_status={item.get('tashkeel_status')!r} (must be 'approved')")

        audio_path = Path(item.get("audio_path", ""))
        if not audio_path.is_file():
            reasons.append(f"missing audio file: {audio_path}")

        dur = int(round(float(item.get("duration") or 0)))
        if not (15 <= dur <= 60):
            reasons.append(f"duration={dur}s outside phrase-aligned 15-60s range")

        val = validate_arabic_tashkeel(
            item.get("lyrics", ""),
            raw_text=item.get("raw_unvoweled_lyrics"),
            register=item.get("register", "iraqi_ammiyya"),
            language_code=item.get("language", ""),
        )
        if val["status"] != "PASS":
            reasons.extend(val["critical_errors"])

        if reasons:
            rejected.append({"id": cid, "reasons": reasons})
            continue

        accepted.append({
            "id": cid,
            "audio_path": str(audio_path.resolve()),
            "filename": audio_path.name,
            "caption": item["caption"],
            "genre": item.get("genre", ""),
            "lyrics": item["lyrics"].strip(),
            "raw_lyrics": item["lyrics"].strip(),
            "formatted_lyrics": item["lyrics"].strip(),
            "bpm": item.get("bpm"),
            "keyscale": "",
            "timesignature": item.get("timesignature", ""),
            "duration": dur,
            "language": "ar",
            "is_instrumental": False,
            "custom_tag": "iraqi maqam vocal",
            "labeled": True,
            "prompt_override": None,
        })

    print(f"Gate check: {len(accepted)} APPROVED & PASSED | {len(rejected)} REJECTED")
    if len(accepted) < args.min_clips:
        print(
            f"BLOCKED: Only {len(accepted)} approved vocal clips passed (minimum required: {args.min_clips}).\n"
            "Fix Arabic tashkeel and approve clips first — Stage 2 vocal dataset NOT written."
        )
        raise SystemExit(1)

    dataset = {
        "metadata": {
            "name": f"iraqi_maqamat_stage2_vocal_approved_{len(accepted)}",
            "custom_tag": "iraqi maqam vocal",
            "tag_position": "prepend",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "num_samples": len(accepted),
            "all_instrumental": False,
            "genre_ratio": 25,
        },
        "samples": accepted,
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(dataset, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"UNLOCKED & EXPORTED: {args.out_json} ({len(accepted)} tashkeel-approved vocal clips)")


if __name__ == "__main__":
    main()
