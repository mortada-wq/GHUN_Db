#!/usr/bin/env python3
"""
Generate 500 standardized per-song JSON files for 'The Golden List'
using the exact `iraqi_song_lyrics_alignment_v1` schema.

Preserves and cleans all existing lyrics/timing/metadata from:
  1. Existing populated `iraqi_song_lyrics_alignment_v1` JSONs (e.g., Yimta Alqak)
  2. Existing `iraqi_authentic_songs/*.json` (strips leaked EN/MD commentary + fixes known ك→گ / ج→چ / MSA-damma typos)
  3. Empty templates & to_source songs (full `iraqi_song_lyrics_alignment_v1` scaffold with complete track/maqam metadata)

Outputs:
  /Users/mortadagzar/Documents/allsahib/chun/MUSIC/the_golden_list/songs/GL-001 - <Title> - <Artist>.lyrics.json
  (500 files total)
Updates:
  the_golden_list_500.json, the_golden_list_500.csv
"""

import csv
import json
import os
import re
from collections import Counter

GOLDEN_DIR = "/Users/mortadagzar/Documents/allsahib/chun/MUSIC/the_golden_list"
GOLDEN_JSON = os.path.join(GOLDEN_DIR, "the_golden_list_500.json")
GOLDEN_CSV = os.path.join(GOLDEN_DIR, "the_golden_list_500.csv")
SONGS_DIR = os.path.join(GOLDEN_DIR, "songs")

DEFAULT_NOTES = {
    "step_1_structural_prosodic_segmentation": "Break the track into explicit sections such as [Intro], [Mawal], [المذهب], [الكوبليه], [Chorus], and [Instrumental]. Add bpm, rhythm, maqam/key, and poetic meter for each section.",
    "step_2_time_aligned_formatting": "Replace placeholder times with exact MM:SS.ms start/end timestamps at section, line, and word level.",
    "step_3_phonetic_dialect_normalization": "Keep lyric text in Arabic script. Use Iraqi dialect mappings such as گ or چ only when they match the sung pronunciation.",
    "step_4_vocal_performance_directives": "Annotate non-lyrical vocal traits such as [Mawal], [Tahrir], [Ad-lib], breath, vocal texture, and energy shifts.",
    "step_5_grid_validation_daw_export": "After timing is complete, export markers_with_lines.mid or a CSV cue sheet synced to bpm/ticks_per_beat and validate in a DAW.",
}

SCRIPT_POLICY = "Use pure Arabic script for lyrics; avoid Latin transliteration inside lyric text."
COPYRIGHT_NOTE = "Fill only from an authorized transcription/source or your own transcription from the recording."


def safe_filename(s: str) -> str:
    s = re.sub(r'[\\/:*?"<>|]+', "", s).strip()
    s = re.sub(r"\s+", " ", s)
    return s


def strip_diacritics(text: str) -> str:
    return re.sub(r"[\u064B-\u065F\u0670]", "", text)


