#!/usr/bin/env python3
"""
Download 38-42s 48kHz 192kbps stereo MP3 vocal windows for all 144 discovered YouTube candidates
into /Users/mortadagzar/Documents/allsahib/maqamat/atwar-rifi-and-maqamat/.
Total disk footprint: ~135 MB (safe inside 1.8 GB free disk).
"""

from __future__ import annotations

import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MQ_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat")
OUT_DIR = MQ_ROOT / "atwar-rifi-and-maqamat"
PLAN_PATH = Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch/atwar_maqamat_yt_plan.json")
DL_MANIFEST = OUT_DIR / "download_manifest.json"


def probe_dur(fp: Path) -> float:
    r = subprocess.run(
        ["/opt/homebrew/bin/ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(fp)],
        capture_output=True, text=True,
    )
    try:
        return round(float(r.stdout.strip()), 2)
    except Exception:
        return 0.0


def download_one(task: tuple[str, dict]) -> dict | None:
    clip_id, item = task
    dst_mp3 = OUT_DIR / f"{clip_id}.mp3"
    if dst_mp3.exists() and dst_mp3.stat().st_size > 100_000:
        d = probe_dur(dst_mp3)
        if 15 <= d <= 60:
            return {**item, "clip_id": clip_id, "audio_path": str(dst_mp3), "clip_duration_sec": int(round(d)), "slice_window": "cached"}

    dur = float(item["duration_sec"])
    # Choose active vocal window skipping opening instrumental/announcement intro
    if dur <= 55:
        s0 = 5
        s1 = int(min(dur - 1, 45))
    elif dur <= 150:
        s0 = 20
        s1 = 58
    else:
        s0 = 35
        s1 = 73

    sec_spec = f"*{s0}-{s1}"
    out_tmpl = str(OUT_DIR / f"{clip_id}.%(ext)s")
    cmd = [
        "/opt/homebrew/bin/yt-dlp",
        "--js-runtimes", "deno:/opt/homebrew/bin/deno",
        "--no-playlist", "--no-warnings", "-q",
        "-x", "--audio-format", "mp3", "--audio-quality", "192K",
        "--postprocessor-args", "ffmpeg:-ar 48000 -ac 2",
        "--download-sections", sec_spec,
        "-o", out_tmpl,
        item["youtube_url"],
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if r.returncode == 0 and dst_mp3.exists() and dst_mp3.stat().st_size > 80_000:
            d = probe_dur(dst_mp3)
            if 15 <= d <= 60:
                return {
                    **item,
                    "clip_id": clip_id,
                    "audio_path": str(dst_mp3),
                    "clip_duration_sec": int(round(d)),
                    "slice_window": f"{s0}s-{s1}s",
                }
        dst_mp3.unlink(missing_ok=True)
    except Exception:
        dst_mp3.unlink(missing_ok=True)
    return None


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    by_class = plan["by_class"]

    tasks: list[tuple[str, dict]] = []
    for cid, items in by_class.items():
        for idx, it in enumerate(items, start=1):
            clip_id = f"{cid}_{idx:03d}"
            tasks.append((clip_id, it))

    print(f"Downloading {len(tasks)} authentic 38s 48kHz clips across {len(by_class)} classes (6 parallel workers)...", flush=True)
    with ThreadPoolExecutor(max_workers=6) as ex:
        results = list(ex.map(download_one, tasks))

    ok_items = [r for r in results if r is not None]
    counts = Counter(r["class_id"] for r in ok_items)
    DL_MANIFEST.write_text(json.dumps(ok_items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"\nDownloaded & verified {len(ok_items)}/{len(tasks)} 48kHz MP3 clips!")
    for cid, cnt in sorted(counts.items()):
        print(f"  {cid:28s}: {cnt} clips")


if __name__ == "__main__":
    main()
