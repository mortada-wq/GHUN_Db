#!/usr/bin/env python3
"""Convert iraqi_authentic_songs_youtube_links.json (202 songs) into ACE-Step 1.5 formats.

Outputs:
1. iraqi_authentic_songs_acestep_1_5_prompts.json
   All 202 songs formatted for ACE-Step 1.5 inference & RunPod Serverless payloads.
2. iraqi_authentic_songs_acestep_1_5_lora_dataset.json
   Official ACE-Step 1.5 LoRA Dataset Builder manifest for all songs with local MP3 audio.
3. iraqi_authentic_songs_acestep_1_5_lora_vocal_verified.json
   Official ACE-Step 1.5 LoRA Dataset Builder manifest restricted to songs with BOTH
   verified local MP3 audio AND verified Iraqi Arabic lyrics.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

MUSIC_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat/MUSIC")
GENERAL_SONGS_DIR = Path("/Users/mortadagzar/Documents/allsahib/sahib/music bank/general_songs")
AUDIO_SEARCH_DIRS = [
    MUSIC_ROOT.parent / "maqams-vocal",
    MUSIC_ROOT.parent / "iraqi-songs",
    MUSIC_ROOT / "iraqi_authentic_songs",
]
GOLDEN_HF_JSONL = MUSIC_ROOT / "the_golden_list" / "hf_export" / "golden_list_500_hf.jsonl"
UPLOADED_JSON = Path(
    "/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/"
    ".user_uploaded/media_1798257750337_7e4716c5.json"
)
OUT_DIR = MUSIC_ROOT / "acestep_1_5_dataset"

ARTIST_PROFILES: dict[str, dict[str, str]] = {
    "ناظم الغزالي": {"gender": "male", "era": "1950s-1960s", "dialect": "baghdadi", "ensemble": "chalghi_baghdadi", "vocal_desc": "expressive lyric tenor vocal with classical Baghdadi maqam tahrir"},
    "سليمة مراد": {"gender": "female", "era": "1940s-1960s", "dialect": "baghdadi", "ensemble": "chalghi_baghdadi", "vocal_desc": "soulful classic Baghdadi female alto vocal with delicate microtonal tahrir"},
    "محمد القبانجي": {"gender": "male", "era": "1940s-1960s", "dialect": "baghdadi", "ensemble": "chalghi_baghdadi", "vocal_desc": "commanding Iraqi Maqam master tenor vocal with traditional Baghdadi tahrir"},
    "زكية جورج": {"gender": "female", "era": "1940s-1950s", "dialect": "baghdadi", "ensemble": "chalghi_baghdadi", "vocal_desc": "bright vintage Baghdadi female soprano vocal in classic pasta style"},
    "عفيفة إسكندر": {"gender": "female", "era": "1950s-1970s", "dialect": "baghdadi", "ensemble": "radio_orchestra", "vocal_desc": "agile, articulate Baghdadi mezzo-soprano vocal with crisp poetic phrasing"},
    "وحيدة خليل": {"gender": "female", "era": "1950s-1970s", "dialect": "rifi_south", "ensemble": "folk_field", "vocal_desc": "plaintive Southern Iraqi female vocal rich in shajan and weeping tahrir"},
    "زهور حسين": {"gender": "female", "era": "1950s-1960s", "dialect": "baghdadi", "ensemble": "folk_field", "vocal_desc": "raw, emotive female contralto vocal steeped in Baghdadi haneen"},
    "مائدة نزهت": {"gender": "female", "era": "1960s-1970s", "dialect": "baghdadi", "ensemble": "radio_orchestra", "vocal_desc": "refined, soaring Baghdadi female soprano vocal with polished orchestral phrasing"},
    "سيتا هاكوبيان": {"gender": "female", "era": "1970s", "dialect": "baghdadi", "ensemble": "studio_small", "vocal_desc": "warm, gentle 1970s Iraqi folk-pop female vocal with nostalgic intimacy"},
    "أمل خضير": {"gender": "female", "era": "1970s-1980s", "dialect": "baghdadi", "ensemble": "tarab_orchestra", "vocal_desc": "warm, expressive Baghdadi female alto-mezzo vocal with graceful tarab phrasing"},
    "بدرية أنور": {"gender": "female", "era": "1960s", "dialect": "rifi_south", "ensemble": "folk_field", "vocal_desc": "earthy rural Iraqi female vocal with traditional southern ornamentation"},
    "فريدة محمد علي": {"gender": "female", "era": "1980s-1990s", "dialect": "baghdadi", "ensemble": "chalghi_baghdadi", "vocal_desc": "powerful classical Iraqi Maqam female contralto vocal with virtuosic tahrir"},
    "شذى حسون": {"gender": "female", "era": "2000s-2010s", "dialect": "baghdadi", "ensemble": "modern_iraqi_pop", "vocal_desc": "clear, vibrant modern Iraqi pop female vocal"},
    "رحمة رياض": {"gender": "female", "era": "2010s-2020s", "dialect": "baghdadi", "ensemble": "modern_iraqi_pop", "vocal_desc": "warm, emotive contemporary Iraqi pop female mezzo-soprano vocal"},
    "سيناء": {"gender": "female", "era": "1990s", "dialect": "baghdadi", "ensemble": "tarab_orchestra", "vocal_desc": "tender 1990s Iraqi pop-tarab female vocal"},
    "حضيري أبو عزيز": {"gender": "male", "era": "1940s-1960s", "dialect": "rifi_south", "ensemble": "folk_field", "vocal_desc": "authentic Southern Iraqi Reefi male vocal with raw Ahwari tahrir"},
    "داخل حسن": {"gender": "male", "era": "1950s-1970s", "dialect": "rifi_south", "ensemble": "folk_field", "vocal_desc": "sorrowful Southern Iraqi Reefi tenor vocal with piercing shajan"},
    "سلمان المنكوب": {"gender": "male", "era": "1960s-1970s", "dialect": "rifi_south", "ensemble": "folk_field", "vocal_desc": "impassioned Southern Iraqi rural lament tenor vocal with raw mawal delivery"},
    "حسين البصري": {"gender": "male", "era": "1970s-1980s", "dialect": "basrawi", "ensemble": "basrawi_khashaba", "vocal_desc": "soulful Basrawi khashaba male vocal with maritime Shatt al-Arab groove"},
    "يوسف عمر": {"gender": "male", "era": "1960s-1970s", "dialect": "baghdadi", "ensemble": "chalghi_baghdadi", "vocal_desc": "traditional Baghdadi Maqam tenor vocal accompanied by classical chalghi"},
    "ياس خضر": {"gender": "male", "era": "1970s-1980s", "dialect": "baghdadi", "ensemble": "tarab_orchestra", "vocal_desc": "deep, gravelly, resonant Iraqi baritone vocal rich in shajan"},
    "حسين نعمة": {"gender": "male", "era": "1970s-1980s", "dialect": "rifi_south", "ensemble": "tarab_orchestra", "vocal_desc": "velvety, warm Iraqi baritone vocal blending Southern tenderness with tarab"},
    "سعدون جابر": {"gender": "male", "era": "1970s-1980s", "dialect": "baghdadi", "ensemble": "tarab_orchestra", "vocal_desc": "silky, nostalgic Iraqi tenor-baritone vocal with melodic warmth"},
    "فؤاد سالم": {"gender": "male", "era": "1970s-1980s", "dialect": "basrawi", "ensemble": "tarab_orchestra", "vocal_desc": "powerful, ringing Basrawi-Baghdadi baritone-tenor vocal with soaring tarab phrasing"},
    "حميد منصور": {"gender": "male", "era": "1970s-1980s", "dialect": "baghdadi", "ensemble": "tarab_orchestra", "vocal_desc": "warm, chest-resonant Iraqi baritone vocal with classic tahrir throat trills"},
    "فاضل عواد": {"gender": "male", "era": "1970s-1980s", "dialect": "baghdadi", "ensemble": "tarab_orchestra", "vocal_desc": "refined, velvet-toned Baghdadi crooner baritone vocal"},
    "قحطان العطار": {"gender": "male", "era": "1970s-1980s", "dialect": "baghdadi", "ensemble": "tarab_orchestra", "vocal_desc": "intimate, aching Iraqi tenor vocal steeped in ghurba and poetic melancholy"},
    "رياض أحمد": {"gender": "male", "era": "1980s-1990s", "dialect": "basrawi", "ensemble": "tarab_orchestra", "vocal_desc": "virtuosic, passionate Iraqi tenor vocal famed for electrifying mawawil and tahrir"},
    "رياض احمد": {"gender": "male", "era": "1980s-1990s", "dialect": "basrawi", "ensemble": "tarab_orchestra", "vocal_desc": "virtuosic, passionate Iraqi tenor vocal famed for electrifying mawawil and tahrir"},
    "سعد الحلي": {"gender": "male", "era": "1980s", "dialect": "furat_middle", "ensemble": "tarab_orchestra", "vocal_desc": "melancholic Middle-Euphrates Iraqi tenor vocal with sweeping analog strings"},
    "كريم منصور": {"gender": "male", "era": "1980s-1990s", "dialect": "baghdadi", "ensemble": "tarab_orchestra", "vocal_desc": "warm, romantic 1980s Iraqi tarab-pop male vocal"},
    "نسيم عودة": {"gender": "male", "era": "1970s-1980s", "dialect": "rifi_south", "ensemble": "folk_field", "vocal_desc": "lively Southern Iraqi Reefi and Chobi folk male vocal"},
    "إلهام المدفعي": {"gender": "male", "era": "1990s-2000s", "dialect": "baghdadi", "ensemble": "acoustic_fusion", "vocal_desc": "relaxed, charismatic Baghdadi baritone vocal over acoustic guitar and Iraqi percussion"},
    "كاظم الساهر": {"gender": "male", "era": "1990s-2000s", "dialect": "baghdadi", "ensemble": "modern_tarab_orchestra", "vocal_desc": "dramatic, wide-ranging Iraqi romantic baritone-tenor vocal"},
    "حاتم العراقي": {"gender": "male", "era": "1990s-2010s", "dialect": "baghdadi", "ensemble": "modern_tarab_orchestra", "vocal_desc": "passionate Iraqi mawwal and tarab-pop tenor vocal with tearful tahrir"},
    "ماجد المهندس": {"gender": "male", "era": "2000s-2010s", "dialect": "baghdadi", "ensemble": "modern_iraqi_pop", "vocal_desc": "smooth, breathy romantic Iraqi tenor vocal"},
    "هيثم يوسف": {"gender": "male", "era": "1990s-2000s", "dialect": "baghdadi", "ensemble": "modern_iraqi_pop", "vocal_desc": "tender, emotional Iraqi romantic pop tenor vocal"},
    "حسام الرسام": {"gender": "male", "era": "2000s-2020s", "dialect": "baghdadi", "ensemble": "modern_iraqi_pop", "vocal_desc": "energetic, heartfelt modern Iraqi pop and chobi male vocal"},
    "علي العيساوي": {"gender": "male", "era": "1990s-2000s", "dialect": "baghdadi", "ensemble": "modern_tarab_orchestra", "vocal_desc": "sorrowful, chest-driven Iraqi tarab-pop male vocal"},
    "داخل حسن و ريم محمود": {"gender": "duet_mf", "era": "1970s", "dialect": "rifi_south", "ensemble": "folk_field", "vocal_desc": "male-and-female Southern Iraqi folkloric call-and-response vocal duet"},
    "داخل حسن و لميعة توفيق": {"gender": "duet_mf", "era": "1960s-1970s", "dialect": "baghdadi", "ensemble": "radio_orchestra", "vocal_desc": "classic Iraqi male-and-female call-and-response vocal duet"},
    "مي أكرم و وحيد سعد": {"gender": "duet_mf", "era": "1980s", "dialect": "baghdadi", "ensemble": "radio_orchestra", "vocal_desc": "warm 1980s Iraqi television male-and-female romantic vocal duet"},
    "نصير شمة لطيفة": {"gender": "female", "era": "2000s", "dialect": "baghdadi", "ensemble": "studio_small", "vocal_desc": "emotive female Arabic vocal paired with virtuosic solo Iraqi oud"},
}

ENSEMBLE_INSTRUMENTS: dict[str, str] = {
    "chalghi_baghdadi": "santur hammered dulcimer, bowed joza spike-fiddle, Iraqi oud, dumbuk, and riq",
    "folk_field": "bowed joza spike-fiddle, breathy nay flute, Iraqi oud, khashaba hand drum, and daf",
    "basrawi_khashaba": "snapping Basrawi khashaba hand drums, resonant daf, Iraqi oud, qanun, and syncopated safga handclaps",
    "radio_orchestra": "unison Arabic violins (kamandjat), qanun, Iraqi oud, nay flute, upright bass, darbuka, and riq",
    "tarab_orchestra": "sweeping unison Arabic violins playing melodic lazimat, qanun, Iraqi oud, nay flute, darbuka, and riq",
    "studio_small": "intimate solo Iraqi oud, qanun, soft nay flute, upright bass, and gentle riq and darbuka",
    "acoustic_fusion": "warm nylon-string acoustic guitar blended with Iraqi oud, qanun, darbuka, riq, and khashaba",
    "modern_tarab_orchestra": "lush Middle Eastern strings, solo Iraqi oud, qanun, nay, deep bass, and crisp khashaba and darbuka",
    "modern_iraqi_pop": "traditional khashaba, darbuka, Iraqi oud, and solo violin blended with tight contemporary pop production",
}

ERA_DISPLAY_MAP: dict[str, str] = {
    "orchestra70": "1970s",
    "golden_age_70s": "1970s",
    "golden_age_80s": "1980s",
    "1990s_iraqi_tv": "1990s",
    "contemporary_traditional": "contemporary traditional",
    "classic_50s": "1950s",
    "classic_60s": "1960s",
}

ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF]")


def norm_ar(text: str) -> str:
    """Normalize Arabic string for fuzzy title/artist matching."""
    s = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text or "")
    for src, dst in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي"), ("گ", "ك"), ("چ", "ج")):
        s = s.replace(src, dst)
    return re.sub(r"\s+", " ", s).strip()


def humanize_era(era: str) -> str:
    """Convert internal era tags like orchestra70 or 1990s_iraqi_tv to clean English."""
    if not era:
        return "1970s-1980s"
    low = era.strip().lower()
    if low in ERA_DISPLAY_MAP:
        return ERA_DISPLAY_MAP[low]
    m = re.search(r"(19\d0s(?:\s*-\s*19\d0s)?|20\d0s(?:\s*-\s*20\d0s)?)", era)
    if m:
        return m.group(1)
    if "70" in low:
        return "1970s"
    if "80" in low:
        return "1980s"
    if "90" in low:
        return "1990s"
    if "60" in low:
        return "1960s"
    if "50" in low:
        return "1950s"
    return era.replace("_", " ")


def strip_arabic_and_markdown(text: str) -> str:
    """Strip Arabic parentheticals/script and markdown tokens from English prose snippets."""
    s = re.sub(r"\([^)]*[\u0600-\u06FF][^)]*\)", "", text)
    s = re.sub(r"[\u0600-\u06FF]+", "", s)
    s = re.sub(r"[*#`]+", "", s)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"\s+", " ", s).strip(" -–—,:;.")
    return s


def map_section_tag(raw_header: str, body: str = "") -> str:
    """Build an ACE-Step 1.5 bracketed structural tag enriched with concise acoustic/vocal cues."""
    h = raw_header.lower()
    if "intro" in h or "مقدمة" in h or ("taqsim" in h and "interlude" not in h):
        base = "Intro"
    elif "mawal" in h or "mawwal" in h or "موّال" in h or "موال" in h:
        base = "Verse - Mawal"
    elif "pre-chorus" in h or "pre chorus" in h:
        base = "Pre-Chorus"
    elif "post-chorus" in h or "climax" in h:
        base = "Chorus"
    elif "chorus" in h or "refrain" in h or "hook" in h or "مذهب" in h:
        base = "Chorus"
    elif "interlude" in h or "instrumental" in h or "solo" in h or "break" in h or "آلات" in h:
        base = "Instrumental Break"
    elif "bridge" in h or "transition" in h or "قرار" in h:
        base = "Bridge"
    elif "outro" in h or "fade" in h or "خاتمة" in h or "coda" in h:
        base = "Outro"
    else:
        m = re.search(r"verse\s*(\d+)", h)
        base = f"Verse {m.group(1)}" if m else "Verse"

    cue_parts: list[str] = []
    for pat in (r"Instrumentation\s*:\s*([^\n]+)", r"(?:Artistic Intent & )?Style\s*:\s*([^\n]+)"):
        cm = re.search(pat, body, re.IGNORECASE)
        if cm:
            snippet = strip_arabic_and_markdown(cm.group(1).split(".")[0])
            if 4 <= len(snippet) <= 65:
                cue_parts.append(snippet)
    if cue_parts:
        cue = ", ".join(cue_parts)[:95].rsplit(" ", 1)[0].rstrip(",;:-")
        return f"[{base} - {cue}]"
    return f"[{base}]"


def map_timesignature(iqa: str, raw_text: str) -> str:
    """Map Iraqi iqa' and meter notes to ACE-Step 1.5 VALID_TIME_SIGNATURES ('2','3','4','6','')."""
    combined = f"{iqa} {raw_text}".lower()
    if "10/8" in combined or "jorgina" in combined or "jurjina" in combined or "جورجينا" in combined:
        return ""
    if "6/8" in combined or ("chobi" in combined and "4/4" not in combined):
        return "6"
    if "3/4" in combined or "samai darij" in combined or "waltz" in combined:
        return "3"
    if "2/4" in combined or ("hacha" in combined and "4/4" not in combined) or "ayub" in combined:
        return "2"
    if any(tok in combined for tok in ("4/4", "wahda", "maqsum", "baladi", "basta", "masmudi", "masmoudi", "rumba", "ruba", "murabba")):
        return "4"
    return ""