def clean_iraqi_lyrics(raw_lyrics: str, song_id: str = "") -> list[str]:
    """
    Remove leaked English/Markdown metadata lines, fix known Iraqi spelling issues,
    and return a clean list of pure-Arabic lyric lines.
    """
    if not raw_lyrics:
        return []
    text = raw_lyrics.replace("\r\n", "\n").replace("\r", "\n")

    # Remove inline parenthetical English notes
    text = re.sub(r"\([^)]*[A-Za-z]{3,}[^)]*\)", "", text)
    # Remove bracketed English markers like [G] or [Ch]
    text = re.sub(r"\[[A-Za-z0-9 /\-]+\]", "", text)

    cleaned_lines = []
    for line in text.split("\n"):
        ln = line.strip()
        if not ln:
            continue
        # Skip pure English / Markdown commentary lines or placeholder angle-bracket lines
        if ln.startswith("<") and ln.endswith(">"):
            continue
        if re.search(r"[A-Za-z]{3,}", ln):
            # If the line has mostly English or starts with English/markdown prefix, check if there's Arabic after a colon/period
            ar_chars = len(re.findall(r"[\u0600-\u06FF]", ln))
            en_chars = len(re.findall(r"[A-Za-z]", ln))
            if ar_chars < 8 or en_chars >= ar_chars:
                continue
            # Otherwise strip leading non-Arabic prefix up to first Arabic letter
            m = re.search(r"[\u0600-\u06FF]", ln)
            if m:
                ln = ln[m.start():].strip()
        # Strip markdown bold/headers/list bullets
        ln = re.sub(r"^[\-\*\#\s]+", "", ln)
        ln = ln.replace("**", "").replace("__", "").strip()
        if not re.search(r"[\u0600-\u06FF]", ln):
            continue

        # Fix known Iraqi spelling inaccuracies audited earlier
        ln = ln.replace("شْكَدْ", "شْگَدْ").replace("شكد", "شگد")
        ln = re.sub(r"\bجَانَتْ\b", "چَانَتْ", ln)
        ln = re.sub(r"\bجانت\b", "چانت", ln)
        if song_id == "ahawil-ansa-hubak-amal-khdair":
            ln = ln.replace("أُحَاوِلُ", "أَحَاوِلْ").replace("وَالْقَلْبُ", "وِالْگَلِبْ").replace("يُرِيدُ", "يِرِيدْ").replace("يِزِيدُ", "يِزِيدْ")
            ln = ln.replace("يِكُول", "يِگُول").replace("يكول", "يگول").replace("كِلِت", "گِلِت").replace("كلت", "گلت")
        if song_id == "ammi-yabu-markab-fouad-salem":
            ln = ln.replace("جَايْ", "چَايْ")

        cleaned_lines.append(ln)
    return cleaned_lines


def make_word_objects(line_text: str) -> list[dict]:
    tokens = [w for w in re.split(r"\s+", line_text.strip()) if w]
    return [
        {
            "word": tok,
            "start": "00:00.000",
            "end": "00:00.000",
            "beat": None,
            "syllables": [],
        }
        for tok in tokens
    ]


def build_scaffold_sections(lines: list[str], bpm, rhythm: str, maqam: str, vocal_style: str) -> list[dict]:
    if lines:
        line_objs = []
        for i, ln in enumerate(lines, start=1):
            line_objs.append({
                "line_id": f"line_{i:03d}",
                "start": "00:00.000",
                "end": "00:00.000",
                "lyrics_arabic": ln,
                "dialect_normalized_arabic": strip_diacritics(ln),
                "phonetic_notes": "Keep Iraqi pronunciation; use گ/چ where heard; add selective tashkeel only where pronunciation is ambiguous.",
                "performance": {
                    "vocal_texture": vocal_style,
                    "energy": "",
                    "ornaments": [],
                },
                "words": make_word_objects(ln),
            })
        return [
            {
                "section_id": "intro_001",
                "tag": "[Intro]",
                "start": "00:00.000",
                "end": "00:00.000",
                "metadata": {
                    "bpm": bpm,
                    "rhythm": rhythm,
                    "maqam_or_key": maqam,
                    "poetic_meter": "instrumental",
                    "performance_directives": ["[Instrumental]"],
                },
                "lines": [],
            },
            {
                "section_id": "chorus_or_madhhab_001",
                "tag": "[المذهب]",
                "start": "00:00.000",
                "end": "00:00.000",
                "metadata": {
                    "bpm": bpm,
                    "rhythm": rhythm,
                    "maqam_or_key": maqam,
                    "poetic_meter": "",
                    "performance_directives": ["[Iraqi Dialect Vocal]", "[Tahrir]"],
                },
                "lines": line_objs,
            },
            {
                "section_id": "instrumental_001",
                "tag": "[Instrumental]",
                "start": "00:00.000",
                "end": "00:00.000",
                "metadata": {
                    "bpm": bpm,
                    "rhythm": rhythm,
                    "maqam_or_key": maqam,
                    "poetic_meter": "instrumental",
                    "performance_directives": ["[Instrumental gap]"],
                },
                "lines": [],
            },
        ]

    # Empty scaffold matching exact Baheeda - Seta Hagopian - 055.mp3.lyrics.json format
    return [
        {
            "section_id": "intro_001",
            "tag": "[Intro]",
            "start": "00:00.000",
            "end": "00:00.000",
            "metadata": {
                "bpm": bpm,
                "rhythm": rhythm,
                "maqam_or_key": maqam,
                "poetic_meter": "instrumental",
                "performance_directives": ["[Instrumental]"],
            },
            "lines": [],
        },
        {
            "section_id": "mawal_or_verse_001",
            "tag": "[Mawal]",
            "start": "00:00.000",
            "end": "00:00.000",
            "metadata": {
                "bpm": bpm,
                "rhythm": rhythm,
                "maqam_or_key": maqam,
                "poetic_meter": "",
                "performance_directives": ["[Mawal]", "[Tahrir]", "[Breath pauses to be marked]"],
            },
            "lines": [
                {
                    "line_id": "line_001",
                    "start": "00:00.000",
                    "end": "00:00.000",
                    "lyrics_arabic": "",
                    "dialect_normalized_arabic": "",
                    "phonetic_notes": "Keep Iraqi pronunciation; use گ/چ where heard; add selective tashkeel only where pronunciation is ambiguous.",
                    "performance": {
                        "vocal_texture": vocal_style,
                        "energy": "",
                        "ornaments": [],
                    },
                    "words": [
                        {
                            "word": "",
                            "start": "00:00.000",
                            "end": "00:00.000",
                            "beat": None,
                            "syllables": [],
                        }
                    ],
                }
            ],
        },
        {
            "section_id": "chorus_or_madhhab_001",
            "tag": "[المذهب]",
            "start": "00:00.000",
            "end": "00:00.000",
            "metadata": {
                "bpm": bpm,
                "rhythm": rhythm,
                "maqam_or_key": maqam,
                "poetic_meter": "",
                "performance_directives": ["[Chorus]", "[Ad-lib if present]"],
            },
            "lines": [],
        },
        {
            "section_id": "instrumental_001",
            "tag": "[Instrumental]",
            "start": "00:00.000",
            "end": "00:00.000",
            "metadata": {
                "bpm": bpm,
                "rhythm": rhythm,
                "maqam_or_key": maqam,
                "poetic_meter": "instrumental",
                "performance_directives": ["[Instrumental gap]"],
            },
            "lines": [],
        },
    ]


