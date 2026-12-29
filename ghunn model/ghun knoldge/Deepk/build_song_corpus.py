#!/usr/bin/env python3
"""
Index all 3,300+ Iraqi song & prompt files in sha_DB for the named agent suite:
- Lahja (Dialect Agent)
- Qaseeda (Lyrics & Prosody Agent)
- Iqa' (Song Prompt & Maqam Agent)
"""

from __future__ import annotations

import collections
import json
import pathlib
import re
from typing import Any


SHA_DB = pathlib.Path("/Users/mortadagzar/Documents/allsahib/chun/sha_DB")
CANONICAL_SAHIB = SHA_DB.parent / "sahib_waffai"
OUT_DIR = SHA_DB / "agents" / "data"

from poetic_craft.literary_critic import evaluate_poem
from poetic_craft.musicality_engine import validate_case_c_iraqi

CLICHE_PHRASES = [
    "اويل ويلي", "أويل ويلي", "متخبل عليك", "متخبلة عليك", "اشبعك حب",
    "أشبعك حب", "قافل عليك", "فديت هذا الجمال", "حب خرافي", "بصمة بالعشگ",
    "بصمه بالعشق", "يا حبيبي تعال", "حبيبي تعال", "قلبي مجروح", "گلبي مجروح",
    "سهر الليالي", "ميت بيك", "حضنة مال انتقام",
]

DIGNIFIED_IMAGERY = [
    "دربونة", "دربونه", "دكة", "دكه", "چاي", "شباك", "شباچ", "نخل", "دجلة",
    "فرات", "مطر", "غريب", "وطن", "صبر", "وفا", "عزة", "عتب", "ليل", "فجر",
    "طين", "ياسمين", "جسر", "شط", "ذاكرة", "خطوة", "صوت", "حنين", "سفر",
    "خبز", "ملح", "بيت", "شمس", "ظل", "مراية", "هدوء", "تعب",
]

IRAQI_DIALECT_MARKERS = {
    "چاي", "شباچ", "دربونة", "دكة", "گلب", "گلبي", "اگول", "گال", "نگدر",
    "تگدر", "اگدر", "چان", "چنت", "هسه", "هواي", "هواية", "كلش", "اكو",
    "ماكو", "شنو", "شلون", "ليش", "هيچ", "فد", "علمود", "وياك", "وياي",
    "وياچ", "بيدي", "بيدك", "گلت", "گتلك", "گتلي", "شلونك", "شلونچ",
    "شگد", "ليلة", "هات", "انطر", "ينطر", "ابو", "يمة", "خوية", "عيني",
}

MSA_PENALTY_MARKERS = {
    "ليس", "سوف", "انني", "لأنني", "هكذا", "جدا", "ماذا", "لماذا",
    "بشده", "روحي لها", "في قلبها", "سيدتي", "انها", "كل شيء",
}

DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")


def strip_diacritics(text: str) -> str:
    return DIACRITICS_RE.sub("", text)


def normalize_ar(text: str) -> str:
    return (
        strip_diacritics(text)
        .replace("\u06a9", "\u0643")
        .replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ة", "ه")
    )


def extract_yaml_block(md_text: str) -> dict[str, str]:
    m = re.search(r"```yaml\s*\n(.*?)\n```", md_text, re.S)
    if not m:
        return {}
    meta: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line and not line.strip().startswith("#") and not line.strip().startswith("-"):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta


def extract_lyrics_from_tagged(md_text: str) -> str:
    # Usually lyrics follow section 2 or '---'
    parts = md_text.split("\n---\n")
    if len(parts) >= 2:
        return "\n---\n".join(parts[1:]).strip()
    return md_text


