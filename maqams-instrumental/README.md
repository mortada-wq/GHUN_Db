# Maqams Instrumental Dataset

Clean corpus of **223 authentic Iraqi & Arabic maqam instrumental recordings** (48 kHz stereo WAV), each paired 1-to-1 with a structured Markdown metadata file (`.md`).

## Quick Summary
- **Audio tracks:** 223 `.wav` files (48 kHz, stereo, 16-bit PCM, full-length source recordings)
- **Metadata files:** 223 matching `.md` files (YAML metadata header + modal/rhythmic descriptions, captions, and training notes)
- **Splits:** 173 `train` / 50 `eval` (recorded inside each `.md` header)
- **Archived pipeline & extra audio copies:** Preserved intact in `../_excluded/maqams-instrumental-pipeline-backup/` (includes 30s normalized WAV copies, deduplicated takes, quarantined synthetic clips, JSON sidecars, and training/audit scripts). The 35 vocal MP3s (`youtube_vocal_mp3/`) were moved to `../maqams-vocal/youtube_vocal_mp3/`.

## Distribution by Maqam

| Maqam | Tracks |
|---|---:|
| Husayni | 37 |
| Saba | 22 |
| Rast | 20 |
| Iraqi traditional | 14 |
| Lami | 14 |
| Hijaz | 13 |
| Nahawand | 13 |
| Bayati | 11 |
| Sikah | 8 |
| Ajam | 7 |
| Bayati Rast | 7 |
| Rifi | 7 |
| Jiharkah | 5 |
| Kurd | 5 |
| Nagriz | 5 |
| Nawa Athar | 5 |
| Hadidi | 4 |
| Bayati Huwayzawi | 3 |
| Dasht | 3 |
| Hijaz Kar | 3 |
| Huwayzawi | 3 |
| Bayati Hijaz | 2 |
| Bayati Hijaz Nahawand | 2 |
| Bayati Saba | 2 |
| Percussion | 2 |
| Arwah | 1 |
| Bayati Kurd | 1 |
| Bayati Lami | 1 |
| Bayati Rast Nahawand | 1 |
| Mahawi | 1 |
| Nahawand Bayati Rast | 1 |
| **Total** | **223** |

## Track Index

