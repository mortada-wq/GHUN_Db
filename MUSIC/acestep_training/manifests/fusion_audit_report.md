# ACE-Step 1.5 Fusion & Schema Compliance Audit Report

Verified 100% against `ace-step/ACE-Step-1.5` (`models.py`, `serialization.py`, `scan.py`, `audio_io.py`, `preprocess_text.py`, `constants.py`).

## Official ACE-Step 1.5 Schema Checks

| Check | Result |
|---|---|
| `acestep_dataset_train_pure.json` | PASS (168 samples, max 50 words <= 256-token budget) |
| `acestep_dataset_train_balanced.json` | PASS (328 samples, max 50 words <= 256-token budget) |
| `acestep_dataset_eval.json` | PASS (50 samples, max 44 words <= 256-token budget) |
| Vocal clips locked out (awaiting tashkeel) | 5 excluded (`091, 092, 093, 095, 181`) |
| Stray `.lyrics.txt` files in `audio/` | 0 (ensures `is_instrumental=True` in `scan.py`) |
| `keyscale` field | `""` (`N/A`) — avoids Western 12-TET major/minor bias |
| `timesignature` values | Strict ACE-Step set `{"", "3", "4"}` (10/8 & free rhythm described in `caption`/`genre`) |
| `custom_tag` / `genre_ratio` | `"iraqi maqam"` (`prepend`) / `30%` |
| Exact DiArMaqAr matches (instrumental active) | 185 / 218 |
| Source captions stripped of AI boilerplate | 98 |
| Source leakage/internal tags removed | 202 |

## Stage 1 Class Weights (Capped at 3.0x)

| Maqam | Train Clips | Sample Weight | Repeat Factor |
|---|---:|---:|---:|
| Husayni | 35 | 1.00x | 1x |
| Saba | 18 | 1.39x | 1x |
| Iraqi traditional | 12 | 1.71x | 2x |
| Lami | 12 | 1.71x | 2x |
| Rast | 12 | 1.71x | 2x |
| Nahawand | 11 | 1.78x | 2x |
| Hijaz | 9 | 1.97x | 2x |
| Bayati | 8 | 2.09x | 2x |
| Sikah | 6 | 2.42x | 2x |
| Ajam | 5 | 2.65x | 3x |
| Bayati Rast | 5 | 2.65x | 3x |
| Rifi | 5 | 2.65x | 3x |
| Jiharkah | 3 | 3.00x | 3x |
| Kurd | 3 | 3.00x | 3x |
| Nagriz | 3 | 3.00x | 3x |
| Nawa Athar | 3 | 3.00x | 3x |
| Bayati Hijaz | 2 | 3.00x | 3x |
| Bayati Hijaz Nahawand | 2 | 3.00x | 3x |
| Bayati Saba | 2 | 3.00x | 3x |
| Hadidi | 2 | 3.00x | 3x |
| Percussion | 2 | 3.00x | 3x |
| Arwah | 1 | 3.00x | 3x |
| Bayati Kurd | 1 | 3.00x | 3x |
| Bayati Lami | 1 | 3.00x | 3x |
| Bayati Rast Nahawand | 1 | 3.00x | 3x |
| Dasht | 1 | 3.00x | 3x |
| Hijaz Kar | 1 | 3.00x | 3x |
| Mahawi | 1 | 3.00x | 3x |
| Nahawand Bayati Rast | 1 | 3.00x | 3x |
