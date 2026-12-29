#!/usr/bin/env python3
"""
Validator CLI for full-track maqams-vocal/*.md transcription & Iraqi/Classical tashkeel batches.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "/Users/mortadagzar/Documents/allsahib/maqamat/MUSIC/vocal_tashkeel")
from tashkeel_validator import validate_arabic_tashkeel


def strip_case_c_word_final_sukun(text: str) -> str:
    out = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s.startswith("["):
            out.append(ln)
            continue
        out.append(re.sub(r"\u0652(?=\s|[،؟!.,؛]|$)", "", ln))
    return "\n".join(out)


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: verify_mv_full_batch.py <batch_json_path>")
        raise SystemExit(2)

    fp = Path(sys.argv[1])
    items = json.loads(fp.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        print("ERROR: JSON root must be a list of track objects.")
        raise SystemExit(1)

    all_ok = True
    for item in items:
        tid = item.get("tid", "unknown")
        disp = item.get("disposition", "vocal_verified")
        if disp in ("instrumental_only", "unintelligible_or_non_arabic"):
            print(f"NON-VOCAL [{tid}] -> {disp} ({item.get('notes', '')[:60]})")
            continue

        reg = item.get("register", "iraqi_ammiyya")
        if reg not in ("iraqi_ammiyya", "fusha_maqam"):
            print(f"FAIL [{tid}]: invalid register={reg!r} (must be 'iraqi_ammiyya' or 'fusha_maqam')")
            all_ok = False
            continue

        lyr = (item.get("lyrics") or "").strip()
        if reg == "iraqi_ammiyya":
            lyr = strip_case_c_word_final_sukun(lyr)
            item["lyrics"] = lyr
        raw = (item.get("raw_unvoweled_lyrics") or "").strip() or None

        res = validate_arabic_tashkeel(
            lyr,
            raw_text=raw,
            register=reg,
            language_code="ar",
        )
        item["validation"] = res
        if res["status"] != "PASS":
            all_ok = False
            print(f"FAIL [{tid}] ({reg}, coverage={res['harakat_coverage_pct']}%):")
            for err in res["critical_errors"]:
                print(f"  - CRITICAL: {err}")
            for wrn in res["warnings"]:
                print(f"  - WARN: {wrn}")
        else:
            print(f"PASS [{tid}] ({reg}, coverage={res['harakat_coverage_pct']}%)")

    fp.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not all_ok:
        print("\nBATCH FAILED VALIDATION — fix the FAIL tracks above and re-run verify_mv_full_batch.py!")
        raise SystemExit(1)
    print(f"\nALL TRACKS IN {fp.name} PASSED VALIDATION!")


if __name__ == "__main__":
    main()
