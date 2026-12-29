#!/usr/bin/env python3
"""
Phrase-Aligned Vocal Slicer & Instrumental Sidecar Stager for ACE-Step 1.5.

Creates /Users/mortadagzar/Documents/allsahib/maqamat/MUSIC/acestep_1_5_vocal_dataset/ with:
  - vocal/<maqam>_<NNN>.mp3 (48kHz 192kbps stereo MP3, 25-45s vocal-active phrase windows)
  - instrumental/inst_<NNNN>.wav (zero-byte APFS hardlinks from local segments/instrumental/*.wav + sidecars)
  - candidate_vocal_manifest.json (metadata + reference lyrics where available, ready for transcription/verification)
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

SF_DATALESS = 0x40000000
MQ_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat")
MUSIC_ROOT = MQ_ROOT / "MUSIC"
SEG_ROOT = MQ_ROOT / "_excluded" / "maqams-vocal-pipeline-backup" / "segments"
DATASET_ROOT = MUSIC_ROOT / "acestep_1_5_vocal_dataset"
VOCAL_OUT_DIR = DATASET_ROOT / "vocal"
INST_OUT_DIR = DATASET_ROOT / "instrumental"
AUDIT_JSON = Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch/vocal_sources_audit.json")

# Known solo instrumentalists to exclude from vocal pool
INSTRUMENTAL_ARTISTS = {
    "munir bashir", "jamil bashir", "salman shukur", "naseer shamma", "amir elsaffar",
    "yusuf pataw", "hugi pataw", "mohamed zaki darwish", "azzuri harun", "ghanem haddad",
}


def is_local(p: Path | str) -> bool:
    try:
        st = os.lstat(p)
        return not (getattr(st, "st_flags", 0) & SF_DATALESS) and st.st_size > 0
    except Exception:
        return False


def decode_16k_mono(audio_path: Path) -> np.ndarray:
    cmd = [
        "ffmpeg", "-nostdin", "-v", "error",
        "-i", str(audio_path),
        "-ac", "1", "-ar", "16000", "-f", "s16le", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    if proc.returncode != 0 or not proc.stdout:
        return np.zeros(0, dtype=np.float32)
    pcm = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32768.0
    return pcm


def find_vocal_windows(
    pcm: np.ndarray,
    sr: int = 16000,
    num_windows: int = 1,
    target_dur: float = 34.0,
    min_dur: float = 25.0,
    max_dur: float = 44.0,
    skip_intro_sec: float = 12.0,
) -> list[tuple[float, float]]:
    """Find non-overlapping 25-44s windows with highest sustained vocal-formant energy, aligned to phrase dips."""
    total_sec = len(pcm) / sr
    if total_sec < 16.0:
        return []
    if total_sec <= max_dur:
        return [(0.0, round(total_sec, 2))]

    hop = int(0.25 * sr)  # 0.25s frames
    win_len = int(0.50 * sr)
    n_frames = max(1, (len(pcm) - win_len) // hop + 1)
    freqs = np.fft.rfftfreq(win_len, d=1.0 / sr)
    vocal_mask = (freqs >= 320) & (freqs <= 3200)
    high_mask = freqs > 4500
    hann = np.hanning(win_len)

    rms = np.zeros(n_frames, dtype=np.float32)
    vocal_score = np.zeros(n_frames, dtype=np.float32)

    for i in range(n_frames):
        seg = pcm[i * hop : i * hop + win_len]
        if len(seg) < win_len:
            break
        rms[i] = np.sqrt(np.mean(seg * seg) + 1e-10)
        spec = np.abs(np.fft.rfft(seg * hann)) + 1e-8
        v_e = float(np.mean(spec[vocal_mask] ** 2))
        h_e = float(np.mean(spec[high_mask] ** 2)) + 1e-8
        # Sustained vocal formants strongly dominate 320-3200 Hz vs >4.5kHz percussive/santur transients
        flatness = float(np.exp(np.mean(np.log(spec[vocal_mask]))) / (np.mean(spec[vocal_mask]) + 1e-8))
        tonality = max(0.0, 1.0 - flatness * 1.8)
        vocal_score[i] = np.log1p(v_e * 1e4) * tonality * min(2.0, (v_e / (h_e * 4.0 + 1e-8)) ** 0.25)

    # Penalize intro & tail fadeout
    start_f = int(min(skip_intro_sec, total_sec * 0.18) / 0.25)
    end_f = max(start_f + int(min_dur / 0.25) + 1, int((total_sec - 3.0) / 0.25))
    win_f = int(target_dur / 0.25)

    used = np.zeros(n_frames, dtype=bool)
    chosen: list[tuple[float, float]] = []

    for _ in range(num_windows):
        best_s = -1
        best_val = -1.0
        for f0 in range(start_f, max(start_f + 1, end_f - win_f), 4):  # step 1.0s
            f1 = min(n_frames, f0 + win_f)
            if (f1 - f0) * 0.25 < min_dur:
                continue
            if np.any(used[f0:f1]):
                continue
            # Check active ratio (avoid silence gaps)
            active = np.mean(rms[f0:f1] > np.percentile(rms, 25) * 0.6)
            if active < 0.65:
                continue
            val = float(np.mean(vocal_score[f0:f1])) * active
            if val > best_val:
                best_val = val
                best_s = f0

        if best_s < 0:
            break

        # Snap start & end to local energy minima (+/- 2.5s) for clean phrase boundaries!
        s_lo = max(0, best_s - 10)
        s_hi = min(n_frames - 1, best_s + 10)
        snapped_s = s_lo + int(np.argmin(rms[s_lo : s_hi + 1]))

        raw_e = min(n_frames - 1, snapped_s + win_f)
        e_lo = max(snapped_s + int(min_dur / 0.25), raw_e - 12)
        e_hi = min(n_frames - 1, min(snapped_s + int(max_dur / 0.25), raw_e + 12))
        if e_hi >= e_lo:
            snapped_e = e_lo + int(np.argmin(rms[e_lo : e_hi + 1]))
        else:
            snapped_e = raw_e

        s_sec = round(snapped_s * 0.25, 2)
        e_sec = round(min(total_sec, snapped_e * 0.25), 2)
        if min_dur <= (e_sec - s_sec) <= max_dur + 1.0:
            chosen.append((s_sec, e_sec))
            pad_f = int(4.0 / 0.25)
            used[max(0, snapped_s - pad_f) : min(n_frames, snapped_e + pad_f)] = True

    return sorted(chosen)


def slice_to_mp3(src: Path, dst: Path, start_sec: float, end_sec: float) -> bool:
    dur = round(end_sec - start_sec, 2)
    fade_out_start = max(0.0, dur - 0.18)
    cmd = [
        "ffmpeg", "-nostdin", "-y", "-v", "error",
        "-ss", f"{start_sec:.2f}",
        "-t", f"{dur:.2f}",
        "-i", str(src),
        "-af", f"afade=t=in:st=0:d=0.12,afade=t=out:st={fade_out_start:.2f}:d=0.18",
        "-ar", "48000", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k",
        str(dst),
    ]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    return proc.returncode == 0 and dst.is_file() and dst.stat().st_size > 10000


def build_caption(maqam_display: str, style: str, artist_hint: str, orig_caption: str, bpm: int | None) -> str:
    """Ensure concise (<220 words, artist-neutral or clean acoustic) ACE-Step 1.5 caption."""
    if orig_caption and len(orig_caption) >= 50 and "maqam," not in orig_caption.lower()[:12]:
        # Clean minor glitches from auto captions
        c = re.sub(r"\bsalima murad's voice is\b", "classic Baghdadi female alto vocal,", orig_caption, flags=re.I)
        c = re.sub(r"\bconveying the dominant emotional mode is\b", "conveying", c, flags=re.I)
        c = re.sub(r"\s+", " ", c).strip()
        return c
    if orig_caption and orig_caption.lower().startswith("maqam"):
        # Upgrade short segment caption to rich ACE-Step 1.5 acoustic prompt
        return (
            f"Traditional Baghdadi Classical Iraqi Maqam vocal performance in Maqam {maqam_display} "
            f"with authentic Iraqi microtonal intonation. Accompanied by acoustic Chalghi Baghdadi ensemble "
            f"({orig_caption}). Expressive Iraqi Maqam vocal delivering ornate tahrir melisma and emotional shajan."
        )
    bpm_str = f" at {bpm} BPM" if bpm else ""
    return (
        f"Authentic Iraqi {style or 'Tarab & Maqam'} vocal recording in Maqam {maqam_display} with microtonal "
        f"Arabic intonation{bpm_str}. Features traditional Iraqi acoustic ensemble (oud, qanun, santur, bowed joza, "
        f"nay, darbuka, and riq) supporting an emotive Iraqi vocal rich in tahrir ornamentation and shajan."
    )


def main() -> None:
    VOCAL_OUT_DIR.mkdir(parents=True, exist_ok=True)
    INST_OUT_DIR.mkdir(parents=True, exist_ok=True)

    audit = json.loads(AUDIT_JSON.read_text(encoding="utf-8"))
    mv_tracks = [
        t for t in audit["mv_tracks"]
        if not t["is_taqsim"]
        and (t["artist"] or "").strip().lower() not in INSTRUMENTAL_ARTISTS
    ]
    gen_windows = audit["matched_general_windows"]

    # Load audio_maqam_167 local MP3s
    am167_by_maq: dict[str, list[dict[str, Any]]] = defaultdict(list)
    am167_fp = MUSIC_ROOT / "the_golden_list" / "hf_export" / "audio_maqam_167.jsonl"
    for ln in am167_fp.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        ap = r.get("audio_path") or ""
        cands = [Path(ap), MQ_ROOT / ap.lstrip("/"), MQ_ROOT / "iraqi-songs" / Path(ap).name]
        found = next((c for c in cands if str(c) and is_local(c)), None)
        if found:
            m = (r.get("maqam") or "").strip().lower()
            am167_by_maq[m].append({
                "golden_id": r["golden_id"],
                "title_ar": r.get("title_ar", ""),
                "artist_ar": r.get("artist_ar", ""),
                "maqam": r.get("maqam", ""),
                "rhythm": r.get("rhythm", ""),
                "gender": r.get("gender", ""),
                "era": r.get("era", ""),
                "audio_path": str(found),
            })

    # Load segments/vocal_instrumental local WAVs grouped by maqam & source track_NNN
    seg_vi_dir = SEG_ROOT / "vocal_instrumental"
    seg_by_maq: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for wav_fp in sorted(seg_vi_dir.glob("*.wav")):
        if not is_local(wav_fp):
            continue
        j_fp = wav_fp.with_suffix(".json")
        meta = json.loads(j_fp.read_text(encoding="utf-8")) if is_local(j_fp) else {}
        cap = meta.get("caption", "")
        m = re.search(r"maqam\s+([a-zA-Z\-\s]+?)(?:,|$)", cap, re.I)
        maq = m.group(1).strip().lower() if m else "rast"
        src_track = wav_fp.stem.split("_clip_")[0]
        seg_by_maq[maq].append({
            "wav_path": str(wav_fp),
            "clip_stem": wav_fp.stem,
            "src_track": src_track,
            "maqam_raw": maq.title(),
            "caption": cap,
            "duration": float(meta.get("duration") or 0),
        })

    # Build candidate tasks per target maqam bucket
    # Each task: (bucket, maqam_display, register_hint, audio_path, fixed_window_or_None, num_slices, meta_dict)
    tasks: list[dict[str, Any]] = []

    def add_gen_windows(bucket: str, maq_filter_fn, limit: int) -> int:
        added = 0
        seen_slugs: Counter[str] = Counter()
        for w in gen_windows:
            if added >= limit:
                break
            if not maq_filter_fn(w["maqam_group"]):
                continue
            if not (22.0 <= w["duration_sec"] <= 46.0):
                continue
            if seen_slugs[w["slug"]] >= 2:  # max 2 slices per song for diversity
                continue
            seen_slugs[w["slug"]] += 1
            tasks.append({
                "bucket": bucket,
                "maqam_display": w["maqam_raw"] or bucket.title(),
                "register": "iraqi_ammiyya",
                "audio_path": w["audio_path"],
                "fixed_window": (w["start_sec"], min(w["end_sec"], w["start_sec"] + 44.0)),
                "num_slices": 1,
                "bpm": w["bpm"],
                "caption": w["caption"],
                "title_hint": w["slug"],
                "artist_hint": "",
                "section_hint": w["section"],
                "candidate_lyrics": "\n".join(w["arabic_lines"]),
                "source_type": "general_songs_timed",
            })
            added += 1
        return added

    # 1) RAST (~24 clips): 16 distinct Rast tracks from segments/vocal_instrumental + 5 maqams-vocal Rast + 3 am167 Rast
    seen_rast_src = set()
    for s in seg_by_maq["rast"]:
        if len(seen_rast_src) >= 16:
            break
        if s["src_track"] in seen_rast_src:
            continue
        seen_rast_src.add(s["src_track"])
        tasks.append({
            "bucket": "rast", "maqam_display": "Rast", "register": "fusha_maqam",
            "audio_path": s["wav_path"], "fixed_window": None, "num_slices": 1,
            "bpm": None, "caption": s["caption"], "title_hint": s["clip_stem"],
            "artist_hint": "", "section_hint": "Tahrir", "candidate_lyrics": "",
            "source_type": "segments_vocal_instrumental",
        })
    for tid in ("065", "067", "073", "076", "077", "080"):
        rec = next((t for t in mv_tracks if t["track_id"] == tid), None)
        if rec:
            tasks.append({
                "bucket": "rast", "maqam_display": "Rast",
                "register": "iraqi_ammiyya" if tid == "065" else "fusha_maqam",
                "audio_path": rec["audio_path"], "fixed_window": None, "num_slices": 1,
                "bpm": rec["bpm"], "caption": rec["caption"], "title_hint": rec["title"],
                "artist_hint": rec["artist"], "section_hint": "Tahrir", "candidate_lyrics": "",
                "source_type": "maqams_vocal_classical",
            })
    for r in am167_by_maq["rast"][:3]:
        tasks.append({
            "bucket": "rast", "maqam_display": "Rast", "register": "iraqi_ammiyya",
            "audio_path": r["audio_path"], "fixed_window": None, "num_slices": 1,
            "bpm": None, "caption": "", "title_hint": r["title_ar"],
            "artist_hint": r["artist_ar"], "section_hint": "Verse", "candidate_lyrics": "",
            "source_type": "golden_list_am167",
        })

    # 2) BAYATI (~22 clips): 20 timed general_songs + 2 classical Bayati (012)
    add_gen_windows("bayati", lambda g: g == "bayati", 20)
    rec_012 = next((t for t in mv_tracks if t["track_id"] == "012"), None)
    if rec_012:
        tasks.append({
            "bucket": "bayati", "maqam_display": "Bayati", "register": "fusha_maqam",
            "audio_path": rec_012["audio_path"], "fixed_window": None, "num_slices": 2,
            "bpm": rec_012["bpm"], "caption": rec_012["caption"], "title_hint": rec_012["title"],
            "artist_hint": rec_012["artist"], "section_hint": "Tahrir", "candidate_lyrics": "",
            "source_type": "maqams_vocal_classical",
        })

    # 3) HIJAZ (~18 clips): 4 segments Hijaz + 8 timed general_songs + 3 maqams-vocal + 3 am167 Hijaz
    for s in seg_by_maq["hijaz"]:
        tasks.append({
            "bucket": "hijaz", "maqam_display": "Hijaz", "register": "fusha_maqam",
            "audio_path": s["wav_path"], "fixed_window": None, "num_slices": 1,
            "bpm": None, "caption": s["caption"], "title_hint": s["clip_stem"],
            "artist_hint": "", "section_hint": "Tahrir", "candidate_lyrics": "",
            "source_type": "segments_vocal_instrumental",
        })
    add_gen_windows("hijaz", lambda g: g == "hijaz", 8)
    for tid in ("024", "221", "222"):
        rec = next((t for t in mv_tracks if t["track_id"] == tid), None)
        if rec:
            tasks.append({
                "bucket": "hijaz", "maqam_display": rec["maqam_raw"], "register": "fusha_maqam",
                "audio_path": rec["audio_path"], "fixed_window": None, "num_slices": 1,
                "bpm": rec["bpm"], "caption": rec["caption"], "title_hint": rec["title"],
                "artist_hint": rec["artist"], "section_hint": "Tahrir", "candidate_lyrics": "",
                "source_type": "maqams_vocal_classical",
            })
    for r in am167_by_maq["hijaz"][:3]:
        tasks.append({
            "bucket": "hijaz", "maqam_display": "Hijaz", "register": "iraqi_ammiyya",
            "audio_path": r["audio_path"], "fixed_window": None, "num_slices": 1,
            "bpm": None, "caption": "", "title_hint": r["title_ar"],
            "artist_hint": r["artist_ar"], "section_hint": "Verse", "candidate_lyrics": "",
            "source_type": "golden_list_am167",
        })

    # 4) MANSURI (~16 clips): all 7 segments Mansuri + 9 maqams-vocal Mansuri
    for s in seg_by_maq["mansuri"]:
        tasks.append({
            "bucket": "mansuri", "maqam_display": "Mansuri", "register": "fusha_maqam",
            "audio_path": s["wav_path"], "fixed_window": None, "num_slices": 1,
            "bpm": None, "caption": s["caption"], "title_hint": s["clip_stem"],
            "artist_hint": "", "section_hint": "Tahrir", "candidate_lyrics": "",
            "source_type": "segments_vocal_instrumental",
        })
    for tid in ("033", "035", "036", "037", "039", "040", "041", "043", "046"):
        rec = next((t for t in mv_tracks if t["track_id"] == tid), None)
        if rec:
            tasks.append({
                "bucket": "mansuri", "maqam_display": "Mansuri", "register": "fusha_maqam",
                "audio_path": rec["audio_path"], "fixed_window": None, "num_slices": 1,
                "bpm": rec["bpm"], "caption": rec["caption"], "title_hint": rec["title"],
                "artist_hint": rec["artist"], "section_hint": "Tahrir", "candidate_lyrics": "",
                "source_type": "maqams_vocal_classical",
            })

    # 5) HUSAYNI / AWJ / ARWAH (~16 clips): 5 segments Arwah + 5 timed general_songs + 6 maqams-vocal/REMAIN
    for s in seg_by_maq["arwah"]:
        tasks.append({
            "bucket": "husayni_awj", "maqam_display": "Arwah", "register": "iraqi_ammiyya",
            "audio_path": s["wav_path"], "fixed_window": None, "num_slices": 1,
            "bpm": None, "caption": s["caption"], "title_hint": s["clip_stem"],
            "artist_hint": "", "section_hint": "Tahrir", "candidate_lyrics": "",
            "source_type": "segments_vocal_instrumental",
        })
    add_gen_windows("husayni_awj", lambda g: g == "husayni_awj", 5)
    for tid in ("002", "003", "004", "005", "223"):
        rec = next((t for t in mv_tracks if t["track_id"] == tid), None)
        if rec:
            tasks.append({
                "bucket": "husayni_awj", "maqam_display": rec["maqam_raw"], "register": "fusha_maqam",
                "audio_path": rec["audio_path"], "fixed_window": None, "num_slices": 1,
                "bpm": rec["bpm"], "caption": rec["caption"], "title_hint": rec["title"],
                "artist_hint": rec["artist"], "section_hint": "Tahrir", "candidate_lyrics": "",
                "source_type": "maqams_vocal_classical",
            })

    # 6) LAMI / DASHT (~16 clips): all timed general_songs + maqams-vocal Lami/Dasht
    n_ld = add_gen_windows("lami_dasht", lambda g: g == "lami_dasht", 7)
    for tid in ("013", "014", "016", "218", "230", "280", "339", "340", "367"):
        rec = next((t for t in mv_tracks if t["track_id"] == tid), None)
        if rec:
            tasks.append({
                "bucket": "lami_dasht", "maqam_display": rec["maqam_raw"], "register": "iraqi_ammiyya",
                "audio_path": rec["audio_path"], "fixed_window": None, "num_slices": 1,
                "bpm": rec["bpm"], "caption": rec["caption"], "title_hint": rec["title"],
                "artist_hint": rec["artist"], "section_hint": "Mawwal", "candidate_lyrics": "",
                "source_type": "maqams_vocal_classical",
            })

    # 7) SABA (~15 clips): timed general_songs + maqams-vocal Saba + 10 am167 Saba
    add_gen_windows("saba", lambda g: g == "saba", 3)
    for tid in ("084", "244"):
        rec = next((t for t in mv_tracks if t["track_id"] == tid), None)
        if rec:
            tasks.append({
                "bucket": "saba", "maqam_display": "Saba", "register": "iraqi_ammiyya",
                "audio_path": rec["audio_path"], "fixed_window": None, "num_slices": 1,
                "bpm": rec["bpm"], "caption": rec["caption"], "title_hint": rec["title"],
                "artist_hint": rec["artist"], "section_hint": "Verse", "candidate_lyrics": "",
                "source_type": "maqams_vocal_classical",
            })
    for r in am167_by_maq["saba"][:10]:
        tasks.append({
            "bucket": "saba", "maqam_display": "Saba", "register": "iraqi_ammiyya",
            "audio_path": r["audio_path"], "fixed_window": None, "num_slices": 1,
            "bpm": None, "caption": "", "title_hint": r["title_ar"],
            "artist_hint": r["artist_ar"], "section_hint": "Verse", "candidate_lyrics": "",
            "source_type": "golden_list_am167",
        })

    # 8) SIKAH / SEGAH / PESTEH (~14 clips): segments Sega + maqams-vocal Segah/Sharqi Dokah + am167 Sikah + Pestehs
    for s in seg_by_maq["sega"]:
        tasks.append({
            "bucket": "sikah", "maqam_display": "Segah", "register": "fusha_maqam",
            "audio_path": s["wav_path"], "fixed_window": None, "num_slices": 2,
            "bpm": None, "caption": s["caption"], "title_hint": s["clip_stem"],
            "artist_hint": "", "section_hint": "Tahrir", "candidate_lyrics": "",
            "source_type": "segments_vocal_instrumental",
        })
    for tid in ("085", "087", "088", "245", "090", "094", "155"):
        rec = next((t for t in mv_tracks if t["track_id"] == tid), None)
        if not rec:
            # 085 might be under Segah
            for mp in (MQ_ROOT / "maqams-vocal").glob(f"{tid}_*.mp3"):
                if is_local(mp):
                    rec = {"audio_path": str(mp), "maqam_raw": "Segah", "bpm": None, "caption": "", "title": mp.stem, "artist": ""}
                    break
        if rec:
            tasks.append({
                "bucket": "sikah", "maqam_display": rec.get("maqam_raw") or "Sikah",
                "register": "iraqi_ammiyya" if tid in ("088", "090", "094", "155") else "fusha_maqam",
                "audio_path": rec["audio_path"], "fixed_window": None, "num_slices": 1,
                "bpm": rec.get("bpm"), "caption": rec.get("caption", ""), "title_hint": rec.get("title", ""),
                "artist_hint": rec.get("artist", ""), "section_hint": "Basta" if tid in ("090", "094", "155") else "Tahrir",
                "candidate_lyrics": "", "source_type": "maqams_vocal_classical",
            })
    for r in am167_by_maq["sikah"]:
        tasks.append({
            "bucket": "sikah", "maqam_display": "Sikah", "register": "iraqi_ammiyya",
            "audio_path": r["audio_path"], "fixed_window": None, "num_slices": 2 if len(am167_by_maq["sikah"]) <= 3 else 1,
            "bpm": None, "caption": "", "title_hint": r["title_ar"],
            "artist_hint": r["artist_ar"], "section_hint": "Verse", "candidate_lyrics": "",
            "source_type": "golden_list_am167",
        })

    # 9) NUHI / MUKHALIF / KURD (~16 clips): segments Nuhi + Bazringosh + Mukhalif + timed Kurd/Nahawand
    for s in seg_by_maq["nuhi"] + seg_by_maq["bazringosh"]:
        tasks.append({
            "bucket": "nuhi_mukhalif", "maqam_display": s["maqam_raw"], "register": "iraqi_ammiyya",
            "audio_path": s["wav_path"], "fixed_window": None, "num_slices": 1,
            "bpm": None, "caption": s["caption"], "title_hint": s["clip_stem"],
            "artist_hint": "", "section_hint": "Mawwal", "candidate_lyrics": "",
            "source_type": "segments_vocal_instrumental",
        })
    for tid in ("047", "049", "051", "058"):
        rec = next((t for t in mv_tracks if t["track_id"] == tid), None)
        if rec:
            tasks.append({
                "bucket": "nuhi_mukhalif", "maqam_display": rec["maqam_raw"], "register": "iraqi_ammiyya",
                "audio_path": rec["audio_path"], "fixed_window": None, "num_slices": 1,
                "bpm": rec["bpm"], "caption": rec["caption"], "title_hint": rec["title"],
                "artist_hint": rec["artist"], "section_hint": "Mawwal", "candidate_lyrics": "",
                "source_type": "maqams_vocal_classical",
            })
    add_gen_windows("kurd_nahawand", lambda g: g in ("kurd", "nahawand"), 8)

    # Execute slicing
    bucket_counters: Counter[str] = Counter()
    pcm_cache: dict[str, np.ndarray] = {}
    manifest: list[dict[str, Any]] = []

    print(f"Processing {len(tasks)} candidate vocal tasks...")
    for t in tasks:
        ap = Path(t["audio_path"])
        if not is_local(ap):
            continue
        key = str(ap)
        if key not in pcm_cache:
            pcm_cache.clear()  # keep memory tiny
            pcm_cache[key] = decode_16k_mono(ap)
        pcm = pcm_cache[key]
        total_dur = len(pcm) / 16000.0
        if total_dur < 16.0:
            continue

        if t["fixed_window"] is not None:
            s0, e0 = t["fixed_window"]
            if e0 > total_dur - 1.0 or (e0 - s0) < 16.0:
                wins = find_vocal_windows(pcm, num_windows=1)
                t["candidate_lyrics"] = ""  # window shifted, transcribe fresh!
            else:
                wins = [(round(s0, 2), round(e0, 2))]
        else:
            wins = find_vocal_windows(pcm, num_windows=t["num_slices"])

        for s_sec, e_sec in wins:
            b = t["bucket"]
            bucket_counters[b] += 1
            clip_id = f"{b}_{bucket_counters[b]:03d}"
            out_mp3 = VOCAL_OUT_DIR / f"{clip_id}.mp3"
            ok = slice_to_mp3(ap, out_mp3, s_sec, e_sec)
            if not ok:
                bucket_counters[b] -= 1
                continue
            dur_int = int(round(e_sec - s_sec))
            cap = build_caption(
                t["maqam_display"],
                "Classical Maqam" if t["register"] == "fusha_maqam" else "Iraqi Tarab & Reefi",
                t["artist_hint"],
                t["caption"],
                t["bpm"],
            )
            manifest.append({
                "clip_id": clip_id,
                "bucket": b,
                "maqam": t["maqam_display"],
                "register": t["register"],
                "audio_path": str(out_mp3),
                "source_audio_path": str(ap),
                "slice_start_sec": s_sec,
                "slice_end_sec": e_sec,
                "duration": dur_int,
                "bpm": t["bpm"],
                "timesignature": "4" if t["bpm"] else "",
                "caption": cap,
                "title_hint": t["title_hint"],
                "artist_hint": t["artist_hint"],
                "section_hint": t["section_hint"],
                "candidate_lyrics": t["candidate_lyrics"],
                "source_type": t["source_type"],
            })

    manifest_fp = DATASET_ROOT / "candidate_vocal_manifest.json"
    manifest_fp.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Stage segments/instrumental via zero-byte APFS hardlinks + clean ACE-Step 1.5 sidecars!
    seg_inst_dir = SEG_ROOT / "instrumental"
    inst_count = 0
    for idx, wav_fp in enumerate(sorted(seg_inst_dir.glob("*.wav")), start=1):
        if not is_local(wav_fp):
            continue
        j_fp = wav_fp.with_suffix(".json")
        meta = json.loads(j_fp.read_text(encoding="utf-8")) if is_local(j_fp) else {}
        inst_id = f"inst_{idx:04d}"
        dst_wav = INST_OUT_DIR / f"{inst_id}.wav"
        if not dst_wav.exists():
            try:
                os.link(wav_fp, dst_wav)
            except OSError:
                os.symlink(wav_fp, dst_wav)
        cap_raw = meta.get("caption") or "Traditional Iraqi Maqam instrumental performance"
        cap = (
            f"Traditional Iraqi Maqam acoustic instrumental performance ({cap_raw}) "
            f"with authentic microtonal Arabic intonation."
        )
        sidecar_json = {
            "caption": cap,
            "bpm": meta.get("bpm"),
            "keyscale": "",
            "timesignature": meta.get("timesignature", ""),
            "language": "unknown",
            "is_instrumental": True,
            "duration": round(float(meta.get("duration") or 0), 2),
            "source_segment": wav_fp.name,
        }
        (INST_OUT_DIR / f"{inst_id}.json").write_text(
            json.dumps(sidecar_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (INST_OUT_DIR / f"{inst_id}.caption.txt").write_text(cap + "\n", encoding="utf-8")
        (INST_OUT_DIR / f"{inst_id}.lyrics.txt").write_text("[Instrumental]\n", encoding="utf-8")
        inst_count += 1

    print(f"Sliced {len(manifest)} vocal clips -> {dict(bucket_counters)}")
    print(f"Staged {inst_count} instrumental clips with zero-copy hardlinks + per-file sidecars in {INST_OUT_DIR}")


if __name__ == "__main__":
    main()