def parse_tags_line(text: str) -> dict[str, str]:
    """Parse top `tags: key=val, ...` header when present."""
    out: dict[str, str] = {}
    for line in text.splitlines()[:5]:
        if line.strip().lower().startswith("tags:"):
            payload = line.split(":", 1)[1]
            for part in payload.split(","):
                if "=" in part:
                    k, v = part.split("=", 1)
                    out[k.strip().lower()] = v.strip()
    return out


def extract_bpm(text: str, fallback: Optional[int] = None) -> Optional[int]:
    """Extract integer BPM from text breakdown (averaging ranges like 80-85 BPM)."""
    m_range = re.search(r"(?:BPM[:\s~حوالي]*|حوالي\s*)(\d{2,3})\s*[-–]\s*(\d{2,3})", text, re.IGNORECASE)
    if m_range:
        val = round((int(m_range.group(1)) + int(m_range.group(2))) / 2)
        if 35 <= val <= 240:
            return val
    for pat in (r"BPM[:\s~]*(\d{2,3})", r"(\d{2,3})\s*BPM"):
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            val = int(m.group(1))
            if 35 <= val <= 240:
                return val
    return fallback


def clean_arabic_lyric_lines(lines: list[str]) -> list[str]:
    """Keep pure Arabic lyric lines, removing English editorial notes or commentary."""
    cleaned: list[str] = []
    for raw in lines:
        line = raw.strip().strip('"').strip("“”")
        if not line:
            continue
        # Extract quoted Arabic inside "(Continuation of '...')" / "(Repeat '...')" notes if present, else strip English parens
        m_en_note = re.match(r"^\([A-Za-z\s]+of\s+[\"“]([^\"”]+)[\"”]\)$", line)
        if m_en_note and ARABIC_CHAR_RE.search(m_en_note.group(1)):
            line = m_en_note.group(1).strip()
        else:
            # Remove parenthetical stage notes containing English words
            line = re.sub(r"\([^)]*[A-Za-z]{3,}[^)]*\)", "", line).strip()

        if not line or line.startswith(("- ", "* ", "Dialect:", "Phonetics", "Delivery:", "Style:", "Production", "Translation")):
            continue
        if not ARABIC_CHAR_RE.search(line):
            continue
        arabic_chars = len(ARABIC_CHAR_RE.findall(line))
        latin_chars = len(re.findall(r"[A-Za-z]", line))
        if latin_chars > 0:
            # Strip any stray Latin characters/annotations if line is predominantly Arabic; skip if English prose
            if latin_chars >= arabic_chars:
                continue
            line = re.sub(r"[A-Za-z]+[:\-]?", "", line).strip()

        for sub in re.split(r"\s*[|/]\s*", line):
            sub = sub.strip(" -–—\"“”")
            if sub and ARABIC_CHAR_RE.search(sub):
                cleaned.append(sub)
    return cleaned


