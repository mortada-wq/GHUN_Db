#!/usr/bin/env python3
"""
Download the complete Digital Arabic Maqam Archive (DiArMaqAr) corpus and build
an ACE-Step 1.5-ready training metadata + microtonal Scala (.scl/.kbm) dataset.

Attribution: Digital Arabic Maqam Archive (DiArMaqAr), Music Intelligence Lab,
American University of Beirut — licensed under CC-BY-NC-SA 4.0.
"""

from __future__ import annotations

import concurrent.futures
import csv
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "raw_archive"
API_DIR = ROOT / "computed_api"
SCALA_TS_DIR = ROOT / "scala" / "tuning_systems"
SCALA_MAQAM_DIR = ROOT / "scala" / "maqamat_allami_2025"
ACESTEP_DIR = ROOT / "acestep_1_5_dataset"

API_BASE = "https://diarmaqar.net/api"
GH_RAW_BASE = "https://raw.githubusercontent.com/Music-Intelligence-Lab/DiArMaqAr/main/data"
USER_AGENT = "DiArMaqAr-Dataset-Downloader/1.0"


def fetch_bytes(url: str, retries: int = 3) -> bytes:
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except Exception as exc:
            last_err = exc
            time.sleep(0.8 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def fetch_json(url: str) -> Any:
    return json.loads(fetch_bytes(url).decode("utf-8"))


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def download_raw_archive() -> None:
    print("[1/6] Downloading official raw corpus JSON files from GitHub...")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    files = [
        "maqamat.json",
        "ajnas.json",
        "tuningSystems.json",
        "sources.json",
        "maqamat-family-rules.json",
        "patterns.json",
    ]
    for fname in files:
        raw = fetch_bytes(f"{GH_RAW_BASE}/{fname}")
        (RAW_DIR / fname).write_bytes(raw)
        print(f"  saved raw_archive/{fname} ({len(raw):,} bytes)")


def fetch_all_maqamat_for_tuning(
    tuning_system: str,
    starting_note: str,
    cents_tolerance: float = 5,
    include_modulations: bool = True,
) -> list[dict[str, Any]]:
    params = {
        "tuningSystem": tuning_system,
        "startingNote": starting_note,
        "pitchClassDataType": "all",
        "includeIntervals": "true",
        "includeModulations": "true" if include_modulations else "false",
        "includeSuyur": "true",
        "includeArabic": "true",
        "centsTolerance": str(cents_tolerance),
    }
    url: str | None = f"{API_BASE}/maqamat/all?{urllib.parse.urlencode(params)}"
    items: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    while url:
        page = fetch_json(url)
        batch = page.get("maqamat", [])
        for item in batch:
            mid = item.get("maqam", {}).get("idName")
            if mid and mid not in seen_ids:
                seen_ids.add(mid)
                items.append(item)
        url = page.get("next")
    return items


def download_computed_maqamat() -> dict[str, list[dict[str, Any]]]:
    print("[2/6] Downloading computed maqamat from DiArMaqAr REST API...")
    targets = [
        ("allami_2025", "rast", 5, True),
        ("alsabbagh_1954", "rast", 5, True),
        ("ibnmunajjim_912", "ushayran", 5, True),
    ]
    results: dict[str, list[dict[str, Any]]] = {}
    for ts, sn, tol, inc_mod in targets:
        key = f"{ts}_{sn}"
        maqamat = fetch_all_maqamat_for_tuning(ts, sn, cents_tolerance=tol, include_modulations=inc_mod)
        out_dir = API_DIR / key
        indiv_dir = out_dir / "maqamat"
        indiv_dir.mkdir(parents=True, exist_ok=True)
        save_json(out_dir / "all_maqamat.json", {
            "tuningSystem": ts,
            "startingNote": sn,
            "centsTolerance": tol,
            "count": len(maqamat),
            "maqamat": maqamat,
        })
        for m in maqamat:
            mid = m["maqam"]["idName"]
            save_json(indiv_dir / f"{mid}.json", m)
        results[key] = maqamat
        print(f"  saved computed_api/{key}/ ({len(maqamat)} maqamat)")
    return results


def download_tuning_systems_and_stats() -> list[dict[str, Any]]:
    print("[3/6] Downloading archive statistics and all 29 tuning systems...")
    stats = fetch_json(f"{API_BASE}/statistics")
    save_json(API_DIR / "statistics.json", stats)

    ts_list = fetch_json(f"{API_BASE}/tuning-systems")
    save_json(API_DIR / "tuning_systems.json", ts_list)

    ts_items = ts_list.get("data", [])
    ts_dir = API_DIR / "tuning_systems"
    ts_dir.mkdir(parents=True, exist_ok=True)

    tasks: list[tuple[str, str]] = []
    for item in ts_items:
        ts_id = item["tuningSystem"]["idName"]
        start_notes = item.get("startingNotes", {}).get("idNames", [])
        if start_notes:
            tasks.append((ts_id, start_notes[0]))

    def _fetch_ts(pair: tuple[str, str]) -> dict[str, Any]:
        ts_id, sn = pair
        url = (
            f"{API_BASE}/tuning-systems/{urllib.parse.quote(ts_id)}/"
            f"{urllib.parse.quote(sn)}/pitch-classes?pitchClassDataType=all&includeArabic=true"
        )
        data = fetch_json(url)
        save_json(ts_dir / f"{ts_id}_{sn}.json", data)
        return data

    downloaded: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(_fetch_ts, tasks):
            downloaded.append(res)
    print(f"  saved {len(downloaded)} tuning system pitch-class tables in computed_api/tuning_systems/")
    return downloaded


def download_computed_ajnas() -> list[dict[str, Any]]:
    print("[4/6] Downloading all computed ajnas (allami_2025 / rast)...")
    listing = fetch_json(f"{API_BASE}/tuning-systems/allami_2025/rast/ajnas")
    jins_ids = [item["jins"]["idName"] for item in listing.get("data", [])]

    def _fetch_jins(jid: str) -> dict[str, Any]:
        url = (
            f"{API_BASE}/ajnas/{urllib.parse.quote(jid)}"
            "?tuningSystem=allami_2025&startingNote=rast&pitchClassDataType=all"
            "&includeIntervals=true&includeArabic=true"
        )
        return fetch_json(url)

    ajnas: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(_fetch_jins, jins_ids):
            ajnas.append(res)

    save_json(API_DIR / "ajnas_allami_2025_rast.json", {
        "tuningSystem": "allami_2025",
        "startingNote": "rast",
        "count": len(ajnas),
        "ajnas": ajnas,
    })
    print(f"  saved computed_api/ajnas_allami_2025_rast.json ({len(ajnas)} ajnas)")
    return ajnas


def write_scala_pair(
    scl_path: Path,
    kbm_path: Path,
    title: str,
    comments: list[str],
    rel_cents: list[float],
    ref_midi: int,
    ref_freq: float,
) -> None:
    """Write a valid Scala (.scl) and Keyboard Mapping (.kbm) pair."""
    scl_path.parent.mkdir(parents=True, exist_ok=True)
    kbm_path.parent.mkdir(parents=True, exist_ok=True)

    # Deduplicate and strictly sort positive intervals in (0, 1200]
    cleaned: list[float] = []
    for c in sorted(rel_cents):
        if c <= 1e-4 or c >= 1200.0 - 1e-4:
            continue
        if not cleaned or abs(c - cleaned[-1]) > 0.05:
            cleaned.append(c)
    cleaned.append(1200.0)
    n_notes = len(cleaned)

    scl_lines = [f"! {scl_path.name}", "!"]
    for cmt in comments:
        scl_lines.append(f"! {cmt}")
    scl_lines.append("!")
    scl_lines.append(title)
    scl_lines.append(f" {n_notes}")
    scl_lines.append("!")
    for val in cleaned:
        if abs(val - 1200.0) < 1e-6:
            scl_lines.append(" 2/1")
        else:
            scl_lines.append(f" {val:.6f}")
    scl_path.write_text("\n".join(scl_lines) + "\n", encoding="utf-8")

    # Standard 1-to-1 Scala keyboard mapping anchored on ref_midi at ref_freq
    kbm_lines = [
        f"! {kbm_path.name}",
        f"! Keyboard mapping for {scl_path.name}",
        "! Size of map (0 = linear 1-to-1 mapping):",
        "0",
        "! First MIDI note number to retune:",
        "0",
        "! Last MIDI note number to retune:",
        "127",
        "! Middle note where scale degree 0 is mapped to:",
        f"{ref_midi}",
        "! Reference note for which frequency is given:",
        f"{ref_midi}",
        "! Frequency to tune the above note to (Hz):",
        f"{ref_freq:.6f}",
        "! Scale degree to consider as formal octave:",
        f"{n_notes}",
        "! Mapping (empty for linear 1-to-1):",
    ]
    kbm_path.write_text("\n".join(kbm_lines) + "\n", encoding="utf-8")


def generate_scala_files(
    tuning_systems_data: list[dict[str, Any]],
    allami_maqamat: list[dict[str, Any]],
) -> tuple[int, int]:
    print("[5/6] Generating microtonal Scala (.scl + .kbm) tuning files...")
    ts_count = 0
    for ts_obj in tuning_systems_data:
        ts_meta = ts_obj["tuningSystem"]
        sn = ts_obj["selectedStartingNote"]
        ts_id = ts_meta["idName"]
        sn_id = sn["idName"]
        pcs = ts_obj.get("pitchClasses", [])

        # Select octave 1 (cents in [0, 1200))
        oct1 = [p for p in pcs if p.get("octave") == 1]
        if not oct1:
            oct1 = [p for p in pcs if 0 <= float(p.get("cents", -1)) < 1200]
        if not oct1:
            continue
        oct1.sort(key=lambda p: float(p["cents"]))
        base_cents = float(oct1[0]["cents"])
        rel_cents = [float(p["cents"]) - base_cents for p in oct1]
        ref_midi = int(round(float(oct1[0].get("midiNoteDecimal", 60))))
        ref_freq = float(oct1[0].get("frequency", 261.625565))

        stem = f"{ts_id}_{sn_id}"
        write_scala_pair(
            SCALA_TS_DIR / f"{stem}.scl",
            SCALA_TS_DIR / f"{stem}.kbm",
            title=f"{ts_meta['displayName']} (start: {sn['displayName']}) - DiArMaqAr",
            comments=[
                "Source: Digital Arabic Maqam Archive (DiArMaqAr) - https://diarmaqar.net",
                f"Tuning system: {ts_meta['displayName']} ({ts_id})",
                f"Starting note: {sn['displayName']} ({sn_id})",
                "License: CC-BY-NC-SA 4.0",
            ],
            rel_cents=rel_cents,
            ref_midi=ref_midi,
            ref_freq=ref_freq,
        )
        ts_count += 1

    maqam_count = 0
    for m in allami_maqamat:
        m_meta = m["maqam"]
        mid = m_meta["idName"]
        asc = m.get("pitchData", {}).get("ascending", [])
        desc = m.get("pitchData", {}).get("descending", [])
        if not asc:
            continue
        tonic_pc = asc[0]
        tonic_cents = float(tonic_pc["cents"])
        ref_midi = int(round(float(tonic_pc.get("midiNoteDecimal", 48))))
        ref_freq = float(tonic_pc.get("frequency", 130.37))

        rel_cents: list[float] = []
        for pc in asc + desc:
            c = (float(pc["cents"]) - tonic_cents) % 1200.0
            rel_cents.append(c)

        write_scala_pair(
            SCALA_MAQAM_DIR / f"{mid}.scl",
            SCALA_MAQAM_DIR / f"{mid}.kbm",
            title=f"{m_meta['displayName']} ({m['tonic']['displayName']}) - Allami 2025 - DiArMaqAr",
            comments=[
                "Source: Digital Arabic Maqam Archive (DiArMaqAr) - https://diarmaqar.net",
                f"Maqam: {m_meta['displayName']} ({m_meta.get('displayNameAr', '')})",
                f"Family: {m.get('family', {}).get('displayName', '')} | Tonic: {m['tonic']['displayName']}",
                "Tuning system: Allami (2025) al-Sabbagh with al-Shawwa's 28-Tones (start: rast)",
                "Includes both ascending and descending pitch classes modulo octave.",
                "License: CC-BY-NC-SA 4.0",
            ],
            rel_cents=rel_cents,
            ref_midi=ref_midi,
            ref_freq=ref_freq,
        )
        maqam_count += 1

    print(f"  generated {ts_count} tuning-system .scl/.kbm pairs and {maqam_count} maqam .scl/.kbm pairs")
    return ts_count, maqam_count


def describe_microtonality(asc_pcs: list[dict[str, Any]], desc_pcs: list[dict[str, Any]]) -> tuple[list[str], bool]:
    """Identify quarter-tone / neutral degrees (>20 cents away from nearest 12-TET semitone)."""
    quarter_notes: list[str] = []
    seen: set[str] = set()
    has_micro = False
    for pc in asc_pcs + desc_pcs:
        dev = abs(float(pc.get("centsDeviation", 0.0)))
        name = pc.get("noteNameDisplay") or pc.get("noteName", "")
        eng = pc.get("englishName", "")
        if dev >= 20.0:
            has_micro = True
            label = f"{name} ({eng}, {float(pc.get('centsDeviation', 0.0)):+.1f}c)"
            if name not in seen:
                seen.add(name)
                quarter_notes.append(label)
    return quarter_notes, has_micro


def extract_jins_names(entries: Any) -> list[str]:
    if not isinstance(entries, list):
        return []
    out: list[str] = []
    for e in entries:
        if isinstance(e, dict) and e.get("jinsDisplayName"):
            deg = e.get("maqamDegree", "")
            note = e.get("noteNameDisplay", "")
            out.append(f"{e['jinsDisplayName']} on {note} ({deg})" if deg else e["jinsDisplayName"])
    return out


def build_acestep_dataset(allami_maqamat: list[dict[str, Any]]) -> None:
    print("[6/6] Building ACE-Step 1.5 training metadata dataset (JSONL + CSV + Vocab)...")
    ACESTEP_DIR.mkdir(parents=True, exist_ok=True)

    records: list[dict[str, Any]] = []
    families_set: set[str] = set()
    tonics_set: set[str] = set()
    jins_set: set[str] = set()

    for m in sorted(allami_maqamat, key=lambda x: x["maqam"]["idName"]):
        mm = m["maqam"]
        mid = mm["idName"]
        name_en = mm["displayName"]
        name_ar = mm.get("displayNameAr", "")
        family_en = m.get("family", {}).get("displayName", "")
        family_ar = m.get("family", {}).get("displayNameAr", "")
        tonic_en = m.get("tonic", {}).get("displayName", "")
        tonic_ar = m.get("tonic", {}).get("displayNameAr", "")

        asc = m.get("pitchData", {}).get("ascending", [])
        desc = m.get("pitchData", {}).get("descending", [])
        tonic_cents = float(asc[0]["cents"]) if asc else 0.0
        tonic_eng = asc[0].get("englishName", "") if asc else ""
        tonic_ipn = asc[0].get("ipnReferenceNoteName", "") if asc else ""

        asc_notes = [p.get("noteNameDisplay", p.get("noteName", "")) for p in asc]
        desc_notes = [p.get("noteNameDisplay", p.get("noteName", "")) for p in desc]
        asc_eng = [p.get("englishName", "") for p in asc]
        asc_rel_cents = [round(float(p["cents"]) - tonic_cents, 2) for p in asc]
        desc_rel_cents = [round(float(p["cents"]) - tonic_cents, 2) for p in desc]
        asc_freqs = [round(float(p.get("frequency", 0.0)), 3) for p in asc]
        asc_midi = [round(float(p.get("midiNoteDecimal", 0.0)), 3) for p in asc]

        raw_asc_intervals = m.get("intervals", {}).get("ascending", [])
        asc_step_cents = [round(float(iv["cents"]), 2) for iv in raw_asc_intervals if "cents" in iv]

        primary_jins = extract_jins_names(m.get("primaryJins"))
        secondary_jins = extract_jins_names(m.get("secondaryJins"))
        tertiary_jins = extract_jins_names(m.get("tertiaryJins"))
        desc_secondary_jins = extract_jins_names(m.get("secondaryJinsDescending"))

        for j in (m.get("primaryJins") or []) + (m.get("secondaryJins") or []) + (m.get("tertiaryJins") or []):
            if isinstance(j, dict) and j.get("jinsDisplayName"):
                jins_set.add(j["jinsDisplayName"])
        if family_en:
            families_set.add(family_en)
        if tonic_en:
            tonics_set.add(tonic_en)

        ghammaz_list = [
            f"{g.get('noteNameDisplay', '')} ({g.get('maqamDegree', '')})"
            for g in (m.get("ghammaz") or [])
            if isinstance(g, dict)
        ]

        chars = m.get("characteristics", {})
        is_oct_rep = bool(chars.get("isOctaveRepeating", True))
        has_asym = bool(chars.get("hasAsymmetricDescending", False))

        quarter_notes, has_micro = describe_microtonality(asc, desc)

        suyur = m.get("suyur") or []
        suyur_en = [s.get("commentsEnglish", "").strip() for s in suyur if s.get("commentsEnglish")]
        suyur_ar = [s.get("commentsArabic", "").strip() for s in suyur if s.get("commentsArabic")]

        mods = m.get("modulations") or {}

        def _extract_mod_targets(bucket: Any, limit: int = 15) -> list[str]:
            if isinstance(bucket, list):
                return [
                    x.get("displayName", x.get("idName", ""))
                    for x in bucket[:limit]
                    if isinstance(x, dict)
                ]
            if isinstance(bucket, dict):
                out: list[str] = []
                seen_m: set[str] = set()
                for deg_key, items in bucket.items():
                    if not isinstance(items, list):
                        continue
                    for x in items:
                        if isinstance(x, dict):
                            lbl = x.get("displayName", x.get("idName", ""))
                            if lbl and lbl not in seen_m:
                                seen_m.add(lbl)
                                out.append(f"{lbl} [{deg_key}]")
                                if len(out) >= limit:
                                    return out
                return out
            return []

        top_maqam_mods = _extract_mod_targets(mods.get("maqamat"), limit=15)
        top_jins_mods = _extract_mod_targets(mods.get("ajnas"), limit=15)

        # Build concise, rich ACE-Step 1.5 style tags & natural-language caption
        tags = [
            "Arabic traditional music",
            "Middle Eastern",
            name_en,
            f"{family_en} family" if family_en else "",
            f"tonic {tonic_en} ({tonic_ipn})" if tonic_ipn else f"tonic {tonic_en}",
            "microtonal" if has_micro else "non-quarter-tone Arabic mode",
            "quarter-tone intonation" if has_micro else "",
            "asymmetric ascending/descending scale" if has_asym else "symmetric scale",
        ]
        for pj in (m.get("primaryJins") or []):
            if isinstance(pj, dict) and pj.get("jinsDisplayName"):
                tags.append(pj["jinsDisplayName"])
        for sj in (m.get("secondaryJins") or []):
            if isinstance(sj, dict) and sj.get("jinsDisplayName"):
                tags.append(sj["jinsDisplayName"])
        tags = [t for t in dict.fromkeys(tags) if t]

        caption_parts = [
            f"Traditional Arabic instrumental music in {name_en} ({name_ar})",
            f"from the {family_en} maqam family" if family_en else "",
            f"centered on tonic {tonic_en} ({tonic_eng}).",
        ]
        if primary_jins:
            jins_desc = f"Primary jins: {', '.join(primary_jins)}"
            if secondary_jins:
                jins_desc += f"; secondary jins: {', '.join(secondary_jins)}"
            if has_asym and desc_secondary_jins:
                jins_desc += f" (descending shifts to {', '.join(desc_secondary_jins)})"
            caption_parts.append(jins_desc + ".")
        if ghammaz_list:
            caption_parts.append(f"Ghammaz (pivot degree): {', '.join(ghammaz_list)}.")
        if has_micro:
            caption_parts.append(
                "Authentic microtonal Arabic intonation with neutral/quarter-tone inflections on "
                + ", ".join(quarter_notes[:4])
                + "."
            )
        if suyur_en:
            caption_parts.append(f"Traditional melodic progression (sayr): {suyur_en[0]}")

        caption = " ".join(p for p in caption_parts if p).strip()

        rec = {
            "id": mid,
            "maqam_name": name_en,
            "maqam_name_ar": name_ar,
            "family": family_en,
            "family_ar": family_ar,
            "tonic": tonic_en,
            "tonic_ar": tonic_ar,
            "keyscale": f"{tonic_ipn} {name_en}".strip(),
            "tuning_system": "allami_2025",
            "tuning_starting_note": "rast",
            "caption": caption,
            "tags": ", ".join(tags),
            "tags_list": tags,
            "is_microtonal_quarter_tone": has_micro,
            "quarter_tone_degrees": quarter_notes,
            "is_octave_repeating": is_oct_rep,
            "has_asymmetric_descending": has_asym,
            "num_pitch_classes": len(asc),
            "ascending_notes": asc_notes,
            "descending_notes": desc_notes,
            "ascending_english_names": asc_eng,
            "ascending_cents_relative": asc_rel_cents,
            "descending_cents_relative": desc_rel_cents,
            "ascending_step_intervals_cents": asc_step_cents,
            "ascending_frequencies_hz": asc_freqs,
            "ascending_midi_decimals": asc_midi,
            "primary_jins": primary_jins,
            "secondary_jins": secondary_jins,
            "tertiary_jins": tertiary_jins,
            "ghammaz": ghammaz_list,
            "suyur_en": suyur_en,
            "suyur_ar": suyur_ar,
            "top_maqam_modulations": top_maqam_mods,
            "top_jins_modulations": top_jins_mods,
            "sources": m.get("sources", []),
            "scala_scl_path": f"scala/maqamat_allami_2025/{mid}.scl",
            "scala_kbm_path": f"scala/maqamat_allami_2025/{mid}.kbm",
            "computed_json_path": f"computed_api/allami_2025_rast/maqamat/{mid}.json",
        }
        records.append(rec)

    # 1. JSONL (primary ML dataset format)
    jsonl_path = ACESTEP_DIR / "maqamat_acestep_prompts.jsonl"
    with jsonl_path.open("w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    # 2. Flat CSV summary
    csv_path = ACESTEP_DIR / "maqamat_acestep_summary.csv"
    csv_fields = [
        "id",
        "maqam_name",
        "maqam_name_ar",
        "family",
        "tonic",
        "keyscale",
        "is_microtonal_quarter_tone",
        "has_asymmetric_descending",
        "num_pitch_classes",
        "ascending_notes",
        "ascending_cents_relative",
        "primary_jins",
        "secondary_jins",
        "ghammaz",
        "tags",
        "caption",
        "scala_scl_path",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        writer.writeheader()
        for r in records:
            row = {k: r[k] for k in csv_fields}
            for list_k in ("ascending_notes", "ascending_cents_relative", "primary_jins", "secondary_jins", "ghammaz"):
                row[list_k] = " | ".join(str(x) for x in r[list_k])
            writer.writerow(row)

    # 3. Tag vocabulary
    save_json(ACESTEP_DIR / "maqamat_acestep_tags_vocab.json", {
        "total_maqamat": len(records),
        "families": sorted(families_set),
        "tonics": sorted(tonics_set),
        "ajnas": sorted(jins_set),
    })

    # 4. ACE-Step 1.5 LoRA audio+metadata pairing template example
    example = records[0]
    save_json(ACESTEP_DIR / "acestep_1_5_lora_sample_template.json", {
        "_comment": (
            "Example ACE-Step 1.5 LoRA training metadata record. "
            "Pair each recorded or microtonally synthesized 48kHz audio clip "
            "(using the linked .scl/.kbm tuning file) with its caption & tags."
        ),
        "audio_path": f"audio/{example['id']}_oud_taqsim_001.wav",
        "caption": example["caption"],
        "tags": example["tags"],
        "lyrics": "[Instrumental]",
        "keyscale": example["keyscale"],
        "bpm": 92,
        "timesignature": "4/4",
        "duration": 30.0,
        "maqam_id": example["id"],
        "scala_scl": example["scala_scl_path"],
        "scala_kbm": example["scala_kbm_path"],
    })
    print(f"  saved {len(records)} ACE-Step 1.5 records to acestep_1_5_dataset/")


def main() -> None:
    if "--build-only" in sys.argv:
        allami_data = json.loads((API_DIR / "allami_2025_rast" / "all_maqamat.json").read_text(encoding="utf-8"))
        build_acestep_dataset(allami_data["maqamat"])
        print("\nDONE! ACE-Step 1.5 dataset built successfully from cached API files.")
        return

    download_raw_archive()
    computed = download_computed_maqamat()
    ts_data = download_tuning_systems_and_stats()
    download_computed_ajnas()
    generate_scala_files(ts_data, computed["allami_2025_rast"])
    build_acestep_dataset(computed["allami_2025_rast"])
    print("\nDONE! Complete DiArMaqAr + ACE-Step 1.5 dataset built successfully.")


if __name__ == "__main__":
    main()
