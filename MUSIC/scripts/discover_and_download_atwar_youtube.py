#!/usr/bin/env python3
"""
Search YouTube for authentic human recordings of missing Iraqi Atwar Rifiyya & rare Maqamat,
apply strict anti-lecture / anti-karaoke / anti-AI / keyword-verification filters,
deduplicate against all existing YouTube video IDs in the workspace, and save a verified download plan.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

MQ_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat")
OUT_PLAN = Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch/atwar_maqamat_yt_plan.json")

REJECT_WORDS = [
    "شرح", "تعليم", "درس", "دروس", "محاضرة", "ندوة", "لقاء", "مقابلة", "وثائقي",
    "تقرير", "برنامج", "حلقة", "كاريوكي", "karaoke", "remix", "ريمكس", "dj ",
    "ذكاء اصطناعي", "ai cover", "حالات واتس", "ستوري", "تصميمي", "بدون موسيقى",
    "تعلم عزف", "نوتة", "تطبيق",
]

# Category definitions:
# (class_id, family, display_name_en, display_name_ar, register, target_tracks, required_title_keywords, search_queries)
CATEGORIES: list[dict[str, Any]] = [
    {
        "class_id": "tawr_subbi",
        "family": "atwar_rifi",
        "display_en": "Tawr Subbi",
        "display_ar": "طور الصبي",
        "register": "iraqi_ammiyya",
        "target_tracks": 10,
        "must_match_any": ["صبي", "الصبي", "subbi", "sabi"],
        "queries": [
            "ytsearch8:طور الصبي داخل حسن",
            "ytsearch8:طور الصبي حضيري ابو عزيز",
            "ytsearch8:طور الصبي سلمان المنكوب",
            "ytsearch8:طور الصبي جبار ونس",
            "ytsearch8:طور الصبي عبد الامير الطويرجاوي",
            "ytsearch8:ابوذية طور الصبي",
        ],
    },
    {
        "class_id": "tawr_anisi",
        "family": "atwar_rifi",
        "display_en": "Tawr Anisi",
        "display_ar": "طور العنيسي",
        "register": "iraqi_ammiyya",
        "target_tracks": 10,
        "must_match_any": ["عنيسي", "العنيسي", "anisi"],
        "queries": [
            "ytsearch8:طور العنيسي داخل حسن",
            "ytsearch8:طور العنيسي ناصر حكيم",
            "ytsearch8:ابوذية طور العنيسي",
            "ytsearch8:طور العنيسي ريف عراقي",
            "ytsearch8:طور العنيسي سيد فالح",
        ],
    },
    {
        "class_id": "tawr_ghafili",
        "family": "atwar_rifi",
        "display_en": "Tawr Ghafili",
        "display_ar": "طور الغافلي",
        "register": "iraqi_ammiyya",
        "target_tracks": 10,
        "must_match_any": ["غافلي", "الغافلي", "ghafili"],
        "queries": [
            "ytsearch8:طور الغافلي داخل حسن",
            "ytsearch8:ابوذية طور الغافلي",
            "ytsearch8:طور الغافلي شهيد كريم",
            "ytsearch8:طور الغافلي ريف عراقي",
            "ytsearch8:طور الغافلي عبادي العماري",
        ],
    },
    {
        "class_id": "tawr_majrawi",
        "family": "atwar_rifi",
        "display_en": "Tawr Majrawi",
        "display_ar": "طور المجراوي",
        "register": "iraqi_ammiyya",
        "target_tracks": 10,
        "must_match_any": ["مجراوي", "المجراوي", "majrawi"],
        "queries": [
            "ytsearch8:طور المجراوي مسعود العمارتلي",
            "ytsearch8:طور المجراوي سلمان المنكوب",
            "ytsearch8:ابوذية طور المجراوي",
            "ytsearch8:طور المجراوي ريف عراقي",
        ],
    },
    {
        "class_id": "tawr_hayyawi",
        "family": "atwar_rifi",
        "display_en": "Tawr Hayyawi",
        "display_ar": "طور الحياوي",
        "register": "iraqi_ammiyya",
        "target_tracks": 10,
        "must_match_any": ["حياوي", "الحياوي", "hayyawi"],
        "queries": [
            "ytsearch8:طور الحياوي داخل حسن",
            "ytsearch8:ابوذية طور الحياوي",
            "ytsearch8:طور الحياوي عبد الامير الطويرجاوي",
            "ytsearch8:طور الحياوي ريف عراقي",
        ],
    },
    {
        "class_id": "tawr_shatrawi",
        "family": "atwar_rifi",
        "display_en": "Tawr Shatrawi",
        "display_ar": "طور الشطراوي",
        "register": "iraqi_ammiyya",
        "target_tracks": 9,
        "must_match_any": ["شطراوي", "الشطراوي", "shatrawi"],
        "queries": [
            "ytsearch8:طور الشطراوي حضيري ابو عزيز",
            "ytsearch8:طور الشطراوي داخل حسن",
            "ytsearch8:طور الشطراوي حسين نعمة",
            "ytsearch8:ابوذية طور الشطراوي",
        ],
    },
    {
        "class_id": "tawr_muhamadawi",
        "family": "atwar_rifi",
        "display_en": "Tawr Muhamadawi",
        "display_ar": "طور المحمداوي",
        "register": "iraqi_ammiyya",
        "target_tracks": 8,
        "must_match_any": ["محمداوي", "المحمداوي", "محاوي", "muhammadawi", "muhamadawi"],
        "queries": [
            "ytsearch8:طور المحمداوي سلمان المنكوب",
            "ytsearch8:طور المحمداوي يوسف عمر",
            "ytsearch8:طور المحمداوي سيد محمد",
            "ytsearch8:طور المحمداوي رياض احمد",
        ],
    },
    {
        "class_id": "tawr_mustatil",
        "family": "atwar_rifi",
        "display_en": "Tawr Mustatil",
        "display_ar": "طور المستطيل",
        "register": "iraqi_ammiyya",
        "target_tracks": 8,
        "must_match_any": ["مستطيل", "المستطيل", "mustatil"],
        "queries": [
            "ytsearch8:طور المستطيل داخل حسن",
            "ytsearch8:طور المستطيل حضيري ابو عزيز",
            "ytsearch8:ابوذية طور المستطيل",
            "ytsearch8:طور المستطيل ريف عراقي",
        ],
    },
    {
        "class_id": "tawr_bahrani_khashaba",
        "family": "atwar_rifi",
        "display_en": "Tawr Bahrani & Basrawi Khashaba",
        "display_ar": "طور البحراني والخشابة البصراوية",
        "register": "iraqi_ammiyya",
        "target_tracks": 9,
        "must_match_any": ["بحراني", "البحراني", "خشابة", "خشابه", "بصراوي", "khashaba"],
        "queries": [
            "ytsearch8:خشابة بصراوية اصيلة",
            "ytsearch8:طور البحراني البصري",
            "ytsearch8:فرج وهاب خشابة",
            "ytsearch8:جواد وادي خشابة",
        ],
    },
    {
        "class_id": "tawr_lami_rifi",
        "family": "atwar_rifi",
        "display_en": "Tawr Lami Rifi",
        "display_ar": "طور اللامي الريفي",
        "register": "iraqi_ammiyya",
        "target_tracks": 8,
        "must_match_any": ["لامي", "اللامي", "lami"],
        "queries": [
            "ytsearch8:طور اللامي حضيري ابو عزيز",
            "ytsearch8:طور اللامي داخل حسن",
            "ytsearch8:ابوذية طور اللامي رياض احمد",
            "ytsearch8:ابوذية لامي ريف عراقي",
        ],
    },
    {
        "class_id": "tawr_huwayzawi",
        "family": "atwar_rifi",
        "display_en": "Tawr Huwayzawi",
        "display_ar": "طور الحويزاوي",
        "register": "iraqi_ammiyya",
        "target_tracks": 8,
        "must_match_any": ["حويزاوي", "الحويزاوي", "huwayzawi"],
        "queries": [
            "ytsearch8:طور الحويزاوي عباس جيجان",
            "ytsearch8:طور الحويزاوي داخل حسن",
            "ytsearch8:ابوذية طور الحويزاوي",
            "ytsearch8:مقام الحويزاوي يوسف عمر",
        ],
    },
    {
        "class_id": "nayil_suwayhli_hajaj",
        "family": "atwar_rifi",
        "display_en": "Iraqi Nayil, Suwayhli & Tawr Hajaj",
        "display_ar": "النايل والسويحلي وطور الحجاج",
        "register": "iraqi_ammiyya",
        "target_tracks": 8,
        "must_match_any": ["سويحلي", "السويحلي", "نايل", "النايل", "حجاج", "الحجاج", "عتابة عراقية", "ركباني"],
        "queries": [
            "ytsearch8:طور السويحلي العراقي",
            "ytsearch8:غناء النايل العراقي حضيري ابو عزيز",
            "ytsearch8:طور الحجاج ريف عراقي",
            "ytsearch8:طور الركباني داخل حسن",
        ],
    },
    # Under-represented Classical Iraqi Maqamat to equalize against Rast & Bayati:
    {
        "class_id": "maqam_segah_huzam",
        "family": "classical_maqam",
        "display_en": "Maqam Segah & Huzam",
        "display_ar": "مقام السيكاه والحزام",
        "register": "fusha_maqam",
        "target_tracks": 8,
        "must_match_any": ["سيكاه", "سيگاه", "السيكاه", "حزام", "الحزام", "اوشار", "الأوشار", "segah", "sikah"],
        "queries": [
            "ytsearch8:مقام السيكاه محمد القبانجي",
            "ytsearch8:مقام السيكاه يوسف عمر",
            "ytsearch8:مقام السيكاه حامد السعدي",
            "ytsearch8:مقام الاوشار العراقي يوسف عمر",
        ],
    },
    {
        "class_id": "maqam_saba",
        "family": "classical_maqam",
        "display_en": "Maqam Saba",
        "display_ar": "مقام الصبا العراقي",
        "register": "fusha_maqam",
        "target_tracks": 7,
        "must_match_any": ["صبا", "الصبا", "saba"],
        "queries": [
            "ytsearch8:مقام الصبا محمد القبانجي",
            "ytsearch8:مقام الصبا يوسف عمر",
            "ytsearch8:مقام الصبا حامد السعدي",
            "ytsearch8:مقام الصبا ناظم الغزالي",
        ],
    },
    {
        "class_id": "maqam_husayni_awj",
        "family": "classical_maqam",
        "display_en": "Maqam Husayni & Awj",
        "display_ar": "مقام الحسيني والأوج",
        "register": "fusha_maqam",
        "target_tracks": 7,
        "must_match_any": ["حسيني", "الحسيني", "اوج", "الأوج", "الاوج", "husayni", "awj"],
        "queries": [
            "ytsearch8:مقام الحسيني محمد القبانجي",
            "ytsearch8:مقام الحسيني حامد السعدي",
            "ytsearch8:مقام الاوج يوسف عمر",
            "ytsearch8:مقام الاوج محمد القبانجي",
        ],
    },
    {
        "class_id": "maqam_ibrahimi_hadidi",
        "family": "classical_maqam",
        "display_en": "Maqam Ibrahimi & Hadidi",
        "display_ar": "مقام الإبراهيمي والحديدي",
        "register": "fusha_maqam",
        "target_tracks": 7,
        "must_match_any": ["ابراهيمي", "الابراهيمي", "الإبراهيمي", "حديدي", "الحديدي"],
        "queries": [
            "ytsearch8:مقام الابراهيمي يوسف عمر",
            "ytsearch8:مقام الابراهيمي حامد السعدي",
            "ytsearch8:مقام الحديدي محمد القبانجي",
            "ytsearch8:مقام الحديدي يوسف عمر",
        ],
    },
    {
        "class_id": "maqam_bahirzawi_mukhalif",
        "family": "classical_maqam",
        "display_en": "Maqam Bahirzawi & Mukhalif",
        "display_ar": "مقام البهيرزاوي والمخالف",
        "register": "fusha_maqam",
        "target_tracks": 6,
        "must_match_any": ["بهيرزاوي", "البهيرزاوي", "مخالف", "المخالف"],
        "queries": [
            "ytsearch8:مقام البهيرزاوي يوسف عمر",
            "ytsearch8:مقام البهيرزاوي حامد السعدي",
            "ytsearch8:مقام المخالف يوسف عمر",
            "ytsearch8:مقام المخالف حامد السعدي",
        ],
    },
    {
        "class_id": "maqam_nawa_ajam_jiharkah",
        "family": "classical_maqam",
        "display_en": "Maqam Nawa, Ajam & Jiharkah",
        "display_ar": "مقام النوى والعجم والجهاركاه",
        "register": "fusha_maqam",
        "target_tracks": 7,
        "must_match_any": ["نوى", "النوى", "عجم", "العجم", "جهاركاه", "الجهاركاه", "طاهر", "الطاهر"],
        "queries": [
            "ytsearch8:مقام النوى محمد القبانجي",
            "ytsearch8:مقام العجم يوسف عمر",
            "ytsearch8:مقام الجهاركاه محمد القبانجي",
            "ytsearch8:مقام الطاهر يوسف عمر",
        ],
    },
]


def collect_existing_video_ids() -> set[str]:
    vids: set[str] = set()
    id_re = re.compile(r"\[([A-Za-z0-9_-]{11})\]|(?:v=|youtu\.be/)([A-Za-z0-9_-]{11})")
    for sub in ["maqams-vocal", "iraqi-songs", "MUSIC/acestep_1_5_dataset"]:
        sp = MQ_ROOT / sub
        if not sp.exists():
            continue
        for fn in os.listdir(sp):
            for m in id_re.finditer(fn):
                vids.add(m.group(1) or m.group(2))
    # Also check maqams-vocal/*.md youtube_url
    for md in (MQ_ROOT / "maqams-vocal").glob("*.md"):
        try:
            txt = md.read_text(encoding="utf-8", errors="ignore")
            for m in id_re.finditer(txt):
                vids.add(m.group(1) or m.group(2))
        except Exception:
            pass
    return vids


def run_query(q: str) -> list[dict[str, Any]]:
    try:
        r = subprocess.run(
            ["/opt/homebrew/bin/yt-dlp", q, "--flat-playlist", "--dump-single-json", "--no-warnings"],
            capture_output=True, text=True, timeout=25,
        )
        if r.returncode == 0 and r.stdout:
            return json.loads(r.stdout).get("entries", []) or []
    except Exception:
        pass
    return []


def main() -> None:
    seen_ids = collect_existing_video_ids()
    print(f"Indexed {len(seen_ids)} existing YouTube IDs in workspace to prevent duplicates.")

    all_queries = [(cat["class_id"], q) for cat in CATEGORIES for q in cat["queries"]]
    print(f"Running {len(all_queries)} targeted archival YouTube searches across {len(CATEGORIES)} classes...")

    with ThreadPoolExecutor(max_workers=10) as ex:
        raw_results = list(ex.map(lambda cq: (cq[0], cq[1], run_query(cq[1])), all_queries))

    by_class_raw: dict[str, list[dict[str, Any]]] = {c["class_id"]: [] for c in CATEGORIES}
    for cid, q, entries in raw_results:
        for e in entries:
            by_class_raw[cid].append({**e, "_query": q})

    selected_by_class: dict[str, list[dict[str, Any]]] = {}
    total_selected = 0

    for cat in CATEGORIES:
        cid = cat["class_id"]
        must_kws = [k.lower() for k in cat["must_match_any"]]
        chosen: list[dict[str, Any]] = []
        seen_titles: set[str] = set()

        for e in by_class_raw[cid]:
            if len(chosen) >= cat["target_tracks"]:
                break
            vid = e.get("id") or ""
            if len(vid) != 11 or vid in seen_ids:
                continue
            title = (e.get("title") or "").strip()
            t_low = title.lower()
            dur = float(e.get("duration") or 0)
            # Filter duration: between 45s and 2400s (40 min; exclude 2-hour radio mixes or <45s shorts)
            if not (45 <= dur <= 2400):
                continue
            if any(bad in t_low for bad in REJECT_WORDS):
                continue
            # Also reject solo instrumental taqsims when sourcing vocal Atwar/Maqamat
            if any(inst_w in t_low for inst_w in ["تقسيم", "عزف منفرد", "taqsim", "solo oud", "solo santur"]):
                continue
            if not any(kw in t_low for kw in must_kws):
                continue
            norm_t = re.sub(r"\W+", "", t_low)[:32]
            if norm_t in seen_titles:
                continue

            seen_ids.add(vid)
            seen_titles.add(norm_t)
            chosen.append({
                "video_id": vid,
                "youtube_url": f"https://www.youtube.com/watch?v={vid}",
                "title": title,
                "channel": e.get("channel") or e.get("uploader") or "",
                "duration_sec": dur,
                "query": e["_query"],
                "class_id": cid,
                "family": cat["family"],
                "display_en": cat["display_en"],
                "display_ar": cat["display_ar"],
                "register": cat["register"],
            })

        selected_by_class[cid] = chosen
        total_selected += len(chosen)
        print(f"  {cid:26s} ({cat['display_ar']}): found {len(chosen)}/{cat['target_tracks']} human tracks")

    OUT_PLAN.write_text(
        json.dumps({"total_selected": total_selected, "by_class": selected_by_class}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"\nTOTAL VERIFIED YOUTUBE CANDIDATES: {total_selected} -> {OUT_PLAN}")


if __name__ == "__main__":
    main()
