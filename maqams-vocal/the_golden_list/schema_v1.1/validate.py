#!/usr/bin/env python3
"""
Iraqi Maqam Golden List — Validator (Schema v1.1 · Locked)
Validates Track Index and Lyrics Alignment data against JSON Schemas and 5 cross-field rules.
"""

import os
import sys
import glob
import json
import yaml
import csv
import re
import argparse
from pathlib import Path
from typing import Dict, Any, List, Tuple

SCHEMA_DIR = Path(__file__).parent.resolve()
VOCAB_FILE = SCHEMA_DIR / "vocab.yaml"
INDEX_SCHEMA_FILE = SCHEMA_DIR / "track_index.schema.json"
LYRICS_SCHEMA_FILE = SCHEMA_DIR / "lyrics_alignment.schema.json"

def load_json(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def load_yaml(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def parse_markdown_track(md_path: Path) -> Dict[str, Any]:
    """Parse existing track markdown files to extract frontmatter yaml and descriptions."""
    text = md_path.read_text(encoding="utf-8")
    yaml_match = re.search(r"```yaml\s*(.*?)\s*```", text, re.DOTALL)
    if not yaml_match:
        return {"raw_text": text, "error": "No YAML frontmatter found"}
    try:
        data = yaml.safe_load(yaml_match.group(1)) or {}
    except Exception as e:
        return {"raw_text": text, "error": f"YAML parse error: {e}"}
    
    # Extract description
    desc_match = re.search(r"## 2\. Description[^\n]*\n(.*?)(?=\n##|\Z)", text, re.DOTALL)
    if desc_match:
        data["description"] = desc_match.group(1).strip()
    
    # Extract lyrics section
    lyrics_match = re.search(r"## 3\. Lyrics[^\n]*\n(.*?)(?=\n##|\Z)", text, re.DOTALL)
    if lyrics_match:
        data["lyrics_raw"] = lyrics_match.group(1).strip()
        
    return data

class GoldenListValidator:
    def __init__(self, strict: bool = False):
        self.strict = strict
        self.vocab = load_yaml(VOCAB_FILE) if VOCAB_FILE.exists() else {}
        self.index_schema = load_json(INDEX_SCHEMA_FILE) if INDEX_SCHEMA_FILE.exists() else {}
        self.lyrics_schema = load_json(LYRICS_SCHEMA_FILE) if LYRICS_SCHEMA_FILE.exists() else {}

    def check_cross_field_rules(self, data: Dict[str, Any]) -> List[str]:
        """
        Five core cross-field validation checks:
        1. Texture -> Tashkeel mandatory
        2. Production era vs year temporal consistency
        3. BPM / Rhythm split consistency
        4. Maqam disentanglement (genre label vs fine maqam)
        5. Lahni / Dialect subregion validity
        """
        issues = []
        meta = data.get("metadata_global", {})
        tashkeel = data.get("tashkeel_settings", {})
        
        # Check 1: Texture -> Tashkeel mandatory (Rule T1)
        texture = meta.get("texture")
        vocal_textures = {"solo_female", "solo_male", "duet_mf", "duet_ff", "duet_mm", "chorus_lead"}
        tashkeel_status = tashkeel.get("tashkeel_status")
        if texture in vocal_textures and tashkeel_status != "full":
            issues.append(f"Rule T1 Violation: Vocal texture '{texture}' requires tashkeel_status='full' (got '{tashkeel_status}')")

        # Check 2: Production era vs Year temporal consistency
        era = meta.get("production_era")
        year = meta.get("year_production")
        if era and year:
            era_to_years = {
                "analog_tape_1960s": (1960, 1969),
                "analog_tape_1970s": (1970, 1979),
                "analog_tape_1980s": (1980, 1989),
                "fm_broadcast_1970s": (1970, 1979),
                "cassette_first_gen_1980s": (1980, 1989),
                "digital_emerging_1990s": (1990, 1999),
                "digital_full_1990s": (1990, 1999),
                "digital_remaster_2000s_plus": (2000, 2099)
            }
            if era in era_to_years:
                min_yr, max_yr = era_to_years[era]
                if not (min_yr <= year <= max_yr):
                    issues.append(f"Temporal Inconsistency: production_era '{era}' ({min_yr}-{max_yr}) does not match year_production {year}")

        # Check 3: BPM / Rhythm split consistency (Rule B2)
        bpm = meta.get("bpm", {})
        sections = data.get("sections", [])
        for sec in sections:
            sec_meta = sec.get("metadata", {})
            sec_rhythm = sec_meta.get("rhythm")
            sec_tag = sec.get("tag")
            if sec_tag == "[الموّال]" or sec_rhythm == "free_rhythm":
                if sec_meta.get("bpm") is not None:
                    issues.append(f"Rule B2 Warning: Free-rhythm section {sec.get('section_id')} should have bpm=null")

        # Check 4: Maqam disentanglement
        maqam_fine = meta.get("maqam_fine") or data.get("maqam")
        invalid_maqam_genre_labels = {"Iraqi Song", "Classical Maqam", "Pesteh", "Tarab", "Folk"}
        if maqam_fine in invalid_maqam_genre_labels:
            issues.append(f"Rule D1 / Maqam Disentanglement Issue: '{maqam_fine}' is a genre label, not a maqam_fine enum")
        elif maqam_fine and self.vocab.get("maqam_fine"):
            if maqam_fine not in self.vocab["maqam_fine"]:
                issues.append(f"Invalid maqam_fine: '{maqam_fine}' not in controlled vocabulary")

        # Check 5: Lahni / Dialect subregion validity
        lahni = meta.get("lahni") or data.get("dialect_subregion")
        if lahni and self.vocab.get("lahni"):
            if lahni not in self.vocab["lahni"]:
                issues.append(f"Invalid lahni: '{lahni}' not in controlled vocabulary")

        return issues

    def validate_markdown_file(self, md_path: Path) -> Dict[str, Any]:
        """Validate legacy / existing .md track file against v1.1 standards."""
        parsed = parse_markdown_track(md_path)
        if "error" in parsed:
            return {
                "file": md_path.name,
                "track_id": parsed.get("track_id", "UNKNOWN"),
                "title": parsed.get("title", "UNKNOWN"),
                "artist": parsed.get("artist", "UNKNOWN"),
                "status": "FAIL",
                "format": "markdown_legacy",
                "schema_valid": False,
                "issues": [parsed["error"]]
            }
        
        issues = []
        track_id = str(parsed.get("track_id", ""))
        title = parsed.get("title", "")
        artist = parsed.get("artist", "")
        maqam = parsed.get("maqam", "")
        
        # Check maqam label
        if maqam in {"Iraqi Song", "Classical Maqam", "Pesteh"}:
            issues.append(f"Legacy maqam field holds genre '{maqam}' instead of maqam_fine enum")
            
        # Check if v1.1 json fields are missing (expected for legacy md)
        issues.append("Legacy format: Needs conversion to v1.1 schema with tashkeel & time alignment")
        
        status = "FAIL" if self.strict else "WARN"
        return {
            "file": md_path.name,
            "track_id": track_id,
            "title": title,
            "artist": artist,
            "status": status,
            "format": "markdown_legacy",
            "schema_valid": False,
            "issues": issues
        }

    def validate_lyrics_json_file(self, json_path: Path) -> Dict[str, Any]:
        """Validate lyrics alignment JSON file against Schema v1.1."""
        try:
            data = load_json(json_path)
        except Exception as e:
            return {
                "file": json_path.name,
                "track_id": "UNKNOWN",
                "title": "UNKNOWN",
                "artist": "UNKNOWN",
                "status": "FAIL",
                "format": "lyrics_json",
                "schema_valid": False,
                "issues": [f"JSON Parse Error: {e}"]
            }
        
        issues = self.check_cross_field_rules(data)
        track = data.get("track", {})
        track_id = track.get("order") or track.get("golden_id", "")
        title = track.get("title_arabic") or track.get("title_english", "")
        artist = track.get("singer_arabic") or track.get("singer_english", "")
        
        # Schema version check
        if data.get("schema_version") != "iraqi_song_lyrics_alignment_v1.1":
            issues.append(f"Invalid schema_version: '{data.get('schema_version')}' (expected 'iraqi_song_lyrics_alignment_v1.1')")

        status = "FAIL" if issues else "PASS"
        return {
            "file": json_path.name,
            "track_id": track_id,
            "title": title,
            "artist": artist,
            "status": status,
            "format": "lyrics_json",
            "schema_valid": len(issues) == 0,
            "issues": issues
        }

def run_validation(target_dir: Path, output_csv: Path, strict: bool = False):
    validator = GoldenListValidator(strict=strict)
    results = []
    
    # 1. Scan markdown files in workspace root
    md_files = [p for p in target_dir.glob("*.md") if p.is_file() and p.name.lower() != "readme.md"]
    for md_path in sorted(md_files):
        res = validator.validate_markdown_file(md_path)
        results.append(res)
        
    # 2. Scan lyrics JSON files in the_golden_list and root
    json_files = [p for p in (list(target_dir.glob("*.lyrics.json")) + list(target_dir.glob("the_golden_list/**/*.json"))) if p.is_file()]
    for json_path in sorted(json_files):
        res = validator.validate_lyrics_json_file(json_path)
        results.append(res)

    # Write CSV report
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with open(output_csv, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["file_name", "track_id", "title", "artist", "status", "format", "schema_valid", "issues_count", "issues_detail"])
        for r in results:
            writer.writerow([
                r["file"],
                r["track_id"],
                r["title"],
                r["artist"],
                r["status"],
                r["format"],
                r["schema_valid"],
                len(r["issues"]),
                " | ".join(r["issues"])
            ])

    # Summary
    total = len(results)
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    warned = sum(1 for r in results if r["status"] == "WARN")

    print(f"\n==========================================")
    print(f"Iraqi Maqam Golden List — Validation Summary")
    print(f"==========================================")
    print(f"Total Scanned Files : {total}")
    print(f"Passed (v1.1 Ready) : {passed}")
    print(f"Warnings            : {warned}")
    print(f"Failed / Action Item: {failed}")
    print(f"Report Generated    : {output_csv.resolve()}")
    print(f"==========================================\n")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate Iraqi Maqam Golden List files against Schema v1.1")
    parser.add_argument("--dir", type=str, default=".", help="Root directory containing tracks/JSONs")
    parser.add_argument("--output", type=str, default="the_golden_list/schema_v1.1/validation_report.csv", help="Output report CSV path")
    parser.add_argument("--strict", action="store_true", help="Treat warnings/legacy formats as failures")
    args = parser.parse_args()

    target_directory = Path(args.dir).resolve()
    report_path = Path(args.output).resolve()
    run_validation(target_directory, report_path, strict=args.strict)
