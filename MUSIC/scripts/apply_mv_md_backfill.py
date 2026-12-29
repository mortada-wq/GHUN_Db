#!/usr/bin/env python3
"""
Apply validated full-track transcriptions back into maqams-vocal/*.md files in-place.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

MQ_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat")
MV_DIR = MQ_ROOT / "maqams-vocal"
BATCH_OUT_DIRS = [
    Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch/mv_full_batches"),
    Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch/mv_fast_pairs"),
]

sys.path.insert(0, str(MQ_ROOT / "MUSIC/vocal_tashkeel"))
from tashkeel_validator import validate_arabic_tashkeel


def update_md_lyrics(md_fp: Path, lyrics_block: str, vocal_flag: bool) -> None:
    txt = md_fp.read_text(encoding="utf-8")
    flag_str = "true" if vocal_flag else "false"
    if re.search(r"(?m)^vocal:\s*(?:true|false)\s*$", txt):
        txt = re.sub(r"(?m)^vocal:\s*(?:true|false)\s*$", f"vocal: {flag_str}", txt)

    if "## 3. Lyrics / Vocal Structure" in txt:
        head, _ = txt.split("## 3. Lyrics / Vocal Structure", 1)
        new_txt = head.rstrip() + "\n\n## 3. Lyrics / Vocal Structure\n" + lyrics_block.strip() + "\n"
    else:
        new_txt = txt.rstrip() + "\n\n## 3. Lyrics / Vocal Structure\n" + lyrics_block.strip() + "\n"
    md_fp.write_text(new_txt, encoding="utf-8")


def main() -> None:
    results_by_tid: dict[str, dict] = {}
    for b_dir in BATCH_OUT_DIRS:
        if not b_dir.is_dir():
            continue
        for b_fp in sorted(b_dir.glob("*.json")):
            try:
                items = json.loads(b_fp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if not isinstance(items, list):
                continue
            for item in items:
                if "tid" in item:
                    results_by_tid[str(item["tid"]).zfill(3)] = item

    counts = Counter()
    failed = []

    for tid, item in sorted(results_by_tid.items()):
        matches = list(MV_DIR.glob(f"{tid}_*.md"))
        if not matches:
            continue
        md_fp = matches[0]
        disp = item.get("disposition", "vocal_verified")

        if disp == "instrumental_only":
            update_md_lyrics(md_fp, "[Instrumental]", vocal_flag=False)
            counts["reclassified_instrumental"] += 1
        elif disp == "unintelligible_or_non_arabic":
            note = item.get("notes") or "Archival recording / non-Arabic lyrics"
            # Keep vocal: true if vocal but non-Arabic/unintelligible archival shellac, with explicit note tag
            tag = "[Archival Vocal - Non-Arabic or Unintelligible Shellac Recording]"
            if "persian" in note.lower() or "فارس" in md_fp.name or "turkish" in note.lower():
                tag = "[Vocal Performance - Persian / Non-Arabic Traditional Text]"
            update_md_lyrics(md_fp, tag, vocal_flag=True)
            counts["archival_or_non_arabic"] += 1
        else:
            reg = item.get("register", "iraqi_ammiyya")
            lyr = (item.get("lyrics") or "").strip()
            val = validate_arabic_tashkeel(
                lyr,
                raw_text=(item.get("raw_unvoweled_lyrics") or "").strip() or None,
                register=reg,
                language_code="ar",
            )
            if val["status"] != "PASS":
                failed.append((tid, val["critical_errors"]))
                continue
            update_md_lyrics(md_fp, lyr, vocal_flag=True)
            counts["vocal_backfilled_pass"] += 1

    print(f"Applied maqams-vocal/*.md updates: {dict(counts)}, failed={len(failed)}")
    if failed:
        for t, e in failed[:10]:
            print(f"  FAIL {t}: {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
