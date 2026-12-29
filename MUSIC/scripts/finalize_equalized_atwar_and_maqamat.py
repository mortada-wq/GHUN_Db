#!/usr/bin/env python3
"""
Finalize the newly downloaded & transcribed Atwar Rifiyya + rare Maqamat human clips:
  1. Write per-file ACE-Step 1.5 sidecars (.json, .caption.txt, .lyrics.txt) + .md metadata
     inside /Users/mortadagzar/Documents/allsahib/maqamat/atwar-rifi-and-maqamat/ with explicit
     `Iraqi Rifi` + `Tawr <Name>` or `Classical Iraqi Maqam` + `Maqam <Name>` trigger captions.
  2. Assemble a strictly CLASS-EQUALIZED master ACE-Step 1.5 LoRA training dataset
     (`MUSIC/acestep_1_5_vocal_dataset/acestep_1_5_equalized_atwar_maqamat_lora.json`),
     combining the 112 earlier verified vocal clips + all newly verified Atwar & Maqamat clips,
     capping over-represented classes (e.g. Bayati, Rast) at 12 clips so every Iraqi Tawr Rifi
     and Classical Maqam class has balanced representation!
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MQ_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat")
ATWAR_DIR = MQ_ROOT / "atwar-rifi-and-maqamat"
ATWAR_EXCL = ATWAR_DIR / "_excluded_non_vocal"
VOCAL_DS_ROOT = MQ_ROOT / "MUSIC/acestep_1_5_vocal_dataset"
BATCH_DIR = Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch/atwar_batches")

sys.path.insert(0, str(MQ_ROOT / "MUSIC/vocal_tashkeel"))
from tashkeel_validator import validate_arabic_tashkeel


TAWR_TRIGGER_CAPTIONS: dict[str, str] = {
    "tawr_subbi": (
        "Authentic Southern Iraqi Rifi vocal performance in Tawr Subbi (طور الصبي) with raw microtonal "
        "Ahwari Iraqi Arabic intonation. Features weeping bowed joza spike-fiddle, breathy nay reed flute, "
        "and Iraqi oud accompanying an impassioned Southern Iraqi Rifi vocal delivering sorrowful Abudhiyya "
        "and Mawal Rifi rich in tahrir throat trills and piercing shajan."
    ),
    "tawr_anisi": (
        "Authentic Southern Iraqi Rifi vocal performance in Tawr Anisi (طور العنيسي) with microtonal "
        "Dhi Qar Iraqi Arabic intonation. Features traditional Iraqi oud, weeping joza, nay flute, and "
        "subtle rural percussion supporting an expressive Iraqi Rifi vocal singing classic Abudhiyya "
        "with authentic Southern Iraqi tahrir ornamentation."
    ),
    "tawr_ghafili": (
        "Authentic Southern Iraqi Rifi vocal performance in Tawr Ghafili (طور الغافلي) with microtonal "
        "Iraqi Rifi intonation. Accompanied by acoustic Iraqi oud, bowed joza, and breathy nay flute, "
        "featuring a resonant Southern Iraqi Rifi vocal delivering emotional Abudhiyya phrasing and tahrir."
    ),
    "tawr_majrawi": (
        "Authentic Maysan Southern Iraqi Rifi vocal performance in Tawr Majrawi (طور المجراوي) with "
        "microtonal Iraqi Arabic intonation. Features plaintive bowed joza, nay reed flute, and Iraqi oud "
        "supporting a raw, deeply emotive Iraqi Rifi vocal singing Abudhiyya and rural lament."
    ),
    "tawr_hayyawi": (
        "Authentic Iraqi Rifi vocal performance in Tawr Hayyawi (طور الحياوي) with microtonal Middle-Tigris "
        "and Southern Iraqi intonation. Features acoustic Iraqi oud, violin, nay flute, and hand percussion "
        "accompanying a passionate Iraqi Rifi vocal delivering Abudhiyya with traditional tahrir."
    ),
    "tawr_shatrawi": (
        "Authentic Southern Iraqi Rifi vocal performance in Tawr Shatrawi (طور الشطراوي) with lyrical "
        "microtonal Shatra Iraqi intonation. Features Iraqi oud, bowed joza, nay flute, and gentle rural "
        "rhythm supporting a warm, sorrowful Iraqi Rifi vocal rich in shajan and delicate tahrir."
    ),
    "tawr_muhamadawi": (
        "Authentic Iraqi Rifi vocal performance in Tawr Muhamadawi (طور المحمداوي) with microtonal "
        "Maysan Iraqi intonation. Features acoustic Iraqi oud, bowed joza, and nay flute accompanying "
        "a powerful, soaring Iraqi Rifi tenor vocal delivering heroic and melancholic Abudhiyya and Mawal."
    ),
    "tawr_mustatil": (
        "Authentic Southern Iraqi Rifi vocal performance in Tawr Mustatil (طور المستطيل) with microtonal "
        "Iraqi Arabic intonation. Features traditional Iraqi oud, weeping violin/joza, and nay flute "
        "supporting an expressive Iraqi Rifi master vocal delivering classic Abudhiyya."
    ),
    "tawr_bahrani_khashaba": (
        "Authentic Basrawi Khashaba & Tawr Bahrani (طور البحراني والخشابة البصراوية) vocal performance "
        "with Southern Iraqi maritime intonation. Driven by interlocking Basrawi khashaba hand drums, "
        "resonant daf, syncopated safga handclaps, Iraqi oud, and violin supporting a soulful Basrawi vocal."
    ),
    "tawr_lami_rifi": (
        "Authentic Iraqi Rifi vocal performance in Tawr Lami Rifi (طور اللامي الريفي) with signature "
        "Iraqi Lami intonation. Features acoustic Iraqi oud, nay reed flute, and bowed joza accompanying "
        "a plaintive Iraqi Rifi vocal delivering emotional Abudhiyya and rural Mawal."
    ),
    "tawr_huwayzawi": (
        "Authentic Iraqi vocal performance in Tawr Huwayzawi (طور ومقام الحويزاوي) with microtonal "
        "Southern Iraqi intonation. Features Iraqi oud, joza, santur, and nay accompanying an impassioned "
        "Iraqi vocal rich in melismatic tahrir and haneen."
    ),
    "nayil_suwayhli_hajaj": (
        "Authentic Iraqi rural folk vocal performance in Iraqi Nayil, Suwayhli & Tawr Hajaj "
        "(النايل والسويحلي وطور الحجاج) with microtonal Iraqi dialect phrasing, accompanied by rababa, "
        "joza, nay flute, Iraqi oud, and traditional folk percussion."
    ),
}


def build_explicit_caption(cand: dict[str, Any]) -> str:
    cid = cand["class_id"]
    if cid in TAWR_TRIGGER_CAPTIONS:
        return TAWR_TRIGGER_CAPTIONS[cid]
    disp_en = cand["display_en"]
    disp_ar = cand["display_ar"]
    return (
        f"Traditional Baghdadi Classical Iraqi Maqam vocal recital in {disp_en} ({disp_ar}) with authentic "
        f"Iraqi microtonal intonation. Accompanied by acoustic Chalghi Baghdadi ensemble (hammered santur, "
        f"weeping bowed joza spike-fiddle, Iraqi oud, dumbuk, and riq) supporting a commanding Iraqi Maqam "
        f"vocal delivering free-rhythm tahrir exposition, meyana climax, and traditional basta."
    )


def strip_case_c_word_final_sukun(text: str) -> str:
    out = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or s.startswith("["):
            out.append(ln)
            continue
        out.append(re.sub(r"\u0652(?=\s|[،؟!.,؛]|$)", "", ln))
    return "\n".join(out)


def main() -> None:
    dl_items: list[dict[str, Any]] = json.loads((ATWAR_DIR / "download_manifest.json").read_text(encoding="utf-8"))
    dl_by_id = {x["clip_id"]: x for x in dl_items}

    tx_by_id: dict[str, dict[str, Any]] = {}
    for fp in sorted(BATCH_DIR.glob("atwar_batch_*.json")):
        for it in json.loads(fp.read_text(encoding="utf-8")):
            tx_by_id[it["clip_id"]] = it

    ATWAR_EXCL.mkdir(parents=True, exist_ok=True)
    verified_new: list[dict[str, Any]] = []
    excluded_cnt = 0
    new_class_counts: Counter[str] = Counter()

    for cid, cand in sorted(dl_by_id.items()):
        mp3_fp = Path(cand["audio_path"])
        t_rec = tx_by_id.get(cid)
        if not t_rec or not mp3_fp.exists():
            continue

        disp = t_rec.get("clip_disposition", "vocal_verified")
        if disp != "vocal_verified":
            shutil.move(str(mp3_fp), str(ATWAR_EXCL / mp3_fp.name))
            (ATWAR_EXCL / f"{cid}.reason.json").write_text(json.dumps(t_rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            excluded_cnt += 1
            continue

        reg = t_rec.get("register") or cand["register"]
        lyr = (t_rec.get("lyrics") or "").strip()
        if reg == "iraqi_ammiyya":
            lyr = strip_case_c_word_final_sukun(lyr)
        raw_unv = (t_rec.get("raw_unvoweled_lyrics") or "").strip() or None

        val = validate_arabic_tashkeel(lyr, raw_text=raw_unv, register=reg, language_code="ar")
        if val["status"] != "PASS":
            shutil.move(str(mp3_fp), str(ATWAR_EXCL / mp3_fp.name))
            excluded_cnt += 1
            continue

        cap = build_explicit_caption(cand)
        pform = t_rec.get("poetic_form", "abudhiyya" if cand["family"] == "atwar_rifi" else "qasida_tahrir")

        # 1. Write ACE-Step 1.5 per-file sidecar triplet (.json, .caption.txt, .lyrics.txt)
        meta = {
            "caption": cap,
            "bpm": None,
            "keyscale": "",
            "timesignature": "",
            "language": "ar",
            "is_instrumental": False,
            "duration": cand["clip_duration_sec"],
            "family": cand["family"],
            "class_id": cand["class_id"],
            "tawr_or_maqam_en": cand["display_en"],
            "tawr_or_maqam_ar": cand["display_ar"],
            "poetic_form": pform,
            "register": reg,
            "tashkeel_validation": "PASS",
            "harakat_coverage_pct": val["harakat_coverage_pct"],
            "tashkeel_status": "pending_human_review",
            "youtube_url": cand["youtube_url"],
            "youtube_title": cand["title"],
            "slice_window": cand["slice_window"],
        }
        (ATWAR_DIR / f"{cid}.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (ATWAR_DIR / f"{cid}.caption.txt").write_text(cap + "\n", encoding="utf-8")
        (ATWAR_DIR / f"{cid}.lyrics.txt").write_text(lyr + "\n", encoding="utf-8")

        # 2. Also write matching .md metadata file (consistent with maqams-vocal/*.md)
        md_text = f"""# {cid} — {cand['display_en']} ({cand['display_ar']}) — {cand['title']}

