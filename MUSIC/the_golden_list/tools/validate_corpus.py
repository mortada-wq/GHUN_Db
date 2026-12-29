#!/usr/bin/env python3
"""
Iraqi Maqam Golden List — Schema v1.1 Corpus Validator.

Validates:
  1. Track index entries (THE_GOLDEN_LIST.json / the_golden_list_500.json)
     against track_index_v1.1.schema.json + vocabulary_v1.1.yaml
  2. Per-song Golden List JSONs (songs/*.lyrics.json or relocated compare with/*.lyrics.json)
     against lyrics_v1.1.schema.json + vocabulary_v1.1.yaml + locked cross-field rules
  3. On-drive Iraqi authentic song JSONs (iraqi_authentic_songs/*.json or relocated sidecars)
     against lyrics_v1.1.schema.json + vocabulary_v1.1.yaml + locked cross-field rules

CLI:
  python validate_corpus.py [--strict] [--target index|lyrics|all]
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

import jsonschema
import yaml

SF_DATALESS = 0x40000000

GOLDEN_LIST_DIR = Path(__file__).resolve().parent.parent
MUSIC_DIR = GOLDEN_LIST_DIR.parent
MAQAMAT_DIR = MUSIC_DIR.parent
SCHEMA_DIR = GOLDEN_LIST_DIR / "schema_v1.1"

VOCAB_PATH = SCHEMA_DIR / "vocabulary_v1.1.yaml"
TRACK_INDEX_SCHEMA_PATH = SCHEMA_DIR / "track_index_v1.1.schema.json"
LYRICS_SCHEMA_PATH = SCHEMA_DIR / "lyrics_v1.1.schema.json"
DEFAULT_REPORT_PATH = SCHEMA_DIR / "validation_report.csv"


def is_dataless_stub(path: Path) -> bool:
    """Detect macOS iCloud Drive SF_DATALESS evicted stubs so open() never hangs."""
    try:
        st = os.lstat(path)
        return bool(getattr(st, "st_flags", 0) & SF_DATALESS)
    except OSError:
        return False


# ============================================================================
# Task 5 — Locked-rule cross-field validators
# ============================================================================


def check_tashkeel_mandate(song: dict[str, Any]) -> list[str]:
    """T1: vocal texture ⇒ tashkeel_status must be 'full'."""
    vocal_textures = {"solo_female", "solo_male", "duet_mf", "duet_ff", "duet_mm", "chorus_lead"}
    tex = song.get("metadata_global", {}).get("texture", "")
    tash = song.get("tashkeel_settings", {}).get("tashkeel_status", "none")
    if tex in vocal_textures and tash != "full":
        return [f"T1 violated: texture={tex} but tashkeel_status={tash} (must be 'full')"]
    return []


def check_production_year_consistency(song: dict[str, Any]) -> list[str]:
    """year_production must align with production_era."""
    era = song.get("metadata_global", {}).get("production_era", "")
    yr = song.get("metadata_global", {}).get("year_production")
    if not era or yr is None:
        return []
    era_year_map = {
        "analog_tape_1960s": (1960, 1969),
        "analog_tape_1970s": (1970, 1979),
        "analog_tape_1980s": (1980, 1989),
        "fm_broadcast_1970s": (1970, 1979),
        "cassette_first_gen_1980s": (1980, 1989),
        "digital_emerging_1990s": (1990, 1999),
        "digital_full_1990s": (1990, 1999),
        "digital_remaster_2000s_plus": (2000, 2030),
    }
    lo, hi = era_year_map.get(era, (1900, 2100))
    if not (lo <= yr <= hi):
        return [f"year_production={yr} inconsistent with production_era={era} ({lo}–{hi})"]
    return []


def check_section_id_format(song: dict[str, Any]) -> list[str]:
    """S1: section_id matches ^[a-z_]+_[0-9]{3}$."""
    pat = re.compile(r"^[a-z_]+_[0-9]{3}$")
    bad = [
        s.get("section_id", "<missing>")
        for s in song.get("sections", [])
        if isinstance(s, dict) and not pat.match(str(s.get("section_id", "")))
    ]
    return [f"section_id format invalid: {s}" for s in bad]


def check_arabic_in_lyrics(song: dict[str, Any]) -> list[str]:
    """B1: lyrics_arabic must contain Arabic script, not Latin transliteration."""
    arabic = re.compile(r"[\u0600-\u06FF]")
    bad: list[str] = []
    for sec in song.get("sections", []):
        if not isinstance(sec, dict):
            continue
        sec_id = sec.get("section_id", "?")
        for line in sec.get("lines", []):
            if not isinstance(line, dict):
                continue
            for field in ("lyrics_arabic", "lyrics_arabic_vocalized", "dialect_normalized_arabic"):
                v = line.get(field, "")
                if v and not arabic.search(str(v)):
                    bad.append(f"{sec_id}/{line.get('line_id', '?')}.{field}: no Arabic script")
    return bad


def check_disjoint_timbre(song: dict[str, Any]) -> list[str]:
    """D1: voice_profile_original.timbre must not include tape/recording character words."""
    forbidden = {"tape_warmth", "vinyl_noise", "cassette_hiss", "analog_saturation", "tape_hiss"}
    vpo = song.get("metadata_global", {}).get("voice_profile_original", {})
    raw_timbre = vpo.get("timbre", []) if isinstance(vpo, dict) else []
    timbre = set(raw_timbre) if isinstance(raw_timbre, list) else set()
    hits = sorted(timbre & forbidden)
    return [f"D1 violated: timbre contains recording character: {hits}"] if hits else []


# ============================================================================
# Explicit Vocabulary Enum Verification (No silent acceptance of unknown enums)
# ============================================================================


def check_index_vocab_enums(entry: dict[str, Any], vocab: dict[str, list[str]]) -> list[str]:
    """Check track_index enum values explicitly against vocabulary_v1.1.yaml."""
    errs: list[str] = []
    field_map = {
        "gender": "gender",
        "dialect_subregion": "lahni",
        "maqam_hint": "maqam_fine",
        # Also catch legacy extra enum fields if present on un-migrated v1.0 index rows
        "rhythm": "rhythm",
        "ensemble": "ensemble",
        "texture": "texture",
    }
    for field, vocab_key in field_map.items():
        if field in entry and entry[field] is not None:
            allowed = set(vocab.get(vocab_key, []))
            val = entry[field]
            if val not in allowed:
                errs.append(f"vocab[{vocab_key}]: {field}={val!r} not in allowed enum")
    return errs


def check_lyrics_vocab_enums(song: dict[str, Any], vocab: dict[str, list[str]]) -> list[str]:
    """Check lyrics JSON enum values explicitly against vocabulary_v1.1.yaml."""
    errs: list[str] = []
    mg = song.get("metadata_global") if isinstance(song.get("metadata_global"), dict) else {}

    mg_checks = [
        ("maqam_fine", "maqam_fine"),
        ("lahni", "lahni"),
        ("ensemble", "ensemble"),
        ("texture", "texture"),
        ("rhythm", "rhythm"),
        ("production_era", "production_era"),
        ("year_production_confidence", "year_production_confidence"),
        ("voice_gender_original", "gender"),
    ]
    for field, vkey in mg_checks:
        if field in mg and mg[field] is not None:
            if mg[field] not in set(vocab[vkey]):
                errs.append(f"vocab[{vkey}]: metadata_global.{field}={mg[field]!r} invalid")

    aq = mg.get("audio_quality") if isinstance(mg.get("audio_quality"), dict) else {}
    if "fidelity_tier" in aq and aq["fidelity_tier"] is not None:
        if aq["fidelity_tier"] not in set(vocab["audio_quality_fidelity_tier"]):
            errs.append(f"vocab[audio_quality_fidelity_tier]: {aq['fidelity_tier']!r} invalid")
    if "tape_saturation" in aq and aq["tape_saturation"] is not None:
        if aq["tape_saturation"] not in set(vocab["tape_saturation"]):
            errs.append(f"vocab[tape_saturation]: {aq['tape_saturation']!r} invalid")

    vpo = mg.get("voice_profile_original") if isinstance(mg.get("voice_profile_original"), dict) else {}
    if "gender" in vpo and vpo["gender"] is not None and vpo["gender"] not in set(vocab["gender"]):
        errs.append(f"vocab[gender]: voice_profile_original.gender={vpo['gender']!r} invalid")
    if "register" in vpo and vpo["register"] is not None and vpo["register"] not in set(vocab["vocal_register"]):
        errs.append(f"vocab[vocal_register]: voice_profile_original.register={vpo['register']!r} invalid")

    for idx, cand in enumerate(mg.get("voice_candidates_for_cover", []) or []):
        if not isinstance(cand, dict):
            continue
        if "gender" in cand and cand["gender"] not in set(vocab["gender"]):
            errs.append(f"vocab[gender]: voice_candidates_for_cover[{idx}].gender={cand['gender']!r} invalid")
        if "register" in cand and cand["register"] not in set(vocab["vocal_register"]):
            errs.append(
                f"vocab[vocal_register]: voice_candidates_for_cover[{idx}].register={cand['register']!r} invalid"
            )

    ts = song.get("tashkeel_settings") if isinstance(song.get("tashkeel_settings"), dict) else {}
    if "tashkeel_status" in ts and ts["tashkeel_status"] not in set(vocab["tashkeel_status"]):
        errs.append(f"vocab[tashkeel_status]: {ts['tashkeel_status']!r} invalid")

    allowed_tags = set(vocab["section_tags_arabic"])
    allowed_dirs = set(vocab["performance_directives"])
    allowed_rhythm = set(vocab["rhythm"])
    allowed_maqam = set(vocab["maqam_fine"])

    for idx, sec in enumerate(song.get("sections", []) or []):
        if not isinstance(sec, dict):
            continue
        sid = sec.get("section_id", f"sections[{idx}]")
        if "tag" in sec and sec["tag"] not in allowed_tags:
            errs.append(f"vocab[section_tags_arabic]: {sid}.tag={sec['tag']!r} must use §1.3 Arabic primary tag")
        smeta = sec.get("metadata") if isinstance(sec.get("metadata"), dict) else {}
        if "rhythm" in smeta and smeta["rhythm"] is not None and smeta["rhythm"] not in allowed_rhythm:
            errs.append(f"vocab[rhythm]: {sid}.metadata.rhythm={smeta['rhythm']!r} invalid")
        if "maqam_fine" in smeta and smeta["maqam_fine"] is not None and smeta["maqam_fine"] not in allowed_maqam:
            errs.append(f"vocab[maqam_fine]: {sid}.metadata.maqam_fine={smeta['maqam_fine']!r} invalid")
        for d in smeta.get("performance_directives", []) or []:
            if d not in allowed_dirs:
                errs.append(f"vocab[performance_directives]: {sid} directive {d!r} not in §1.4")

    return errs


# ============================================================================
# Schema Validation Helpers & Discovery
# ============================================================================


def format_jsonschema_errors(validator: jsonschema.Draft7Validator, instance: Any) -> list[str]:
    errors = sorted(validator.iter_errors(instance), key=lambda e: list(e.absolute_path))
    formatted: list[str] = []
    for err in errors:
        loc = ".".join(str(p) for p in err.absolute_path) or "<root>"
        formatted.append(f"{loc}: {err.message}")
    return formatted


def validate_index_entry(
    entry: Any,
    validator: jsonschema.Draft7Validator,
    vocab: dict[str, list[str]],
) -> list[str]:
    errs = format_jsonschema_errors(validator, entry)
    if isinstance(entry, dict):
        errs.extend(check_index_vocab_enums(entry, vocab))
    return _dedup(errs)


def validate_lyrics_doc(
    doc: Any,
    validator: jsonschema.Draft7Validator,
    vocab: dict[str, list[str]],
) -> list[str]:
    errs = format_jsonschema_errors(validator, doc)
    if isinstance(doc, dict):
        errs.extend(check_lyrics_vocab_enums(doc, vocab))
        errs.extend(check_tashkeel_mandate(doc))
        errs.extend(check_production_year_consistency(doc))
        errs.extend(check_section_id_format(doc))
        errs.extend(check_arabic_in_lyrics(doc))
        errs.extend(check_disjoint_timbre(doc))
    return _dedup(errs)


def _dedup(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for it in items:
        if it not in seen:
            seen.add(it)
            out.append(it)
    return out


def resolve_index_file() -> Path:
    for candidate in (
        GOLDEN_LIST_DIR / "THE_GOLDEN_LIST.json",
        GOLDEN_LIST_DIR / "the_golden_list_500.json",
    ):
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"Could not find THE_GOLDEN_LIST.json or the_golden_list_500.json in {GOLDEN_LIST_DIR}")


def discover_golden_song_files() -> list[Path]:
    for candidate_dir in (
        GOLDEN_LIST_DIR / "songs",
        MAQAMAT_DIR / "compare with",
    ):
        if candidate_dir.is_dir():
            files = sorted(candidate_dir.glob("*.lyrics.json"))
            if files:
                return files
    return []


def discover_authentic_song_files(index_entries: list[dict[str, Any]]) -> list[Path]:
    """Discover iraqi_authentic_songs/*.json, resolving relocated raw_json_sidecars when moved."""
    primary_dir = MUSIC_DIR / "iraqi_authentic_songs"
    direct = sorted(primary_dir.glob("*.json")) if primary_dir.is_dir() else []
    if direct:
        return direct

    # Auto-discover the relocated legacy JSON files referenced by local_json_path in the 500 index
    relocated_dirs = [
        MAQAMAT_DIR / "_excluded" / "maqams-vocal-pipeline-backup" / "raw_json_sidecars",
        MAQAMAT_DIR / "iraqi-songs",
    ]
    found: list[Path] = []
    seen: set[Path] = set()
    for entry in index_entries:
        ljp = entry.get("local_json_path")
        if not ljp:
            continue
        bname = os.path.basename(str(ljp))
        for rdir in relocated_dirs:
            cand = rdir / bname
            if os.path.lexists(cand) and cand not in seen:
                seen.add(cand)
                found.append(cand)
                break
    return sorted(found)


def load_schemas_and_vocab() -> tuple[dict[str, list[str]], jsonschema.Draft7Validator, jsonschema.Draft7Validator]:
    vocab: dict[str, list[str]] = yaml.safe_load(VOCAB_PATH.read_text(encoding="utf-8"))
    index_schema = json.loads(TRACK_INDEX_SCHEMA_PATH.read_text(encoding="utf-8"))
    lyrics_schema = json.loads(LYRICS_SCHEMA_PATH.read_text(encoding="utf-8"))

    jsonschema.Draft7Validator.check_schema(index_schema)
    jsonschema.Draft7Validator.check_schema(lyrics_schema)

    return (
        vocab,
        jsonschema.Draft7Validator(index_schema),
        jsonschema.Draft7Validator(lyrics_schema),
    )


def summarize_errors(errors: list[str], max_items: int = 8) -> str:
    if not errors:
        return ""
    head = " | ".join(errors[:max_items])
    if len(errors) > max_items:
        head += f" | ... (+{len(errors) - max_items} more)"
    return head


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate Iraqi Maqam Golden List corpus against Schema v1.1.")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any validation error is found.")
    parser.add_argument(
        "--target",
        choices=["index", "lyrics", "all"],
        default="all",
        help="Subset of corpus to validate (default: all).",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=DEFAULT_REPORT_PATH,
        help="Output CSV report path (default: schema_v1.1/validation_report.csv).",
    )
    args = parser.parse_args()

    vocab, index_validator, lyrics_validator = load_schemas_and_vocab()

    index_fp = resolve_index_file()
    raw_index = json.loads(index_fp.read_text(encoding="utf-8"))
    index_entries: list[dict[str, Any]] = (
        raw_index["songs"] if isinstance(raw_index, dict) and "songs" in raw_index else raw_index
    )

    rows: list[dict[str, Any]] = []
    total_errors = 0

    if args.target in ("index", "all"):
        for idx, entry in enumerate(index_entries, start=1):
            gid = entry.get("golden_id", f"row_{idx:03d}") if isinstance(entry, dict) else f"row_{idx:03d}"
            errs = validate_index_entry(entry, index_validator, vocab)
            status = "PASS" if not errs else "FAIL"
            total_errors += len(errs)
            rows.append({
                "file_path": f"{index_fp}#{gid}",
                "file_type": "track_index",
                "status": status,
                "error_count": len(errs),
                "errors_summary": summarize_errors(errs),
            })

    if args.target in ("lyrics", "all"):
        gl_files = discover_golden_song_files()
        auth_files = discover_authentic_song_files(index_entries)

        for ftype, file_list in (("golden_lyrics", gl_files), ("authentic_song_lyrics", auth_files)):
            for fp in file_list:
                if is_dataless_stub(fp):
                    msg = "iCloud Drive stub (SF_DATALESS); materialize file locally to validate JSON contents"
                    total_errors += 1
                    rows.append({
                        "file_path": str(fp),
                        "file_type": ftype,
                        "status": "SKIPPED_DATALESS",
                        "error_count": 1,
                        "errors_summary": msg,
                    })
                    continue

                try:
                    doc = json.loads(fp.read_text(encoding="utf-8"))
                except Exception as exc:
                    total_errors += 1
                    rows.append({
                        "file_path": str(fp),
                        "file_type": ftype,
                        "status": "FAIL",
                        "error_count": 1,
                        "errors_summary": f"JSON parse error: {exc}",
                    })
                    continue

                errs = validate_lyrics_doc(doc, lyrics_validator, vocab)
                status = "PASS" if not errs else "FAIL"
                total_errors += len(errs)
                rows.append({
                    "file_path": str(fp),
                    "file_type": ftype,
                    "status": status,
                    "error_count": len(errs),
                    "errors_summary": summarize_errors(errs),
                })

    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["file_path", "file_type", "status", "error_count", "errors_summary"],
        )
        writer.writeheader()
        writer.writerows(rows)

    pass_count = sum(1 for r in rows if r["status"] == "PASS")
    fail_count = sum(1 for r in rows if r["status"] == "FAIL")
    skip_count = sum(1 for r in rows if r["status"] == "SKIPPED_DATALESS")
    print(
        f"Validated {len(rows)} records -> PASS={pass_count}, FAIL={fail_count}, "
        f"SKIPPED_DATALESS={skip_count}, total_errors={total_errors}"
    )
    print(f"Report written: {args.report}")

    if args.strict and (fail_count > 0 or skip_count > 0):
        sys.exit(1)


if __name__ == "__main__":
    main()
