#!/usr/bin/env python3
"""
Build duration-balanced batches for full-track maqams-vocal/*.md transcription.
"""

from __future__ import annotations

import json
from pathlib import Path

MQ_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat")
AUDIT_PATH = Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch/maqams_vocal_407_audit.json")
OUT_BATCHES_MANIFEST = Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch/mv_239_batches_plan.json")


def audio_windows_ms(dur_sec: float) -> list[dict[str, int]]:
    """Compute read_file AudioOptions windows (max 15 min per window, up to 30 min total)."""
    total_ms = int(round(dur_sec * 1000))
    if total_ms <= 300_000:
        return []  # default 5-min window covers entire file without AudioOptions
    if total_ms <= 1_200_000:  # up to 20 min in single window (max allowed is 30 min)
        return [{"StartTime": 0, "EndTime": total_ms}]
    # For >20 min compilations, take two representative 12-min windows
    w1_end = min(total_ms, 720_000)
    w2_start = min(w1_end, max(0, total_ms // 2 - 180_000))
    w2_end = min(total_ms, w2_start + 720_000)
    return [{"StartTime": 0, "EndTime": w1_end}, {"StartTime": w2_start, "EndTime": w2_end}]


def main() -> None:
    tracks = json.loads(AUDIT_PATH.read_text(encoding="utf-8"))
    prompts_202 = json.loads((MQ_ROOT / "MUSIC/acestep_1_5_dataset/iraqi_authentic_songs_acestep_1_5_prompts.json").read_text(encoding="utf-8"))
    by_id_202 = {p["id"]: p for p in prompts_202}

    pending = [t for t in tracks if not t["is_meta_inst"] and t["num_ar_lines"] < 2 and t["audio_local"]]

    enriched = []
    for t in pending:
        cand_lyrics = ""
        if t["original_file"]:
            stem = Path(t["original_file"]).stem
            p = by_id_202.get(stem)
            if p and p.get("lyrics_status") == "verified_iraqi_tashkeel":
                cand_lyrics = p.get("lyrics", "")

        style_low = (t["style"] or "").lower()
        suggested_reg = (
            "fusha_maqam"
            if ("classical maqam" in style_low and int(t["tid"]) <= 248)
            else "iraqi_ammiyya"
        )
        enriched.append({
            "tid": t["tid"],
            "md_path": t["md_path"],
            "audio_path": t["audio_path"],
            "duration_sec": t["duration_sec"],
            "audio_windows": audio_windows_ms(t["duration_sec"]),
            "title": t["title"],
            "artist": t["artist"],
            "maqam": t["maqam"],
            "style": t["style"],
            "suggested_register": suggested_reg,
            "candidate_lyrics_if_any": cand_lyrics,
        })

    # Pack into batches: max 5 tracks per batch AND max 2100s (~35 min, ~67k audio tokens) per batch
    MAX_TRACKS = 5
    MAX_BATCH_SEC = 2100.0
    batches = []
    cur: list[dict] = []
    cur_sec = 0.0

    for item in enriched:
        eff_sec = min(item["duration_sec"], 1440.0)
        if cur and (len(cur) >= MAX_TRACKS or (cur_sec + eff_sec) > MAX_BATCH_SEC):
            batches.append(cur)
            cur = []
            cur_sec = 0.0
        cur.append(item)
        cur_sec += eff_sec
    if cur:
        batches.append(cur)

    plan = [
        {"batch_id": f"mv_batch_{i + 1:03d}", "tracks": b, "total_sec": round(sum(x["duration_sec"] for x in b), 1)}
        for i, b in enumerate(batches)
    ]
    OUT_BATCHES_MANIFEST.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Prepared {len(plan)} duration-balanced batches across {len(enriched)} local vocal tracks.")
    print("Sample batch sizes:", [(p["batch_id"], len(p["tracks"]), p["total_sec"]) for p in plan[:6]])


if __name__ == "__main__":
    main()
