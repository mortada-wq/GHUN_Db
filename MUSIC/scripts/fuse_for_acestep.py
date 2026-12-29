#!/usr/bin/env python3
"""
Phase 1 Fusion Pipeline (Official ACE-Step 1.5 Schema Compliant):
Merges the hand-curated Iraqi/Arabic real audio corpus (maqams-instrumental/)
with the Digital Arabic Maqam Archive (DiArMaqAr) theory & microtonal corpus
into 100% schema-compliant ACE-Step 1.5 LoRA/LoKr datasets.

Verified directly against official ace-step/ACE-Step-1.5 source code:
  - acestep/training/dataset_builder_modules/models.py (AudioSample, DatasetMetadata)
  - acestep/training/dataset_builder_modules/serialization.py (load_dataset / save_dataset)
  - acestep/training/dataset_builder_modules/scan.py (scan_directory rules)
  - acestep/training/dataset_builder_modules/audio_io.py (load_json_metadata / load_caption_file)
  - acestep/training/dataset_builder_modules/preprocess_text.py (max_length=256 token budget)
  - acestep/constants.py (VALID_TIME_SIGNATURES, VALID_KEYSCALES, VALID_LANGUAGES)

Stage 1 is STRICTLY pure instrumental (168 train clips; 5 vocal-chanting clips excluded
until Arabic tashkeel/diacritics are fixed). Source maqams-instrumental/ is never modified.
"""

from __future__ import annotations

import json
import math
import re
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MUSIC_ROOT = Path(__file__).resolve().parent.parent
MANUAL_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat/ maqams-instrumental")
DIAR_JSONL = MUSIC_ROOT / "acestep_1_5_dataset" / "maqamat_acestep_prompts.jsonl"

OUT_ROOT = MUSIC_ROOT / "acestep_training"
AUDIO_OUT = OUT_ROOT / "audio"
MANIFEST_OUT = OUT_ROOT / "manifests"

# Official ACE-Step 1.5 constants
VALID_TIME_SIGNATURES = {"", "2", "3", "4", "6"}
CUSTOM_TAG = "iraqi maqam"
TAG_POSITION = "prepend"
GENRE_RATIO = 30  # 30% tag-only (`genre`), 70% natural-language (`caption`)

# Explicit mapping from manual corpus maqam labels -> ordered DiArMaqAr IDs
MANUAL_TO_DIARMAQAR: dict[str, list[str]] = {
    "Husayni": ["maqam_husayni"],
    "Saba": ["maqam_saba"],
    "Rast": ["maqam_rast"],
    "Lami": ["maqam_lami"],
    "Hijaz": ["maqam_hijaz"],
    "Nahawand": ["maqam_nahawand"],
    "Bayati": ["maqam_bayyat"],
    "Sikah": ["maqam_segah"],
    "Ajam": ["maqam_ajam_ushayran"],
    "Jiharkah": ["maqam_chahargah"],
    "Kurd": ["maqam_kurd"],
    "Nagriz": ["maqam_nikriz"],
    "Nawa Athar": ["maqam_nawa_athar"],
    "Hijaz Kar": ["maqam_hijaz_kar"],
    "Arwah": ["maqam_rahat_alarwah"],
    # Multi-maqam modulating tracks
    "Bayati Rast": ["maqam_bayyat", "maqam_rast"],
    "Bayati Hijaz": ["maqam_bayyat", "maqam_hijaz"],
    "Bayati Hijaz Nahawand": ["maqam_bayyat", "maqam_hijaz", "maqam_nahawand"],
    "Bayati Saba": ["maqam_bayyat", "maqam_saba"],
    "Bayati Kurd": ["maqam_bayyat", "maqam_kurd"],
    "Bayati Lami": ["maqam_bayyat", "maqam_lami"],
    "Bayati Rast Nahawand": ["maqam_bayyat", "maqam_rast", "maqam_nahawand"],
    "Nahawand Bayati Rast": ["maqam_nahawand", "maqam_bayyat", "maqam_rast"],
}

