#!/usr/bin/env python3
"""Generate individual per-track ACE-Step 1.5 sidecar files (.json, .caption.txt, .lyrics.txt).

1. For all 412 .mp3 files in `/Users/mortadagzar/Documents/allsahib/maqamat/maqams-vocal/`:
   Writes right next to each `<song_name>.mp3`:
     - `<song_name>.json`        (caption, bpm, keyscale, timesignature, language + preserved _source_metadata)
     - `<song_name>.caption.txt` (pure-English ACE-Step 1.5 studio caption < 500 chars)
     - `<song_name>.lyrics.txt`  ([Intro]/[Verse]/[Chorus] Iraqi Arabic lyrics or [Instrumental] for Taqsims)

2. Also exports individual per-song files for all 202 entries of `iraqi_authentic_songs_youtube_links.json`
   into `/Users/mortadagzar/Documents/allsahib/maqamat/MUSIC/acestep_1_5_dataset/per_song_prompts/`.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Optional

MAQAMAT_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat")
MAQAMS_VOCAL_DIR = MAQAMAT_ROOT / "maqams-vocal"
MUSIC_ROOT = MAQAMAT_ROOT / "MUSIC"
PROMPTS_202_JSON = MUSIC_ROOT / "acestep_1_5_dataset" / "iraqi_authentic_songs_acestep_1_5_prompts.json"
DIARMAQAR_JSONL = MUSIC_ROOT / "acestep_1_5_dataset" / "maqamat_acestep_prompts.jsonl"
PER_SONG_PROMPTS_DIR = MUSIC_ROOT / "acestep_1_5_dataset" / "per_song_prompts"

SF_DATALESS = 0x40000000

# Pure instrumentalists in maqams-vocal (Oud / Qanun / Santur / Trumpet Taqsims)
INSTRUMENTAL_MASTERS: dict[str, str] = {
    "munir bashir": "solo Iraqi oud master performing contemplative, microtonal free-rhythm taqsim with deep resonant silences",
    "jamil bashir": "virtuosic solo Iraqi oud performing intricate Baghdadi melodic taqsim and warm tremolo phrasing",
    "salman shukur": "expressive solo Iraqi oud performing classical Baghdadi modal taqsim",
    "naseer shamma": "virtuosic solo Iraqi oud with crisp articulation, dynamic tremolos, and expressive microtonal slides",
    "rahim alhaj": "intimate solo Iraqi oud performing expressive microtonal modal taqsim",
    "ahmed mukhtar": "expressive solo Iraqi oud with traditional Baghdadi ornamentation and warm acoustic resonance",
    "omar bashir": "fluid solo Iraqi oud blending classical Baghdadi maqam phrasing with warm studio acoustics",
    "yusuf pataw": "vintage 1930s-1950s Baghdadi qanun and Chalghi instrumental taqsim with delicate microtonal ornamentation",
    "hugi pataw": "vintage Baghdadi Chalghi instrumental taqsim featuring santur and bowed joza",
    "amir elsaffar": "contemporary Iraqi maqam ensemble blending microtonal santur, oud, and modal brass/strings",
    "yousif hantoosh": "expressive Iraqi modal instrumental improvisation with warm acoustic phrasing",
}

FEMALE_SINGERS_LOWER = (
    "salima murad", "sultana yusuf", "farida", "freada", "zakiya george", "afifa iskandar",
    "zuhour hussein", "wahida khalil", "amal khudeir", "amal khdair", "maida nazhat",
    "seta hagopian", "badriya anwar", "lamia tawfiq", "siddiqah", "shatha", "rahma",
    "سليمة مراد", "زكية جورج", "عفيفة إسكندر", "وحيدة خليل", "زهور حسين", "أمل خضير", "فريدة",
)

EARLY_SHELLAC_SINGERS_LOWER = (
    "najm al-shaykhli", "rashid al-qundarchi", "sultana yusuf", "yusuf pataw",
    "hugi pataw", "hasan khaiwka", "yusuf huresh", "sayyid jamil", "abbas al-shaykhli",
)

YT_KNOWN_LYRICS_MATCHES: dict[str, str] = {
    "al-banafsej": "al-banafsaj-yas-khidr",
    "ya nab'at el rayhan": "ya-nabaat-al-rayhan-salima-murad",
    "ya umm el ayoun el soud": "ya-um-al-ouyoun-al-sud-nazem-ghazali",
    "tal'a min beit abuha": "talaa-min-bait-abuha-nazem-ghazali",
    "guli ya helu": "gulli-ya-hilu-nazem-ghazali",
}


def is_local_file(p: Path) -> bool:
    """Return True if `p` exists locally and is not an evicted iCloud dataless stub."""
    return p.is_file() and not (getattr(os.lstat(p), "st_flags", 0) & SF_DATALESS)


def norm_key(s: str) -> str:
    """Normalize maqam name for lookup against DiArMaqAr."""
    s = s.lower()
    for a, b in (("ā", "a"), ("ī", "i"), ("ū", "u"), ("ḥ", "h"), ("ṣ", "s"), ("ṭ", "t"), ("ẓ", "z"), ("ʿ", ""), ("ʾ", ""), ("-", " "), ("_", " ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def load_diarmaqar_hints() -> dict[str, str]:
    """Load concise microtonal jins/tonic notes per maqam from DiArMaqAr."""
    hints: dict[str, str] = {}
    if not DIARMAQAR_JSONL.is_file():
        return hints
    for line in DIARMAQAR_JSONL.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        d = json.loads(line)
        name = norm_key(d.get("maqam_name", ""))
        tonic = d.get("tonic", "")
        fam = d.get("family", "")
        if name and name not in hints:
            hints[name] = f"centered on {tonic} ({fam} family) with authentic quarter-tone microtonal intonation"
    # Common Iraqi aliases
    for alias, target in (("bayati", "bayyat"), ("bayat", "bayyat"), ("sigah", "segah"), ("panjgah", "penjigah"), ("mokhalef", "mukhalif")):
        if target in hints and alias not in hints:
            hints[alias] = hints[target]
    return hints


def build_group2_sidecar(
    stem: str,
    maqam_hints: dict[str, str],
) -> tuple[str, Optional[int], str, str, str, bool]:
    """Build (caption, bpm, timesig, language, lyrics, lyrics_transcribed) for NNN_Maqam files."""
    # Format: NNN_Maqam - Singer - Form - Details
    rest = re.sub(r"^\d{3}_", "", stem)
    parts = [p.strip() for p in rest.split(" - ")]
    maqam_raw = parts[0] if parts else "Iraqi Maqam"
    singer = parts[1] if len(parts) > 1 else "Traditional Ensemble"
    form = parts[2] if len(parts) > 2 else "Classical Maqam"
    details = parts[3] if len(parts) > 3 else ""

    singer_low = singer.lower()
    form_low = form.lower()

    # Check archival year in details (e.g. 1925, 1932) or singer era
    yr_m = re.search(r"\b(19\d{2})\b", details)
    if yr_m:
        era_str = f"{yr_m.group(1)} archival Baghdadi"
    elif any(k in singer_low for k in EARLY_SHELLAC_SINGERS_LOWER):
        era_str = "1930s-1950s archival Baghdadi"
    else:
        era_str = "1960s-1980s vintage Baghdadi"

    m_hint = maqam_hints.get(norm_key(maqam_raw), "with authentic Iraqi microtonal intonation")
    is_female = any(f in singer_low for f in FEMALE_SINGERS_LOWER)
    vocal_gender = "powerful classical Iraqi female contralto-alto vocal" if is_female else "commanding classical Iraqi Maqam male tenor-baritone vocal"

    # Pure instrumental Taqsim check
    if form_low == "taqsim" or any(inst_m in singer_low for inst_m in ("pataw", "quintet", "instrumental")):
        inst_desc = INSTRUMENTAL_MASTERS.get(
            singer_low,
            "traditional Chalghi Baghdadi acoustic ensemble featuring hammered santur, bowed joza spike-fiddle, and Iraqi oud",
        )
        caption = (
            f"{era_str} instrumental Taqsim in Maqam {maqam_raw} {m_hint}. "
            f"Free-rhythm Muharrer modal improvisation performed by {inst_desc}, "
            f"rich in expressive pauses, microtonal slides, and warm vintage acoustic room tone."
        )
        return caption[:495], None, "", "unknown", "[Instrumental]", True

    if form_low == "pesteh":
        caption = (
            f"{era_str} Iraqi Pesteh song in Maqam {maqam_raw} {m_hint}. "
            f"Driven by a steady 4/4 Baghdadi Chalghi rhythm on dumbuk and riq tambourine with hammered santur, bowed joza spike-fiddle, and Iraqi oud. "
            f"Features a {vocal_gender} in Gilit Baghdadi Iraqi Arabic with crisp tahrir ornamentation and ensemble refrain."
        )
        lyrics = (
            "[Intro - Chalghi Baghdadi Santur, Joza & Dumbuk Groove]\n\n"
            "[Verse 1 - Traditional Baghdadi Pesteh Vocal]\n\n"
            "[Chorus - Unison Chalghi Ensemble Refrain]\n\n"
            "[Outro]"
        )
        return caption[:495], 96, "4", "ar", lyrics, False

    if form_low in ("khoshaba", "folk songs", "traditional song"):
        is_khashaba = "khoshaba" in form_low
        rhythm_desc = "energetic Basrawi Khashaba hand-drum and safga clap groove" if is_khashaba else "traditional Iraqi acoustic percussion groove on dumbuk, khashaba, and riq"
        caption = (
            f"{era_str} Iraqi {form} in Maqam {maqam_raw} {m_hint}. "
            f"Driven by a {rhythm_desc} with Iraqi oud, bowed joza spike-fiddle, santur, and nay flute. "
            f"Features an emotive {vocal_gender} in colloquial Iraqi Arabic with heartfelt tahrir ornamentation and analog warmth."
        )
        lyrics = (
            "[Intro - Traditional Iraqi Oud & Percussion]\n\n"
            "[Verse 1 - Authentic Iraqi Vocal with Tahrir]\n\n"
            "[Chorus]\n\n"
            "[Outro]"
        )
        return caption[:495], 92, "4", "ar", lyrics, False

    # Default: Classical Iraqi Maqam recital (Tahrir -> Taslim with Chalghi Baghdadi)
    caption = (
        f"{era_str} Classical Iraqi Maqam recital in Maqam {maqam_raw} {m_hint}. "
        f"Accompanied by traditional Chalghi Baghdadi ensemble of hammered santur, weeping bowed joza spike-fiddle, Iraqi oud, dumbuk, and riq. "
        f"Features a {vocal_gender} delivering free-rhythm tahrir exposition, soaring meyana high-register climax, and cadential taslim."
    )
    lyrics = (
        "[Intro - Chalghi Baghdadi Santur & Bowed Joza Prelude]\n\n"
        "[Verse - Classical Iraqi Maqam Tahrir & Melismatic Vocal Exposition]\n\n"
        "[Bridge - High-Register Meyana Climax]\n\n"
        "[Outro - Cadential Taslim]"
    )
    return caption[:495], None, "", "ar", lyrics, False


def build_group3_sidecar(
    stem: str,
    prompts_by_id: dict[str, dict[str, Any]],
    maqam_hints: dict[str, str],
) -> tuple[str, Optional[int], str, str, str, bool]:
    """Build (caption, bpm, timesig, language, lyrics, lyrics_transcribed) for YouTube [id] MP3s."""
    clean_title = re.sub(r"\s*\[[^\]]+\](?:\s*\d+)?$", "", stem)
    clean_title = re.sub(r"^\d+\s*-\s*", "", clean_title).strip()
    low = clean_title.lower()

    # Check if this YouTube track matches a song in our 202 verified lyrics bank
    for key_sub, target_id in YT_KNOWN_LYRICS_MATCHES.items():
        if key_sub in low and target_id in prompts_by_id:
            rec = prompts_by_id[target_id]
            has_lyr = rec["lyrics_status"] == "verified_iraqi_tashkeel"
            return rec["caption"], rec["bpm"], rec["timesignature"], rec["language"], rec["lyrics"], has_lyr

    # Check pure instrumental Oud / Taqsim masters
    for master_key, master_desc in INSTRUMENTAL_MASTERS.items():
        if master_key in low or ("taqsim" in low and "mawal" not in low):
            mq_m = re.search(r"maqam\s+([a-z\s]+?)(?:\(|$)", low)
            mq_name = mq_m.group(1).strip().title() if mq_m else "Bayati"
            m_hint = maqam_hints.get(norm_key(mq_name), "with authentic Iraqi microtonal quarter-tone intonation")
            caption = (
                f"Authentic Iraqi instrumental recording in Maqam {mq_name} {m_hint}. "
                f"Features {master_desc}, captured with warm, intimate acoustic studio presence and natural room resonance."
            )
            return caption[:495], None, "", "unknown", "[Instrumental]", True

    # Vocal track: detect Maqam / Tawr / Abudhiya / Mawal / Reefi / Tarab
    mq_m = re.search(r"(?:maqam|tawer|طور|مقام)\s+([A-Za-z\u0600-\u06FF\s-]+?)(?:\(|$)", clean_title, re.I)
    mq_name = mq_m.group(1).strip().title() if mq_m else "Bayati"
    is_abudhiya_or_mawal = any(k in low for k in ("abudhiya", "mawal", "tawer", "فرج وهاب", "dakhil hassan", "hudhayri", "hudhairy", "nasser hakim"))
    is_female = any(f in low for f in FEMALE_SINGERS_LOWER)
    vocal_desc = (
        "plaintive Iraqi female vocal rich in shajan and microtonal tahrir"
        if is_female
        else (
            "raw, deeply sorrowful Southern Iraqi Reefi male tenor vocal with weeping abudhiyya and mawal tahrir"
            if is_abudhiya_or_mawal
            else "warm, resonant Iraqi Tarab male vocal in colloquial Gilit Baghdadi dialect with expressive tahrir"
        )
    )

    if is_abudhiya_or_mawal and ("abudhiya" in low or "mawal" in low or "tawer" in low):
        caption = (
            f"Vintage Southern Iraqi Reefi and Mawal vocal recording in {mq_name} with authentic microtonal intonation. "
            f"Opens in free-rhythm sorrowful vocal improvisation accompanied by weeping bowed joza spike-fiddle, breathy nay flute, Iraqi oud, and soft khashaba hand drum. "
            f"Features a {vocal_desc} conveying deep shajan and rural Mesopotamian haneen."
        )
        lyrics = (
            "[Intro - Bowed Joza & Iraqi Oud Taqsim]\n\n"
            "[Verse - Free-Rhythm Iraqi Mawal & Abudhiyya Vocal with Heavy Tahrir]\n\n"
            "[Outro - Plucked Oud & Nay Cadence]"
        )
        return caption[:495], None, "", "ar", lyrics, False

    caption = (
        f"Authentic 1970s-1980s Iraqi Tarab vocal track in Maqam {mq_name} with microtonal Arabic intonation. "
        f"Driven by a traditional 4/4 Iraqi Wahda percussion groove on darbuka, khashaba, and riq with Iraqi oud, qanun, nay flute, and unison Arabic violins. "
        f"Features a {vocal_desc}, captured with warm analog tape saturation."
    )
    lyrics = (
        "[Intro - Iraqi Oud, Qanun & Unison Violins]\n\n"
        "[Verse 1 - Emotive Iraqi Vocal]\n\n"
        "[Chorus - Full Tarab Ensemble Refrain]\n\n"
        "[Outro]"
    )
    return caption[:495], 90, "4", "ar", lyrics, False


def main() -> None:
    prompts_list: list[dict[str, Any]] = json.loads(PROMPTS_202_JSON.read_text(encoding="utf-8"))
    prompts_by_id: dict[str, dict[str, Any]] = {rec["id"]: rec for rec in prompts_list}
    maqam_hints = load_diarmaqar_hints()

    # 1. Process all 412 .mp3 files in maqams-vocal/
    mp3_files = sorted(p for p in MAQAMS_VOCAL_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".mp3")
    stats = {"total_mp3": len(mp3_files), "from_202_bank": 0, "classical_maqam": 0, "yt_vocal_inst": 0, "verified_word_lyrics": 0, "instrumental_taqsim": 0}

    for mp3_path in mp3_files:
        stem = mp3_path.stem
        json_path = MAQAMS_VOCAL_DIR / f"{stem}.json"
        caption_path = MAQAMS_VOCAL_DIR / f"{stem}.caption.txt"
        lyrics_path = MAQAMS_VOCAL_DIR / f"{stem}.lyrics.txt"

        # Preserve any pre-existing non-ACE-Step provenance metadata safely
        existing_meta: dict[str, Any] = {}
        if is_local_file(json_path):
            try:
                loaded = json.loads(json_path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    existing_meta = loaded.get("_source_metadata") or {
                        k: v for k, v in loaded.items()
                        if k not in {"caption", "bpm", "keyscale", "timesignature", "language", "lyrics_transcribed"}
                    }
            except Exception:
                existing_meta = {}

        if stem in prompts_by_id:
            rec = prompts_by_id[stem]
            caption = rec["caption"]
            bpm = rec["bpm"]
            timesig = rec["timesignature"]
            has_words = rec["lyrics_status"] == "verified_iraqi_tashkeel"
            language = "ar"
            lyrics = (
                rec["lyrics"]
                if has_words
                else "[Intro - Iraqi Ensemble Prelude]\n\n[Verse 1 - Authentic Iraqi Vocal]\n\n[Chorus]\n\n[Outro]"
            )
            lyrics_transcribed = has_words
            stats["from_202_bank"] += 1
        elif re.match(r"^\d{3}_[A-Za-z]", stem):
            caption, bpm, timesig, language, lyrics, lyrics_transcribed = build_group2_sidecar(stem, maqam_hints)
            stats["classical_maqam"] += 1
        else:
            caption, bpm, timesig, language, lyrics, lyrics_transcribed = build_group3_sidecar(stem, prompts_by_id, maqam_hints)
            stats["yt_vocal_inst"] += 1

        if lyrics == "[Instrumental]":
            stats["instrumental_taqsim"] += 1
        elif lyrics_transcribed:
            stats["verified_word_lyrics"] += 1

        acestep_json: dict[str, Any] = {
            "caption": caption,
            "bpm": bpm,
            "keyscale": "",
            "timesignature": timesig,
            "language": language,
            "lyrics_transcribed": lyrics_transcribed,
        }
        if existing_meta:
            acestep_json["_source_metadata"] = existing_meta

        json_path.write_text(json.dumps(acestep_json, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        caption_path.write_text(caption + "\n", encoding="utf-8")
        lyrics_path.write_text(lyrics + "\n", encoding="utf-8")

    # 2. Also write individual per-song files for all 202 catalog songs in per_song_prompts/
    PER_SONG_PROMPTS_DIR.mkdir(parents=True, exist_ok=True)
    for rec in prompts_list:
        sid = rec["id"]
        (PER_SONG_PROMPTS_DIR / f"{sid}.caption.txt").write_text(rec["caption"] + "\n", encoding="utf-8")
        (PER_SONG_PROMPTS_DIR / f"{sid}.lyrics.txt").write_text(rec["lyrics"] + "\n", encoding="utf-8")
        (PER_SONG_PROMPTS_DIR / f"{sid}.json").write_text(
            json.dumps(
                {
                    "caption": rec["caption"],
                    "bpm": rec["bpm"],
                    "keyscale": "",
                    "timesignature": rec["timesignature"],
                    "language": rec["language"],
                    "duration": rec["duration"],
                    "title_ar": rec["title_ar"],
                    "artist_ar": rec["artist_ar"],
                    "lyrics_status": rec["lyrics_status"],
                    "runpod_payload": rec["runpod_payload"],
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    print("maqams-vocal sidecar stats:", json.dumps(stats, indent=2))
    print(f"Exported 202 individual per-song triplets -> {PER_SONG_PROMPTS_DIR}")


if __name__ == "__main__":
    main()