def extract_structured_lyrics_from_txt(text: str) -> tuple[str, str]:
    """Extract ACE-Step 1.5 section-tagged lyrics and raw lyrics from a .txt breakdown."""
    block_pattern = re.compile(
        r"\[(\d+:\d+\s*-\s*\d+:\d+)\]\s*([^\n]+)\n(.*?)(?=\n\[\d+:\d+\s*-\s*\d+:\d+\]|\nGlobal Phonetic|\nNegative [Pp]rompt|\n8\.\s*Negative|\Z)",
        re.DOTALL,
    )
    blocks = list(block_pattern.finditer(text))
    structured_parts: list[str] = []
    raw_lines_all: list[str] = []

    if blocks:
        for bm in blocks:
            header = bm.group(2).strip()
            body = bm.group(3)
            tag = map_section_tag(header, body)

            header_quote = re.search(r'["“]([^"”]+)["”]', header)
            sec_lines: list[str] = []
            if header_quote and ARABIC_CHAR_RE.search(header_quote.group(1)):
                sec_lines.extend(clean_arabic_lyric_lines([header_quote.group(1)]))

            lyr_match = re.search(
                r"Lyrics(?:\s*&\s*Phonetic Scripting)?\s*:\s*(.*?)(?=\n(?:Vocal Delivery|Delivery|Style|Production|---)|\Z)",
                body,
                re.DOTALL | re.IGNORECASE,
            )
            if lyr_match and not sec_lines:
                lyr_body = lyr_match.group(1).strip()
                if "[instrumental" not in lyr_body.lower() and "no lyrics" not in lyr_body.lower():
                    sec_lines.extend(clean_arabic_lyric_lines(lyr_body.splitlines()))

            if sec_lines:
                structured_parts.append(f"{tag}\n" + "\n".join(sec_lines))
                raw_lines_all.extend(sec_lines)
            elif any(tag.startswith(p) for p in ("[Intro", "[Instrumental Break", "[Outro")):
                structured_parts.append(tag)

    if raw_lines_all:
        return "\n\n".join(structured_parts), "\n".join(raw_lines_all)

    sec6 = re.search(
        r"(?:###?\s*)?6\.\s*Lyrics[^\n]*\n(.*?)(?=\n(?:###?\s*)?7\.|\n## Global Settings|\Z)",
        text,
        re.DOTALL | re.IGNORECASE,
    )
    if not sec6:
        sec6 = re.search(
            r"^Lyrics\s*:\s*\n(.*?)(?=\n## Global Settings|\n---|\Z)",
            text,
            re.DOTALL | re.MULTILINE,
        )
    if sec6:
        raw_stanzas = re.split(r"\n\s*\n", sec6.group(1).strip())
        stanzas: list[list[str]] = []
        for st in raw_stanzas:
            cl = clean_arabic_lyric_lines(st.splitlines())
            if cl:
                stanzas.append(cl)
        if stanzas:
            parts = ["[Intro]"]
            verse_num = 1
            for idx, st in enumerate(stanzas):
                if idx == 1 and len(stanzas) >= 3 and len(st) <= 4:
                    parts.append("[Chorus]\n" + "\n".join(st))
                else:
                    parts.append(f"[Verse {verse_num}]\n" + "\n".join(st))
                    verse_num += 1
            parts.append("[Outro]")
            raw_joined = "\n\n".join("\n".join(st) for st in stanzas)
            return "\n\n".join(parts), raw_joined

    return "", ""