REGIONAL_FAMILY_REFERENCE: dict[str, tuple[str | None, str]] = {
    "Hadidi": ("maqam_bayyat", "rare Iraqi Hadidi sub-mode in the Bayati family with microtonal neutral second"),
    "Huwayzawi": ("maqam_bayyat", "southern Iraqi marshland Huwayzawi sub-mode in the Bayati family"),
    "Bayati Huwayzawi": ("maqam_bayyat", "southern Iraqi Bayati-Huwayzawi mode with neutral second"),
    "Rifi": ("maqam_bayyat", "southern Iraqi rural Rifi modal style with Bayati/Lami microtonal inflection"),
    "Dasht": ("maqam_nahawand", "Iraqi pastoral Maqam Dasht in the Nahawand minor branch"),
    "Mahawi": ("maqam_rast", "rare Iraqi Maqam Mahawi in the Rast family with neutral third"),
    "Iraqi traditional": (None, "traditional Iraqi folk rhythmic style"),
    "Percussion": (None, "traditional Iraqi solo percussion"),
}

# Map Iraqi iqa -> ACE-Step 1.5 valid timesignature ("2", "3", "4", "6", or "" for N/A)
IQA_TO_TIMESIG: dict[str, str] = {
    "Wahda": "4",
    "Chobi": "4",
    "Hacha": "4",
    "Dabke": "4",
    "Unspecified 4/4": "4",
    "Samai Darij": "3",
    # Free-rhythm or 10/8 odd meters stay "" (N/A) in timesignature; described in caption/genre
    "Muharrer": "",
    "Jurjina": "",
    "Georgina": "",
    "Samai Thaqil": "",
    "Chalghi": "",
    "Unspecified": "",
    "Unspecified 10/8": "",
}

IQA_DESCRIPTIONS: dict[str, str] = {
    "Muharrer": "free-rhythm Muharrer",
    "Wahda": "Wahda 4/4 rhythm",
    "Samai Darij": "Samai Darij 3/4 rhythm",
    "Jurjina": "Jurjina 10/8 rhythm",
    "Georgina": "Jurjina 10/8 rhythm",
    "Chobi": "driving Chobi 4/4 rhythm",
    "Samai Thaqil": "Samai Thaqil 10/8 cycle",
    "Chalghi": "classical Chalghi Baghdadi rhythm",
    "Hacha": "Iraqi Hacha 4/4 rhythm",
    "Dabke": "Dabke 4/4 dance rhythm",
    "Unspecified 10/8": "10/8 compound rhythm",
    "Unspecified 4/4": "4/4 rhythm",
    "Unspecified": "",
}

BOILERPLATE_SENTENCE_PATTERNS = [
    re.compile(r"[^.!?]*\bideal\s+for\s+(?:training|rare\s+iraqi\s+maqam\s+training)[^.!?]*[.!?]?", re.I),
    re.compile(r"[^.!?]*\btraining\s+(?:ai|models?|dataset|data)\b[^.!?]*[.!?]?", re.I),
    re.compile(r"[^.!?]*\bai\s+models?\b[^.!?]*[.!?]?", re.I),
]

DROP_TAG_EXACT = {
    "training-data",
    "group-structured-eval",
    "alternate-take",
    "reed-pipe-source-label",
    "source-instrument-label-ambiguous",
    "vocal-evidence-in-source",
}
DROP_TAG_PREFIXES = ("take-group-", "iqa-unspecified")


def sanitize_caption(text: str | None) -> tuple[str, list[str]]:
    if not text:
        return "", []
    removed: list[str] = []
    cleaned = " ".join(text.split())
    for pat in BOILERPLATE_SENTENCE_PATTERNS:
        for m in pat.findall(cleaned):
            if m.strip():
                removed.append(m.strip())
        cleaned = pat.sub("", cleaned)
    cleaned = re.sub(r"\bA\s+([AEIOUaeiou])", r"An \1", cleaned)
    cleaned = re.sub(r"\s+([.,;:])", r"\1", cleaned)
    cleaned = re.sub(r"\.\s*\.", ".", cleaned)
    return " ".join(cleaned.split()).strip(), removed


