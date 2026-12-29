#!/usr/bin/env python3
"""
Strict Arabic & Iraqi Dialect Tashkeel Validator and Vocal Corpus Auditor.

Enforces TASHKEEL_SPEC.md rules before ANY vocal clip is allowed into ACE-Step 1.5:
  1. Zero placeholder lyrics
  2. Strict ACE-Step 1.5 language code == "ar"
  3. Zero Iraqi dialect letter corruption (گ/چ/پ/ڤ preserved vs raw transcription)
  4. Consonant harakat coverage >= 70% (excluding silent alif & long vowel letters)
  5. Sun-letter shadda check (ال + sun letters must carry ّ)
  6. Double-vowel / malformed diacritic check
  7. Register contamination check (flags MSA tanwin/case endings in iraqi_ammiyya)

Usage:
  # Audit existing maqams-vocal + iraqi-songs and generate report + worklist:
  python3 vocal_tashkeel/tashkeel_validator.py --audit-corpus

  # Validate a single diacritized lyric file (optionally comparing against raw .lang.txt):
  python3 vocal_tashkeel/tashkeel_validator.py --file path/to/clip.tash.txt --raw path/to/clip.lang.txt --register iraqi_ammiyya
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

MUSIC_ROOT = Path(__file__).resolve().parent.parent
VOCAL_DIR = MUSIC_ROOT / "vocal_tashkeel"
MAQAMS_VOCAL_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat/maqams-vocal")
IRAQI_SONGS_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat/iraqi-songs")

# Unicode character classes
ARABIC_CONSONANTS = set("ءأؤإئابتثجحخدذرزسشصضطظعغفقكلمنهةويچگپڤژ")
LONG_VOWEL_EXEMPT = set("اآى")
VOWEL_MARKS = set("\u064B\u064C\u064D\u064E\u064F\u0650\u0652\u0670")  # tanwin, fatha, damma, kasra, sukun, dagger alif
SHADDA = "\u0651"
ALL_DIACRITICS = VOWEL_MARKS | {SHADDA}
TANWIN_MARKS = set("\u064B\u064C\u064D")
SUN_LETTERS = set("تثدذرزسشصضطظلن")
SUN_SHADDA_EXEMPT = {"الذي", "التي", "الذين", "اللاتي", "اللواتي", "الله", "اللهم"}
IRAQI_LETTERS = ("گ", "چ", "پ", "ڤ", "ژ")
DANGLING_END_WORDS = {
    "يا", "اي", "أي", "ما", "لا", "من", "في", "على", "عن", "لو", "هل", "و", "بس", "اللي", "الي", "إللي", "ان", "إن", "أن",
}

TIMESTAMP_PREFIX_RE = re.compile(r"^\s*\d{1,2}:\d{2}(?:\.\d+)?\s+")
SECTION_TAG_RE = re.compile(r"^\s*\[[^\]]+\]\s*$")
PLACEHOLDER_RE = re.compile(
    r"^\s*\[(?:iraqi\s+maqam\s+vocal|rifi\s+song|abu-?dhiyat|vocal|mawwal|instrumental)[^\]]*\]\s*$",
    re.I,
)


def strip_diacritics(text: str) -> str:
    return "".join(ch for ch in text if ch not in ALL_DIACRITICS)


def clean_lyric_lines(text: str) -> list[str]:
    lines: list[str] = []
    for raw in text.splitlines():
        line = TIMESTAMP_PREFIX_RE.sub("", raw).strip()
        if not line or SECTION_TAG_RE.match(line):
            continue
        lines.append(line)
    return lines


def split_sections(text: str) -> list[tuple[str, list[str]]]:
    """Group lyric lines by [Section] headers so line balance is checked within each section."""
    sections: list[tuple[str, list[str]]] = []
    cur_header = "[Body]"
    cur_lines: list[str] = []
    for raw in text.splitlines():
        line = TIMESTAMP_PREFIX_RE.sub("", raw).strip()
        if not line:
            continue
        if SECTION_TAG_RE.match(line):
            if cur_lines:
                sections.append((cur_header, cur_lines))
                cur_lines = []
            cur_header = line
            continue
        cur_lines.append(line)
    if cur_lines:
        sections.append((cur_header, cur_lines))
    return sections


def validate_line_alignment(
    text: str,
    max_ratio: float = 1.8,
    max_words_per_line: int = 10,
    max_base_chars_per_line: int = 50,
) -> tuple[list[str], list[str], dict[str, Any]]:
    """Verify lyric lines are balanced/equal per section with no prose run-ons or dangling breaks."""
    errors: list[str] = []
    warnings: list[str] = []
    sections = split_sections(text)
    section_metrics: list[dict[str, Any]] = []

    for header, lines in sections:
        if not lines:
            continue
        dangling: list[str] = []
        prose_lines: list[str] = []
        base_lens: list[int] = []
        word_counts: list[int] = []

        for ln in lines:
            toks = re.findall(r"[\u0600-\u06FF]+", ln)
            if not toks:
                continue
            last_base = strip_diacritics(toks[-1])
            if last_base in DANGLING_END_WORDS:
                dangling.append(f"{ln} (ends on '{last_base}')")
            b_len = sum(len(strip_diacritics(t)) for t in toks)
            if len(toks) > max_words_per_line or b_len > max_base_chars_per_line:
                prose_lines.append(f"{len(toks)} words / {b_len} chars: {ln[:45]}...")
            base_lens.append(b_len)
            word_counts.append(len(toks))

        if prose_lines:
            errors.append(
                f"PROSE_RUNON_LINE in {header}: {len(prose_lines)} line(s) exceed lyric bar length "
                f"(>{max_words_per_line} words or >{max_base_chars_per_line} base chars) -> {prose_lines[0]}"
            )

        if dangling:
            errors.append(
                f"DANGLING_LINE_END in {header}: {len(dangling)} mid-phrase break(s) -> {dangling[0]}"
            )

        ratio = round(max(base_lens) / max(min(base_lens), 1), 2) if len(base_lens) >= 2 else 1.0
        tiny_lines = sum(1 for w in word_counts if w <= 2)
        if len(base_lens) >= 2 and ratio > max_ratio:
            errors.append(
                f"UNBALANCED_LINE_LENGTHS in {header}: max/min base-char ratio={ratio}x > {max_ratio}x "
                f"(lengths={base_lens}, words={word_counts}) — align lines to equal poetic hemistichs."
            )
        elif tiny_lines >= 2 and len(lines) >= 3:
            warnings.append(
                f"CHOPPY_SHORT_LINES in {header}: {tiny_lines}/{len(lines)} lines have <=2 words (words={word_counts})."
            )

        section_metrics.append({
            "section": header,
            "num_lines": len(lines),
            "word_counts": word_counts,
            "base_char_lengths": base_lens,
            "max_min_ratio": ratio,
        })

    return errors, warnings, {"sections": section_metrics}


def validate_arabic_tashkeel(
    text: str,
    *,
    raw_text: str | None = None,
    register: str = "iraqi_ammiyya",
    min_coverage: float = 0.70,
    language_code: str | None = None,
) -> dict[str, Any]:
    """Validate an Arabic/Iraqi lyric string against TASHKEEL_SPEC.md."""
    critical_errors: list[str] = []
    warnings: list[str] = []

    stripped_whole = (text or "").strip()
    if not stripped_whole or PLACEHOLDER_RE.match(stripped_whole):
        critical_errors.append("PLACEHOLDER_OR_EMPTY_LYRICS: Lyrics are missing or still a placeholder tag.")

    if language_code is not None and language_code != "ar":
        critical_errors.append(
            f"INVALID_ACESTEP_LANGUAGE: language={language_code!r} (ACE-Step 1.5 requires ISO code 'ar')."
        )

    lines = clean_lyric_lines(stripped_whole)
    body = "\n".join(lines)

    # 1. Consonant-accurate harakat coverage & double-vowel detection (Case C aware!)
    vocalizable_consonants = 0
    diacritized_consonants = 0
    shadda_count = 0
    double_vowel_errors = 0
    tanwin_count = 0
    word_final_sukun_words: list[str] = []
    galb_geminated_lam_words: list[str] = []
    missing_sun_shadda: list[str] = []

    tokens = re.findall(r"[\u0600-\u06FF]+", body)
    for tok in tokens:
        chars = list(tok)
        n = len(chars)
        base_tok = strip_diacritics(tok)
        n_base = len(base_tok)

        # Case C rule: never geminate Lam on گلب (e.g. گَلّب / گَلّبي)
        if register == "iraqi_ammiyya" and "گلب" in base_tok and ("لّ" in tok or "ل\u0651" in tok):
            galb_geminated_lam_words.append(tok)

        # Case C rule: omit word-final sukun in iraqi_ammiyya
        if register == "iraqi_ammiyya" and tok.endswith("\u0652"):
            word_final_sukun_words.append(tok)

        # Check sun-letter shadda on الـ words (skipping relative pronouns/Allah where ل itself carries shadda)
        if n_base >= 4 and base_tok.startswith("ال") and base_tok not in SUN_SHADDA_EXEMPT and base_tok[2] in SUN_LETTERS:
            base_seen = 0
            sun_has_shadda = False
            for idx, ch in enumerate(chars):
                if ch not in ALL_DIACRITICS:
                    base_seen += 1
                    if base_seen == 3:
                        j = idx + 1
                        while j < n and chars[j] in ALL_DIACRITICS:
                            if chars[j] == SHADDA:
                                sun_has_shadda = True
                            j += 1
                        break
            if not sun_has_shadda:
                missing_sun_shadda.append(tok)

        # Scan base letters and attached diacritics
        i = 0
        base_pos = 0
        while i < n:
            ch = chars[i]
            if ch in ALL_DIACRITICS:
                i += 1
                continue
            j = i + 1
            marks: list[str] = []
            while j < n and chars[j] in ALL_DIACRITICS:
                marks.append(chars[j])
                j += 1

            vowels = [m for m in marks if m in VOWEL_MARKS]
            if SHADDA in marks:
                shadda_count += 1
            if len(vowels) > 1:
                double_vowel_errors += 1
            if any(m in TANWIN_MARKS for m in vowels):
                tanwin_count += 1

            # Determine if this consonant should carry a vowel/sukun mark:
            # Skip silent long-vowel alif/alif-maqsura, silent alif in الـ, trailing long و/ي,
            # AND word-final consonant in Case C (iraqi_ammiyya omits word-final sukun & i'rab!)
            is_al_prefix = (base_pos == 0 and base_tok.startswith("ال")) or (
                base_pos == 1 and base_tok.startswith("ال") and n_base >= 3 and base_tok[2] in SUN_LETTERS
            )
            is_exempt_long = ch in LONG_VOWEL_EXEMPT
            is_trailing_mater = (ch in ("و", "ي") and not marks and base_pos > 0)
            is_case_c_word_final = (register == "iraqi_ammiyya" and base_pos == n_base - 1 and n_base >= 2)

            if (
                ch in ARABIC_CONSONANTS
                and not is_exempt_long
                and not is_al_prefix
                and not is_trailing_mater
                and not is_case_c_word_final
            ):
                vocalizable_consonants += 1
                if vowels or SHADDA in marks:
                    diacritized_consonants += 1

            base_pos += 1
            i = j

    coverage = (diacritized_consonants / vocalizable_consonants) if vocalizable_consonants > 0 else 0.0

    if vocalizable_consonants == 0 and not critical_errors:
        critical_errors.append("NO_ARABIC_TEXT: No vocalizable Arabic consonants found.")
    elif vocalizable_consonants > 0 and coverage < min_coverage:
        critical_errors.append(
            f"LOW_TASHKEEL_COVERAGE: {coverage * 100:.1f}% < required {min_coverage * 100:.0f}% "
            f"({diacritized_consonants}/{vocalizable_consonants} internal consonants)."
        )

    if double_vowel_errors > 0:
        critical_errors.append(f"DOUBLE_VOWEL_TYPOS: {double_vowel_errors} letters have multiple conflicting harakat.")

    if galb_geminated_lam_words:
        critical_errors.append(
            f"CASE_C_GALB_LAM_GEMINATION: Never geminate Lam on گلب ({', '.join(galb_geminated_lam_words[:5])})."
        )

    if missing_sun_shadda:
        msg = f"MISSING_SUN_SHADDA: {len(missing_sun_shadda)} words (e.g. {', '.join(missing_sun_shadda[:5])})"
        if len(missing_sun_shadda) >= 3:
            critical_errors.append(msg)
        else:
            warnings.append(msg)

    # 2. Iraqi dialect letter corruption check against raw transcription (.lang.txt)
    iraqi_corruptions: list[str] = []
    if raw_text:
        raw_body = "\n".join(clean_lyric_lines(raw_text))
        for letter in IRAQI_LETTERS:
            raw_n = raw_body.count(letter)
            tash_n = body.count(letter)
            if raw_n > 0 and tash_n < raw_n:
                iraqi_corruptions.append(f"Letter '{letter}' dropped: {raw_n} in raw -> {tash_n} in tashkeel!")
        if iraqi_corruptions:
            critical_errors.append("IRAQI_LETTER_CORRUPTION: " + "; ".join(iraqi_corruptions))

    # 3. Case C strict checks for iraqi_ammiyya (omit classical i'rab, tanwin, and word-final sukun)
    if register == "iraqi_ammiyya":
        if word_final_sukun_words:
            warnings.append(
                f"CASE_C_WORD_FINAL_SUKUN: {len(word_final_sukun_words)} words have word-final sukun "
                f"(e.g. {', '.join(word_final_sukun_words[:5])}) — strip word-final sukun for Case C."
            )
        msa_nom_endings = [t for t in tokens if len(strip_diacritics(t)) >= 4 and t.endswith("\u064F")]
        if len(msa_nom_endings) >= 3:
            critical_errors.append(
                f"CASE_C_MSA_IRAB_CONTAMINATION: {len(msa_nom_endings)} words end in classical damma (-u) "
                f"(e.g. {', '.join(msa_nom_endings[:5])}) — Case C omits classical I'rab."
            )
        if tanwin_count >= 1:
            critical_errors.append(f"CASE_C_TANWIN_FORBIDDEN: {tanwin_count} classical tanwin marks found in Case C.")

    # 4. Line balance, poetic hemistich alignment & dangling-particle check
    align_errors, align_warnings, align_metrics = validate_line_alignment(stripped_whole)
    critical_errors.extend(align_errors)
    warnings.extend(align_warnings)

    status = "PASS" if not critical_errors else "FAIL"
    return {
        "status": status,
        "register": register,
        "arabic_tokens": len(tokens),
        "vocalizable_consonants": vocalizable_consonants,
        "diacritized_consonants": diacritized_consonants,
        "harakat_coverage_pct": round(coverage * 100.0, 1),
        "shadda_count": shadda_count,
        "line_alignment": align_metrics,
        "critical_errors": critical_errors,
        "warnings": warnings,
    }


def audit_existing_vocal_corpora() -> None:
    """Audit maqams-vocal and iraqi-songs tashkeel files and emit report + worklist."""
    VOCAL_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Audit existing .tash.txt pairs in iraqi-songs (comparing against .lang.txt!)
    tash_results: list[dict[str, Any]] = []
    if IRAQI_SONGS_ROOT.exists():
        for tash_fp in sorted(IRAQI_SONGS_ROOT.rglob("*.tash.txt")):
            st = tash_fp.stat()
            if st.st_size > 0 and st.st_blocks == 0:
                continue
            raw_fp = Path(str(tash_fp).replace(".tash.txt", ".lang.txt"))
            raw_txt = raw_fp.read_text(encoding="utf-8", errors="ignore") if raw_fp.exists() else None
            tash_txt = tash_fp.read_text(encoding="utf-8", errors="ignore")
            res = validate_arabic_tashkeel(tash_txt, raw_text=raw_txt, register="iraqi_ammiyya")
            res["file"] = str(tash_fp.relative_to(IRAQI_SONGS_ROOT))
            res["paired_raw"] = str(raw_fp.relative_to(IRAQI_SONGS_ROOT)) if raw_fp.exists() else None
            tash_results.append(res)

    # 2. Audit maqams-vocal/segments/vocal_instrumental/*.json
    mv_dir = MAQAMS_VOCAL_ROOT / "segments" / "vocal_instrumental"
    mv_items: list[dict[str, Any]] = []
    mv_maqam_counts: Counter[str] = Counter()
    mv_errors: Counter[str] = Counter()
    if mv_dir.exists():
        for fp in sorted(mv_dir.glob("*.json")):
            d = json.loads(fp.read_text(encoding="utf-8"))
            cap = d.get("caption", "")
            m = re.search(r"maqam\s+([a-zA-Z\-\s]+?)(?:,|$)", cap, re.I)
            maq = m.group(1).strip().lower() if m else "unknown"
            mv_maqam_counts[maq] += 1
            res = validate_arabic_tashkeel(
                d.get("lyrics", ""),
                register="fusha_maqam",
                language_code=d.get("language"),
            )
            for err in res["critical_errors"]:
                mv_errors[err.split(":")[0]] += 1
            mv_items.append({
                "clip_id": fp.stem,
                "audio_rel": f"segments/vocal_instrumental/{fp.stem}.wav",
                "maqam": maq,
                "duration_sec": round(float(d.get("duration") or 0), 1),
                "recommended_35s_slices": max(1, int(round(float(d.get("duration") or 0) / 35.0))),
                "current_language": d.get("language"),
                "validator_status": res["status"],
                "tashkeel_status": "needs_transcription_and_tashkeel",
                "critical_errors": res["critical_errors"],
            })

    # Write machine-readable worklist for human/assisted tashkeel workflow
    worklist = {
        "policy": "STRICT_APPROVAL_GATE: Vocal clips cannot enter ACE-Step 1.5 until validator_status=='PASS' AND tashkeel_status=='approved'.",
        "recommended_stage2_target": {
            "core_vocal_maqamat": ["rast", "bayati", "hijaz", "saba", "sikah", "husayni", "mansuri", "lami_or_dasht"],
            "clips_per_maqam_min": 15,
            "clips_per_maqam_sweet_spot": 25,
            "clips_per_maqam_cap": 40,
            "clip_duration_target_sec": "25-45s",
        },
        "existing_tash_files_audited": tash_results,
        "maqams_vocal_segments_worklist": mv_items,
    }
    (VOCAL_DIR / "vocal_tashkeel_worklist.json").write_text(
        json.dumps(worklist, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Write Markdown Audit Report
    lines = [
        "# Vocal Tashkīl Audit Report (Before Stage 2 Vocal Training)",
        "",
        "Audited against `vocal_tashkeel/TASHKEEL_SPEC.md`.",
        "",
        "## 1. Existing `.tash.txt` Files in `iraqi-songs/`",
        "",
    ]
    if tash_results:
        lines.append("| File | Status | Harakāt Coverage | Critical Errors | Warnings |")
        lines.append("|---|---|---:|---|---|")
        for r in tash_results:
            ce = "; ".join(r["critical_errors"]) or "None"
            wr = "; ".join(r["warnings"]) or "None"
            lines.append(f"| `{r['file']}` | **{r['status']}** | {r['harakat_coverage_pct']}% | {ce} | {wr} |")
    else:
        lines.append("No `.tash.txt` files found.")

    lines.extend([
        "",
        "## 2. `maqams-vocal/segments/vocal_instrumental/` Audit (95 Clips)",
        "",
        f"- **Total vocal clips audited:** {len(mv_items)}",
        f"- **Currently passing tashkīl gate:** **0 / {len(mv_items)}**",
        "- **Blocking issues found:**",
    ])
    for err_code, cnt in mv_errors.most_common():
        lines.append(f"  - `{cnt}x` `{err_code}`")

    lines.extend([
        "",
        "### Current Maqām Coverage vs. Stage 2 Vocal Target (15–30 clips/maqām at 25–45 s)",
        "",
        "| Target Vocal Maqām | Raw Clips in `vocal_instrumental/` | Est. 35 s Slices Available | Status vs. Target (15–30) |",
        "|---|---:|---:|---|",
    ])
    target_order = ["rast", "bayati", "hijaz", "saba", "sikah", "husayni", "mansuri", "arwah", "nuhi", "bazringosh"]
    for tm in target_order:
        raw_c = mv_maqam_counts.get(tm, 0) if tm != "sikah" else mv_maqam_counts.get("sega", 0)
        slices = sum(x["recommended_35s_slices"] for x in mv_items if x["maqam"] == (tm if tm != "sikah" else "sega"))
        if tm == "rast":
            note = f"OVER-REPRESENTED — cap at 35–40 slices after tashkīl"
        elif slices >= 15:
            note = f"Ready for transcription & tashkīl (~{slices} slices)"
        elif slices > 0:
            note = f"Needs +{15 - slices} more slices (pull from `iraqi-songs/`)"
        else:
            note = "MISSING in `vocal_instrumental/` — source 15–25 slices from `iraqi-songs/`"
        lines.append(f"| {tm.title()} | {raw_c} | ~{slices} | {note} |")

    (VOCAL_DIR / "VOCAL_TASHKEEL_AUDIT_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Audit complete! Checked {len(tash_results)} .tash.txt files and {len(mv_items)} vocal_instrumental clips.")
    for r in tash_results:
        print(f"  {r['file']}: {r['status']} ({r['harakat_coverage_pct']}%) | errors={r['critical_errors']} | warnings={r['warnings']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Strict Arabic & Iraqi Dialect Tashkeel Validator.")
    parser.add_argument("--audit-corpus", action="store_true", help="Audit maqams-vocal & iraqi-songs")
    parser.add_argument("--file", type=Path, default=None, help="Single .txt lyric file to validate")
    parser.add_argument("--raw", type=Path, default=None, help="Optional raw .lang.txt file to diff Iraqi letters against")
    parser.add_argument("--register", choices=["iraqi_ammiyya", "fusha_maqam"], default="iraqi_ammiyya")
    args = parser.parse_args()

    if args.audit_corpus:
        audit_existing_vocal_corpora()
        return
    if args.file:
        txt = args.file.read_text(encoding="utf-8")
        raw = args.raw.read_text(encoding="utf-8") if args.raw and args.raw.exists() else None
        res = validate_arabic_tashkeel(txt, raw_text=raw, register=args.register)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        raise SystemExit(0 if res["status"] == "PASS" else 1)
    parser.print_help()


if __name__ == "__main__":
    main()