def format_plain_transcript_as_structured(transcript: str) -> str:
    """Add ACE-Step 1.5 [Intro]/[Verse]/[Chorus]/[Outro] tags to a plain Arabic transcript."""
    lines = clean_arabic_lyric_lines(transcript.splitlines())
    if not lines:
        return ""
    chunk_size = 4
    chunks = [lines[i : i + chunk_size] for i in range(0, len(lines), chunk_size)]
    line_counts: dict[str, int] = {}
    for ln in lines:
        line_counts[norm_ar(ln)] = line_counts.get(norm_ar(ln), 0) + 1

    parts = ["[Intro]"]
    v_idx = 1
    for ch in chunks:
        repeats = sum(1 for ln in ch if line_counts.get(norm_ar(ln), 0) >= 3)
        if repeats >= 2 and len(chunks) > 1:
            parts.append("[Chorus]\n" + "\n".join(ch))
        else:
            parts.append(f"[Verse {v_idx}]\n" + "\n".join(ch))
            v_idx += 1
    parts.append("[Outro]")
    return "\n\n".join(parts)


def extract_english_field(text: str, label_regex: str, max_len: int = 110) -> str:
    """Extract a complete, grammatically clean English clause after a field header."""
    m = re.search(label_regex + r"\s*:\s*([^\n]+)", text, re.IGNORECASE)
    if not m:
        return ""
    raw_val = m.group(1).split("—")[0].split(" - ")[0]
    cleaned = strip_arabic_and_markdown(raw_val)
    # Take first sentence only
    cleaned = cleaned.split(".")[0].strip()
    if len(re.findall(r"[A-Za-z]", cleaned)) < 4:
        return ""
    if len(cleaned) > max_len:
        cut = cleaned[:max_len]
        if "," in cut[35:]:
            cleaned = cut.rsplit(",", 1)[0]
        else:
            cleaned = cut.rsplit(" ", 1)[0]
    # Remove dangling conjunctions/articles or unclosed parens at end
    if cleaned.count("(") > cleaned.count(")"):
        cleaned = cleaned.rsplit("(", 1)[0].strip()
    cleaned = re.sub(r"\b(?:and|or|with|a|an|the|of|in|on|to)$", "", cleaned, flags=re.I).strip(" ,;:-")
    return cleaned


