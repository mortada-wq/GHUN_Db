# Arabic & Iraqi Dialect Tashkīl Specification for ACE-Step 1.5 Vocal Training

> **Priority #1 Gate:** **ZERO vocal audio enters ACE-Step 1.5 training** until every lyric line passes automated validation (`tashkeel_validator.py`) AND receives explicit human approval (`"tashkeel_status": "approved"`).

---

## Why Tashkīl Matters More Than Anything Else for Arabic Vocal AI

Un-diacritized Arabic text is phonetically ambiguous: the same 3 consonants (`كتب`, `سلم`, `هجر`, `گلب`) map to completely different vowel sequences. In ACE-Step 1.5:
- **Without accurate tashkīl**, the vocal encoder guesses Modern Standard Arabic (MSA) default vowels, producing **robotic news-anchor pronunciation** that breaks Iraqi poetic meter (*wazn*), destroys emotional *mawwāl* / *taḥrīr* vowel sustains, and mispronounces Iraqi dialect words.
- **With naive auto-diacritizers**, MSA models actively **corrupt Iraqi dialect words** — e.g., an error we already caught in your existing `iraqi-songs` folder (`123.tash.txt`):
  - Raw Iraqi line (`123.lang.txt`): `والگلب ينحب تلتهب نارك` (*"and the heart weeps..."*)
  - Broken MSA auto-tashkīl (`123.tash.txt`): `وَالْكَلْبُ يَنْحِبُ...` — turned **`گَلْب` (heart)** into **`كَلْب` (dog)** and forced MSA nominative `-u` (`نَخْلُ السَّمَاوَةِ يَقُولُ`) onto a spoken Iraqi song!
  - Good Iraqi tashkīl (`113.tash.txt`): `گَلْبِي هِجَرْنِي هِجَرْنِي وَسَاحْ` — preserved **`گ`**, used spoken Iraqi vowels, and placed **sukūn (`ْ`)** on pausal/colloquial endings!

---

## Mandatory Rules (Enforced by `tashkeel_validator.py`)

### Rule 1 — Separate Two Registers Explicitly (`register`: `"fusha_maqam"` vs `"iraqi_ammiyya"`)
| Register | Where Used | Tashkīl Rules |
|---|---|---|
| **`fusha_maqam`** | Classical Iraqi Maqām *qaṣīda*, *taḥrīr*, *badwa*, classical *zuhayrī* | Full Classical Arabic diacritics (`َ ِ ُ ْ ّ ً ٍ ٌ`), accurate *i‘rāb* case endings, pausal *sukūn* (`ْ`) on verse endings where sung with pause |
| **`iraqi_ammiyya` (Official Case C — Approved Standard)** | *Abūdhiyya*, *Basta*, *Rīfī*, *Chobi*, Iraqi folk/tarab songs | **Full internal spoken Iraqi vowels + geminated *Shadda* (`ّ`)**; preserve native **`گ`** (`/g/`) and **`چ`** (`/tʃ/`); keep dark velarized *Lām* on **`گَلْب` / `گَلْبِي`** (never geminate the `ل`); **omit all classical *I‘rāb*, *Tanwīn* (`ً ٍ ٌ`), and word-final *Sukūn* (`ْ`)** |

### Rule 2 — Zero Iraqi Letter Corruption (CRITICAL BLOCK)
- Never convert `گ` → `ك` (`گَلْب`, `يِگُول`, `وْگِفْ`), `چ` → `ج`/`ش` (`چَان`, `چَـفْ`), `پ` → `ب`, or `ڤ` → `ف`.
- Any diff showing `گ/چ/پ/ڤ` dropped between raw transcription (`.lang.txt`) and diacritized lyrics (`.tash.txt`) is an **automatic HARD FAIL**.