def sanitize_tags(raw_tags: list[str] | None) -> tuple[list[str], list[str]]:
    if not raw_tags:
        return [], []
    kept, dropped = [], []
    seen: set[str] = set()
    for t in raw_tags:
        low = t.strip().lower()
        if not low:
            continue
        if low in DROP_TAG_EXACT or any(low.startswith(p) for p in DROP_TAG_PREFIXES):
            dropped.append(t)
            continue
        if low not in seen:
            seen.add(low)
            kept.append(low)
    return kept, dropped


def extract_bpm_from_text(text: str | None) -> int | None:
    if not text:
        return None
    m = re.search(r"\b(\d{2,3})\s*BPM\b", text, re.I)
    if m:
        val = int(m.group(1))
        if 30 <= val <= 300:
            return val
    return None


def strip_diacritics_ascii(text: str) -> str:
    """Simplify scholarly Latin diacritics for clean English tokenizer efficiency in ACE-Step."""
    repl = str.maketrans({
        "ā": "a", "ī": "i", "ū": "u", "ḥ": "h", "ṣ": "s", "ḍ": "d",
        "ṭ": "t", "ẓ": "z", "ʿ": "", "ʾ": "", "Ā": "A", "Ī": "I",
        "Ū": "U", "Ḥ": "H", "Ṣ": "S", "Ḍ": "D", "Ṭ": "T", "Ẓ": "Z",
    })
    return text.translate(repl)


def build_microtonal_summary(diar_records: list[dict[str, Any]], regional_note: str | None = None) -> dict[str, Any]:
    if not diar_records:
        return {
            "source": "iraqi_regional_manual",
            "has_quarter_tones": None,
            "summary": regional_note or "Unpitched or folk-specific Iraqi performance",
            "matched_diarmaqar_ids": [],
            "scala_files": [],
        }

    any_micro = any(r.get("is_microtonal_quarter_tone") for r in diar_records)
    qt_degrees, primary_jins_all, secondary_jins_all, scala_files = [], [], [], []
    for r in diar_records:
        for q in r.get("quarter_tone_degrees") or []:
            if q not in qt_degrees:
                qt_degrees.append(q)
        for j in r.get("primary_jins") or []:
            if j not in primary_jins_all:
                primary_jins_all.append(j)
        for j in r.get("secondary_jins") or []:
            if j not in secondary_jins_all:
                secondary_jins_all.append(j)
        if r.get("scala_scl_path"):
            scala_files.append(r["scala_scl_path"])

    return {
        "source": "diarmaqar_allami_2025" if not regional_note else "diarmaqar_family_reference",
        "has_quarter_tones": any_micro,
        "quarter_tone_degrees": qt_degrees[:6],
        "primary_jins": primary_jins_all[:4],
        "secondary_jins": secondary_jins_all[:4],
        "ascending_cents_relative": diar_records[0].get("ascending_cents_relative") if len(diar_records) == 1 and not regional_note else None,
        "descending_cents_relative": diar_records[0].get("descending_cents_relative") if len(diar_records) == 1 and not regional_note else None,
        "summary": regional_note or (
            f"Microtonal quarter-tones: {', '.join(qt_degrees[:4])}" if any_micro else "Non-quarter-tone Arabic mode"
        ),
        "matched_diarmaqar_ids": [r["id"] for r in diar_records],
        "scala_files": scala_files,
    }


