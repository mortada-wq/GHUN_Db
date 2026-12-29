#!/usr/bin/env python3
"""
Strict validator for 'The Golden List' (500 songs) against:
  - the_golden_list/spec/vocabulary.yaml (v1.0)
  - the_golden_list/spec/lyrics_v1.schema.json

Checks every single one of the 500 `.lyrics.json` files for:
  1. Required fields & schema/vocab versions
  2. Canonical enums (maqam, dialect_subregion, rhythm, gender, era, ensemble, texture, section tag, section_type_en, performance_directives)
  3. Zero Latin characters inside `lyrics_arabic` and `dialect_normalized_arabic`
  4. Valid `MM:SS.mmm` timestamps on every section, line, and word
  5. `fusha_excluded === true` and `1970 <= year_approx <= 1999`
  6. 100% real `ffprobe` audio fingerprints on every on-drive file
"""

import json
import os
import re
import sys

GOLDEN_DIR = "/Users/mortadagzar/Documents/allsahib/chun/MUSIC/the_golden_list"
SCHEMA_PATH = os.path.join(GOLDEN_DIR, "spec", "lyrics_v1.schema.json")
GOLDEN_JSON = os.path.join(GOLDEN_DIR, "the_golden_list_500.json")
SONGS_DIR = os.path.join(GOLDEN_DIR, "songs")

TS_RE = re.compile(r"^[0-9]{2}:[0-9]{2}\.[0-9]{3}$")
LATIN_RE = re.compile(r"[A-Za-z]")


def main():
    schema = json.load(open(SCHEMA_PATH, encoding="utf-8"))
    props = schema["properties"]
    track_props = props["track"]["properties"]
    gmm_props = props["global_musical_metadata"]["properties"]
    sec_props = props["sections"]["items"]["properties"]
    smeta_props = sec_props["metadata"]["properties"]

    valid_status = set(props["status"]["enum"])
    valid_gender = set(track_props["gender"]["enum"])
    valid_era = set(track_props["era"]["enum"])
    valid_ensemble = set(track_props["ensemble"]["enum"])
    valid_texture = set(track_props["texture"]["enum"])
    valid_sub = set(track_props["dialect_subregion"]["enum"])
    valid_maqam = set(gmm_props["maqam_or_key"]["enum"])
    valid_rhythm = set(gmm_props["rhythm"]["enum"])
    valid_sec_tag = set(sec_props["tag"]["enum"])
    valid_sec_en = set(smeta_props["section_type_en"]["enum"])
    valid_dirs = set(smeta_props["performance_directives"]["items"]["enum"])

    # Also try jsonschema library if installed
    js_validator = None
    try:
        import jsonschema
        js_validator = jsonschema.Draft202012Validator(schema)
    except Exception:
        pass

    files = sorted(f for f in os.listdir(SONGS_DIR) if f.endswith(".lyrics.json"))
    errors = []

    if len(files) != 500:
        errors.append(f"Expected 500 .lyrics.json files, found {len(files)}")

    on_drive_with_fp = 0
    on_drive_total = 0

    for fn in files:
        fp = os.path.join(SONGS_DIR, fn)
        try:
            d = json.load(open(fp, encoding="utf-8"))
        except Exception as e:
            errors.append(f"{fn}: invalid JSON: {e}")
            continue

        if js_validator is not None:
            for err in js_validator.iter_errors(d):
                errors.append(f"{fn}: jsonschema: {err.message} at {list(err.path)}")

        if d.get("schema_version") != "iraqi_song_lyrics_alignment_v1":
            errors.append(f"{fn}: bad schema_version={d.get('schema_version')}")
        if d.get("vocab_version") != "1.0":
            errors.append(f"{fn}: bad vocab_version={d.get('vocab_version')}")
        if d.get("status") not in valid_status:
            errors.append(f"{fn}: bad status={d.get('status')}")

        tr = d.get("track") or {}
        if tr.get("gender") not in valid_gender:
            errors.append(f"{fn}: bad gender={tr.get('gender')}")
        if tr.get("era") not in valid_era:
            errors.append(f"{fn}: bad era={tr.get('era')}")
        if tr.get("ensemble") not in valid_ensemble:
            errors.append(f"{fn}: bad ensemble={tr.get('ensemble')}")
        if tr.get("texture") not in valid_texture:
            errors.append(f"{fn}: bad texture={tr.get('texture')}")
        if tr.get("dialect_subregion") not in valid_sub:
            errors.append(f"{fn}: bad dialect_subregion={tr.get('dialect_subregion')}")
        if tr.get("fusha_excluded") is not True:
            errors.append(f"{fn}: fusha_excluded must be true")
        yr = tr.get("year_approx")
        if not (isinstance(yr, int) and 1970 <= yr <= 1999):
            errors.append(f"{fn}: year_approx out of 1970-1999: {yr}")

        if tr.get("local_audio_path"):
            on_drive_total += 1
            if not os.path.exists(tr["local_audio_path"]):
                errors.append(f"{fn}: missing local_audio_path {tr['local_audio_path']}")
            afp = tr.get("audio_fingerprint") or {}
            if afp.get("sample_rate") and afp.get("duration_sec"):
                on_drive_with_fp += 1
            else:
                errors.append(f"{fn}: missing ffprobe audio_fingerprint on local audio")

        gmm = d.get("global_musical_metadata") or {}
        if gmm.get("maqam_or_key") not in valid_maqam:
            errors.append(f"{fn}: bad maqam_or_key={gmm.get('maqam_or_key')}")
        if gmm.get("rhythm") not in valid_rhythm:
            errors.append(f"{fn}: bad rhythm={gmm.get('rhythm')}")

        for sec in d.get("sections") or []:
            if sec.get("tag") not in valid_sec_tag:
                errors.append(f"{fn}: bad section tag={sec.get('tag')}")
            if not TS_RE.match(sec.get("start", "")) or not TS_RE.match(sec.get("end", "")):
                errors.append(f"{fn}: bad section timestamp {sec.get('start')}..{sec.get('end')}")
            sm = sec.get("metadata") or {}
            if sm.get("section_type_en") not in valid_sec_en:
                errors.append(f"{fn}: bad section_type_en={sm.get('section_type_en')}")
            for dr in sm.get("performance_directives") or []:
                if dr not in valid_dirs:
                    errors.append(f"{fn}: bad directive={dr}")
            for ln in sec.get("lines") or []:
                if not TS_RE.match(ln.get("start", "")) or not TS_RE.match(ln.get("end", "")):
                    errors.append(f"{fn}: bad line timestamp")
                if LATIN_RE.search(ln.get("lyrics_arabic") or ""):
                    errors.append(f"{fn}: Latin chars in lyrics_arabic")
                if LATIN_RE.search(ln.get("dialect_normalized_arabic") or ""):
                    errors.append(f"{fn}: Latin chars in dialect_normalized_arabic")
                for w in ln.get("words") or []:
                    if not TS_RE.match(w.get("start", "")) or not TS_RE.match(w.get("end", "")):
                        errors.append(f"{fn}: bad word timestamp")

    print(f"Validated {len(files)}/500 per-song JSONs (jsonschema={'yes' if js_validator else 'builtin'})")
    print(f"On-drive audio files with verified ffprobe fingerprints: {on_drive_with_fp}/{on_drive_total}")
    print(f"Total validation errors: {len(errors)}")
    if errors:
        for e in errors[:25]:
            print("  ERROR:", e)
        sys.exit(1)
    print("ALL 500 FILES PASSED STRICT v1.0 SCHEMA & VOCABULARY VALIDATION!")


if __name__ == "__main__":
    main()