def build_acestep_caption(
    *,
    txt_content: str,
    maqam: str,
    iqa: str,
    bpm: Optional[int],
    gender: str,
    dialect: str,
    era: str,
    ensemble: str,
    vocal_ornament: str,
    artist_ar: str,
    has_lyrics: bool,
) -> tuple[str, str]:
    """Synthesize a pure-English ACE-Step 1.5 studio caption (<490 chars) + genre tags."""
    prof = ARTIST_PROFILES.get(artist_ar, {})
    eff_era = humanize_era(era or prof.get("era", "1970s-1980s"))
    eff_gender = (gender or prof.get("gender", "male")).strip()
    eff_dialect = (dialect or prof.get("dialect", "baghdadi")).replace("_", " ").strip()
    eff_ensemble = (ensemble or prof.get("ensemble", "tarab_orchestra")).strip()

    # Check if Section 7 has an English Technical Lyria Descriptor that fits cleanly and includes vocal info
    desc_m = re.search(
        r"7\.\s*Technical Lyria Descriptor\s*:\s*\n+(.*?)(?=\n\d+\.|\nGlobal Phonetic|\Z)",
        txt_content,
        re.DOTALL | re.IGNORECASE,
    )
    if desc_m and not ARABIC_CHAR_RE.search(desc_m.group(1)):
        s = " ".join(desc_m.group(1).strip().split())
        for name in (
            "Fouad Salem", "Hamid Mansour", "Yas Khidr", "Saadoun Jaber", "Kadim Al Sahir",
            "Kadhem Al-Saher", "Nazem Al-Ghazali", "Salima Murad", "Ilham Al-Madfai",
            "Amal Khdair", "Riyadh Ahmed", "Hussein Nima", "Qahtan Al-Attar", "Zuhoor Hussein",
            "Fadhel Awad", "Hussam Al-Rassam", "Saad Al-Hilli", "Karim Mansour", "Nasim Ouda",
        ):
            s = re.sub(re.escape(name) + r"'s\b", "the vocalist's", s, flags=re.IGNORECASE)
            s = re.sub(re.escape(name), "the lead vocalist", s, flags=re.IGNORECASE)
        has_vocal_mention = bool(re.search(r"vocal|baritone|tenor|soprano|alto|mezzo|contralto|duet|singer|voice", s, re.I))
        if len(s) <= 495 and (not has_lyrics or has_vocal_mention):
            return s, _build_genre_tags(maqam, iqa, eff_gender, eff_dialect, eff_era, eff_ensemble, vocal_ornament, has_lyrics)

    subgenre = extract_english_field(txt_content, r"(?:^|\n)\s*[-*]?\s*Sub-Genre", 60) or "authentic Iraqi Tarab"
    lead_inst = extract_english_field(txt_content, r"(?:^|\n)\s*[-*]?\s*Lead Instruments", 120)
    vocal_sec_m = re.search(r"5\.\s*Vocal.*?(?=\n(?:###?\s*)?6\.|\Z)", txt_content, re.DOTALL | re.IGNORECASE)
    vocal_sec = vocal_sec_m.group(0) if vocal_sec_m else txt_content
    vocal_tex = extract_english_field(vocal_sec, r"(?:^|\n)\s*[-*]?\s*(?:Vocal\s+)?Texture", 85)
    emotion = extract_english_field(vocal_sec, r"(?:^|\n)\s*[-*]?\s*Emotional (?:Mode|Delivery)", 70)

    maqam_phrase = (
        f"in Maqam {maqam.replace('_', ' ').title()} with microtonal Arabic intonation"
        if maqam
        else "with authentic Iraqi maqam microtonal intonation"
    )
    bpm_phrase = f" at {bpm} BPM" if bpm else ""
    iqa_clean = iqa.replace("_", " ") if iqa else "traditional Iraqi"
    rhythm_phrase = f"Driven by a {iqa_clean} percussion groove{bpm_phrase}."

    inst_text = lead_inst or ENSEMBLE_INSTRUMENTS.get(eff_ensemble, ENSEMBLE_INSTRUMENTS["tarab_orchestra"])
    inst_phrase = f"{inst_text}." if re.search(r"\b(is|are|plays|provides|blends|combines)\b", inst_text) else f"Features {inst_text}."

    def _a_or_an(phrase: str) -> str:
        clean = re.sub(r"^(?:a|an|the)\s+", "", phrase.strip(), flags=re.I)
        art = "an" if clean[:1].lower() in "aeiou" else "a"
        return f"{art} {clean}"

    if has_lyrics:
        if vocal_tex:
            v_core = re.sub(r"^(?:a|an|the)\s+", "", vocal_tex.lower().strip())
            if not re.search(r"vocal|baritone|tenor|soprano|alto|mezzo|contralto|voice", v_core):
                v_core = f"{v_core} {eff_gender} vocal"
            vocal_phrase = f"Sung by {_a_or_an(v_core)} in {eff_dialect} Iraqi Arabic with {vocal_ornament or 'tahrir'} ornamentation"
        elif prof.get("vocal_desc"):
            vocal_phrase = f"Features {_a_or_an(prof['vocal_desc'])} in {eff_dialect} Iraqi Arabic"
        else:
            g_word = "male-and-female vocal duet" if "duet" in eff_gender else f"{eff_gender} vocal"
            vocal_phrase = f"Features an emotive {g_word} in {eff_dialect} Iraqi Arabic with {vocal_ornament or 'tahrir'} ornamentation"
        vocal_phrase += f", conveying {emotion.lower()}." if emotion else ", rich in shajan and haneen."
    else:
        vocal_phrase = f"Expressive instrumental phrasing rooted in {eff_dialect} Iraqi heritage and warm analog studio tone."

    caption = f"{eff_era} {subgenre} {maqam_phrase}. {rhythm_phrase} {inst_phrase} {vocal_phrase}"
    caption = re.sub(r"\s+", " ", caption).replace("..", ".").strip()
    if len(caption) > 495:
        caption = caption[:492].rsplit(" ", 1)[0].rstrip(",;:") + "."

    genre_tags = _build_genre_tags(maqam, iqa, eff_gender, eff_dialect, eff_era, eff_ensemble, vocal_ornament, has_lyrics)
    return caption, genre_tags


