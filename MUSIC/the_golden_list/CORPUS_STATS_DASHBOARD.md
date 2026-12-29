# The Golden List — Maqām × Lahni Corpus Stats Dashboard (v1.0)

- **Controlled Vocabulary:** `v1.0` (`spec/vocabulary.yaml` + `spec/lyrics_v1.schema.json`)

- **Total Catalog:** **500** unique 1970–1999 Iraqi-dialect songs (**0 Fusha**)

- **Audio-First Maqām Trainable Set (on disk now):** **167** songs (**18.1 hours** of verified audio; `ffprobe` complete on `167/167`)

- **Lyrics + Audio Trainable Set (on disk now):** **63** songs (`hf_export/train_lyrics_ready.jsonl`)


## 1. Maqām Histogram (500 Catalog vs. 167 On-Drive Audio)

| Maqām | Total (500) | % of 500 | On-Drive Audio (167) |
|---|---:|---:|---:|
| `Bayati` | 171 | 34.2% | 77 |
| `Saba` | 81 | 16.2% | 20 |
| `Hijaz` | 74 | 14.8% | 17 |
| `Kurd` | 70 | 14.0% | 21 |
| `Rast` | 57 | 11.4% | 15 |
| `Nahawand` | 24 | 4.8% | 6 |
| `Sikah` | 12 | 2.4% | 3 |
| `Ajam` | 8 | 1.6% | 5 |
| `Lami` | 2 | 0.4% | 2 |
| `Dasht` | 1 | 0.2% | 1 |

## 2. Maqām × Lahni (`dialect_subregion`) Cross-Tab (Core Iraqi Musicology Signal)

| Maqām | `baghdadi` | `rifi_south` | `basrawi` | `furat_middle` | `moslawi` | Total |
|---|---:|---:|---:|---:|---:|---:|
| `Bayati` | 118 | 34 | 12 | 5 | 2 | **171** |
| `Saba` | 46 | 23 | 8 | 3 | 1 | **81** |
| `Hijaz` | 60 | 7 | 5 | 1 | 1 | **74** |
| `Kurd` | 63 | 2 | 5 | 0 | 0 | **70** |
| `Rast` | 43 | 3 | 9 | 1 | 1 | **57** |
| `Nahawand` | 23 | 0 | 1 | 0 | 0 | **24** |
| `Sikah` | 10 | 0 | 2 | 0 | 0 | **12** |
| `Ajam` | 8 | 0 | 0 | 0 | 0 | **8** |
| `Lami` | 1 | 1 | 0 | 0 | 0 | **2** |
| `Dasht` | 1 | 0 | 0 | 0 | 0 | **1** |

## 3. Maqām × Era Cross-Tab

| Maqām | `1970s` | `1980s` | `1990s` | Total |
|---|---:|---:|---:|---:|
| `Bayati` | 87 | 52 | 32 | **171** |
| `Saba` | 31 | 23 | 27 | **81** |
| `Hijaz` | 24 | 28 | 22 | **74** |
| `Kurd` | 17 | 25 | 28 | **70** |
| `Rast` | 30 | 19 | 8 | **57** |
| `Nahawand` | 9 | 2 | 13 | **24** |
| `Sikah` | 8 | 3 | 1 | **12** |
| `Ajam` | 6 | 2 | 0 | **8** |
| `Lami` | 2 | 0 | 0 | **2** |
| `Dasht` | 1 | 0 | 0 | **1** |

## 4. Gender × Era Cross-Tab (Stratification Guide)

| Gender | `1970s` | `1980s` | `1990s` | Total | Share |
|---|---:|---:|---:|---:|---:|
| `female` | 87 | 45 | 38 | **170** | 34.0% |
| `duet_mf` | 4 | 6 | 0 | **10** | 2.0% |
| `male` | 124 | 103 | 93 | **320** | 64.0% |

## 5. Ensemble & Vocal Texture Breakdown (Split Vocal Style)

| Ensemble | Songs |
|---|---:|
| `tarab_orchestra` | 366 |
| `folk_field` | 83 |
| `radio_orchestra` | 27 |
| `studio_small` | 23 |
| `live_concert` | 1 |

| Texture | Songs |
|---|---:|
| `solo_male` | 320 |
| `solo_female` | 170 |
| `duet_mf` | 10 |

## 6. Audio Fingerprint & Sample Rate Split (167 On-Drive Files)

| Sample Rate (Hz) | Files | Action on Ingest |
|---|---:|---|
| `48000` | 157 | Native 48 kHz (keep) |
| `44100` | 10 | Resample to 48 kHz on ingest (`resample_to_48k_needed: true`) |

## 7. Key Gaps & Recommended Training Strategy

- **Northern (`moslawi`) dialect (`5` songs = 1.0%)**: mark as **eval-only / zero-shot probe** or expand before multi-dialect training.

- **Resampling**: **10** on-drive files are not 48 kHz — standardize all audio to **48 kHz** on ingest.

- **Two parallel tracks**:

  1. **Maqām + Lahni audio classifier** → train immediately on all **167** songs in `hf_export/audio_maqam_167.jsonl` (18.1 hrs).

  2. **Vocal / Lyrics model** → gate strictly on `hf_export/train_lyrics_ready.jsonl` (**63** verified Iraqi-dialect songs) while growing transcription coverage.
