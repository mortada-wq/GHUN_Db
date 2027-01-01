#!/usr/bin/env python3
"""
Scan 'the extra 6 hrs maqam/mp3/' (or a directory passed as arg 1) and generate
a paired .md metadata file with the exact same basename for every .mp3/.wav file,
matching the maqams-instrumental/ 4-section YAML + musicological format.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

MAQAM_INFO = {
    "Hijaz Kar Kurd": ("Hijaz_family", ["Dramatic", "Deep", "Expressive", "Refined"], "Maqam Hijaz Kar Kurd blends the mystery of Hijaz with the lyrical melancholy of Kurd."),
    "Hijaz Kar": ("Hijaz_family", ["Mystical", "Dramatic", "Expressive", "Ornate"], "Maqam Hijaz Kar extends the Hijaz tetrachord with heightened ornamental drama."),
    "Saba Zamzam": ("Saba_family", ["Mournful", "Intense", "Deep", "Melancholic"], "Maqam Saba Zamzam is a deeply sorrowful variant of Saba with intense emotional weight."),
    "Nawa Athar": ("Nawa_Athar_family", ["Intense", "Dramatic", "Mysterious", "Deep"], "Maqam Nawa Athar features two augmented seconds creating a dramatic, haunting atmosphere."),
    "Bayati": ("Bayati_family", ["Longing", "Warm", "Melancholic", "Earthy"], "Maqam Bayati is the warm, microtonal foundation of Iraqi and Arabic music, rich with Haneen."),
    "Rast": ("Rast_family", ["Noble", "Majestic", "Balanced", "Classical"], "Maqam Rast is the proud, balanced backbone of classical Arabic and Iraqi music."),
    "Nahawand": ("Nahawand_family", ["Emotional", "Lyrical", "Romantic", "Expressive"], "Maqam Nahawand delivers lyrical warmth and deep emotional expression."),
    "Hijaz": ("Hijaz_family", ["Mystical", "Yearning", "Desert", "Soulful"], "Maqam Hijaz is defined by its augmented second, evoking spirituality and deep yearning."),
    "Kurd": ("Kurd_family", ["Introspective", "Tender", "Melancholic", "Lyrical"], "Maqam Kurd offers a smooth, intimate minor-inflected color for tender expression."),
    "Saba": ("Saba_family", ["Mournful", "Sorrowful", "Intense", "Deep"], "Maqam Saba is the most sorrowful and emotionally charged maqam in Iraqi and Arabic music."),
    "Ajam": ("Ajam_family", ["Bright", "Uplifting", "Joyful", "Festive"], "Maqam Ajam sits on a bright major-like scale, ideal for joyful and festive Iraqi music."),
    "Lami": ("Kurd_family", ["Nostalgic", "Iraqi", "Wistful", "Deep"], "Maqam Lami is a signature Iraqi maqam with a poignant, floating melodic contour."),
    "Sikah": ("Sikah_family", ["Contemplative", "Traditional", "Warm", "Refined"], "Maqam Sikah (Segah) centers on the distinctive three-quarter-tone degree."),
    "Dasht": ("Bayati_family", ["Pastoral", "Nostalgic", "Soulful", "Iraqi"], "Maqam Dasht is a beloved Iraqi maqam evoking pastoral nostalgia and heartfelt Baghdadi expression."),
    "Mukhalif": ("Sikah_family", ["Ancient", "Deep", "Iraqi", "Classical"], "Maqam Mukhalif is a quintessential Baghdadi Iraqi maqam with deep archival gravity."),
    "Mansouri": ("Sikah_family", ["Dignified", "Iraqi", "Classical", "Expressive"], "Maqam Mansouri is a classic Iraqi maqam treasured in the Baghdadi Chalghi tradition."),
    "Ibrahim": ("Bayati_family", ["Intense", "Iraqi", "Classical", "Deep"], "Maqam Ibrahimi is a demanding, deeply expressive classical Iraqi maqam."),
    "Nawa": ("Rast_family", ["Balanced", "Classical", "Warm", "Resonant"], "Maqam Nawa brings classical poise and warm resonance rooted in the upper Rast register."),
    "Banjgah": ("Rast_family", ["Ornate", "Classical", "Majestic", "Expressive"], "Maqam Banjgah (Panjgah) is an ornate Baghdadi branch of the Rast family."),
    "Qazaz": ("Bayati_family", ["Traditional", "Iraqi", "Expressive", "Classical"], "Maqam Qazaz is a cherished classical Baghdadi maqam in the Chalghi repertoire."),
    "Orfa": ("Bayati_family", ["Historical", "Iraqi", "Melancholic", "Classical"], "Maqam Orfa (Urfa) is a storied Iraqi maqam known for poignant, refined modal phrasing."),
    "Husseini": ("Bayati_family", ["Dignified", "Melancholic", "Classical", "Deep"], "Maqam Husseini elevates the Bayati scale with dignified, expressive upper-register phrasing."),
    "Tahir": ("Bayati_family", ["Pure", "Classical", "Iraqi", "Balanced"], "Maqam Tahir is a refined classical Baghdadi maqam with clear, balanced modal motion."),
    "Mahur": ("Rast_family", ["Regal", "Bright", "Classical", "Majestic"], "Maqam Mahur combines bright major-like radiance with regal classical Iraqi phrasing."),
    "Hakimi": ("Sikah_family", ["Soulful", "Iraqi", "Traditional", "Classical"], "Maqam Hakimi is a classic Iraqi branch of the Sikah family, rich in Baghdadi ornament."),
}

def probe_audio(path: Path) -> tuple[float, int, int]:
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", "-show_format", str(path)],
            text=True, timeout=15
        )
        info = json.loads(out)
        dur = round(float(info.get("format", {}).get("duration", 0.0)), 2)
        sr, ch = 48000, 2
        for s in info.get("streams", []):
            if s.get("codec_type") == "audio":
                sr = int(s.get("sample_rate", 48000))
                ch = int(s.get("channels", 2))
                break
        return dur, sr, ch
    except Exception:
        return 0.0, 48000, 2

def detect_maqam(name: str) -> str:
    t = name.lower()
    for m in sorted(MAQAM_INFO.keys(), key=len, reverse=True):
        if re.search(rf"\b{re.escape(m.lower())}\b", t):
            return m
    if "bayat" in t:
        return "Bayati"
    if "segah" in t or "sikah" in t:
        return "Sikah"
    if "ibrahim" in t:
        return "Ibrahim"
    if "urfa" in t or "orfa" in t:
        return "Orfa"
    return "Rast"

def detect_instruments(name: str) -> tuple[list[str], str, str]:
    t = name.lower()
    found = []
    mapping = [
        ("Oud", ["oud"]),
        ("Joza", ["joza"]),
        ("Santur", ["santur"]),
        ("Qanun", ["qanun", "kanun"]),
        ("Ney", ["ney", "nay"]),
        ("Violin", ["violin", "strings"]),
        ("Rabab", ["rabab", "rababa"]),
        ("Riqq", ["riqq"]),
        ("Daf", ["daf", "duff"]),
        ("Tabl", ["tabl", "percussion"]),
        ("Khashaba", ["khashaba", "khishba"]),
    ]
    for label, keys in mapping:
        if any(k in t for k in keys):
            found.append(label)
    if any(k in t for k in ["chalghi", "takht", "ensemble", "chobi"]):
        if not found:
            found = ["Takht Ensemble"]
        return found, found[0].lower().replace(" ", "_"), "ensemble"
    if not found:
        return ["Oud"], "oud", "solo"
    size = "solo" if len(found) == 1 else ("duet" if len(found) == 2 else "ensemble")
    return found, found[0].lower().replace(" ", "_"), size

def detect_iqa_and_form(name: str) -> tuple[str, str, str]:
    t = name.lower()
    if "jurjina" in t or "10-8" in t:
        return "Jurjina", "Jurjina (10/8)", "Classical"
    if "wahda" in t:
        return "Wahda", "Wahda (4/4)", "Classical"
    if "masmoudi" in t:
        return "Masmoudi", "Masmoudi (8/4)", "Classical"
    if "chobi" in t:
        return "Chobi", "Chobi (4/4 folk)", "Folk"
    if "basta" in t:
        return "Wahda", "Basta / Wahda", "Basta"
    if "chalghi" in t:
        return "Jurjina", "Chalghi Baghdadi", "Chalghi"
    return "Muharrer", "Mursal (free)", "Taqsim"

def main():
    mp3_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "mp3"
    if not mp3_dir.exists():
        print(f"Folder not found: {mp3_dir}")
        sys.exit(1)

    audio_files = sorted(
        [p for p in mp3_dir.iterdir() if p.is_file() and p.suffix.lower() in {".mp3", ".wav", ".flac", ".m4a"}]
    )
    if not audio_files:
        print(f"No audio files found in {mp3_dir}")
        sys.exit(0)

    for idx, audio_path in enumerate(audio_files, 1):
        stem = audio_path.stem
        md_path = audio_path.with_suffix(".md")
        dur, sr, ch = probe_audio(audio_path)
        maqam = detect_maqam(stem)
        family, moods, maqam_desc = MAQAM_INFO.get(maqam, MAQAM_INFO["Rast"])
        instruments, lead_inst, size = detect_instruments(stem)
        iqa, iqa_orig, form = detect_iqa_and_form(stem)

        tid_match = re.match(r"^(\d+)", stem)
        tid = tid_match.group(1) if tid_match else f"{idx:03d}"

        mid = max(15.0, round(dur / 2.0, 2)) if dur > 0 else 15.0
        w_start = round(max(0.0, mid - 15.0), 2)
        w_end = round(min(dur, w_start + 30.0), 2) if dur > 0 else 30.0

        inst_yaml = "\n".join(f'  - "{i}"' for i in instruments)
        mood_yaml = "\n".join(f'  - "{m}"' for m in moods)
        tags = [
            maqam.lower().replace(" ", "-"),
            lead_inst,
            form.lower(),
            moods[0].lower(),
            "instrumental",
            "vocal-free",
            "generated",
            "iraqi-music",
            "maqam",
            "training-data",
            f"iqa-{iqa.lower()}",
        ]
        tags_yaml = "\n".join(f'  - "{t}"' for t in tags)

        md = f"""# {tid} — {stem}

