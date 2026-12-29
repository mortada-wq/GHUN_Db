#!/usr/bin/env python3
"""Map all local vocal audio files to existing verified lyric sources & build transcription queue."""

from __future__ import annotations

import csv
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

SF_DATALESS = 0x40000000
MQ_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat")
MUSIC_ROOT = MQ_ROOT / "MUSIC"
GENERAL_SONGS_DIR = Path("/Users/mortadagzar/Documents/allsahib/sahib/music bank/general_songs")
OUT_MANIFEST_DIR = Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch")


def is_local(p: Path | str) -> bool:
    try:
        st = os.lstat(p)
        return not (getattr(st, "st_flags", 0) & SF_DATALESS) and st.st_size > 0
    except Exception:
        return False


def norm_ar(text: str) -> str:
    s = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text or "")
    for src, dst in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي"), ("گ", "ك"), ("چ", "ج")):
        s = s.replace(src, dst)
    s = re.sub(r"[^\u0600-\u06FF0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm_maqam(raw: str) -> str:
    r = (raw or "").strip().lower()
    if not r or r in ("iraqi maqam", "iraqi song", "iraqi vocal", "iraqi rifi", "rifi", "unknown"):
        return "other_iraqi"
    if "rast" in r or "رست" in r:
        return "rast"
    if "bayat" in r or "بيات" in r:
        return "bayati"
    if "hijaz" in r or "hujaz" in r or "حجاز" in r:
        return "hijaz"
    if "saba" in r or "صبا" in r:
        return "saba"
    if "sikah" in r or "segah" in r or "sigah" in r or "sega" in r or "huzam" in r or "sharqi dokah" in r:
        return "sikah"
    if "husayn" in r or "awj" in r or "arwah" in r or "حسيني" in r or "اوج" in r:
        return "husayni_awj"
    if "mansur" in r or "منصوري" in r:
        return "mansuri"
    if "lami" in r or "dasht" in r or "لامي" in r or "دشت" in r:
        return "lami_dasht"
    if "kurd" in r or "كرد" in r:
        return "kurd"
    if "nahawand" in r or "نهاوند" in r:
        return "nahawand"
    return r.replace(" ", "_")


def parse_mmss(ts: str) -> float:
    parts = ts.strip().split(":")
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    return 0.0


def parse_general_song_windows(txt_path: Path) -> list[dict[str, Any]]:
    txt = txt_path.read_text(encoding="utf-8", errors="ignore")
    # Match blocks starting with [m:ss - m:ss] Section
    pattern = re.compile(
        r"\[(\d+:\d{2})\s*-\s*(\d+:\d{2})\]\s*([^\n—\-]+).*?\nLyrics\s*&\s*Phonetic\s*Scripting:\s*\n(.*?)(?=\nVocal\s*Delivery|\n---|\Z)",
        re.S,
    )
    ar_re = re.compile(r"[\u0600-\u06FF]")
    windows = []
    for m in pattern.finditer(txt):
        s_sec = parse_mmss(m.group(1))
        e_sec = parse_mmss(m.group(2))
        sec_name = m.group(3).strip()
        lyr_raw = m.group(4).strip()
        ar_lines = [
            ln.strip()
            for ln in lyr_raw.splitlines()
            if ln.strip() and not ln.strip().startswith("[") and not ln.strip().startswith("(") and ar_re.search(ln)
        ]
        if ar_lines and (e_sec - s_sec) >= 12:
            windows.append({
                "start_sec": s_sec,
                "end_sec": e_sec,
                "duration_sec": round(e_sec - s_sec, 1),
                "section": sec_name,
                "arabic_lines": ar_lines,
            })
    return windows


def main() -> None:
    # 1. Index maqams-vocal/*.md + *.mp3
    mv_dir = MQ_ROOT / "maqams-vocal"
    slug_to_mv: dict[str, dict[str, Any]] = {}
    mv_tracks: list[dict[str, Any]] = []

    for md_fp in sorted(mv_dir.glob("*.md")):
        if md_fp.name == "README.md" or not is_local(md_fp):
            continue
        txt = md_fp.read_text(encoding="utf-8", errors="ignore")
        get_f = lambda k: (re.search(rf'{k}:\s*"([^"]*)"', txt) or [None, ""])[1]
        audio_fn = get_f("audio_file") or (md_fp.stem + ".mp3")
        orig_fn = get_f("original_file")
        audio_fp = mv_dir / audio_fn
        if not is_local(audio_fp):
            continue
        maq_raw = get_f("maqam")
        style_raw = get_f("style")
        title_raw = get_f("title")
        artist_raw = get_f("artist")
        dur_m = re.search(r"duration_sec:\s*([0-9.]+)", txt)
        bpm_m = re.search(r"bpm:\s*([0-9]+)", txt)
        cap = ""
        if "## 2. Description & Generation Caption" in txt:
            cap = txt.split("## 2. Description & Generation Caption")[1].split("## 3.")[0].strip()
        lyr = ""
        if "## 3. Lyrics / Vocal Structure" in txt:
            lyr = txt.split("## 3. Lyrics / Vocal Structure")[1].strip()
        ar_lines = [
            ln.strip()
            for ln in lyr.splitlines()
            if ln.strip() and not ln.strip().startswith("[") and re.search(r"[\u0600-\u06FF]", ln)
        ]
        is_taqsim = any(w in (style_raw + " " + md_fp.name).lower() for w in ("taqsim", "تقسيم", "instrumental", "عزف منفرد", "عزف سنطور"))
        rec = {
            "track_id": get_f("track_id") or md_fp.name[:3],
            "md_path": str(md_fp),
            "audio_path": str(audio_fp),
            "original_file": orig_fn,
            "title": title_raw,
            "artist": artist_raw,
            "maqam_raw": maq_raw,
            "maqam_group": norm_maqam(maq_raw),
            "style": style_raw,
            "bpm": int(bpm_m.group(1)) if bpm_m else None,
            "duration_sec": float(dur_m.group(1)) if dur_m else None,
            "caption": cap,
            "lyrics": lyr,
            "num_ar_lines": len(ar_lines),
            "is_taqsim": is_taqsim,
        }
        mv_tracks.append(rec)
        if orig_fn:
            slug_to_mv[Path(orig_fn).stem] = rec

    # 2. Match general_songs/*.txt time-mapped windows to local maqams-vocal MP3s!
    matched_general_windows = []
    for txt_fp in sorted(GENERAL_SONGS_DIR.glob("*.txt")):
        if not is_local(txt_fp):
            continue
        stem = txt_fp.stem
        rec = slug_to_mv.get(stem)
        if not rec:
            continue
        wins = parse_general_song_windows(txt_fp)
        for w in wins:
            matched_general_windows.append({
                "slug": stem,
                "maqam_group": rec["maqam_group"],
                "maqam_raw": rec["maqam_raw"],
                "audio_path": rec["audio_path"],
                "bpm": rec["bpm"],
                "caption": rec["caption"],
                **w,
            })

    # 3. Match train_lyrics_ready.jsonl (63 verified songs) via slug!
    tlr_fp = MUSIC_ROOT / "the_golden_list" / "hf_export" / "train_lyrics_ready.jsonl"
    tlr_matched = 0
    if is_local(tlr_fp):
        for ln in tlr_fp.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            ap = r.get("audio_path") or ""
            stem = Path(ap).stem
            if stem in slug_to_mv:
                tlr_matched += 1

    # 4. Summarize untranscribed maqams-vocal tracks by maqam_group (for under-represented maqams!)
    untranscribed_mv = [t for t in mv_tracks if not t["is_taqsim"] and t["num_ar_lines"] < 2]
    untrans_by_maq = Counter(t["maqam_group"] for t in untranscribed_mv)
    with_lyrics_by_maq = Counter(t["maqam_group"] for t in mv_tracks if not t["is_taqsim"] and t["num_ar_lines"] >= 2)
    win_by_maq = Counter(w["maqam_group"] for w in matched_general_windows if 15 <= w["duration_sec"] <= 60)

    print(f"Total local maqams-vocal tracks: {len(mv_tracks)} (taqsim={sum(1 for x in mv_tracks if x['is_taqsim'])})")
    print(f"  Tracks WITH Arabic lyrics: {sum(with_lyrics_by_maq.values())} -> {dict(with_lyrics_by_maq)}")
    print(f"  Time-mapped 15-60s vocal windows from general_songs/*.txt: {sum(win_by_maq.values())} -> {dict(win_by_maq)}")
    print(f"  train_lyrics_ready.jsonl matched via original_file slug: {tlr_matched}/63")
    print(f"  Untranscribed vocal tracks in maqams-vocal: {len(untranscribed_mv)} -> {dict(untrans_by_maq)}")

    # Save audit JSON for next step
    out_json = OUT_MANIFEST_DIR / "vocal_sources_audit.json"
    out_json.write_text(
        json.dumps(
            {
                "mv_tracks": mv_tracks,
                "matched_general_windows": matched_general_windows,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print("Saved:", out_json)


if __name__ == "__main__":
    main()
