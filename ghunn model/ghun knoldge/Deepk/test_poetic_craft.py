#!/usr/bin/env python3
"""
End-to-end verification tests for the 6-Pillar Poetic Craft Engine,
Case-C Iraqi Phonetics Validator, Canonical 3,892 Corpus Index, and PoetAgent.
"""

from __future__ import annotations

import json
import pathlib
import sys
import unittest

AGENTS_DIR = pathlib.Path(__file__).resolve().parent
SHA_DB = AGENTS_DIR.parent
sys.path.insert(0, str(AGENTS_DIR))

from poetic_craft import (
    PoeticEngine,
    analyze_emotional_evocation,
    analyze_musicality,
    detect_cliches,
    detect_tradition,
    evaluate_poem,
    load_tradition_pack,
    recommend_models,
    score_compression,
    validate_case_c_iraqi,
)
from prosody_validator import validate_lyrics


class TestPoeticCraftEngine(unittest.TestCase):
    def test_all_six_tradition_packs_exist_and_load(self) -> None:
        for code in ("en", "ar-IQ", "ar-MSA", "fa", "fr", "es"):
            pack = load_tradition_pack(code)
            self.assertEqual(pack["code"], code)
            self.assertGreater(len(pack["content"]), 500, f"Pack {code} should have rich guidelines")
            self.assertTrue(len(pack["default_models"]) >= 2)

    def test_language_and_tradition_detection(self) -> None:
        self.assertEqual(detect_tradition("Write a quiet English poem about rain"), "en")
        self.assertEqual(detect_tradition("اكتب أغنية عراقية بغدادية عن الچاي والدربونة"), "ar-IQ")
        self.assertEqual(detect_tradition("قصيدة عربية فصيحة عن الحنين"), "ar-MSA")
        self.assertEqual(detect_tradition("شعر فارسی درباره پنجره و آینه که در شب می‌گذرد"), "fa")
        self.assertEqual(detect_tradition("Écris un poème français sur la nuit et le silence"), "fr")
        self.assertEqual(detect_tradition("Escribe un poema español sobre la ausencia y la sombra"), "es")

    def test_model_routing_recommendations(self) -> None:
        en_deep = recommend_models("en", "deep_emotional")
        self.assertIn("claude", en_deep[:2])
        self.assertIn("gpt", en_deep[:2])
        phil = recommend_models("en", "philosophical")
        self.assertIn("deepseek", phil)
        iraqi = recommend_models("ar-IQ", "iraqi_song")
        self.assertEqual(iraqi[0], "gemini-pro")

    def test_emotional_intelligence_show_vs_tell(self) -> None:
        weak = "I miss you, and my heart is sad."
        strong = (
            "Your absence has learned the shape\n"
            "of every room in this house.\n"
            "I kept the door unlocked for a ghost."
        )
        w_res = analyze_emotional_evocation(weak, "en")
        s_res = analyze_emotional_evocation(strong, "en")
        self.assertFalse(w_res["passed"])
        self.assertGreaterEqual(len(w_res["tell_not_show_hits"]), 2)
        self.assertTrue(s_res["passed"])
        self.assertGreater(s_res["score"], w_res["score"])
        self.assertGreaterEqual(s_res["anchor_count"], 3)

    def test_cliche_detector_multilingual(self) -> None:
        cliche_en = "My broken heart cries tears like rain under the stars in your eyes, love like an ocean."
        fresh_en = "Some memories don't fade; they simply learn to speak more quietly."
        self.assertFalse(detect_cliches(cliche_en, "en")["passed"])
        self.assertGreaterEqual(len(detect_cliches(cliche_en, "en")["cliches_found"]), 4)
        self.assertTrue(detect_cliches(fresh_en, "en")["passed"])

        cliche_iq = "أويل ويلي گلبي مجروح وسهر الليالي يذبحني"
        self.assertFalse(detect_cliches(cliche_iq, "ar-IQ")["passed"])

    def test_compression_scorer(self) -> None:
        verbose = "I have spent many years waiting for someone who will never return in order to feel very happy."
        compressed = "I kept the door unlocked for a ghost."
        v_res = score_compression(verbose, "en")
        c_res = score_compression(compressed, "en")
        self.assertFalse(v_res["passed"])
        self.assertGreaterEqual(len(v_res["filler_hits"]), 2)
        self.assertTrue(c_res["passed"])
        self.assertGreater(c_res["score"], v_res["score"])

    def test_case_c_iraqi_phonetics_validator(self) -> None:
        # Authentic Case-C Iraqi text (internal vowels + shaddah, bare گلب, zero final sukun)
        good_case_c = (
            "أريد أگِلَّك آني قافِل عَليك\n"
            "وشلون عَنَّك أفتِرِگ\n"
            "وإنتَ بَصمه بالعِشِگ\n"
            "وگلب الحبيب يِنتِظِر بَعِد المَطَر"
        )
        good_res = validate_case_c_iraqi(good_case_c, require_tashkeel=True)
        self.assertTrue(good_res["passed"], f"Expected Case-C pass, got issues: {good_res['issues']}")
        self.assertGreater(good_res["gaf_cha_count"], 2)

        # Bad Case-B/D + Heart sukun + Levantine/MSA contamination
        bad_iraqi = "مِنْ يَوْمْ ما رِحِتْ بدي گَلْبِي ليس لَيْلً"
        bad_res = validate_case_c_iraqi(bad_iraqi, require_tashkeel=False)
        self.assertFalse(bad_res["passed"])
        self.assertGreater(bad_res["final_sukun_count"], 0)
        self.assertGreater(bad_res["diphthong_sukun_count"], 0)
        self.assertGreater(bad_res["tanween_count"], 0)
        self.assertGreater(len(bad_res["heart_sukun_hits"]), 0)
        self.assertIn("بدي", bad_res["non_iraqi_found"])
        self.assertIn("ليس", bad_res["msa_bleed_found"])

    def test_deliberative_3_stage_writer_critic_rewriter_loop(self) -> None:
        draft_1 = (
            "I miss you so much and my heart is sad.\n"
            "My broken heart cries tears like rain.\n"
            "I have spent many years waiting for someone who will never return."
        )
        rewrite_1 = (
            "Your absence has learned the shape\n"
            "of every room in this house.\n\n"
            "Two mugs dry on the narrow sill;\n"
            "only one still rings with heat.\n\n"
            "I kept the door unlocked for a ghost."
        )
        calls: list[str] = []

        def mock_llm(sys_prompt: str, usr_prompt: str) -> str:
            calls.append(usr_prompt)
            return draft_1 if len(calls) == 1 else rewrite_1

        engine = PoeticEngine(max_rewrites=2)
        result = engine.compose(
            topic="Quiet longing for someone who left the house",
            call_llm=mock_llm,
            tradition="en",
            poetry_type="deep_emotional",
        )
        self.assertTrue(result["rewritten"])
        self.assertEqual(result["poem"], rewrite_1)
        self.assertTrue(result["evaluation"]["passed"])
        self.assertGreater(result["evaluation"]["composite_score"], 4.2)
        self.assertGreaterEqual(len(calls), 2)
        # Verify critic prompt flagged the clichés & telling from Draft 1
        self.assertIn("broken heart", calls[1].lower())
        self.assertIn("tears like rain", calls[1].lower())

    def test_canonical_3892_corpus_index_built(self) -> None:
        idx_path = AGENTS_DIR / "data" / "qaseeda_high_craft_index.json"
        gold_path = AGENTS_DIR / "data" / "gold_poetics_index.jsonl"
        corpus_path = AGENTS_DIR / "data" / "lyrics_corpus_index.jsonl"
        self.assertTrue(idx_path.exists())
        self.assertTrue(gold_path.exists())
        self.assertTrue(corpus_path.exists())

        q_data = json.loads(idx_path.read_text(encoding="utf-8"))
        self.assertEqual(q_data["total"], 500)
        with corpus_path.open(encoding="utf-8") as fh:
            total_lines = sum(1 for _ in fh)
        self.assertGreaterEqual(total_lines, 3890, "Canonical 3,892-song corpus should be indexed")

    def test_prosody_validator_backwards_compat_plus_case_c(self) -> None:
        orig_path = SHA_DB / "original_songs" / "al-chai-yibrad.md"
        if orig_path.exists():
            txt = orig_path.read_text(encoding="utf-8")
            sec = txt.split("## 1. Lyrics (Iraqi Arabic)")[1].split("## 2.")[0]
            rep = validate_lyrics(sec)
            self.assertIn("case_c_audit", rep)
            self.assertIn("emotional_evocation", rep)
            self.assertIn("compression", rep)
            self.assertEqual(rep["cliches_found"], [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