def build_song_json(song: dict) -> dict:
    order_str = f"{song['rank']:03d}"
    local_audio = song.get("local_audio_path")
    local_json = song.get("local_json_path")

    default_media_name = (
        os.path.basename(local_audio)
        if local_audio
        else f"{safe_filename(song['title_en'])} - {safe_filename(song['artist_en'])} - {order_str}.mp3"
    )

    bpm = None
    rhythm = ""
    maqam = song.get("maqam_hint") or ""
    status = "needs_transcription_and_grid_validation"
    sections = None
    notes = dict(DEFAULT_NOTES)
    daw_export = {
        "markers_csv_file": f"{default_media_name}.markers.csv",
        "markers_midi_file": f"{default_media_name}.markers_with_lines.mid",
        "validation_status": "not_started",
    }

    # Case 1: Existing local JSON is already `iraqi_song_lyrics_alignment_v1`
    if local_json and os.path.exists(local_json):
        src_data = json.load(open(local_json, encoding="utf-8"))
        if src_data.get("schema_version") == "iraqi_song_lyrics_alignment_v1":
            status = src_data.get("status", status)
            gmm = src_data.get("global_musical_metadata") or {}
            bpm = gmm.get("bpm")
            rhythm = gmm.get("rhythm") or ""
            maqam = gmm.get("maqam_or_key") or maqam
            if src_data.get("sections"):
                sections = src_data["sections"]
            if src_data.get("notes"):
                notes = src_data["notes"]
            if src_data.get("daw_export"):
                daw_export = src_data["daw_export"]
        else:
            # Case 2: Existing local JSON is from `iraqi_authentic_songs/*.json`
            bpm = src_data.get("bpm")
            rhythm = str(src_data.get("iqa") or "")
            maqam = str(src_data.get("maqam") or maqam)
            raw_lyr = str(src_data.get("lyrics") or "")
            lines = clean_iraqi_lyrics(raw_lyr, song_id=src_data.get("song_id", ""))
            if lines:
                status = "lyrics_populated_needs_time_alignment"
            sections = build_scaffold_sections(lines, bpm, rhythm, maqam, song.get("vocal_style", ""))

    if sections is None:
        sections = build_scaffold_sections([], bpm, rhythm, maqam, song.get("vocal_style", ""))

    return {
        "schema_version": "iraqi_song_lyrics_alignment_v1",
        "status": status,
        "source_media_file": default_media_name,
        "track": {
            "golden_id": song["golden_id"],
            "order": order_str,
            "title_english": song["title_en"],
            "singer_english": song["artist_en"],
            "title_arabic": song["title_ar"],
            "singer_arabic": song["artist_ar"],
            "gender": song["gender"],
            "decade": song["decade"],
            "year_approx": song["year_approx"],
            "language": "Arabic",
            "dialect": "Iraqi Arabic",
            "dialect_subregion": song["dialect_subregion"],
            "fusha_excluded": True,
            "drive_status": song["drive_status"],
            "local_audio_path": local_audio,
            "script_policy": SCRIPT_POLICY,
            "copyright_note": COPYRIGHT_NOTE,
        },
        "global_musical_metadata": {
            "bpm": bpm,
            "rhythm": rhythm,
            "maqam_or_key": maqam,
            "poetic_meter": "",
            "ticks_per_beat": 480,
            "time_signature": "4/4",
        },
        "sections": sections,
        "notes": notes,
        "daw_export": daw_export,
    }