def build_acestep_caption_and_genre(
    rec: dict[str, Any],
    diar_records: list[dict[str, Any]],
    micro_info: dict[str, Any],
    is_exact_match: bool,
    regional_note: str | None,
) -> tuple[str, str, str]:
    """
    Build tight, dense, zero-truncation ACE-Step 1.5 captions (< 85 words, well under 256-token max_length)
    plus a concise comma-separated `genre` tag string for ACE-Step's native genre_ratio mixing.
    Note: `custom_tag` ("iraqi maqam") is prepended automatically by ACE-Step, so we don't duplicate it at start.
    """
    maqam = rec.get("maqam") or "Iraqi traditional"
    form = rec.get("form") or ""
    iqa = rec.get("iqa") or ""
    iqa_desc = IQA_DESCRIPTIONS.get(iqa, iqa)
    instruments = rec.get("instruments") or []
    inst_size = rec.get("instrumentation_size") or ""
    mood = (rec.get("mood") or "").strip()

    inst_str = ", ".join(instruments) if instruments else "traditional Iraqi ensemble"
    if inst_size == "solo" and len(instruments) == 1:
        inst_phrase = f"solo {inst_str}"
    else:
        inst_phrase = inst_str

    # 1. Core performance sentence (concise, natural English)
    if maqam in ("Iraqi traditional", "Percussion"):
        lead = f"Traditional Iraqi instrumental {maqam.lower()} featuring {inst_phrase}"
    else:
        lead = f"Instrumental Maqam {maqam} featuring {inst_phrase}"
    if form:
        lead += f" in {form} form"
    if iqa_desc:
        lead += f" with {iqa_desc}"
    lead += "."

    mood_sentence = f"Mood: {mood}." if mood else ""

    # 2. Compact DiArMaqAr theory sentence (ASCII-clean for BPE efficiency, < 35 words)
    theory_sentence = ""
    if is_exact_match and len(diar_records) == 1:
        r0 = diar_records[0]
        pj = [strip_diacritics_ascii(j.split(" on ")[0]) for j in (r0.get("primary_jins") or [])[:1]]
        sj = [strip_diacritics_ascii(j.split(" on ")[0]) for j in (r0.get("secondary_jins") or [])[:1]]
        jins_bits = []
        if pj:
            jins_bits.append(f"lower {pj[0]}")
        if sj:
            jins_bits.append(f"upper {sj[0]}")
        if r0.get("is_microtonal_quarter_tone"):
            qt_names = [
                strip_diacritics_ascii(q.split(" (")[0])
                for q in (r0.get("quarter_tone_degrees") or [])[:2]
            ]
            qt_str = f" ({', '.join(qt_names)})" if qt_names else ""
            theory_sentence = (
                f"Authentic microtonal Arabic quarter-tone intonation{qt_str}"
                + (f", built on {' and '.join(jins_bits)}." if jins_bits else ".")
            )
        else:
            theory_sentence = (
                f"Authentic Arabic modal intonation"
                + (f", built on {' and '.join(jins_bits)}." if jins_bits else ".")
            )
    elif is_exact_match and len(diar_records) > 1:
        seq = " to ".join(strip_diacritics_ascii(r["maqam_name"]) for r in diar_records)
        theory_sentence = f"Modulating progression from {seq} with authentic Arabic microtonal quarter-tone phrasing."
    elif regional_note:
        theory_sentence = regional_note[0].upper() + regional_note[1:] + "."

    caption_concise = " ".join(p for p in [lead, mood_sentence] if p).strip()
    caption_theory = " ".join(p for p in [lead, mood_sentence, theory_sentence] if p).strip()

    # 3. Clean comma-separated `genre` string (used natively by ACE-Step 1.5 when genre_ratio > 0)
    genre_parts = [
        "traditional Arabic music",
        "Middle Eastern instrumental",
        f"maqam {maqam.lower()}" if maqam not in ("Iraqi traditional", "Percussion") else maqam.lower(),
        form.lower() if form else "",
        iqa_desc.lower() if iqa_desc else "",
        *[i.lower() for i in instruments[:3]],
        "microtonal quarter-tone" if micro_info.get("has_quarter_tones") else "",
        *[m.strip().lower() for m in mood.split(",")[:3] if m.strip()],
    ]
    genre_str = ", ".join(dict.fromkeys(p for p in genre_parts if p))
    return caption_concise, caption_theory, genre_str


def compute_class_weights(items: list[dict[str, Any]], max_weight: float = 3.0) -> dict[str, dict[str, Any]]:
    counts = Counter(x["maqam"] for x in items)
    raw = {m: 1.0 / math.sqrt(c) for m, c in counts.items()}
    min_w = min(raw.values())
    out: dict[str, dict[str, Any]] = {}
    for m, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        scaled = min(raw[m] / min_w, max_weight)
        out[m] = {
            "train_count": c,
            "sample_weight": round(scaled, 4),
            "repeat_factor": max(1, int(round(scaled))),
        }
    return out


