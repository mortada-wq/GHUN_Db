# DiArMaqAr Microtonal Audio & Metadata Dataset (`maqam_dataset`)

Automated microtonal audio (`.wav`) and structured musicological metadata (`.json`) dataset generated from the **Digital Arabic Maqām Archive ([DiArMaqAr](https://digitalarabicmaqamarchive.net))** for **Ghun** research and evaluation.

---

## 1. License & Attribution Notice (Important)

> **License:** [Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (`CC BY-NC-SA 4.0`)](https://creativecommons.org/licenses/by-nc-sa/4.0/)  
> **Credit:** Developed by **Dr. Khyam Allami** and **Ibrahim El Khansa**, **Music Intelligence Lab**, **American University of Beirut** (2024–2026).  
> **Commercial Use Warning:** Obtain explicit written permission from DiArMaqAr / Music Intelligence Lab before incorporating this licensed material into commercial **Ghun** model training or commercial products. See [`LICENSE_NOTICE.txt`](./LICENSE_NOTICE.txt).

---

## 2. Directory Structure

```text
maqam_dataset/
├── LICENSE_NOTICE.txt          # CC BY-NC-SA 4.0 attribution & commercial notice
├── README.md                   # Dataset documentation & batch CLI usage
├── manifest.jsonl              # Unified JSONL index of all generated WAV + JSON pairs
├── intervals/                  # Complete pitch-space tables & microtonal interval matrices (.json)
├── tuning_systems/             # Single-octave scales & full multi-octave diwan sweeps (.wav + .json)
├── maqamat/                    # Maqāmāt scales (asc_desc, ascending, descending) (.wav + .json)
├── ajnas/                      # Ajnās tri/tetra/pentachord building blocks (.wav + .json)
├── melodic_pathways/           # Suyūr documented historical performance pathways (.wav + .json)
├── modulations/                # Intiqālāt maqām-to-maqām & maqām-to-jins transitions (.wav + .json)
└── raw_archive/
    ├── openapi.yaml            # Full DiArMaqAr REST OpenAPI specification
    ├── data/                   # Raw archive JSONs (maqamat.json, ajnas.json, tuningSystems.json, ...)
    └── api_cache/              # Locally cached API responses for offline reproducibility
```

---

## 3. Initial Exported Configuration (`Ibn Munajjim 912`)

Generated from:
`https://digitalarabicmaqamarchive.net/en/app?tuningSystem=ibnmunajjim_912&startingNoteName=ushayran&refFreq=110&centsTolerance=5&view=tables`

- **Tuning System:** `ibnmunajjim_912` — *Ibn Munajjim (912) 10-Tone* (`إبن منجّم (912) 10-نغمات`)
- **Starting Note:** `ushayran` (`ʿushayrān` / `عُشَيران`)
- **Reference Frequency:** `110 Hz`
- **Cents Tolerance:** `5 cents`
- **Pitch Space:** 10 Pythagorean ratios per octave (`1/1, 256/243, 9/8, 32/27, 4/3, 1024/729, 3/2, 128/81, 27/16, 16/9`), 40 pitch classes across 4 octaves (`0..3`)
- **Synthesized Timbres (44.1 kHz, 16-bit PCM mono, 0.0000-cent exact floating-point tuning):**
  - `synth` — Exact DiArMaqAr Web Audio zero-phase triangle periodic wave + ADSR + qarār drone
  - `oud` — Fretless double-course (*shajara*) lute model with woody body formants & *risha* transient
  - `qanun` — Triple-course (*mandal*) zither model with crisp *raqma* bridge brilliance
  - `nay` — End-blown reed flute model with cylindrical pipe harmonics, breath chiff & delayed vibrato
  - `santur` — Quadruple-course hammered dulcimer model with *mizrāb* mallet strike & sympathetic shimmer

---

## 4. Generating Additional Tuning Systems (e.g., Quarter-Tone Arabic Maqāmāt)

Run [`../export_diarmaqar_dataset.py`](../export_diarmaqar_dataset.py) to add any of the 29 DiArMaqAr tuning systems into `maqam_dataset/` (automatically merged into `manifest.jsonl`):

```bash
# Re-run Ibn Munajjim (912) on ushayran @ 110 Hz (including all 50 transpositions/forms if desired)
python3 ../export_diarmaqar_dataset.py \
  --tuning-system ibnmunajjim_912 \
  --starting-note ushayran \
  --ref-freq 110 \
  --cents-tolerance 5

# Export Modernist Arabic 24-tone quarter-tone system (Ronzevalle 1904: 105 maqāmāt, 42 ajnās, 129 suyūr)
python3 ../export_diarmaqar_dataset.py \
  --tuning-system ronzevalle_1904 \
  --starting-note ushayran \
  --ref-freq 0 \
  --cents-tolerance 5

# Export Allami (2025) al-Ṣabbāgh + al-Shawwā 28-tone system (ALL 145 maqāmāt, 43 ajnās, 153 suyūr)
python3 ../export_diarmaqar_dataset.py \
  --tuning-system allami_2025 \
  --starting-note rast \
  --ref-freq 0 \
  --cents-tolerance 5
```