def main():
    os.makedirs(SONGS_DIR, exist_ok=True)
    # Clean any stale files in SONGS_DIR before writing fresh 500
    for existing in os.listdir(SONGS_DIR):
        if existing.endswith(".json"):
            os.remove(os.path.join(SONGS_DIR, existing))

    catalog = json.load(open(GOLDEN_JSON, encoding="utf-8"))
    songs = catalog["songs"]
    assert len(songs) == 500, f"Expected 500 songs, got {len(songs)}"

    status_counts = Counter()
    populated_count = 0
    leaked_latin_errors = []

    for song in songs:
        doc = build_song_json(song)
        fname = f"{song['golden_id']} - {safe_filename(song['title_en'])} - {safe_filename(song['artist_en'])}.lyrics.json"
        fpath = os.path.join(SONGS_DIR, fname)
        with open(fpath, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)

        song["golden_json_file"] = fname
        song["golden_json_path"] = fpath
        song["standard_tag_schema_status"] = "iraqi_song_lyrics_alignment_v1"

        status_counts[doc["status"]] += 1

        # Validate every generated file
        has_any_lyr = False
        for sec in doc["sections"]:
            for ln in sec.get("lines", []):
                txt = (ln.get("lyrics_arabic") or "").strip()
                if txt:
                    has_any_lyr = True
                    if re.search(r"[A-Za-z]{3,}", txt):
                        leaked_latin_errors.append((fname, txt[:80]))
        if has_any_lyr:
            populated_count += 1

    # Update master catalog JSON & CSV
    catalog["metadata"]["standard_tag_schema_status"] = "iraqi_song_lyrics_alignment_v1"
    catalog["metadata"]["per_song_jsons_dir"] = SONGS_DIR
    catalog["metadata"]["per_song_jsons_count"] = len(songs)
    catalog["metadata"]["per_song_json_status_breakdown"] = dict(status_counts)
    catalog["metadata"]["per_song_jsons_with_populated_lyrics"] = populated_count

    with open(GOLDEN_JSON, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    fields = list(songs[0].keys())
    with open(GOLDEN_CSV, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(songs)

    # Final verification pass reading every file from disk
    written_files = [f for f in os.listdir(SONGS_DIR) if f.endswith(".lyrics.json")]
    assert len(written_files) == 500, f"Expected 500 JSON files on disk, got {len(written_files)}"
    for wf in written_files:
        d = json.load(open(os.path.join(SONGS_DIR, wf), encoding="utf-8"))
        assert d["schema_version"] == "iraqi_song_lyrics_alignment_v1"
        for req in ("status", "source_media_file", "track", "global_musical_metadata", "sections", "notes", "daw_export"):
            assert req in d, f"Missing {req} in {wf}"
        assert d["track"]["title_arabic"] and d["track"]["singer_arabic"], f"Missing Arabic track info in {wf}"

    print(f"SUCCESS: Generated and validated {len(written_files)} standardized JSON files in {SONGS_DIR}")
    print("Status breakdown:", dict(status_counts))
    print(f"Populated lyrics count: {populated_count} / 500")
    print(f"Leaked Latin/EN errors in lyrics_arabic: {len(leaked_latin_errors)}")
    if leaked_latin_errors:
        for e in leaked_latin_errors[:10]:
            print("  LEAK:", e)


if __name__ == "__main__":
    main()