def _build_genre_tags(
    maqam: str,
    iqa: str,
    gender: str,
    dialect: str,
    era: str,
    ensemble: str,
    vocal_ornament: str,
    has_lyrics: bool,
) -> str:
    tags = ["iraqi music", "middle eastern", "arabic tarab"]
    if maqam:
        tags.append(f"maqam {maqam.replace('_', ' ').lower()}")
        tags.append("microtonal")
    if iqa:
        tags.append(f"{iqa.replace('_', ' ').lower()} rhythm")
    if ensemble:
        tags.append(ensemble.replace("_", " ").lower())
    tags.extend(["oud", "qanun", "nay", "darbuka", "riq"])
    if has_lyrics:
        tags.append(f"{gender.replace('_', ' ')} vocal" if gender else "arabic vocal")
        if dialect:
            tags.append(f"{dialect.replace('_', ' ').lower()} dialect")
        if vocal_ornament:
            tags.append(vocal_ornament.replace("_", " ").lower())
    else:
        tags.append("instrumental")
    if era:
        tags.append(era.lower())
    seen: set[str] = set()
    deduped = [t for t in tags if not (t in seen or seen.add(t))]
    return ", ".join(deduped)


def main() -> None:
    links: list[dict[str, Any]] = json.loads(UPLOADED_JSON.read_text(encoding="utf-8"))

    hf_by_stem: dict[str, dict[str, Any]] = {}
    hf_by_ta: dict[tuple[str, str], dict[str, Any]] = {}
    hf_by_title: dict[str, dict[str, Any]] = {}
    for line in GOLDEN_HF_JSONL.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        ap = rec.get("audio_path") or ""
        if ap:
            hf_by_stem[Path(ap).stem] = rec
        hf_by_ta[(norm_ar(rec.get("title_ar", "")), norm_ar(rec.get("artist_ar", "")))] = rec
        hf_by_title.setdefault(norm_ar(rec.get("title_ar", "")), rec)

    prompts_out: list[dict[str, Any]] = []
    lora_all_audio_samples: list[dict[str, Any]] = []
    lora_vocal_verified_samples: list[dict[str, Any]] = []

    for item in links:
        fn = item["filename"]
        stem = Path(fn).stem
        title_ar = item.get("title_ar", "").strip()
        artist_ar = item.get("artist_ar", "").strip()

        src_file = GENERAL_SONGS_DIR / fn
        txt_content = src_file.read_text(encoding="utf-8", errors="replace") if src_file.is_file() else ""
        if "Master Prompt v4" in txt_content[:200]:
            txt_content = ""

        ias_json_path = next((d / f"{stem}.json" for d in AUDIO_SEARCH_DIRS if (d / f"{stem}.json").is_file()), None)
        ias_data = json.loads(ias_json_path.read_text(encoding="utf-8")) if ias_json_path else {}
        mp3_path = next(
            (d / f"{stem}{ext}" for d in AUDIO_SEARCH_DIRS for ext in (".mp3", ".wav", ".flac") if os.path.lexists(d / f"{stem}{ext}")),
            AUDIO_SEARCH_DIRS[0] / f"{stem}.mp3",
        )
        has_local_mp3 = os.path.lexists(mp3_path)

        hf_rec = (
            hf_by_stem.get(stem)
            or hf_by_ta.get((norm_ar(title_ar), norm_ar(artist_ar)))
            or hf_by_title.get(norm_ar(title_ar))
            or {}
        )
        tags_hdr = parse_tags_line(txt_content)
        prof = ARTIST_PROFILES.get(artist_ar, {})

        maqam = (tags_hdr.get("maqam") or ias_data.get("maqam") or hf_rec.get("maqam") or "").strip()
        iqa = (tags_hdr.get("iqa") or ias_data.get("iqa") or hf_rec.get("rhythm") or "").strip()
        vocal_ornament = (tags_hdr.get("vocal_ornament") or ias_data.get("vocal_ornament") or "tahrir").strip()
        gender = (tags_hdr.get("gender") or ias_data.get("gender") or hf_rec.get("gender") or prof.get("gender") or "male").strip()
        dialect = (tags_hdr.get("dialect") or ias_data.get("dialect") or hf_rec.get("dialect_subregion") or prof.get("dialect") or "gilit_baghdadi").strip()
        era = (tags_hdr.get("era") or ias_data.get("era") or hf_rec.get("era") or prof.get("era") or "1970s-1980s").strip()
        ensemble = (hf_rec.get("ensemble") or prof.get("ensemble") or "tarab_orchestra").strip()

        bpm = extract_bpm(txt_content, fallback=ias_data.get("bpm"))
        timesig = map_timesignature(iqa, txt_content)

        structured_lyrics, raw_lyrics = extract_structured_lyrics_from_txt(txt_content)
        if not raw_lyrics and hf_rec.get("transcript"):
            raw_lyrics = "\n".join(clean_arabic_lyric_lines(hf_rec["transcript"].splitlines()))
            structured_lyrics = format_plain_transcript_as_structured(raw_lyrics)
        elif not raw_lyrics and ias_data.get("lyrics") and "<Full Arabic" not in ias_data.get("lyrics", ""):
            raw_lyrics = "\n".join(clean_arabic_lyric_lines(ias_data["lyrics"].splitlines()))
            structured_lyrics = format_plain_transcript_as_structured(raw_lyrics)

        has_verified_lyrics = bool(raw_lyrics.strip())
        acestep_lyrics = structured_lyrics if has_verified_lyrics else "[Instrumental]"
        language = "ar" if has_verified_lyrics else "unknown"

        dur_raw = ias_data.get("duration_sec") or hf_rec.get("duration_sec") or item.get("duration_sec") or 120
        duration_sec = round(float(dur_raw), 2) if float(dur_raw) > 0 else 120.0
        acestep_duration = int(min(600, max(15, round(duration_sec))))
        runpod_duration = int(min(150, max(30, round(duration_sec))))

        caption, genre_tags = build_acestep_caption(
            txt_content=txt_content,
            maqam=maqam,
            iqa=iqa,
            bpm=bpm,
            gender=gender,
            dialect=dialect,
            era=era,
            ensemble=ensemble,
            vocal_ornament=vocal_ornament,
            artist_ar=artist_ar,
            has_lyrics=has_verified_lyrics,
        )

        prompt_record: dict[str, Any] = {
            "id": stem,
            "title_ar": title_ar,
            "artist_ar": artist_ar,
            "think": True,
            "caption": caption,
            "genre": genre_tags,
            "lyrics": acestep_lyrics,
            "bpm": bpm,
            "keyscale": "",
            "timesignature": timesig,
            "duration": acestep_duration,
            "language": language,
            "lyrics_status": "verified_iraqi_tashkeel" if has_verified_lyrics else "pending_transcription",
            "musicology": {
                "maqam": maqam,
                "iqa": iqa,
                "vocal_ornament": vocal_ornament,
                "gender": gender,
                "dialect": dialect,
                "era": humanize_era(era),
                "ensemble": ensemble,
            },
            "source": {
                "source_group": item.get("source_group", ""),
                "filename": fn,
                "has_local_mp3": has_local_mp3,
                "local_audio_path": str(mp3_path) if has_local_mp3 else None,
                "youtube_url": item.get("youtube_url", ""),
                "youtube_status": item.get("status", ""),
                "youtube_confidence": item.get("confidence", ""),
                "video_title": item.get("video_title", ""),
                "channel": item.get("channel", ""),
                "views": item.get("views", 0),
                "notes": item.get("notes", ""),
            },
            "runpod_payload": {
                "input": {
                    "prompt": caption,
                    "lyrics": acestep_lyrics,
                    "vocal_language": language,
                    "bpm": bpm,
                    "keyscale": "",
                    "timesignature": timesig,
                    "duration": runpod_duration,
                    "thinking": True,
                    "use_cot_caption": False,
                    "use_cot_language": False,
                    "use_cot_metas": False,
                    "lm_temperature": 0.72,
                    "lm_cfg_scale": 2.8,
                    "inference_steps": 8,
                    "audio_format": "mp3",
                    "mp3_bitrate": "192k",
                }
            },
        }
        prompts_out.append(prompt_record)

        if has_local_mp3:
            lora_sample = {
                "id": stem,
                "audio_path": str(mp3_path),
                "filename": mp3_path.name,
                "caption": caption,
                "genre": genre_tags,
                "lyrics": structured_lyrics if has_verified_lyrics else "[Instrumental]",
                "raw_lyrics": raw_lyrics,
                "formatted_lyrics": structured_lyrics,
                "bpm": bpm,
                "keyscale": "",
                "timesignature": timesig,
                "duration": acestep_duration,
                "language": language,
                "is_instrumental": not has_verified_lyrics,
                "custom_tag": "iraqi authentic song",
                "labeled": True,
                "prompt_override": None,
            }
            lora_all_audio_samples.append(lora_sample)
            if has_verified_lyrics:
                lora_vocal_verified_samples.append(lora_sample)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    now_iso = datetime.now(timezone.utc).isoformat()

    out_prompts_path = OUT_DIR / "iraqi_authentic_songs_acestep_1_5_prompts.json"
    out_prompts_path.write_text(json.dumps(prompts_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    out_lora_all_path = OUT_DIR / "iraqi_authentic_songs_acestep_1_5_lora_dataset.json"
    out_lora_all_path.write_text(
        json.dumps(
            {
                "metadata": {
                    "name": f"iraqi_authentic_songs_all_audio_{len(lora_all_audio_samples)}",
                    "custom_tag": "iraqi authentic song",
                    "tag_position": "prepend",
                    "created_at": now_iso,
                    "num_samples": len(lora_all_audio_samples),
                    "all_instrumental": False,
                    "genre_ratio": 25,
                },
                "samples": lora_all_audio_samples,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    out_lora_vocal_path = OUT_DIR / "iraqi_authentic_songs_acestep_1_5_lora_vocal_verified.json"
    out_lora_vocal_path.write_text(
        json.dumps(
            {
                "metadata": {
                    "name": f"iraqi_authentic_songs_vocal_verified_{len(lora_vocal_verified_samples)}",
                    "custom_tag": "iraqi authentic song",
                    "tag_position": "prepend",
                    "created_at": now_iso,
                    "num_samples": len(lora_vocal_verified_samples),
                    "all_instrumental": False,
                    "genre_ratio": 25,
                },
                "samples": lora_vocal_verified_samples,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"Wrote {len(prompts_out)} entries -> {out_prompts_path}")
    print(f"Wrote {len(lora_all_audio_samples)} audio-backed LoRA samples -> {out_lora_all_path}")
    print(f"Wrote {len(lora_vocal_verified_samples)} audio+lyrics verified LoRA samples -> {out_lora_vocal_path}")


if __name__ == "__main__":
    main()