| ID | Maqam | Iqa' | Form | Instruments | Duration | Split | Audio File |
|---|---|---|---|---|---:|---|---|
| `019` | Ajam | Samai Darij | Classical | Khishba | 29.1s | `eval` | `019_Ajam - Khishba - Intense - Classical.wav` |
| `020` | Ajam | Muharrer | Taqsim | Oud | 50.1s | `train` | `020_Ajam - Oud - Bright - Taqsim.wav` |
| `021` | Ajam | Samai Darij | Ensemble | Qanun, Oud, Riqq | 65.2s | `train` | `021_Ajam - Oud & Qanun - Festive - Ensemble.wav` |
| `022` | Ajam | Samai Darij | Ensemble | Qanun, Oud, Riqq | 55.5s | `train` | `022_Ajam - Oud & Qanun - Festive - Ensemble.wav` |
| `023` | Ajam | Muharrer | Taqsim | Qanun | 182.0s | `eval` | `023_Ajam - Qanun - Festive - Taqsim.wav` |
| `024` | Ajam | Muharrer | Taqsim | Qanun | 67.3s | `train` | `024_Ajam - Qanun - Festive - Taqsim.wav` |
| `025` | Ajam | Jurjina | Takht | Qanun, Ney, Oud, Riqq, Violin, Takht Ensemble | 28.1s | `train` | `025_Ajam - Takht Ensemble - Festive - Takht.wav` |
| `026` | Arwah | Wahda | Classical | Santur, Riqq | 142.7s | `train` | `026_Arwah - Santur & Riqq - Bright - Classical.wav` |
| `027` | Bayati Kurd | Dabke | Folk | Buzuq | 63.8s | `train` | `027_Bayati - Buzuq - Northern Character - Folk.wav` |
| `028` | Bayati | Muharrer | Taqsim | Joza | 66.4s | `train` | `028_Bayati - Joza - Mournful - Taqsim.wav` |
| `029` | Bayati | Unspecified | Classical | Joza | 44.5s | `train` | `029_Bayati - Joza - Worn - Classical.wav` |
| `030` | Bayati | Muharrer | Tahrir Style Instrumental | Ney | 180.8s | `eval` | `030_Bayati - Ney - Exposed - Tahrir.wav` |
| `031` | Bayati | Muharrer | Taqsim | Ney | 29.6s | `train` | `031_Bayati - Ney - Longing - Taqsim.wav` |
| `032` | Bayati | Samai Thaqil | Orchestral | Orchestral | 29.1s | `train` | `032_Bayati - Orchestral - Symphonic - Orchestral.wav` |
| `033` | Bayati | Chalghi | Pesta | Oud, Tabla | 179.0s | `eval` | `033_Bayati - Oud & Tabla - Warm - Pesta.wav` |
| `034` | Bayati | Samai Darij | Classical | Qanun | 29.2s | `train` | `034_Bayati - Qanun - Longing - Classical.wav` |
| `035` | Bayati | Muharrer | Folk | Rabab | 36.9s | `train` | `035_Bayati - Rabab - Raw - Folk.wav` |
| `036` | Bayati | Georgina | Classical | Santur | 152.8s | `train` | `036_Bayati - Santur - Driving - Classical.wav` |
| `037` | Bayati | Muharrer | Taqsim | Santur | 28.1s | `train` | `037_Bayati - Santur - Longing - Taqsim.wav` |
| `038` | Bayati | Wahda | Pesta | Joza, Santur, Tabla, Small Ensemble | 180.6s | `eval` | `038_Bayati - Small Ensemble - Light - Pesta.wav` |
| `039` | Bayati Hijaz | Muharrer | Classical | Qanun | 56.2s | `train` | `039_Bayati Hijaz - Qanun - Northern Refinement - Classical.wav` |
| `040` | Bayati Hijaz | Unspecified | Classical | Santur | 125.8s | `train` | `040_Bayati Hijaz - Santur - Percussive - Classical.wav` |
| `042` | Bayati Hijaz Nahawand | Jurjina | Chalghi | Joza, Santur, Oud, Riqq, Takht Ensemble, Naqqarat | 180.3s | `train` | `042_Bayati Hijaz Nahawand - Takht Ensemble - Classical - Chalghi.wav` |
| `043` | Bayati Hijaz Nahawand | Wahda | Classical | Qanun, Oud, Riqq, Violin, Takht Ensemble | 159.8s | `train` | `043_Bayati Hijaz Nahawand - Takht Ensemble - Nostalgic - Classical.wav` |
| `044` | Bayati Huwayzawi | Muharrer | Taqsim | Ney | 141.4s | `eval` | `044_Bayati Huwayzawi - Reed Pipe - Profound Silence - Taqsim.wav` |
| `045` | Bayati Lami | Wahda | Classical | Ney, Santur, Oud, Violin, Takht Ensemble, Light Percussion | 171.2s | `train` | `045_Bayati Lami - Takht Ensemble - Haneen (Deep Nostalgia) - Classical.wav` |
| `046` | Bayati Rast | Muharrer | Taqsim | Santur | 160.3s | `train` | `046_Bayati Rast - Santur - Ancient - Taqsim.wav` |
| `048` | Bayati Rast | Unspecified | Classical | Santur | 59.7s | `train` | `048_Bayati Rast - Santur - Percussive - Classical.wav` |
| `050` | Bayati Rast | Jurjina | Chalghi | Joza, Santur, Oud, Riqq, Takht Ensemble, Naqqarat | 167.9s | `eval` | `050_Bayati Rast - Takht Ensemble - Classical - Chalghi.wav` |
| `051` | Bayati Rast | Chobi | Festive | Oud, Darbuka, Zurna, Buzuq, Takht Ensemble, Clarinet, Duff | 147.5s | `eval` | `051_Bayati Rast - Takht Ensemble - Euphoric - Festive.wav` |
| `052` | Bayati Rast | Jurjina | Chalghi | Joza, Santur, Oud, Riqq, Takht Ensemble, Naqqarat | 148.0s | `train` | `052_Bayati Rast - Takht Ensemble - Noble - Chalghi.wav` |
| `053` | Bayati Rast | Chalghi | Chalghi | Joza, Santur, Oud, Riqq, Takht Ensemble, Chalghi Ensemble, Naqqarat | 49.6s | `train` | `053_Bayati Rast - Takht Ensemble - Sophisticated - Chalghi.wav` |
| `054` | Bayati Rast | Jurjina | Chalghi | Joza, Santur, Oud, Riqq, Takht Ensemble, Naqqarat | 145.5s | `train` | `054_Bayati Rast - Takht Ensemble - Spirited - Chalghi.wav` |
| `055` | Bayati Rast Nahawand | Unspecified | Classical | Santur | 148.6s | `train` | `055_Bayati Rast Nahawand - Santur - Complex - Classical.wav` |
| `056` | Bayati Saba | Unspecified 4/4 | Classical | Ney, Oud, Light Percussion | 147.0s | `train` | `056_Bayati Saba - Ney & Oud - Flowing - Classical.wav` |
| `057` | Dasht | Muharrer | Folk | Clarinet | 51.5s | `eval` | `057_Dasht - Clarinet - Pastoral - Folk.wav` |
| `058` | Dasht | Muharrer | Rural Folk | Ney, Mixed Ensemble, Flute | 178.3s | `train` | `058_Dasht - Flute & Ney - Pastoral - Rural Folk.wav` |
| `059` | Dasht | Wahda | Taqsim | Santur, Oud, Violin, Georgina, Percussion | 148.9s | `eval` | `059_Dasht - Georgina Ensemble - Pastoral - Taqsim.wav` |
| `060` | Hadidi | Georgina | Folk | Joza | 146.5s | `eval` | `060_Hadidi - Joza - Bittersweet - Folk.wav` |
| `061` | Hadidi | Georgina | Folk | Joza | 140.6s | `train` | `061_Hadidi - Joza - Bittersweet - Folk.wav` |
| `063` | Hadidi | Georgina | Folk | Joza | 147.1s | `eval` | `063_Hadidi - Joza - Bittersweet - Folk.wav` |
| `064` | Hadidi | Samai Thaqil | Classical | Qanun | 138.1s | `train` | `064_Hadidi - Qanun - Sorrowful - Classical.wav` |
| `066` | Hijaz | Samai Darij | Classical | Mixed Ensemble | 29.7s | `train` | `066_Hijaz - Ensemble - Dramatic - Classical.wav` |
| `067` | Hijaz | Wahda | Classical | Oud, Violin, Georgina, Percussion | 163.8s | `train` | `067_Hijaz - Georgina Ensemble - Dramatic - Classical.wav` |
| `073` | Hijaz | Unspecified | Classical | Joza, Santur | 46.9s | `train` | `073_Hijaz - Joza & Santur - Dramatic - Classical.wav` |
| `074` | Hijaz | Muharrer | Taqsim | Ney | 178.0s | `eval` | `074_Hijaz - Ney - Breathy Low Register - Taqsim.wav` |
| `075` | Hijaz | Muharrer | Taqsim | Ney | 67.0s | `train` | `075_Hijaz - Ney - Desert Vastness - Taqsim.wav` |
| `076` | Hijaz | Chalghi | Folk Song Instrumental | Ney, Mixed Ensemble | 179.1s | `eval` | `076_Hijaz - Ney & Ensemble - Communal - Folk Song.wav` |
| `077` | Hijaz | Samai Thaqil | Orchestral | Orchestral | 54.7s | `train` | `077_Hijaz - Orchestral - Dramatic - Orchestral.wav` |
| `078` | Hijaz | Samai Darij | Classical | Oud | 29.3s | `train` | `078_Hijaz - Oud - Dramatic - Classical.wav` |
| `079` | Hijaz | Muharrer | Taqsim | Qanun | 83.9s | `train` | `079_Hijaz - Qanun - Dramatic - Taqsim.wav` |
| `080` | Hijaz | Muharrer | Taqsim | Qanun | 58.1s | `train` | `080_Hijaz - Qanun - Dramatic - Taqsim.wav` |
| `081` | Hijaz | Muharrer | Taqsim | Qanun | 178.9s | `eval` | `081_Hijaz - Qanun - Tense Then Resolving - Taqsim.wav` |
| `082` | Hijaz | Chalghi | Heja | Rababa | 179.5s | `eval` | `082_Hijaz - Rababa - Austere - Heja.wav` |
| `083` | Hijaz | Samai Darij | Classical | Qanun, Oud, Riqq, Violin, Takht Ensemble | 47.8s | `train` | `083_Hijaz - Takht Ensemble - Intense - Classical.wav` |
| `086` | Hijaz Kar | Wahda | Classical | Santur, Oud, Violin, Georgina, Percussion | 149.3s | `eval` | `086_Hijaz Kar - Georgina Ensemble - Grand - Classical.wav` |
| `087` | Hijaz Kar | Muharrer | Classical | Joza | 59.3s | `train` | `087_Hijaz Kar - Joza - Grand Sorrow - Classical.wav` |
| `088` | Hijaz Kar | Wahda | Classical | Qanun, Joza, Oud, Violin | 170.2s | `eval` | `088_Hijaz Kar - Two Instruments in Dialog - Dramatic - Classical.wav` |
| `089` | Husayni | Georgina | Chalghi | Joza, Santur, Riqq, Chalghi Ensemble, Naqqarat | 172.5s | `train` | `089_Husayni - Chalghi Ensemble - Devotional - Chalghi.wav` |
| `091` | Huwayzawi | Chobi | Folk | Ney, Takht Ensemble, Duff, Hand Clapping, Voice | 177.9s | `train` | `091_Huwayzawi - Takht Ensemble - Celebratory - Folk.wav` |
| `092` | Huwayzawi | Chobi | Folk | Ney, Takht Ensemble, Duff, Hand Clapping, Voice | 179.6s | `train` | `092_Huwayzawi - Takht Ensemble - Celebratory - Folk.wav` |
| `093` | Huwayzawi | Chobi | Folk | Ney, Takht Ensemble, Duff, Hand Clapping, Voice | 165.0s | `train` | `093_Huwayzawi - Takht Ensemble - Celebratory - Folk.wav` |
| `094` | Bayati Huwayzawi | Muharrer | Taqsim | Qassaba | 49.4s | `eval` | `094_Huwayzawi Bayati - Reed Pipe - Serene - Taqsim.wav` |
| `095` | Bayati Huwayzawi | Chobi | Festive | Ney, Darbuka, Zurna, Takht Ensemble, Duff, Hand Clapping, Voice | 98.1s | `train` | `095_Huwayzawi Bayati - Takht Ensemble - Peak Euphoria - Festive.wav` |
| `097` | Iraqi traditional | Hacha | Hacha | Khishba | 29.4s | `train` | `097_Iraqi traditional - Khishba - Raw - Hacha.wav` |
| `098` | Iraqi traditional | Hacha | Hacha | Khishba | 27.9s | `train` | `098_Iraqi traditional - Khishba - Raw - Hacha.wav` |
| `099` | Iraqi traditional | Samai Darij | Rural Folk | Darbuka, Khishba | 41.2s | `train` | `099_Iraqi traditional - Khishba & Darbuka - Expressive - Rural Folk.wav` |
| `100` | Iraqi traditional | Hacha | Hacha | Darbuka, Khishba | 75.3s | `train` | `100_Iraqi traditional - Khishba & Darbuka - Intense - Hacha.wav` |
| `101` | Iraqi traditional | Hacha | Hacha | Darbuka, Khishba | 28.2s | `train` | `101_Iraqi traditional - Khishba & Darbuka - Intense - Hacha.wav` |
| `102` | Iraqi traditional | Samai Darij | Rural Folk | Darbuka, Khishba | 41.2s | `train` | `102_Iraqi traditional - Khishba & Darbuka - Intense - Rural Folk.wav` |
| `103` | Iraqi traditional | Hacha | Hacha | Darbuka, Khishba | 165.7s | `eval` | `103_Iraqi traditional - Khishba & Darbuka - Raw - Hacha.wav` |
| `104` | Iraqi traditional | Muharrer | Street Folk | Santur | 31.1s | `train` | `104_Iraqi traditional - Santur - Raw - Street Folk.wav` |
| `105` | Iraqi traditional | Jurjina | Street Folk | Qanun, Ney, Oud, Riqq, Violin, Takht Ensemble | 29.0s | `train` | `105_Iraqi traditional - Takht Ensemble - Raw - Street Folk.wav` |
| `106` | Iraqi traditional | Chobi | Village Wedding | Tabla, Darbuka, Zurna | 174.0s | `eval` | `106_Iraqi traditional - Zurna & Darbuka Tabl - Festive - Village Wedding.wav` |
| `107` | Iraqi traditional | Chobi | Wedding Dance | Tabla, Darbuka, Zurna | 28.5s | `train` | `107_Iraqi traditional - Zurna & Darbuka Tabl - Festive - Wedding Dance.wav` |
| `108` | Iraqi traditional | Chobi | Street Folk | Tabla, Darbuka, Zurna | 61.4s | `train` | `108_Iraqi traditional - Zurna & Darbuka Tabl - Intense - Street Folk.wav` |
| `109` | Iraqi traditional | Chobi | Wedding | Khishba, Zurna | 29.9s | `train` | `109_Iraqi traditional - Zurna & Khishba - Festive - Wedding.wav` |
| `110` | Iraqi traditional | Chobi | Street Wedding | Khishba, Zurna | 181.0s | `train` | `110_Iraqi traditional - Zurna & Khishba - Raw - Street Wedding.wav` |
| `111` | Jiharkah | Chobi | Festive | Khishba | 29.1s | `train` | `111_Jiharkah - Khishba - Gentle - Festive.wav` |
| `112` | Jiharkah | Samai Darij | Classical | Ney | 55.9s | `train` | `112_Jiharkah - Ney - Gentle - Classical.wav` |
| `113` | Jiharkah | Muharrer | Taqsim | Oud | 39.2s | `eval` | `113_Jiharkah - Oud - Gentle - Taqsim.wav` |
| `114` | Jiharkah | Samai Darij | Ensemble | Qanun, Oud, Riqq | 21.0s | `train` | `114_Jiharkah - Oud & Qanun - Lyrical - Ensemble.wav` |
| `115` | Jiharkah | Muharrer | Taqsim | Qanun | 58.8s | `eval` | `115_Jiharkah - Qanun - Gentle - Taqsim.wav` |
| `116` | Kurd | Unspecified | Classical | Joza, Santur | 40.6s | `train` | `116_Kurd - Joza & Santur - Introspective - Classical.wav` |
| `117` | Kurd | Wahda | Classical | Khishba | 29.5s | `eval` | `117_Kurd - Khishba - Introspective - Classical.wav` |
| `118` | Kurd | Muharrer | Taqsim | Ney | 30.8s | `train` | `118_Kurd - Ney - Introspective - Taqsim.wav` |
| `119` | Kurd | Samai Darij | Classical | Oud | 48.3s | `train` | `119_Kurd - Oud - Introspective - Classical.wav` |
| `120` | Kurd | Samai Darij | Classical | Qanun, Oud, Riqq, Violin, Takht Ensemble | 34.1s | `eval` | `120_Kurd - Takht Ensemble - Introspective - Classical.wav` |
| `121` | Lami | Muharrer | Taqsim | Buzuq | 42.4s | `train` | `121_Lami - Buzuq - Ancient - Taqsim.wav` |
| `122` | Lami | Muharrer | Taqsim | Joza | 178.8s | `train` | `122_Lami - Joza - Profoundly Deep - Taqsim.wav` |
| `123` | Lami | Muharrer | Taqsim | Joza | 165.1s | `train` | `123_Lami - Joza - Pure Ancient Sorrow - Taqsim.wav` |
| `124` | Lami | Muharrer | Taqsim | Ney, Joza, Oud | 174.4s | `eval` | `124_Lami - Joza & Oud - Ancient Grief - Taqsim.wav` |
| `125` | Lami | Wahda | Taqsim | Ney, Joza, Oud | 140.2s | `train` | `125_Lami - Joza & Oud - Deep Longing - Taqsim.wav` |
| `126` | Lami | Unspecified | Classical | Joza, Oud | 166.6s | `train` | `126_Lami - Joza & Oud - Sorrowful Beauty - Classical.wav` |
| `127` | Lami | Wahda | Classical | Joza, Oud, Light Percussion | 140.4s | `train` | `127_Lami - Joza & Oud - Yearning - Classical.wav` |
| `128` | Lami | Muharrer | Taqsim | Rabab | 160.3s | `train` | `128_Lami - Rabab - Ancient - Taqsim.wav` |
| `129` | Lami | Muharrer | Taqsim | Rabab | 130.1s | `train` | `129_Lami - Rabab - Ancient - Taqsim.wav` |
| `130` | Lami | Muharrer | Classical | Santur | 141.8s | `train` | `130_Lami - Santur - Shimmering Sorrow - Classical.wav` |
| `131` | Lami | Unspecified | Classical | Ney, Santur, Oud, Violin, Takht Ensemble, Light Percussion | 167.4s | `eval` | `131_Lami - Takht Ensemble - Golden Nostalgia - Classical.wav` |
| `132` | Lami | Wahda | Classical | Santur, Oud, Violin, Takht Ensemble, Percussion | 166.6s | `train` | `132_Lami - Takht Ensemble - Nostalgic Vintage - Classical.wav` |
| `133` | Lami | Chalghi | Chalghi | Qanun, Joza, Santur, Oud, Riqq, Orchestral, Takht Ensemble, Chalghi Ensemble, Naqqarat | 165.3s | `train` | `133_Lami - Takht Ensemble - Rare Beauty - Chalghi.wav` |
| `134` | Lami | Muharrer | Taqsim | Joza | 166.0s | `train` | `134_Lami - Voice or Joza - Ancient Grief - Taqsim.wav` |
| `135` | Mahawi | Georgina | Chalghi | Joza, Santur, Riqq, Chalghi Ensemble, Naqqarat | 147.7s | `train` | `135_Mahawi - Chalghi Ensemble - Lively - Chalghi.wav` |
| `136` | Nagriz | Samai Thaqil | Chalghi | Joza, Santur, Riqq, Chalghi Ensemble, Naqqarat | 171.0s | `eval` | `136_Nagriz - Chalghi Ensemble - Noble - Chalghi.wav` |
| `137` | Nagriz | Muharrer | Taqsim | Ney | 162.8s | `train` | `137_Nagriz - Ney - Meditative - Taqsim.wav` |
| `138` | Nagriz | Muharrer | Taqsim | Ney | 143.7s | `train` | `138_Nagriz - Ney - Soulful - Taqsim.wav` |
| `140` | Nagriz | Samai Thaqil | Classical | Qanun | 152.8s | `train` | `140_Nagriz - Qanun - Classical - Classical.wav` |
| `142` | Nagriz | Wahda | Taqsim | Santur | 147.7s | `eval` | `142_Nagriz - Santur - Bright - Taqsim.wav` |
| `143` | Nahawand | Wahda | Classical | Santur, Oud, Violin, Georgina, Percussion | 173.0s | `train` | `143_Nahawand - Georgina Ensemble - Romantic - Classical.wav` |
| `144` | Nahawand | Wahda | Classical | Santur, Oud, Violin, Georgina, Percussion | 145.8s | `train` | `144_Nahawand - Georgina Ensemble - Romantic - Classical.wav` |
| `145` | Nahawand | Samai Darij | Classical | Joza, Oud | 41.3s | `train` | `145_Nahawand - Joza & Oud - Romantic - Classical.wav` |
| `147` | Nahawand | Wahda | Classical | Khishba | 161.3s | `train` | `147_Nahawand - Khishba - Romantic - Classical.wav` |
| `148` | Nahawand | Muharrer | Taqsim | Oud | 180.0s | `eval` | `148_Nahawand - Oud - Lyrical - Taqsim.wav` |
| `149` | Nahawand | Muharrer | Taqsim | Oud | 29.5s | `train` | `149_Nahawand - Oud - Romantic - Taqsim.wav` |
| `150` | Nahawand | Muharrer | Taqsim | Oud | 60.0s | `train` | `150_Nahawand - Oud - Romantic - Taqsim.wav` |
| `151` | Nahawand | Muharrer | Taqsim | Oud | 54.3s | `train` | `151_Nahawand - Oud - Romantic - Taqsim.wav` |
| `152` | Nahawand | Muharrer | Taqsim | Ney, Oud, Riqq, Orchestral | 177.7s | `eval` | `152_Nahawand - Oud & Nay - Timeless - Taqsim.wav` |
| `153` | Nahawand | Unspecified | Classical | Ney, Oud, Riqq, Violin | 174.8s | `train` | `153_Nahawand - Oud & Violin or Nay - Contemplative - Classical.wav` |
| `154` | Nahawand | Wahda | Taqsim | Qanun, Ney | 27.9s | `train` | `154_Nahawand - Qanun & Ney - Romantic - Taqsim.wav` |
| `155` | Nahawand | Samai Darij | Classical | Qanun, Oud, Riqq, Violin, Takht Ensemble | 29.8s | `train` | `155_Nahawand - Takht Ensemble - Lyrical - Classical.wav` |
| `156` | Nahawand | Wahda | Classical | Qanun, Santur, Oud, Riqq, Violin, Takht Ensemble | 46.3s | `train` | `156_Nahawand - Takht Ensemble - Urban Romance - Classical.wav` |
| `157` | Nahawand Bayati Rast | Wahda | Classical | Qanun, Oud, Riqq, Violin, Takht Ensemble | 145.3s | `train` | `157_Nahawand Bayati Rast - Takht Ensemble - Urban Nostalgia - Classical.wav` |
| `158` | Nawa Athar | Samai Darij | Classical | Khishba | 30.0s | `train` | `158_Nawa Athar - Khishba - Intense - Classical.wav` |
| `159` | Nawa Athar | Muharrer | Taqsim | Oud | 28.6s | `eval` | `159_Nawa Athar - Oud - Mysterious - Taqsim.wav` |
| `160` | Nawa Athar | Muharrer | Taqsim | Qanun | 76.9s | `train` | `160_Nawa Athar - Qanun - Mysterious - Taqsim.wav` |
| `161` | Nawa Athar | Muharrer | Taqsim | Santur | 32.0s | `eval` | `161_Nawa Athar - Santur - Mysterious - Taqsim.wav` |
| `162` | Nawa Athar | Samai Darij | Classical | Qanun, Oud, Riqq, Violin, Takht Ensemble | 57.0s | `train` | `162_Nawa Athar - Takht Ensemble - Intense - Classical.wav` |
| `163` | Percussion | Unspecified 10/8 | Taqsim | Clay Drum | 33.1s | `train` | `163_Percussion - Clay Drum - Ancient - Taqsim.wav` |
| `164` | Percussion | Unspecified 10/8 | Taqsim | Clay Drum | 97.6s | `train` | `164_Percussion - Clay Drum - Ancient - Taqsim.wav` |
| `165` | Rast | Chobi | Chobi | Tabla, Mixed Ensemble | 176.0s | `eval` | `165_Rast - Big Drum & Ensemble - Festive - Chobi.wav` |
| `166` | Rast | Jurjina | Basta | Joza, Santur, Tabla, Chalghi Ensemble, Duff | 179.1s | `eval` | `166_Rast - Chalghi Ensemble - Celebratory - Basta.wav` |
| `167` | Rast | Chalghi | Qasida Instrumental | Qanun, Joza, Santur, Chalghi Ensemble, Percussion | 176.2s | `eval` | `167_Rast - Chalghi Ensemble - Declamatory - Qasida.wav` |
| `168` | Rast | Georgina | Chalghi | Joza, Santur, Riqq, Chalghi Ensemble, Naqqarat | 176.9s | `train` | `168_Rast - Chalghi Ensemble - Joyful - Chalghi.wav` |
| `170` | Rast | Samai Darij | Classical | Mixed Ensemble | 29.7s | `train` | `170_Rast - Ensemble - Warm - Classical.wav` |
| `171` | Rast | Muharrer | Taqsim | Joza | 180.7s | `eval` | `171_Rast - Joza - Meditative - Taqsim.wav` |
| `172` | Rast | Chalghi | Qasida Instrumental | Qanun, Joza, Santur | 177.8s | `eval` | `172_Rast - Joza, Santur & Qanun - Call and Response Dialogue - Qasida.wav` |
| `173` | Rast | Muharrer | Taqsim | Ney | 60.8s | `train` | `173_Rast - Ney - Open - Taqsim.wav` |
| `174` | Rast | Samai Thaqil | Orchestral | Orchestral | 54.2s | `train` | `174_Rast - Orchestral - Warm - Orchestral.wav` |
| `175` | Rast | Muharrer | Taqsim | Oud | 27.6s | `train` | `175_Rast - Oud - Warm - Taqsim.wav` |
| `176` | Rast | Muharrer | Taqsim | Oud | 59.5s | `train` | `176_Rast - Oud - Warm - Taqsim.wav` |
| `177` | Rast | Samai Darij | Ensemble | Qanun, Oud, Riqq, Small Ensemble | 47.9s | `train` | `177_Rast - Oud & Qanun - Warm - Ensemble.wav` |
| `178` | Rast | Muharrer | Taqsim | Qanun | 64.7s | `train` | `178_Rast - Qanun - Warm - Taqsim.wav` |
| `179` | Rast | Muharrer | Taqsim | Santur | 179.0s | `eval` | `179_Rast - Santur - Bright - Taqsim.wav` |
| `180` | Rast | Muharrer | Taqsim | Santur | 174.3s | `eval` | `180_Rast - Santur - Sparse - Taqsim.wav` |
| `181` | Rast | Chobi | Folk | Darbuka, Zurna, Takht Ensemble, Clarinet, Duff, Voice | 116.9s | `train` | `181_Rast - Takht Ensemble - Joyful - Folk.wav` |
| `182` | Rast | Chobi | Festive | Oud, Darbuka, Zurna, Takht Ensemble, Clarinet, Duff | 104.0s | `train` | `182_Rast - Takht Ensemble - Maximum Joy - Festive.wav` |
| `183` | Rast | Wahda | Taqsim | Qanun, Oud, Riqq, Violin, Takht Ensemble | 29.1s | `train` | `183_Rast - Takht Ensemble - Meditative - Taqsim.wav` |
| `184` | Rast | Jurjina | Takht | Qanun, Ney, Oud, Riqq, Violin, Takht Ensemble | 71.8s | `train` | `184_Rast - Takht Ensemble - Warm - Takht.wav` |
| `185` | Rast | Jurjina | Chalghi | Joza, Santur, Oud, Riqq, Takht Ensemble, Chalghi Ensemble, Naqqarat | 166.3s | `train` | `185_Rast - Takht Ensemble - Warm Nobility - Chalghi.wav` |
| `188` | Rifi | Samai Darij | Classical | Mixed Ensemble | 61.0s | `eval` | `188_Rifi - Ensemble - Raw - Classical.wav` |
| `189` | Rifi | Samai Darij | Classical | Mixed Ensemble | 34.5s | `train` | `189_Rifi - Ensemble - Raw - Classical.wav` |
| `190` | Rifi | Muharrer | Taqsim | Joza | 28.3s | `train` | `190_Rifi - Joza - Raw - Taqsim.wav` |
| `191` | Rifi | Muharrer | Taqsim | Ney | 28.6s | `train` | `191_Rifi - Ney - Raw - Taqsim.wav` |
| `192` | Rifi | Muharrer | Taqsim | Rababa | 29.4s | `train` | `192_Rifi - Rababa - Raw - Taqsim.wav` |
| `193` | Rifi | Jurjina | Rural Folk | Qanun, Ney, Oud, Riqq, Violin, Takht Ensemble | 175.8s | `eval` | `193_Rifi - Takht Ensemble - Raw - Rural Folk.wav` |
| `194` | Rifi | Wahda | Taqsim | Violin | 46.8s | `train` | `194_Rifi - Violin - Raw - Taqsim.wav` |
| `195` | Saba | Wahda | Classical | Mixed Ensemble | 29.4s | `train` | `195_Saba - Ensemble - Intense - Classical.wav` |
| `196` | Saba | Wahda | Taqsim | Mixed Ensemble | 42.0s | `train` | `196_Saba - Ensemble - Sorrowful - Taqsim.wav` |
| `197` | Saba | Muharrer | Mawwal Instrumental | Joza | 179.5s | `eval` | `197_Saba - Joza - Anguished - Mawwal.wav` |
| `198` | Saba | Muharrer | Taqsim | Joza | 28.5s | `train` | `198_Saba - Joza - Haunting - Taqsim.wav` |
| `199` | Saba | Muharrer | Lament | Joza | 149.9s | `train` | `199_Saba - Joza - Melancholic - Lament.wav` |
| `200` | Saba | Muharrer | Rural Folk | Ney, Joza | 172.2s | `train` | `200_Saba - Joza & Ney - Devastating Grief - Rural Folk.wav` |
| `201` | Saba | Wahda | Taqsim | Ney, Joza, Oud | 152.6s | `train` | `201_Saba - Joza & Ney - Exile (Ghurba) - Taqsim.wav` |
| `202` | Saba | Muharrer | Taqsim | Ney, Joza, Oud | 153.6s | `train` | `202_Saba - Joza & Ney - Raw Grief - Taqsim.wav` |
| `203` | Saba | Muharrer | Taqsim | Qanun, Joza | 29.9s | `train` | `203_Saba - Joza & Qanun - Devastating Grief - Taqsim.wav` |
| `204` | Saba | Muharrer | Tahrir Into Qasida Transition | Joza, Santur | 177.9s | `eval` | `204_Saba - Joza & Santur - Expressive Traditional Progression - Tahrir Into Qasida Transition.wav` |
| `205` | Saba | Muharrer | Taqsim | Joza, Santur | 179.0s | `eval` | `205_Saba - Joza & Santur - Plaintive - Taqsim.wav` |
| `206` | Saba | Muharrer | Lament | Mixed Ensemble | 56.3s | `train` | `206_Saba - Mixed Ensemble - Sorrowful - Lament.wav` |
| `207` | Saba | Muharrer | Lament | Mixed Ensemble | 54.0s | `train` | `207_Saba - Mixed Ensemble - Sorrowful - Lament.wav` |
| `208` | Saba | Muharrer | Lament | Ney | 173.8s | `train` | `208_Saba - Ney - Mournful - Lament.wav` |
| `209` | Saba | Muharrer | Taqsim | Ney | 46.2s | `train` | `209_Saba - Ney - Weeping - Taqsim.wav` |
| `210` | Saba | Muharrer | Taqsim | Ney, Joza | 59.0s | `train` | `210_Saba - Ney & Joza - Desert Vastness - Taqsim.wav` |
| `211` | Saba | Samai Thaqil | Orchestral | Orchestral | 16.6s | `train` | `211_Saba - Orchestral - Sorrowful - Orchestral.wav` |
| `212` | Saba | Muharrer | Taqsim | Oud | 180.3s | `eval` | `212_Saba - Oud - Sorrowful - Taqsim.wav` |
| `213` | Saba | Wahda | Taqsim | Oud | 59.2s | `train` | `213_Saba - Oud - Sorrowful - Taqsim.wav` |
| `214` | Saba | Samai Darij | Classical | Qanun | 29.2s | `train` | `214_Saba - Qanun - Sorrowful - Classical.wav` |
| `215` | Saba | Muharrer | Taqsim | Qanun | 39.3s | `train` | `215_Saba - Qanun - Sorrowful - Taqsim.wav` |
| `216` | Saba | Muharrer | Lament | Santur | 149.2s | `train` | `216_Saba - Santur - Intense - Lament.wav` |
| `218` | Bayati Saba | Wahda | Taqsim | Ney, Oud, Light Percussion | 171.7s | `train` | `218_Saba Bayati - Oud & Nay - Exile (Ghurba) - Taqsim.wav` |
| `235` | Sikah | Wahda | Taqsim | Khishba | 60.9s | `train` | `235_Sikah - Khishba - Spiritual - Taqsim.wav` |
| `236` | Sikah | Muharrer | Taqsim | Ney | 28.9s | `eval` | `236_Sikah - Ney - Spiritual - Taqsim.wav` |
| `237` | Sikah | Muharrer | Taqsim | Oud | 59.9s | `train` | `237_Sikah - Oud - Quarter-Tone Warmth - Taqsim.wav` |
| `238` | Sikah | Muharrer | Taqsim | Oud | 54.9s | `train` | `238_Sikah - Oud - Spiritual - Taqsim.wav` |
| `239` | Sikah | Samai Darij | Classical | Qanun | 29.2s | `train` | `239_Sikah - Qanun - Spiritual - Classical.wav` |
| `240` | Sikah | Muharrer | Classical | Santur | 36.1s | `train` | `240_Sikah - Santur - Shimmering Warmth - Classical.wav` |
| `242` | Sikah | Jurjina | Takht | Qanun, Ney, Oud, Riqq, Violin, Takht Ensemble | 65.6s | `eval` | `242_Sikah - Takht Ensemble - Spiritual - Takht.wav` |
| `243` | Sikah | Muharrer | Taqsim | Joza | 158.4s | `train` | `243_Sikah - Voice or Joza - Spiritual Nostalgia - Taqsim.wav` |
| `244` | Husayni | Jurjina | Chalghi | Joza, Santur, Riqq, Darbuka, Chalghi Ensemble | 173.8s | `train` | `244_Husayni - Chalghi Ensemble - Devotional - Chalghi.wav` |
| `245` | Husayni | Wahda | Classical | Qanun, Ney, Oud, Riqq | 155.5s | `train` | `245_Husayni - Ensemble - Warm - Classical.wav` |
| `246` | Husayni | Muharrer | Taqsim | Oud | 143.9s | `train` | `246_Husayni - Oud - Devotional - Taqsim.wav` |
| `247` | Husayni | Wahda | Classical | Ney, Riqq | 158.1s | `train` | `247_Husayni - Ney - Meditative - Classical.wav` |
| `248` | Husayni | Jurjina | Chalghi | Joza, Santur, Riqq, Darbuka, Chalghi Ensemble | 176.4s | `train` | `248_Husayni - Chalghi Ensemble - Lively - Chalghi.wav` |
| `249` | Husayni | Samai Thaqil | Chalghi | Joza, Santur, Riqq, Chalghi Ensemble | 169.9s | `train` | `249_Husayni - Chalghi Ensemble - Solemn - Chalghi.wav` |
| `250` | Husayni | Wahda | Chalghi | Joza, Santur, Riqq, Chalghi Ensemble | 145.6s | `eval` | `250_Husayni - Chalghi Ensemble - Dignified - Chalghi.wav` |
| `251` | Husayni | Muharrer | Classical | Ney, Joza | 146.9s | `train` | `251_Husayni - Joza & Ney - Contemplative - Classical.wav` |
| `252` | Husayni | Muharrer | Lament | Qanun, Ney, Joza | 144.8s | `train` | `252_Husayni - Ensemble - Mournful - Lament.wav` |
| `253` | Husayni | Muharrer | Lament | Qanun | 146.6s | `train` | `253_Husayni - Qanun - Mournful - Lament.wav` |
| `254` | Husayni | Muharrer | Lament | Qanun, Joza | 146.1s | `train` | `254_Husayni - Qanun & Joza - Mournful - Lament.wav` |
| `255` | Husayni | Wahda | Classical | Qanun, Ney, Oud, Riqq | 173.4s | `train` | `255_Husayni - Ensemble - Solemn - Classical.wav` |
| `256` | Husayni | Muharrer | Taqsim | Santur | 143.3s | `train` | `256_Husayni - Santur - Meditative - Taqsim.wav` |
| `257` | Husayni | Muharrer | Taqsim | Qanun | 144.5s | `train` | `257_Husayni - Qanun - Dynamic Arc - Taqsim.wav` |
| `258` | Husayni | Muharrer | Duet | Qanun, Ney | 20.0s | `train` | `258_Husayni - Qanun & Ney - Contemplative - Duet.wav` |
| `259` | Husayni | Muharrer | Taqsim | Qanun | 20.0s | `train` | `259_Husayni - Qanun - Brief Sketch - Taqsim.wav` |
| `260` | Husayni | Muharrer | Taqsim | Qanun | 20.0s | `train` | `260_Husayni - Qanun - Short Edit - Taqsim.wav` |
| `261` | Husayni | Samai Thaqil | Classical | Qanun, Riqq | 175.5s | `train` | `261_Husayni - Qanun - Majestic - Classical.wav` |
| `262` | Husayni | Muharrer | Taqsim | Qanun | 154.8s | `train` | `262_Husayni - Qanun - Exploratory - Taqsim.wav` |
| `263` | Husayni | Wahda | Classical | Qanun, Darbuka | 150.3s | `eval` | `263_Husayni - Qanun - Steady - Classical.wav` |
| `264` | Husayni | Muharrer | Lament | Qanun | 143.7s | `train` | `264_Husayni - Qanun - Plaintive - Lament.wav` |
| `267` | Husayni | Samai Darij | Classical | Qanun, Riqq | 147.8s | `train` | `267_Husayni - Qanun - Flowing - Classical.wav` |
| `269` | Husayni | Samai Darij | Classical | Qanun, Riqq | 147.5s | `train` | `269_Husayni - Qanun - Development - Classical.wav` |
| `270` | Husayni | Muharrer | Taqsim | Qanun | 151.6s | `train` | `270_Husayni - Qanun - Concise - Taqsim.wav` |
| `271` | Husayni | Muharrer | Study | Qanun | 53.8s | `train` | `271_Husayni - Qanun - Fragment - Study.wav` |
| `272` | Husayni | Wahda | Classical | Qanun, Duff | 173.0s | `train` | `272_Husayni - Qanun - Measured - Classical.wav` |
| `274` | Husayni | Wahda | Classical | Qanun, Percussion | 149.7s | `train` | `274_Husayni - Qanun - Continuation - Classical.wav` |
| `275` | Husayni | Muharrer | Duet | Qanun, Ney | 53.4s | `train` | `275_Husayni - Qanun & Ney - Layered - Duet.wav` |
| `276` | Husayni | Muharrer | Taqsim | Mixed Ensemble | 110.4s | `train` | `276_Husayni - Ensemble - Contrast - Taqsim.wav` |
| `277` | Husayni | Wahda | Classical | Takht Ensemble | 174.5s | `train` | `277_Husayni - Ensemble - Dignified - Classical.wav` |
| `278` | Husayni | Muharrer | Taqsim | Santur | 167.0s | `train` | `278_Husayni - Santur - Mourning - Taqsim.wav` |
| `279` | Husayni | Muharrer | Lament | Qanun | 150.6s | `train` | `279_Husayni - Qanun - Grief - Lament.wav` |
| `281` | Husayni | Muharrer | Lament | Santur | 178.1s | `train` | `281_Husayni - Santur - Resonant - Lament.wav` |
| `282` | Husayni | Muharrer | Taqsim | Qanun | 167.6s | `train` | `282_Husayni - Qanun - Sacred - Taqsim.wav` |
| `283` | Husayni | Wahda | Classical | Santur, Percussion | 172.5s | `train` | `283_Husayni - Santur - Rhythmic - Classical.wav` |
| `284` | Husayni | Jurjina | Classical | Georgina, Mixed Ensemble | 146.4s | `train` | `284_Husayni - Ensemble - Georgina - Classical.wav` |
