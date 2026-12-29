#!/usr/bin/env python3
"""
Arabic / Iraqi Prosody (Wazn & Qafiya) + Cliché & Dialect Validator for Qaseeda.
Checks:
1. Wazn (syllabic/beat balance across lines in a stanza)
2. Qafiya (end-rhyme letter/radif consistency)
3. Cliché & Stereotype rejection
4. Anti-MSA / Anti-Levantine / Anti-Gulf contamination
"""

from __future__ import annotations

import collections
import re
from typing import Any

from poetic_craft.musicality_engine import validate_case_c_iraqi
from poetic_craft.objective_correlative import analyze_emotional_evocation
from poetic_craft.compression_scorer import score_compression


DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u0640]")
LONG_VOWELS = set("اويى")

BANNED_CLICHES = [
    "اويل ويلي", "أويل ويلي", "متخبل عليك", "متخبلة عليك", "اشبعك حب",
    "أشبعك حب", "قافل عليك", "فديت هذا الجمال", "حب خرافي", "بصمة بالعشگ",
    "يا حبيبي تعال", "حبيبي تعال", "قلبي مجروح", "گلبي مجروح", "سهر الليالي",
    "ميت بيك", "حضنة مال انتقام", "نار العشق", "سهم الغرام",
    "دموعي مثل المطر", "بحر الهوى", "نار بگلبي", "قمر بالليالي", "جرح الزمان",
]

NON_IRAQI_WORDS = {"بدي", "بدك", "كتير", "هيك", "مشان", "هلق", "عنجد", "وش", "ايش", "ذحين", "ابغى", "عشان", "كده", "ازاي"}
MSA_BLEED_WORDS = {"ليس", "سوف", "انني", "لأنني", "هكذا", "جدا", "ماذا", "لماذا", "بشدة", "بشده"}


def strip_diacritics(s: str) -> str:
    return DIACRITICS_RE.sub("", s)


def normalize_ar(s: str) -> str:
    return (
        strip_diacritics(s)
        .replace("\u06a9", "\u0643")
        .replace("أ", "ا")
        .replace("إ", "ا")
        .replace("آ", "ا")
        .replace("ة", "ه")
        .replace("ى", "ي")
    )


