#!/usr/bin/env python3
"""
Create compact 75s vocal summary MP3s (opening vocal verse + closing basta, 64kbps mono ~550KB)
for the remaining maqams-vocal tracks so read_file never injects 25-minute full MP3s or triggers compaction.
"""

from __future__ import annotations

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRATCH = Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch")
PLAN_PATH = SCRATCH / "mv_239_batches_plan.json"
BATCH_OUT_DIR = SCRATCH / "mv_full_batches"
FAST_OUT_DIR = SCRATCH / "mv_fast_pairs"
SNIP_DIR = SCRATCH / "mv_snippets"
OUT_SNIP_PLAN = SCRATCH / "mv_snippets_plan.json"


def make_snippet(item: dict) -> dict:
    tid = str(item["tid"]).zfill(3)
    src = Path(item["audio_path"])
    dur = float(item["duration_sec"])
    dst = SNIP_DIR / f"mv_{tid}.mp3"
    if dst.exists() and dst.stat().st_size > 8000:
        return {**item, "snippet_path": str(dst)}

    if dur <= 85.0:
        cmd = [
            "ffmpeg", "-nostdin", "-y", "-v", "error",
            "-i", str(src),
            "-ac", "1", "-ar", "24000", "-b:a", "64k", str(dst),
        ]
    else:
        # Take 40s after intro (min 20s or 12% in) + 35s from closing basta (75% in)
        s1 = round(min(30.0, dur * 0.12), 1)
        s2 = round(max(s1 + 42.0, dur * 0.72), 1)
        t2 = round(min(35.0, max(10.0, dur - s2 - 2.0)), 1)
        cmd = [
            "ffmpeg", "-nostdin", "-y", "-v", "error",
            "-ss", str(s1), "-t", "40", "-i", str(src),
            "-ss", str(s2), "-t", str(t2), "-i", str(src),
            "-filter_complex", "[0:a][1:a]concat=n=2:v=0:a=1[out]",
            "-map", "[out]", "-ac", "1", "-ar", "24000", "-b:a", "64k", str(dst),
        ]
    subprocess.run(cmd, check=False)
    return {**item, "snippet_path": str(dst) if dst.exists() else str(src)}


def main() -> None:
    SNIP_DIR.mkdir(parents=True, exist_ok=True)
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))

    done_tids = set()
    for d in (BATCH_OUT_DIR, FAST_OUT_DIR):
        if not d.is_dir():
            continue
        for fp in sorted(d.glob("*.json")):
            r = subprocess.run(
                ["python3", "/Users/mortadagzar/Documents/allsahib/maqamat/MUSIC/scripts/verify_mv_full_batch.py", str(fp)],
                capture_output=True, text=True,
            )
            if r.returncode == 0:
                for it in json.loads(fp.read_text(encoding="utf-8")):
                    done_tids.add(str(it["tid"]).zfill(3))

    rem = [t for entry in plan for t in entry["tracks"] if str(t["tid"]).zfill(3) not in done_tids]
    print(f"Building 75s vocal snippets for {len(rem)} remaining tracks (already done={len(done_tids)})...")
    with ThreadPoolExecutor(max_workers=8) as ex:
        snipped = list(ex.map(make_snippet, rem))

    OUT_SNIP_PLAN.write_text(json.dumps(snipped, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Created {len(snipped)} snippets -> {OUT_SNIP_PLAN}")


if __name__ == "__main__":
    main()