### Rule 3 — Harakāt Coverage & Shadda Completeness
- **Consonant harakāt coverage ≥ 70%** (measured across vocalizable Arabic consonants, excluding silent `ال` alif and long-vowel `ا / ى`).
- **Shadda (`ّ`) mandatory** on all geminated consonants and all **sun-letter** definite articles (`الشَّـ`, `السَّـ`, `النَّـ`, `الرَّـ`, `الدَّـ`, `التَّـ`, etc.).
- **No double-vowel typos** (e.g., `فتحة + كسرة` on the same letter).

### Rule 4 — Phrase-Aligned 25–45 s Clips & Official ACE-Step 1.5 Fields
- Slice long vocal performances (avg 114 s in `maqams-vocal/`) on natural phrase pauses into **25–45 s** clips (hard range `15–60 s`).
- Every clip's `lyrics` MUST contain **only the exact Arabic lines sung inside that 25–45 s window** (with section headers like `[Mawwal]`, `[Tahrir]`, `[Basta]`, `[Verse]`, `[Chorus]`).
- **Zero placeholders** (reject `"[Iraqi Maqam Vocal Performance - Arabic Poem & Tahrir]"`).
- **Mandatory ACE-Step 1.5 vocal metadata**:
  - `"language": "ar"` (NEVER `"Arabic"` — ACE-Step 1.5's `VALID_LANGUAGES` strictly requires ISO code `"ar"`!)
  - `"is_instrumental": false`
  - `"keyscale": ""` (never force Western 12-TET major/minor!)
  - `"tashkeel_status": "approved"` (set ONLY after human listening/reading sign-off!)

### Rule 5 — Balanced, Meter-Aligned Lyric Lines (NO Random Line Breaks!)
Because ACE-Step 1.5 maps vocal breathing, melodic phrasing, and bar boundaries to newline (`\n`) breaks:
- **1 line = 1 complete sung musical phrase / poetic hemistich (*shaṭr*)** — never break a sentence randomly mid-phrase.
- **Equal, balanced line lengths per section** — lines inside the same `[Verse]` or `[Chorus]` must match in syllable/letter length (max/min ratio **≤ 1.8×**), **max 10 words / 50 base letters per line** (rejects prose run-on paragraphs!), aligned cleanly to rhyme (*qāfiya*) and musical bar length.
- **Zero dangling particle endings** — never end a line on an orphan word like `يا`, `أي`, `ما`, `لا`, `من`, `في`, `على`, `لو`, `هل`, `و`, `بس`, `عن`.
- **Example (from `4_song_01130.md`):**
  - ❌ **Broken / Random wraps:**
    `تِدري بمكَانك يا` / `حبِيبي بمكَان العِين` / `لو هِيه بِيدي أي` / `ازِيدك من حِياتي سنِيين`
  - ✅ **Aligned, equal-length Case C lines:**
    `تِدْرِي بْمَكَانَك يَا حَبِيبِي بْمَكَان الْعِين`
    `لَو هِيَّه بْإِيدِي أَي أَزِيدَك مِن حَيَاتِي سْنِين`
    `خَلِّينِي يَمَّك وْمِن أَشِمَّك رَاح أَحِير مْنِين`
    `كِلِّش أَنَانِي بْحُبَّك أَنِي لِلْأَبَد مَا أَلِين`

---

## Recommended Stage 2 Vocal Starter Target (6–8 Core Maqāmāt)

Start Stage 2 Vocal LoRA with **6–8 balanced vocal maqāmāt**, **15–30 approved clips each (25–45 s)** = **120–240 total vocal clips** (~1.5–3 hrs), capped at **max 35–40 clips per maqām** (so `Rast` does not drown out the rest):
1. **Rast** (cap at 35 clips from your 71 existing vocal clips after slicing & tashkīl)
2. **Bayati** (15–30 clips)
3. **Hijaz** (15–30 clips)
4. **Saba** (15–30 clips)
5. **Sikah** (15–30 clips)
6. **Husayni** (15–30 clips)
7. **Mansuri** (15–25 clips — signature Iraqi vocal maqām)
8. **Lami / Dasht** (15–25 clips — signature Iraqi vocal maqām)