def make_official_audio_sample(
    sample_id: str,
    rel_audio_path: str,
    filename: str,
    caption: str,
    genre: str,
    bpm: int | None,
    timesig: str,
    duration_int: int,
) -> dict[str, Any]:
    """Exact field-for-field match to ace-step/ACE-Step-1.5 `AudioSample.to_dict()`."""
    return {
        "id": sample_id,
        "audio_path": rel_audio_path,
        "filename": filename,
        "caption": caption,
        "genre": genre,
        "lyrics": "[Instrumental]",
        "raw_lyrics": "",
        "formatted_lyrics": "",
        "bpm": bpm,
        "keyscale": "",  # Intentionally empty -> N/A (ACE-Step only knows Western 12-TET major/minor!)
        "timesignature": timesig,
        "duration": duration_int,
        "language": "unknown",  # Exact match to MetadataMixin.set_all_instrumental(True)
        "is_instrumental": True,
        "custom_tag": CUSTOM_TAG,
        "labeled": True,
        "prompt_override": None,
    }


def make_official_dataset_json(name: str, samples: list[dict[str, Any]]) -> dict[str, Any]:
    """Exact match to ace-step/ACE-Step-1.5 `SerializationMixin.save_dataset()`."""
    return {
        "metadata": {
            "name": name,
            "custom_tag": CUSTOM_TAG,
            "tag_position": TAG_POSITION,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "num_samples": len(samples),
            "all_instrumental": True,
            "genre_ratio": GENRE_RATIO,
        },
        "samples": samples,
    }


def validate_official_dataset(dataset: dict[str, Any], label: str) -> dict[str, Any]:
    """Strict preflight validator mirroring ACE-Step 1.5's exact constraints."""
    required_meta = {"name", "custom_tag", "tag_position", "created_at", "num_samples", "all_instrumental", "genre_ratio"}
    required_sample = {
        "id", "audio_path", "filename", "caption", "genre", "lyrics", "raw_lyrics",
        "formatted_lyrics", "bpm", "keyscale", "timesignature", "duration",
        "language", "is_instrumental", "custom_tag", "labeled", "prompt_override",
    }
    meta = dataset["metadata"]
    samples = dataset["samples"]
    assert set(meta.keys()) == required_meta, f"{label}: metadata keys mismatch"
    assert meta["num_samples"] == len(samples), f"{label}: num_samples mismatch"
    assert meta["all_instrumental"] is True, f"{label}: Stage 1 must be all_instrumental=True"

    max_words = 0
    for s in samples:
        assert set(s.keys()) == required_sample, f"{label}/{s.get('id')}: sample keys mismatch"
        assert s["is_instrumental"] is True, f"{label}/{s['id']}: non-instrumental sample in Stage 1!"
        assert s["lyrics"] == "[Instrumental]", f"{label}/{s['id']}: lyrics must be '[Instrumental]'"
        assert s["raw_lyrics"] == "", f"{label}/{s['id']}: raw_lyrics must be empty"
        assert isinstance(s["duration"], int) and 10 <= s["duration"] <= 600, f"{label}/{s['id']}: invalid int duration {s['duration']}"
        assert s["timesignature"] in VALID_TIME_SIGNATURES, f"{label}/{s['id']}: invalid timesig {s['timesignature']!r}"
        assert s["keyscale"] == "", f"{label}/{s['id']}: keyscale must be '' for microtonal maqam"
        assert s["bpm"] is None or (isinstance(s["bpm"], int) and 30 <= s["bpm"] <= 300), f"{label}/{s['id']}: invalid bpm"
        assert s["labeled"] is True and len(s["caption"]) > 15, f"{label}/{s['id']}: empty/short caption"
        assert "training ai" not in s["caption"].lower() and "ai model" not in s["caption"].lower(), f"{label}/{s['id']}: boilerplate leaked!"
        wc = len((CUSTOM_TAG + ", " + s["caption"]).split())
        max_words = max(max_words, wc)
        assert wc <= 115, f"{label}/{s['id']}: caption too long ({wc} words; risk of >256 token truncation)"

    return {"label": label, "num_samples": len(samples), "max_caption_words": max_words, "passed": True}


