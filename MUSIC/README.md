# Digital Arabic Maqām Archive (DiArMaqAr) — ACE-Step 1.5 Dataset Package

This workspace contains the complete **Digital Arabic Maqām Archive (DiArMaqAr)** corpus formatted for **ACE-Step 1.5** training/LoRA dataset preparation and microtonal audio synthesis.

> **Important note on audio:** DiArMaqAr is a music-theory and microtonal tuning corpus (not a recorded audio library). ACE-Step 1.5 LoRA training requires **audio clips paired with rich text/JSON conditioning metadata**. This package gives you:
> 1. **ACE-Step 1.5-ready captions, style tags, and musicological metadata** for all 145 maqāmāt (to label real Arabic recordings or synthetic audio clips).
> 2. **Microtonal Scala tuning & keymap files (`.scl` + `.kbm`)** for all 145 maqāmāt and all 29 tuning systems (so you can synthesize authentic quarter-tone / historical maqām audio in DAWs/synths like Surge XT, Kontakt, FluidSynth, or MTS-ESP).
> 3. **Complete raw + computed JSON datasets** for programmatic MIDI/audio generation or custom training pipelines.

## Directory Structure

- `acestep_1_5_dataset/` — **Start here for ACE-Step 1.5 training**
  - `maqamat_acestep_prompts.jsonl` — All 145 maqāmāt with ready-to-use `caption`, `tags`, `keyscale`, bilingual English/Arabic names, ascending/descending notes & cents, frequencies (Hz), MIDI decimals, quarter-tone degrees, ajnās, ghammāz, suyūr (melodic pathways), modulations, and linked `.scl`/`.kbm` paths.
  - `maqamat_acestep_summary.csv` — Flat spreadsheet view of all 145 maqāmāt.
  - `maqamat_acestep_tags_vocab.json` — Clean vocabulary of families, tonics, and ajnās.
  - `acestep_1_5_lora_sample_template.json` — Example showing how to pair an audio clip with a maqām entry for ACE-Step 1.5 LoRA fine-tuning.
- `scala/` — **Microtonal tuning files for audio synthesis**
  - `maqamat_allami_2025/` — 145 `.scl` + `.kbm` pairs (one per maqām, covering ascending + descending pitch classes in `allami_2025` starting on `rast`).
  - `tuning_systems/` — 29 `.scl` + `.kbm` pairs covering every historical & modern tuning system in DiArMaqAr.
- `computed_api/` — **Full computed JSONs from the DiArMaqAr REST API**
  - `allami_2025_rast/` — **145/145 (100%)** maqāmāt (Allami 2025 28-tone, highest coverage in the archive).
  - `alsabbagh_1954_rast/` — **142/145** maqāmāt (Contemporary Arabic 24-tone tuning).
  - `ibnmunajjim_912_ushayran/` — **7/145** maqāmāt (the exact tuning system from the original URL: Ibn Munajjim 912 10-tone on `ushayran`).
  - `ajnas_allami_2025_rast.json` — All 43 ajnās available in `allami_2025/rast` (all 44 raw ajnās are in `raw_archive/ajnas.json`).
  - `tuning_systems/` — Full multi-octave pitch-class tables for all 29 tuning systems.
  - `statistics.json` — Archive statistics across all 49 tuning-system × starting-note combinations.
- `raw_archive/` — **Official raw source JSONs** (`maqamat.json`, `ajnas.json`, `tuningSystems.json`, `sources.json`, `maqamat-family-rules.json`, `patterns.json`).
- `scripts/build_maqam_dataset.py` — Reproducible script used to download and generate the DiArMaqAr corpus.
- `scripts/fuse_for_acestep.py` — Fuses `maqams-instrumental/` (223 normalized 48 kHz WAVs) with DiArMaqAr into `acestep_training/`.
- `scripts/eval_microtonal_accuracy.py` — Evaluates real or generated WAV clips against DiArMaqAr's exact cent pitch-class templates.
- `acestep_training/` — **Ready-to-train ACE-Step 1.5 Stage 1 workspace** (leaves source `maqams-instrumental/` untouched):
  - `audio/{train,eval}/` — 173 train + 50 eval symlinks to 48 kHz WAVs with paired `.caption.txt`, `.concise.txt`, `.lyrics.txt`, and `.json` sidecars.
  - `staged_pure_balanced_true/` — 328 class-balanced training entries staged from 168 pure-instrumental clips (capped at 3x repeat, alternating theory-enriched and concise captions).
  - `manifests/` — `train_pure_instrumental.json`, `train_all.json`, `train_weighted_pure_instrumental.jsonl`, `eval.json`, `eval_prompts_50.json`, `fusion_audit_report.md`, and `eval_ground_truth_microtonal_baseline.json`.
  - `configs/` — `acestep_1_5_lora_24gb.yaml`, `acestep_1_5_lora_a100.yaml`, and `train_acestep_1_5.sh`.

## License & Attribution

All underlying maqām, jins, tuning system, sayr, and bibliographic data is sourced from the **Digital Arabic Maqām Archive (DiArMaqAr)** by the Music Intelligence Lab, American University of Beirut (`https://diarmaqar.net`), licensed under **CC-BY-NC-SA 4.0**.