def clean_lyric_lines(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        s = raw.strip()
        if not s or s.startswith("#") or s.startswith("[") or s.startswith("*") or s.startswith(">"):
            continue
        if s.startswith("---") or s.startswith("```"):
            continue
        lines.append(s)
    return lines


def compute_cliche_and_craft(text: str, lines: list[str]) -> tuple[float, int, int, int, int]:
    norm = normalize_ar(text)
    words = set(re.findall(r"[\u0600-\u06FF]+", norm))
    cliche_hits = sum(1 for c in CLICHE_PHRASES if normalize_ar(c) in norm)
    imagery_hits = sum(1 for im in DIGNIFIED_IMAGERY if normalize_ar(im) in norm)
    iq_hits = sum(1 for m in IRAQI_DIALECT_MARKERS if normalize_ar(m) in words)
    msa_hits = sum(1 for m in MSA_PENALTY_MARKERS if normalize_ar(m) in norm)
    unique_ratio = len(set(normalize_ar(l) for l in lines)) / max(len(lines), 1)
    craft_score = round(
        (imagery_hits * 1.5) + (iq_hits * 1.2) + (unique_ratio * 3.0) - (cliche_hits * 3.0) - (msa_hits * 3.5),
        2,
    )
    return craft_score, cliche_hits, imagery_hits, iq_hits, msa_hits


def detect_rhyme_tail(line: str) -> str:
    words = re.findall(r"[\u0600-\u06FF]+", strip_diacritics(line))
    if not words:
        return ""
    last = words[-1]
    return last[-2:] if len(last) >= 2 else last


def _resolve_stage_dir(folder_name: str) -> tuple[pathlib.Path, pathlib.Path]:
    """Prefer canonical 3,892-song sahib_waffai folder when present, else sha_DB."""
    canonical = CANONICAL_SAHIB / folder_name
    if canonical.is_dir() and any(canonical.iterdir()):
        return canonical, CANONICAL_SAHIB
    return SHA_DB / folder_name, SHA_DB


def build_corpus() -> dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    tagged_dir, tagged_root = _resolve_stage_dir("3_lyrics_tagged")
    prompts_dir, prompts_root = _resolve_stage_dir("4_song_prompts")
    lyrics2_dir, lyrics2_root = _resolve_stage_dir("2_lyrics_only")

    # 1. Read 3_lyrics_tagged metadata + Case-C lyrics (3,892 canonical)
    tagged_by_id: dict[str, dict[str, Any]] = {}
    for p in sorted(tagged_dir.glob("3_song_*.md")):
        txt = p.read_text(encoding="utf-8", errors="ignore")
        meta = extract_yaml_block(txt)
        sid = meta.get("song_id") or p.stem.replace("3_", "")
        lyrics_body = extract_lyrics_from_tagged(txt)
        tagged_by_id[sid] = {
            "meta": meta,
            "lyrics": lyrics_body,
            "path": f"{tagged_root.name}/{p.relative_to(tagged_root)}",
        }

    # 2. Read 4_song_prompts metadata (3,892 canonical)
    prompts_by_id: dict[str, dict[str, Any]] = {}
    for p in sorted(prompts_dir.glob("4_song_*.md")):
        txt = p.read_text(encoding="utf-8", errors="ignore")
        meta = extract_yaml_block(txt)
        sid = meta.get("song_id") or p.stem.replace("4_", "")
        prompts_by_id[sid] = {
            "meta": meta,
            "text": txt,
            "path": f"{prompts_root.name}/{p.relative_to(prompts_root)}",
        }

    # 3. Read canonical Case-C 2_lyrics_only (3,892) + original_songs (deduped by song_id)
    all_records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    counts = collections.Counter()
    case_c_stats = collections.Counter()

    def process_song(sid: str, source_folder: str, rel_path: str, raw_text: str, is_original: bool = False) -> None:
        if sid in seen_ids:
            return
        lines = clean_lyric_lines(raw_text)
        if len(lines) < 4:
            return
        seen_ids.add(sid)

        craft_score, cliche_hits, imagery_hits, iq_hits, msa_hits = compute_cliche_and_craft(raw_text, lines)
        case_c = validate_case_c_iraqi(raw_text, require_tashkeel=False)
        poetic_eval = evaluate_poem(raw_text, tradition="ar-IQ", require_case_c_tashkeel=False)
        if is_original:
            craft_score += 10.0  # Gold-standard original songs
            iq_hits = max(iq_hits, 3)

        if case_c["passed"]:
            case_c_stats["case_c_clean"] += 1
        else:
            case_c_stats["case_c_flagged"] += 1

        t_info = tagged_by_id.get(sid, {})
        p_info = prompts_by_id.get(sid, {})
        t_meta = t_info.get("meta", {})
        p_meta = p_info.get("meta", {})

        rhymes = [detect_rhyme_tail(l) for l in lines if detect_rhyme_tail(l)]
        top_rhyme = collections.Counter(rhymes).most_common(1)[0][0] if rhymes else ""

        rec = {
            "song_id": sid,
            "source_folder": source_folder,
            "source_path": rel_path,
            "title_ar": t_meta.get("title_ar") or lines[0][:40],
            "dialect": t_meta.get("dialect", "iraqi_baghdadi"),
            "poetic_form": t_meta.get("poetic_form", "iraqi_song"),
            "theme": t_meta.get("theme", "general_iraqi"),
            "emotional_arc": t_meta.get("emotional_arc", ""),
            "rhyme_anchor": t_meta.get("rhyme_anchor") or top_rhyme,
            "maqam": p_meta.get("maqam", ""),
            "bpm": p_meta.get("bpm", ""),
            "iqa_rhythm": p_meta.get("iqa_rhythm", ""),
            "line_count": len(lines),
            "craft_score": craft_score,
            "poetic_composite_score": poetic_eval["composite_score"],
            "case_c_passed": case_c["passed"],
            "tashkeel_density": case_c["tashkeel_density"],
            "gaf_cha_count": case_c["gaf_cha_count"],
            "cliche_hits": cliche_hits,
            "imagery_hits": imagery_hits,
            "iraqi_dialect_hits": iq_hits,
            "msa_hits": msa_hits,
            "is_high_craft": (
                cliche_hits == 0
                and msa_hits == 0
                and iq_hits >= 2
                and craft_score >= 3.0
                and case_c["passed"]
            ),
            "sample_stanza": "\n".join(lines[:8]),
        }
        all_records.append(rec)
        counts[source_folder] += 1

    # Priority 1: Original gold songs in sha_DB
    for p in sorted((SHA_DB / "original_songs").glob("*.md")):
        process_song(
            p.stem,
            "original_songs",
            f"sha_DB/{p.relative_to(SHA_DB)}",
            p.read_text(encoding="utf-8", errors="ignore"),
            is_original=True,
        )

    # Priority 2: Canonical 3,892 Case-C 2_lyrics_only
    for p in sorted(lyrics2_dir.glob("2_song_*.txt")):
        sid = p.stem.replace("2_", "")
        process_song(
            sid,
            f"{lyrics2_root.name}/2_lyrics_only",
            f"{lyrics2_root.name}/{p.relative_to(lyrics2_root)}",
            p.read_text(encoding="utf-8", errors="ignore"),
        )

    # Priority 3: Any songs present in 3_lyrics_tagged not already indexed
    for sid, info in sorted(tagged_by_id.items()):
        process_song(sid, f"{tagged_root.name}/3_lyrics_tagged", info["path"], info["lyrics"])

    # Sort by combined craft + 6-pillar poetic composite descending
    all_records.sort(
        key=lambda x: (x["poetic_composite_score"] * 2.0 + x["craft_score"]),
        reverse=True,
    )

    corpus_path = OUT_DIR / "lyrics_corpus_index.jsonl"
    with corpus_path.open("w", encoding="utf-8") as fh:
        for r in all_records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Save top-500 high-craft, zero-cliche, Case-C verified Iraqi exemplars for Qaseeda RAG
    high_craft = [
        r for r in all_records
        if r["cliche_hits"] == 0
        and r["msa_hits"] == 0
        and r["iraqi_dialect_hits"] >= 2
        and r["case_c_passed"]
    ][:500]
    (OUT_DIR / "qaseeda_high_craft_index.json").write_text(
        json.dumps({"total": len(high_craft), "entries": high_craft}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Save Gold Poetics Index (poetic_composite_score >= 4.0, Case-C verified, zero clichés)
    gold_poetics = [
        r for r in all_records
        if r["poetic_composite_score"] >= 4.0
        and r["case_c_passed"]
        and r["cliche_hits"] == 0
        and r["msa_hits"] == 0
    ]
    with (OUT_DIR / "gold_poetics_index.jsonl").open("w", encoding="utf-8") as gfh:
        for r in gold_poetics:
            gfh.write(json.dumps(r, ensure_ascii=False) + "\n")

    # Save Song Prompt (Iqa') index from canonical 4_song_prompts
    prompt_entries = []
    for sid, info in sorted(prompts_by_id.items()):
        m = info["meta"]
        prompt_entries.append(
            {
                "song_id": sid,
                "title_ar": m.get("title_ar", ""),
                "maqam": m.get("maqam", ""),
                "bpm": m.get("bpm", ""),
                "time_signature": m.get("time_signature", ""),
                "iqa_rhythm": m.get("iqa_rhythm", ""),
                "era_style": m.get("era_style", ""),
                "vocal_profile": m.get("vocal_profile", ""),
                "source_path": info["path"],
            }
        )
    (OUT_DIR / "iqa_prompts_index.json").write_text(
        json.dumps({"total": len(prompt_entries), "entries": prompt_entries}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return {
        "canonical_lyrics_source": str(lyrics2_dir),
        "total_unique_songs_indexed": len(all_records),
        "by_folder": dict(counts),
        "case_c_audit_summary": dict(case_c_stats),
        "high_craft_zero_cliche_exemplars": len(high_craft),
        "gold_poetics_4plus_exemplars": len(gold_poetics),
        "iqa_song_prompts_indexed": len(prompt_entries),
    }


if __name__ == "__main__":
    print(json.dumps(build_corpus(), ensure_ascii=False, indent=2))