def estimate_beats(line: str) -> int:
    """Estimate prosodic syllable/beat weight of an Iraqi Arabic poetic line."""
    clean = strip_diacritics(line)
    words = re.findall(r"[\u0600-\u06FF]+", clean)
    beats = 0
    for w in words:
        # Each Arabic consonant+vowel core ~1 beat; long vowels add weight; shaddah adds 1
        beats += max(1, len(w) - sum(1 for ch in w[1:] if ch in LONG_VOWELS) // 2)
    shaddahs = line.count("\u0651")
    return beats + shaddahs


def extract_rhyme_key(line: str) -> str:
    """Extract the last 2 normalized Arabic letters (rawi + preceding vowel/radif)."""
    words = re.findall(r"[\u0600-\u06FF]+", normalize_ar(line))
    if not words:
        return ""
    last = words[-1]
    if len(last) >= 2 and last[-1] in {"ه", "ا", "ي", "و"} and len(last) >= 3:
        return last[-2:]
    return last[-1:]


def validate_lyrics(lyrics_text: str) -> dict[str, Any]:
    """Validate stanza Wazn, Qafiya, clichés, and Iraqi authenticity."""
    stanzas: list[list[str]] = []
    cur: list[str] = []
    for raw in lyrics_text.splitlines():
        s = raw.strip()
        if not s:
            if cur:
                stanzas.append(cur)
                cur = []
            continue
        if s.startswith("#") or s.startswith("[") or s.startswith(">"):
            if cur:
                stanzas.append(cur)
                cur = []
            continue
        cur.append(s)
    if cur:
        stanzas.append(cur)

    all_lines = [l for st in stanzas for l in st]
    norm_full = normalize_ar(lyrics_text)

    cliches_found = [c for c in BANNED_CLICHES if normalize_ar(c) in norm_full]
    words_set = set(re.findall(r"[\u0600-\u06FF]+", norm_full))
    non_iraqi_found = sorted(words_set & NON_IRAQI_WORDS)
    msa_bleed_found = sorted(words_set & {normalize_ar(w) for w in MSA_BLEED_WORDS})

    stanza_reports = []
    balanced_stanzas = 0
    rhymed_stanzas = 0

    for idx, st in enumerate(stanzas, start=1):
        if len(st) < 2:
            continue
        beats = [estimate_beats(l) for l in st]
        spread = max(beats) - min(beats)
        is_balanced = spread <= 6  # Tolerates natural Iraqi hemistich variation
        if is_balanced:
            balanced_stanzas += 1

        rkeys = [extract_rhyme_key(l) for l in st if extract_rhyme_key(l)]
        counts = collections.Counter(rkeys)
        top_rhyme, top_cnt = counts.most_common(1)[0] if counts else ("", 0)
        # Rhymed if >=50% share main rawi or AABB pairs exist
        is_rhymed = (top_cnt >= max(2, len(st) // 2))
        if is_rhymed:
            rhymed_stanzas += 1

        stanza_reports.append(
            {
                "stanza": idx,
                "lines": len(st),
                "beats": beats,
                "beat_spread": spread,
                "wazn_balanced": is_balanced,
                "rhyme_keys": rkeys,
                "dominant_rawi": top_rhyme,
                "qafiya_consistent": is_rhymed,
            }
        )

    evaluated_stanzas = len(stanza_reports)
    repair_instructions: list[str] = []
    if cliches_found:
        repair_instructions.append(f"Remove banned clichés: {', '.join(cliches_found)}")
    if non_iraqi_found:
        repair_instructions.append(f"Replace non-Iraqi words with Baghdadi: {', '.join(non_iraqi_found)}")
    if msa_bleed_found:
        repair_instructions.append(f"Replace formal MSA words with Baghdadi: {', '.join(msa_bleed_found)}")
    for sr in stanza_reports:
        if not sr["wazn_balanced"]:
            repair_instructions.append(
                f"Stanza {sr['stanza']}: beat counts {sr['beats']} (spread={sr['beat_spread']}) are uneven; balance line lengths."
            )
        if not sr["qafiya_consistent"]:
            repair_instructions.append(
                f"Stanza {sr['stanza']}: rhyme endings {sr['rhyme_keys']} lack a consistent rawi ({sr['dominant_rawi']}); unify end-rhymes."
            )

    case_c_audit = validate_case_c_iraqi(lyrics_text, require_tashkeel=False)
    emotion_audit = analyze_emotional_evocation(lyrics_text, tradition="ar-IQ")
    compression_audit = score_compression(lyrics_text, tradition="ar-IQ")

    for iss in case_c_audit["issues"]:
        if iss not in repair_instructions and not iss.startswith(("Non-Iraqi", "MSA bleed")):
            repair_instructions.append(iss)
    for hit in emotion_audit["tell_not_show_hits"]:
        repair_instructions.append(
            f"Line {hit['line']}: replace direct emotion statement '{hit['match']}' with concrete Iraqi imagery."
        )
    if compression_audit["filler_hits"]:
        repair_instructions.append(
            f"Cut verbose prose filler: {', '.join(compression_audit['filler_hits'])}"
        )

    passed = (
        len(cliches_found) == 0
        and len(non_iraqi_found) == 0
        and len(msa_bleed_found) == 0
        and case_c_audit["final_sukun_count"] == 0
        and case_c_audit["diphthong_sukun_count"] == 0
        and len(case_c_audit["heart_sukun_hits"]) == 0
        and len(emotion_audit["tell_not_show_hits"]) == 0
        and evaluated_stanzas > 0
        and (balanced_stanzas / evaluated_stanzas) >= 0.75
        and (rhymed_stanzas / evaluated_stanzas) >= 0.75
    )

    return {
        "passed": passed,
        "total_lines": len(all_lines),
        "evaluated_stanzas": evaluated_stanzas,
        "balanced_stanzas": balanced_stanzas,
        "rhymed_stanzas": rhymed_stanzas,
        "cliches_found": cliches_found,
        "non_iraqi_contamination": non_iraqi_found,
        "msa_bleed_found": msa_bleed_found,
        "case_c_audit": case_c_audit,
        "emotional_evocation": emotion_audit,
        "compression": compression_audit,
        "repair_instructions": repair_instructions,
        "stanzas": stanza_reports,
    }


if __name__ == "__main__":
    import pathlib, json
    sample = pathlib.Path("/Users/mortadagzar/Documents/allsahib/chun/sha_DB/original_songs/al-chai-yibrad.md").read_text(encoding="utf-8")
    # Extract just section 1 lyrics
    sec = sample.split("## 1. Lyrics (Iraqi Arabic)")[1].split("## 2.")[0]
    print(json.dumps(validate_lyrics(sec), ensure_ascii=False, indent=2))