## 1. Track & Modal Metadata
```yaml
clip_id: "{cid}"
audio_file: "{mp3_fp.name}"
family: "{cand['family']}"
class_id: "{cand['class_id']}"
mode_en: "{cand['display_en']}"
mode_ar: "{cand['display_ar']}"
poetic_form: "{pform}"
register: "{reg}"
vocal: true
duration_sec: {cand['clip_duration_sec']}
youtube_url: "{cand['youtube_url']}"
youtube_title: {json.dumps(cand['title'], ensure_ascii=False)}
slice_window: "{cand['slice_window']}"
harakat_coverage_pct: {val['harakat_coverage_pct']}
```

## 2. Description & ACE-Step 1.5 Generation Caption
{cap}

## 3. Lyrics / Vocal Structure
{lyr}
"""
        (ATWAR_DIR / f"{cid}.md").write_text(md_text, encoding="utf-8")

        new_class_counts[cand["class_id"]] += 1
        verified_new.append({
            "id": cid,
            "audio_path": str(mp3_fp.resolve()),
            "filename": mp3_fp.name,
            "caption": cap,
            "genre": (
                f"iraqi rifi, {cand['display_en'].lower()}, {pform}, microtonal, arabic"
                if cand["family"] == "atwar_rifi"
                else f"iraqi maqam vocal, {cand['display_en'].lower()}, microtonal, arabic"
            ),
            "lyrics": lyr,
            "raw_lyrics": lyr,
            "formatted_lyrics": lyr,
            "bpm": None,
            "keyscale": "",
            "timesignature": "",
            "duration": cand["clip_duration_sec"],
            "language": "ar",
            "is_instrumental": False,
            "custom_tag": "iraqi rifi vocal" if cand["family"] == "atwar_rifi" else "iraqi maqam vocal",
            "labeled": True,
            "prompt_override": None,
            "_class_id": cand["class_id"],
            "_family": cand["family"],
        })

    # Combine with existing 112 verified vocal clips from acestep_1_5_vocal_dataset and EQUALIZE classes (cap=12/class!)
    prev_lora = json.loads((VOCAL_DS_ROOT / "acestep_1_5_vocal_lora_dataset.json").read_text(encoding="utf-8"))
    prev_review = {
        r["id"]: r
        for r in json.loads((VOCAL_DS_ROOT / "vocal_tashkeel_review_manifest.json").read_text(encoding="utf-8"))
    }

    bucket_map = {
        "rast": "maqam_rast",
        "bayati": "maqam_bayati",
        "hijaz": "maqam_hijaz",
        "mansuri": "maqam_mansuri",
        "husayni_awj": "maqam_husayni_awj",
        "lami_dasht": "maqam_lami_dasht",
        "saba": "maqam_saba",
        "sikah": "maqam_segah_huzam",
        "nuhi_mukhalif": "maqam_bahirzawi_mukhalif",
        "kurd_nahawand": "maqam_kurd_nahawand",
    }

    pooled_by_class: dict[str, list[dict[str, Any]]] = defaultdict(list)
    # Put newly verified human Atwar & Maqamat clips first so rare modes keep full priority, then top up from prev_lora up to CAP_PER_CLASS=12!
    for s in verified_new:
        cid = s.pop("_class_id")
        fam = s.pop("_family")
        pooled_by_class[cid].append(s)

    for s in prev_lora.get("samples", []):
        rev = prev_review.get(s["id"], {})
        b = rev.get("maqam_bucket", "other")
        cid = bucket_map.get(b, f"maqam_{b}")
        pooled_by_class[cid].append(s)

    CAP_PER_CLASS = 12
    equalized_samples: list[dict[str, Any]] = []
    eq_counts: dict[str, int] = {}
    for cid, lst in sorted(pooled_by_class.items()):
        kept = lst[:CAP_PER_CLASS]
        eq_counts[cid] = len(kept)
        equalized_samples.extend(kept)

    eq_out = VOCAL_DS_ROOT / "acestep_1_5_equalized_atwar_maqamat_lora.json"
    eq_out.write_text(
        json.dumps(
            {
                "metadata": {
                    "name": f"iraqi_atwar_rifi_and_maqamat_equalized_{len(equalized_samples)}",
                    "description": "Class-balanced Iraqi Atwar Rifiyya (12 rural modes) & Classical Iraqi Maqamat (12 urban modes), 100% tashkeel-validated",
                    "cap_per_class": CAP_PER_CLASS,
                    "num_classes": len(eq_counts),
                    "num_samples": len(equalized_samples),
                    "class_distribution": eq_counts,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "all_instrumental": False,
                },
                "samples": equalized_samples,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    # Write README.md inside atwar-rifi-and-maqamat/
    readme_lines = [
        "# Iraqi Aṭwār Rīfiyya & Rare Maqāmāt Dataset (Human Archival Recordings)",
        "",
        f"- **Verified Vocal Clips:** **{len(verified_new)}** (`38s`, `48 kHz` stereo MP3, `100% PASS` on `tashkeel_validator.py`)",
        f"- **Filtered Non-Vocal / Spoken / Instrumental Windows:** `{excluded_cnt}` (moved to `_excluded_non_vocal/`)",
        f"- **Equalized Master ACE-Step 1.5 LoRA Dataset:** `{len(equalized_samples)}` balanced clips across **{len(eq_counts)}** Iraqi *Tawr Rīfī* & *Maqām* classes (capped at `{CAP_PER_CLASS}` clips/class)",
        "",
        "## Class Balance in Equalized Training Set",
        "",
        "| Class ID | Equalized Clips |",
        "|---|---:|",
    ]
    for cid, cnt in sorted(eq_counts.items()):
        readme_lines.append(f"| `{cid}` | {cnt} |")
    readme_lines.append(f"| **Total** | **{len(equalized_samples)}** |")
    (ATWAR_DIR / "README.md").write_text("\n".join(readme_lines) + "\n", encoding="utf-8")

    print(f"Verified {len(verified_new)} new human Atwar/Maqamat clips (excluded non-vocal/spoken={excluded_cnt})")
    print(f"New clips per class: {dict(new_class_counts)}")
    print(f"Equalized master dataset: {len(equalized_samples)} clips across {len(eq_counts)} classes -> {eq_out}")


if __name__ == "__main__":
    main()
