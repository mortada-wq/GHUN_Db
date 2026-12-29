# Vocal Tashkīl Audit Report (Before Stage 2 Vocal Training)

Audited against `vocal_tashkeel/TASHKEEL_SPEC.md`.

## 1. Existing `.tash.txt` Files in `iraqi-songs/`

| File | Status | Harakāt Coverage | Critical Errors | Warnings |
|---|---|---:|---|---|
| `.tools/fixed/113.tash.txt` | **PASS** | 98.7% | None | None |
| `.tools/fixed/123.tash.txt` | **FAIL** | 100.0% | IRAQI_LETTER_CORRUPTION: Letter 'گ' dropped: 8 in raw -> 0 in tashkeel! | POSSIBLE_MSA_CASE_CONTAMINATION: 10 words end in damma (-u) inside iraqi_ammiyya (e.g. يَقُولُ, يَقُولُ, وَالْكَلْبُ, يَنْحِبُ, تَلْتَهِبُ) — verify whether sung as colloquial sukun instead. |

## 2. `maqams-vocal/segments/vocal_instrumental/` Audit (95 Clips)

- **Total vocal clips audited:** 95
- **Currently passing tashkīl gate:** **0 / 95**
- **Blocking issues found:**
  - `95x` `PLACEHOLDER_OR_EMPTY_LYRICS`
  - `95x` `INVALID_ACESTEP_LANGUAGE`

### Current Maqām Coverage vs. Stage 2 Vocal Target (15–30 clips/maqām at 25–45 s)

| Target Vocal Maqām | Raw Clips in `vocal_instrumental/` | Est. 35 s Slices Available | Status vs. Target (15–30) |
|---|---:|---:|---|
| Rast | 71 | ~230 | OVER-REPRESENTED — cap at 35–40 slices after tashkīl |
| Bayati | 0 | ~0 | MISSING in `vocal_instrumental/` — source 15–25 slices from `iraqi-songs/` |
| Hijaz | 4 | ~10 | Needs +5 more slices (pull from `iraqi-songs/`) |
| Saba | 0 | ~0 | MISSING in `vocal_instrumental/` — source 15–25 slices from `iraqi-songs/` |
| Sikah | 1 | ~3 | Needs +12 more slices (pull from `iraqi-songs/`) |
| Husayni | 0 | ~0 | MISSING in `vocal_instrumental/` — source 15–25 slices from `iraqi-songs/` |
| Mansuri | 8 | ~26 | Ready for transcription & tashkīl (~26 slices) |
| Arwah | 5 | ~15 | Ready for transcription & tashkīl (~15 slices) |
| Nuhi | 4 | ~15 | Ready for transcription & tashkīl (~15 slices) |
| Bazringosh | 2 | ~5 | Needs +10 more slices (pull from `iraqi-songs/`) |