## 1. Acoustic & Musicological Metadata
```yaml
track_id: "{tid}"
audio_file: "{audio_path.name}"
maqam: "{maqam}"
maqam_family: "{family}"
iqa: "{iqa}"
iqa_original: "{iqa_orig}"
form: "{form}"
instruments:
{inst_yaml}
lead_instrument: "{lead_inst}"
instrumentation_size: "{size}"
tempo_feel: "Moderate"
mood:
{mood_yaml}
region: "Iraq — classical maqam tradition"
iraqi_relevance: "high"
vocal: false
split: "train"
sample_rate_hz: {sr}
channels: {ch}
full_duration_sec: {dur}
normalized_30s_window_sec: [{w_start}, {w_end}]
tags:
{tags_yaml}
```

## 2. Modal & Rhythmic Context
- **Maqam ({maqam})**: {maqam_desc}
- **Iqa' ({iqa})**: {iqa_orig}.
- **Style**: Iraqi instrumental {form.lower()} ({size}) featuring {', '.join(instruments)}.
- **Recording Notes**: Generated vocal-free Iraqi maqam instrumental track (`{audio_path.name}`).

## 3. Description & Caption
{stem}. An instrumental Maqam {maqam} performance featuring {', '.join(instruments)}. Character: {moods[0].lower()}, {moods[1].lower()}. Vocal-free Iraqi maqam recording suitable for AI music model training.

## 4. Training Notes
Use for: {maqam.lower()} maqam training, {lead_inst} timbre recognition, {form.lower()} phrasing, Iraqi instrumental audio modeling.
"""
        md_path.write_text(md, encoding="utf-8")
        print(f"Created: {md_path.name}")

    print(f"\nDone! Created {len(audio_files)} paired .md files in {mp3_dir}")

if __name__ == "__main__":
    main()
