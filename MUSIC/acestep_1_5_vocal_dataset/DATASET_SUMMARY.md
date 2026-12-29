# ACE-Step 1.5 Iraqi Maqām Vocal & Instrumental Per-File Dataset

## Overview
- **Verified Vocal Clips (`vocal/`):** **112** phrase-aligned clips (`25–45s`, `48 kHz` MP3)
- **Tashkīl Validator Pass Rate:** **112 / 112 (100% PASS)**
- **Mean Consonant Harakāt Coverage:** **98.7%** (gate requirement: `>= 70%`)
- **Staged Instrumental Clips (`instrumental/`):** **286** clips (`language: "unknown"`, `[Instrumental]`)
- **Reclassified Purely Instrumental Slices:** 0
- **Excluded Unintelligible / Archival-Noise Slices:** 0

## Per-File Sidecar Structure (ACE-Step 1.5 Native Folder Scanner)
Every clip uses clean ASCII filenames (preventing macOS Finder RTL scrambling) with 4 files side-by-side:
- `<clip_id>.mp3` (or `.wav` in `instrumental/`)
- `<clip_id>.json` (`caption`, `bpm`, `keyscale: ""`, `timesignature`, `language: "ar"`)
- `<clip_id>.caption.txt`
- `<clip_id>.lyrics.txt` (`[Verse]` / `[Chorus]` / `[Mawwal]` / `[Tahrir]` / `[Basta]` + validated Iraqi/Classical tashkīl)

## Vocal Clips by Maqām Bucket

| Maqām Bucket | Verified Clips |
|---|---:|
| `bayati` | 21 |
| `rast` | 18 |
| `sikah` | 12 |
| `mansuri` | 11 |
| `saba` | 10 |
| `hijaz` | 9 |
| `husayni_awj` | 8 |
| `lami_dasht` | 8 |
| `kurd_nahawand` | 8 |
| `nuhi_mukhalif` | 7 |
| **Total** | **112** |