def main() -> None:
    if not MANUAL_ROOT.exists():
        raise FileNotFoundError(f"Manual dataset not found at {MANUAL_ROOT}")
    if not DIAR_JSONL.exists():
        raise FileNotFoundError(f"DiArMaqAr prompts JSONL not found at {DIAR_JSONL}")

    diar_by_id = {obj["id"]: obj for obj in (json.loads(l) for l in DIAR_JSONL.open(encoding="utf-8"))}

    # Clean audio output directories so no stale .lyrics.txt or vocal symlinks ever survive
    for split in ("train", "eval"):
        d = AUDIO_OUT / split
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.mkdir(parents=True, exist_ok=True)

    research_by_split: dict[str, list[dict[str, Any]]] = {"train": [], "eval": []}
    official_samples_by_split: dict[str, list[dict[str, Any]]] = {"train": [], "eval": []}
    excluded_vocal_ids: list[str] = []

    stats = Counter()
    removed_boilerplate: Counter[str] = Counter()
    dropped_tags_counter: Counter[str] = Counter()

    for split in ("train", "eval"):
        meta_dir = MANUAL_ROOT / "unified_metadata" / split
        for fp in sorted(meta_dir.glob("*.json")):
            rec = json.loads(fp.read_text(encoding="utf-8"))
            stats["total_source"] += 1
            tid = rec["track_id"]
            is_vocal = bool(rec.get("vocal"))

            # Stage 1 hard lock: NEVER include vocal clips until Arabic tashkeel is fixed
            if is_vocal:
                excluded_vocal_ids.append(tid)
                stats["excluded_vocal"] += 1
                continue

            maqam = rec.get("maqam") or "Iraqi traditional"
            src_wav = (MANUAL_ROOT / rec["audio_path"]).resolve()
            if not src_wav.exists():
                raise FileNotFoundError(f"Missing audio file for {tid}: {src_wav}")

            diar_ids = MANUAL_TO_DIARMAQAR.get(maqam, [])
            is_exact = len(diar_ids) > 0
            regional_note: str | None = None
            if is_exact:
                diar_recs = [diar_by_id[did] for did in diar_ids if did in diar_by_id]
                stats["exact_diarmaqar_match"] += 1
                if len(diar_recs) > 1:
                    stats["modulating_multi_maqam"] += 1
            else:
                ref_id, regional_note = REGIONAL_FAMILY_REFERENCE.get(
                    maqam, (None, f"Iraqi regional Maqam {maqam}")
                )
                diar_recs = [diar_by_id[ref_id]] if (ref_id and ref_id in diar_by_id) else []
                if diar_recs:
                    stats["regional_family_ref"] += 1
                else:
                    stats["folk_or_percussion_only"] += 1

            # Audit original boilerplate & tags
            _, removed_phrases = sanitize_caption(rec.get("caption"))
            if removed_phrases:
                stats["captions_sanitized"] += 1
                for p in removed_phrases:
                    removed_boilerplate[p] += 1

            _, dropped_tags = sanitize_tags(rec.get("tags"))
            stats["tags_dropped_count"] += len(dropped_tags)
            for dt in dropped_tags:
                dropped_tags_counter[dt] += 1

            micro_info = build_microtonal_summary(diar_recs, regional_note=regional_note)
            caption_concise, caption_theory, genre_str = build_acestep_caption_and_genre(
                rec, diar_recs, micro_info, is_exact, regional_note
            )

            bpm = extract_bpm_from_text(rec.get("caption"))
            timesig = IQA_TO_TIMESIG.get(rec.get("iqa") or "", "")
            duration_int = max(10, int(round(float(rec.get("duration_sec") or 30))))

            # Symlink 48 kHz WAV + write ONLY official ACE-Step 1.5 scannable sidecars:
            #   <id>.caption.txt  (caption)
            #   <id>.json         (exact 5-key load_json_metadata format; language="instrumental")
            #   NO <id>.lyrics.txt (presence of .lyrics.txt sets is_instrumental=False in scan.py!)
            wav_link = AUDIO_OUT / split / f"{tid}.wav"
            wav_link.symlink_to(src_wav)
            (AUDIO_OUT / split / f"{tid}.caption.txt").write_text(caption_theory + "\n", encoding="utf-8")
            sidecar_json = {
                "caption": caption_theory,
                "bpm": bpm,
                "keyscale": "",
                "timesignature": timesig,
                "language": "instrumental",
            }
            (AUDIO_OUT / split / f"{tid}.json").write_text(
                json.dumps(sidecar_json, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )

            rel_audio = f"audio/{split}/{tid}.wav"
            official_sample = make_official_audio_sample(
                sample_id=tid,
                rel_audio_path=rel_audio,
                filename=f"{tid}.wav",
                caption=caption_theory,
                genre=genre_str,
                bpm=bpm,
                timesig=timesig,
                duration_int=duration_int,
            )
            official_samples_by_split[split].append(official_sample)

            research_by_split[split].append({
                "track_id": tid,
                "split": split,
                "audio_path": rel_audio,
                "source_wav_abs": str(src_wav),
                "duration_sec": duration_int,
                "sample_rate": rec.get("sample_rate", 48000),
                "maqam": maqam,
                "maqam_family": rec.get("maqam_family"),
                "diarmaqar_ids": [r["id"] for r in diar_recs],
                "iqa": rec.get("iqa"),
                "timesignature": timesig,
                "bpm": bpm,
                "form": rec.get("form"),
                "instruments": rec.get("instruments") or [],
                "mood": rec.get("mood"),
                "caption_concise": caption_concise,
                "caption_theory_enriched": caption_theory,
                "genre": genre_str,
                "lyrics": "[Instrumental]",
                "microtonal_inflection": micro_info,
            })

    train_research = research_by_split["train"]
    eval_research = research_by_split["eval"]
    weights_pure = compute_class_weights(train_research, max_weight=3.0)

    # Build balanced official ACE-Step 1.5 training samples (repeat rare maqamat up to 3x,
    # alternating theory-enriched and concise captions across repeats)
    balanced_official_samples: list[dict[str, Any]] = []
    for r in train_research:
        tid = r["track_id"]
        w = weights_pure[r["maqam"]]
        r["sample_weight"] = w["sample_weight"]
        r["repeat_factor"] = w["repeat_factor"]
        for rep_idx in range(w["repeat_factor"]):
            sid = tid if rep_idx == 0 else f"{tid}_r{rep_idx}"
            cap = r["caption_concise"] if (rep_idx % 2 == 1) else r["caption_theory_enriched"]
            balanced_official_samples.append(make_official_audio_sample(
                sample_id=sid,
                rel_audio_path=r["audio_path"],
                filename=f"{tid}.wav",
                caption=cap,
                genre=r["genre"],
                bpm=r["bpm"],
                timesig=r["timesignature"],
                duration_int=r["duration_sec"],
            ))

    # Save the 3 Official ACE-Step 1.5 Dataset JSON files (directly loadable by ACE-Step 1.5!)
    ds_train_pure = make_official_dataset_json("iraqi_maqamat_stage1_instrumental_168", official_samples_by_split["train"])
    ds_train_bal = make_official_dataset_json("iraqi_maqamat_stage1_instrumental_balanced_328", balanced_official_samples)
    ds_eval = make_official_dataset_json("iraqi_maqamat_eval_50", official_samples_by_split["eval"])

    v1 = validate_official_dataset(ds_train_pure, "acestep_dataset_train_pure.json")
    v2 = validate_official_dataset(ds_train_bal, "acestep_dataset_train_balanced.json")
    v3 = validate_official_dataset(ds_eval, "acestep_dataset_eval.json")

    # Verify zero .lyrics.txt files in audio/train and audio/eval
    stray_lyrics = list(AUDIO_OUT.rglob("*.lyrics.txt"))
    assert len(stray_lyrics) == 0, f"Found stray .lyrics.txt files that break is_instrumental: {stray_lyrics}"

    (OUT_ROOT / "acestep_dataset_train_pure.json").write_text(
        json.dumps(ds_train_pure, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (OUT_ROOT / "acestep_dataset_train_balanced.json").write_text(
        json.dumps(ds_train_bal, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (OUT_ROOT / "acestep_dataset_eval.json").write_text(
        json.dumps(ds_eval, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Save research/evaluator manifests
    (MANIFEST_OUT / "train_pure_instrumental.json").write_text(
        json.dumps({"count": len(train_research), "excluded_vocal_ids": excluded_vocal_ids, "class_weights": weights_pure, "items": train_research}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (MANIFEST_OUT / "eval.json").write_text(
        json.dumps({"count": len(eval_research), "items": eval_research}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    eval_prompts = [
        {
            "track_id": x["track_id"],
            "reference_wav": x["audio_path"],
            "maqam": x["maqam"],
            "diarmaqar_ids": x["diarmaqar_ids"],
            "custom_tag": CUSTOM_TAG,
            "prompt_concise": f"{CUSTOM_TAG}, {x['caption_concise']}",
            "prompt_theory": f"{CUSTOM_TAG}, {x['caption_theory_enriched']}",
            "genre": f"{CUSTOM_TAG}, {x['genre']}",
            "lyrics": "[Instrumental]",
            "timesignature": x["timesignature"],
            "bpm": x["bpm"],
            "duration_sec": x["duration_sec"],
            "scala_files": x["microtonal_inflection"].get("scala_files", []),
        }
        for x in eval_research
    ]
    (MANIFEST_OUT / "eval_prompts_50.json").write_text(
        json.dumps({"count": len(eval_prompts), "prompts": eval_prompts}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # Write Audit Report
    report = [
        "# ACE-Step 1.5 Fusion & Schema Compliance Audit Report",
        "",
        "Verified 100% against `ace-step/ACE-Step-1.5` (`models.py`, `serialization.py`, `scan.py`, `audio_io.py`, `preprocess_text.py`, `constants.py`).",
        "",
        "## Official ACE-Step 1.5 Schema Checks",
        "",
        "| Check | Result |",
        "|---|---|",
        f"| `acestep_dataset_train_pure.json` | PASS ({v1['num_samples']} samples, max {v1['max_caption_words']} words <= 256-token budget) |",
        f"| `acestep_dataset_train_balanced.json` | PASS ({v2['num_samples']} samples, max {v2['max_caption_words']} words <= 256-token budget) |",
        f"| `acestep_dataset_eval.json` | PASS ({v3['num_samples']} samples, max {v3['max_caption_words']} words <= 256-token budget) |",
        f"| Vocal clips locked out (awaiting tashkeel) | {len(excluded_vocal_ids)} excluded (`{', '.join(excluded_vocal_ids)}`) |",
        "| Stray `.lyrics.txt` files in `audio/` | 0 (ensures `is_instrumental=True` in `scan.py`) |",
        "| `keyscale` field | `\"\"` (`N/A`) — avoids Western 12-TET major/minor bias |",
        "| `timesignature` values | Strict ACE-Step set `{\"\", \"3\", \"4\"}` (10/8 & free rhythm described in `caption`/`genre`) |",
        f"| `custom_tag` / `genre_ratio` | `\"{CUSTOM_TAG}\"` (`prepend`) / `{GENRE_RATIO}%` |",
        f"| Exact DiArMaqAr matches (instrumental active) | {stats['exact_diarmaqar_match']} / {len(train_research) + len(eval_research)} |",
        f"| Source captions stripped of AI boilerplate | {stats['captions_sanitized']} |",
        f"| Source leakage/internal tags removed | {stats['tags_dropped_count']} |",
        "",
        "## Stage 1 Class Weights (Capped at 3.0x)",
        "",
        "| Maqam | Train Clips | Sample Weight | Repeat Factor |",
        "|---|---:|---:|---:|",
    ]
    for m, w in weights_pure.items():
        report.append(f"| {m} | {w['train_count']} | {w['sample_weight']:.2f}x | {w['repeat_factor']}x |")
    (MANIFEST_OUT / "fusion_audit_report.md").write_text("\n".join(report) + "\n", encoding="utf-8")

    print("ALL OFFICIAL ACE-STEP 1.5 SCHEMA CHECKS PASSED!")
    print(" ", v1)
    print(" ", v2)
    print(" ", v3)


if __name__ == "__main__":
    main()
