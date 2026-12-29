# The Golden List — Controlled Vocabulary Glossary (v1.0)

One-page bilingual reference locking all tags across the 500-song Iraqi Maqām & Lahni corpus (`iraqi_song_lyrics_alignment_v1`).

## Bilingual Rule
- **Index & metadata fields** (`maqam_or_key`, `dialect_subregion`, `ensemble`, `texture`, `rhythm`, `gender`): **English transliteration** (`snake_case` or `Title_Case`), machine-readable.
- **Section `tag` field**: **Arabic primary** (`[الموّال]`, `[المذهب]`, `[الكوبليه]`) with English alias always mirrored in `metadata.section_type_en`.
- **Lyrics text (`lyrics_arabic`, `dialect_normalized_arabic`)**: **Pure Arabic script only** — zero Latin characters, zero Fusha/MSA corrections (`fusha_excluded: true`), native Iraqi letters (`گ`, `چ`) preserved whenever heard.

---

## 1. Maqām (Modal Axis — Primary)
- **Principal (9):** `Rast`, `Bayati`, `Hijaz`, `Kurd`, `Saba`, `Sikah`, `Nahawand`, `Ajam`, `Awj`
- **Iraqi-Specific (10):** `Husayni`, `Suznak`, `Huzam`, `Bastanikar`, `Uzzal`, `Lami`, `Dasht`, `Mansuri`, `Nawa`, `Hijaz_Kar`

## 2. Dialect Subregion / Lahni (Regional Axis — Secondary)
| Canonical Tag | Arabic / Region |
|---|---|
| `baghdadi` | بغدادي (Baghdadi colloquial / urban Iraqi) |
| `rifi_south` | ريفي جنوبي (Southern rural / Ahwar / Dhi Qar / Maysan / Samawah) |
| `basrawi` | بصراوي (Basra / Shatt al-Arab / Khashaba tradition) |
| `furat_middle` | الفرات الأوسط (Hilla / Najaf / Karbala / Diwaniyah) |
| `moslawi` | موصلي / شمالي (Mosul / Kirkuk / Northern Iraq) |
| `koistani` | كوستاني / كردستاني (Optional northern Kurdish-influenced Iraqi) |
| `jazrawi` | جزراوي (Optional Al-Jazira / western Euphrates) |

## 3. Section Tags (Arabic Primary + English Alias)
| `tag` (Arabic Primary) | `metadata.section_type_en` | `section_id` Prefix | Musical Role |
|---|---|---|---|
| `[المقدمة]` | `Intro` | `intro_` | Opening instrumental / prelude |
| `[الموّال]` | `Mawal` | `mawal_` | Free-rhythm vocal prelude establishing the maqām sayr |
| `[المذهب]` | `Chorus` | `madhab_` | Recurring refrain / main hook |
| `[الكوبليه]` | `Verse` | `kupli_` | Developing lyrical stanza |
| `[الآلات]` | `Instrumental` | `instrumental_` | Taqsim or instrumental interlude |
| `[القرار]` | `Bridge` | `qarar_` | Modulating bridge / tonal resolution |
| `[الخاتمة]` | `Outro` | `outro_` | Closing cadence |

## 4. Performance Directives (`metadata.performance_directives`)
`[Mawal]` · `[Tahrir]` · `[Takhmis]` · `[Ad-lib]` · `[Layli]` · `[Instrumental]` · `[Breath]` · `[Silence]` · `[Tarab-Crescendo]`

## 5. Vocal Style (Split into 3 Orthogonal Fields)
- **`era`**: `1970s` · `1980s` · `1990s`
- **`ensemble`**: `tarab_orchestra` · `radio_orchestra` · `studio_small` · `live_concert` · `folk_field`
- **`texture`**: `solo_female` · `solo_male` · `duet_mf` · `chorus_lead`

## 6. Rhythm / Īqāʿ (`global_musical_metadata.rhythm`)
`Maqsum` · `Wahda` · `Samai` · `Chiftetelli` · `Ayub` · `Masmudi` · `Baladi` · `Yarkah` · `Dawri`

## 7. Gender (`track.gender`)
`female` · `male` · `duet_mf` · `ensemble` · `chorus`
