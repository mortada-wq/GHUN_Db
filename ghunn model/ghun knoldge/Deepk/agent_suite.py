#!/usr/bin/env python3
"""
Unified 3-Agent Suite for sha_DB:
1. Lahja (لَهْجَة)   — Iraqi Dialect Agent (grounded in 4,333 verified Iraqi dialect turns)
2. Qaseeda (قَصِيدَة) — Iraqi Lyrics & Prosody Agent (grounded in 3,302 indexed Iraqi songs, Wazn & Qafiya)
3. Iqa' (إِيقَاع)    — Song Prompt & Maqam Production Agent (grounded in 1,098 4_song_prompts)
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys
from typing import Any

SHA_DB = pathlib.Path("/Users/mortadagzar/Documents/allsahib/chun/sha_DB")
TRANSCRIPTS_SRC = SHA_DB / "real talks" / "transcripts" / "src"
sys.path.insert(0, str(TRANSCRIPTS_SRC))
sys.path.insert(0, str(SHA_DB / "agents"))

from retrieval.iraqi_rag_client import BaghdadiRAGClient, call_with_fallback
from prosody_validator import validate_lyrics, normalize_ar
from poetic_craft import (
    PoeticEngine,
    build_critic_rewrite_messages,
    build_writer_messages,
    evaluate_poem,
)


DIGNIFIED_THEMES = {
    "neighborhood_memory": "ذكريات الدربونة القديمة والبيت والجار والچاي الصباحي",
    "quiet_dignity": "عزة النفس والصبر والعتاب الراقي بلا انكسار ولا تجريح",
    "exile_longing": "الحنين لبغداد ودجلة وصوت الأهل بالصوت البعيد",
    "parents_gratitude": "تعب الأب والأم وتضحيتهم الصامتة بالبيت العراقي",
    "working_day_hope": "كفاح الإنسان البسيط الصبح وعزمه رغم تعب الدنيا",
    "unspoken_affection": "محبة محترمة وصادقة بلا ابتذال ولا مبالغة سوقية",
}


class LahjaAgent:
    """Agent 1: Iraqi Dialect Agent (لَهْجَة)."""

    name = "Lahja (لَهْجَة)"
    role = "Iraqi Dialect & Conversational Style Specialist"

    def __init__(self) -> None:
        self.client = BaghdadiRAGClient(
            config_path=SHA_DB / "real talks" / "transcripts" / "configs" / "project_config.yaml",
            prompt_path=SHA_DB / "real talks" / "transcripts" / "prompts" / "iraqi_dialect_system_prompt.md",
        )

    def build_prompt(self, query: str, gender: str = "neutral", register: str = "natural") -> list[dict[str, str]]:
        return self.client.build_messages(query, mode="respond_iraqi", addressee_gender=gender, register=register)


class QaseedaAgent:
    """Agent 2: Iraqi Lyrics & Prosody Agent (قَصِيدَة)."""

    name = "Qaseeda (قَصِيدَة)"
    role = "Creative Iraqi dialect Lyricist (Wazn, Qafiya & Anti-Cliche Craft)"

    def __init__(self) -> None:
        idx_path = SHA_DB / "agents" / "data" / "qaseeda_high_craft_index.json"
        self.entries: list[dict[str, Any]] = json.loads(idx_path.read_text(encoding="utf-8"))["entries"]
        self.lahja = LahjaAgent()

    def retrieve_exemplars(self, topic: str, top_k: int = 3) -> list[dict[str, Any]]:
        q_tokens = set(normalize_ar(topic).split())
        scored = []
        for e in self.entries:
            norm = normalize_ar(f"{e['title_ar']} {e['theme']} {e['sample_stanza']}")
            overlap = sum(1 for t in q_tokens if len(t) >= 2 and t in norm)
            score = overlap * 2.0 + e["craft_score"] * 0.25
            scored.append((score, e))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [e for _, e in scored[:top_k]]

    def build_prompt(self, topic: str, meter_style: str = "iraqi_tarab_ballad", gender: str = "neutral") -> list[dict[str, str]]:
        exemplars = self.retrieve_exemplars(topic, top_k=3)
        dialect_views = self.lahja.client.retrieve_multiview(topic)

        ex_block = "\n\n".join(
            f"### Exemplar ({e['song_id']} | form={e['poetic_form']} | rawi={e['rhyme_anchor']})\n{e['sample_stanza']}"
            for e in exemplars
        )
        dialect_lines = "\n".join(f"- {h['text'][:160]}" for h in dialect_views["conversational_flow"])

        system_prompt = f"""You are **{self.name}**, a master Iraqi dialect lyricist.

## Core Creative & Ethical Mandate
1. **Dignified, Real Human Subjects:** Write about real, respectful, emotionally honest Iraqi life (quiet neighborhoods, rain on mud-brick alleys, tea on the bench, parents' silent sacrifice, dignity after parting, longing for Baghdad). NEVER write silly, vulgar, shallow, or stereotypical pop lyrics.
2. **Zero Clichés:** Strictly FORBIDDEN: «تعال أشبعك حب», «أويل ويلي», «متخبل عليك», «قافل عليك», «فديت هذا الجمال», «سهر الليالي», «قلبي مجروح».
3. **Strict Wazn (الوزن والإيقاع):** Every line inside a stanza MUST share a balanced rhythmic beat count (within ±2 syllables/beats) so it sings effortlessly without stumbling.
4. **Strict Qafiya (القافية والروي):** Maintain a disciplined end-rhyme (e.g., AAAA in Chorus, ABAB or AABB in Verses) with an authentic Iraqi rawi.
5. **Authentic Iraqi dialect (`ar-IQ-baghdadi`):** Use `گ` (`/g/`) for Gilit hard-g (`گال`, `نگدر`, `طريگ`) and `چ` (`/tʃ/`) for `/ch/` (`چان`, `چاي`, `هيچ`). Keep plain `ك` for `/k/` (`كتاب`, `كلام`, `كل`) and `ق` for classical/religious or Mosuli words. Leave the heart family (`گلب`, `گلبي`, `گلبك`, `گلبچ`, `الگلب`) completely bare (no sukun or diacritic on Lam) so it keeps the dark velarized Lam. Use Iraqi `گُتلك` (never Southern `گِتلك`), and zero word-final classical I'rab or Tanween. Match addressee gender strictly (`-ك`: `عيونك`, `بيك`, `وياك` for male; `-چ`: `عيونچ`, `بيچ`, `وياچ` for female; 1st-person/neutral when `gender=neutral`).
6. **Structure:** `[المقدمة]`, `[الكورس]`, `[الكوبليه الأول]`, `[الكوبليه الثاني]`, `[الكورس]`, `[الخاتمة]`.

## Reference High-Craft Iraqi Lyrics (From 3,302-Song Corpus — Style Inspiration Only)
{ex_block}

## Living Iraqi Dialect Speech Rhythm (From Lahja)
{dialect_lines}
"""
        user_msg = (
            f"Write an original, respectful, deeply human Iraqi dialect song.\n"
            f"Topic / Feeling: {topic}\n"
            f"Meter / Form: {meter_style}\n"
            f"Addressee gender context: {gender}"
        )
        return [{"role": "system", "content": system_prompt}, {"role": "user", "content": user_msg}]

    def validate(self, lyrics_text: str) -> dict[str, Any]:
        return validate_lyrics(lyrics_text)

    def generate_and_verify(
        self, topic: str, call_llm: Any, meter_style: str = "iraqi_tarab_ballad", gender: str = "neutral"
    ) -> dict[str, Any]:
        """Generate lyrics, run Prosody + 6-Pillar Poetic Craft gate, and self-critique/repair if needed."""
        msgs = self.build_prompt(topic, meter_style=meter_style, gender=gender)
        draft = call_llm(msgs[0]["content"], msgs[1]["content"])
        report = self.validate(draft)
        poetic_eval = evaluate_poem(draft, tradition="ar-IQ", require_case_c_tashkeel=False)
        report["poetic_evaluation"] = poetic_eval
        if report["passed"] and poetic_eval["passed"]:
            return {"lyrics": draft, "validation": report, "repaired": False}

        repairs = list(report.get("repair_instructions", []))
        for r in poetic_eval.get("repair_instructions", []):
            if r not in repairs:
                repairs.append(r)
        critic_msgs = build_critic_rewrite_messages(
            draft=draft,
            topic=topic,
            eval_report={**poetic_eval, "repair_instructions": repairs},
            tradition="ar-IQ",
        )
        revised = call_llm(critic_msgs[0]["content"], critic_msgs[1]["content"])
        revised_report = self.validate(revised)
        revised_report["poetic_evaluation"] = evaluate_poem(
            revised, tradition="ar-IQ", require_case_c_tashkeel=False
        )
        return {"lyrics": revised, "validation": revised_report, "repaired": True}


class PoetAgent:
    """Agent 4: Multilingual Literary Poet Agent (EN first, AR-IQ Case-C, AR-MSA, FA, FR, ES)."""

    name = "Poet (شَاعِر)"
    role = "Multilingual Literary Poet (6-Pillar Craft + Self-Critique Rewriter)"

    def __init__(self, max_rewrites: int = 2) -> None:
        self.engine = PoeticEngine(max_rewrites=max_rewrites)
        idx_path = SHA_DB / "agents" / "data" / "qaseeda_high_craft_index.json"
        self.iraqi_entries: list[dict[str, Any]] = (
            json.loads(idx_path.read_text(encoding="utf-8"))["entries"]
            if idx_path.exists()
            else []
        )

    def _iraqi_exemplars(self, topic: str, top_k: int = 2) -> str:
        if not self.iraqi_entries:
            return ""
        q_tokens = set(normalize_ar(topic).split())
        scored = []
        for e in self.iraqi_entries:
            norm = normalize_ar(f"{e.get('title_ar', '')} {e.get('theme', '')} {e.get('sample_stanza', '')}")
            overlap = sum(1 for t in q_tokens if len(t) >= 2 and t in norm)
            score = overlap * 2.0 + e.get("poetic_composite_score", 3.0)
            scored.append((score, e))
        scored.sort(key=lambda x: x[0], reverse=True)
        return "\n\n".join(
            f"### {e['song_id']} ({e.get('dialect', 'ar-IQ')})\n{e['sample_stanza']}"
            for _, e in scored[:top_k]
        )

    def build_prompt(
        self,
        topic: str,
        lang: str | None = None,
        poetry_type: str = "deep_emotional",
        form: str | None = None,
        require_case_c_tashkeel: bool = False,
    ) -> tuple[list[dict[str, str]], dict[str, Any]]:
        exemplars = self._iraqi_exemplars(topic) if (lang or "").lower() in {"ar-iq", "iraqi", "iq"} else ""
        return build_writer_messages(
            topic=topic,
            tradition=lang,
            poetry_type=poetry_type,
            form=form,
            exemplars_block=exemplars,
            require_case_c_tashkeel=require_case_c_tashkeel,
        )

    def compose(
        self,
        topic: str,
        call_llm: Any,
        lang: str | None = None,
        poetry_type: str = "deep_emotional",
        form: str | None = None,
        require_case_c_tashkeel: bool = False,
    ) -> dict[str, Any]:
        exemplars = self._iraqi_exemplars(topic) if (lang or "").lower() in {"ar-iq", "iraqi", "iq"} else ""
        return self.engine.compose(
            topic=topic,
            call_llm=call_llm,
            tradition=lang,
            poetry_type=poetry_type,
            form=form,
            exemplars_block=exemplars,
            require_case_c_tashkeel=require_case_c_tashkeel,
        )


class IqaAgent:
    """Agent 3: Song Prompt & Maqam Production Agent (إِيقَاع)."""

    name = "Iqa' (إِيقَاع)"
    role = "Iraqi Maqam, Rhythm & Suno/Audio Production Prompt Architect"

    def __init__(self) -> None:
        idx_path = SHA_DB / "agents" / "data" / "iqa_prompts_index.json"
        self.entries: list[dict[str, Any]] = json.loads(idx_path.read_text(encoding="utf-8"))["entries"]

    def retrieve_references(self, mood_or_topic: str, top_k: int = 3) -> list[dict[str, Any]]:
        q_tokens = set(normalize_ar(mood_or_topic).lower().split())
        scored = []
        for e in self.entries:
            blob = normalize_ar(f"{e['title_ar']} {e['maqam']} {e['iqa_rhythm']} {e['vocal_profile']}").lower()
            overlap = sum(1 for t in q_tokens if len(t) >= 2 and t in blob)
            scored.append((overlap, e))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [e for _, e in scored[:top_k]]

    def build_prompt(self, lyrics_or_topic: str, mood: str = "warm nostalgic Baghdadi") -> list[dict[str, str]]:
        refs = self.retrieve_references(mood, top_k=3)
        ref_block = "\n".join(
            f"- {r['song_id']}: Maqam={r['maqam']}, BPM={r['bpm']}, Iqa={r['iqa_rhythm']}, Vocal={r['vocal_profile']}"
            for r in refs
        )
        system_prompt = f"""You are **{self.name}**, an Iraqi Maqam & music production prompt architect.
Given Iraqi lyrics or a song brief, produce a clean, production-ready musical & vocal direction sheet:
1. Maqam (e.g., Bayati, Hijaz, Rast, Saba, Lami) & microtonal inflection notes.
2. Exact BPM, Time Signature, and Iraqi Iqa' (e.g., Jurjina 10/8, Wahda w Nisf, Khashaba, Chobi).
3. Authentic Acoustic/Modern Ensemble (Oud, Joza, Santur, Ney, Riqq, Duff/Khashaba).
4. Case C Vocal Phonetics: native Iraqi dialect `گ` / `چ`, dark velarized Lam on `گَلب`, no final classical I'rab.
5. Chronological Section Map (`[0:00]` Intro → Chorus → Verse 1 → Verse 2 → Outro).

## Reference Production Specs (From 1,098 4_song_prompts)
{ref_block}
"""
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Mood: {mood}\n\nLyrics / Brief:\n{lyrics_or_topic}"},
        ]


def main() -> None:
    parser = argparse.ArgumentParser(description="sha_DB Named Agent Suite: Lahja, Qaseeda, Iqa', Poet")
    parser.add_argument("--agent", required=True, choices=["lahja", "qaseeda", "iqa", "poet", "pipeline"])
    parser.add_argument("--query", required=True, help="Topic, prompt, or user message")
    parser.add_argument("--gender", default="neutral", choices=["M", "F", "neutral"])
    parser.add_argument("--lang", default=None, help="Tradition code for --agent poet (en, ar-IQ, ar-MSA, fa, fr, es)")
    parser.add_argument("--poetry-type", default="deep_emotional", help="Poetry type for model routing")
    parser.add_argument("--model", default="gemini-2.5-pro", help="Primary model (default: gemini-2.5-pro)")
    parser.add_argument("--call-gemini", action="store_true", help="Execute via Gemini Pro with OpenRouter & AI Studio Flash/Gemma fallback")
    args = parser.parse_args()

    if args.agent == "lahja":
        msgs = LahjaAgent().build_prompt(args.query, gender=args.gender)
        out = {"agent": LahjaAgent.name, "messages": msgs}
    elif args.agent == "qaseeda":
        msgs = QaseedaAgent().build_prompt(args.query, gender=args.gender)
        out = {"agent": QaseedaAgent.name, "messages": msgs}
    elif args.agent == "iqa":
        msgs = IqaAgent().build_prompt(args.query)
        out = {"agent": IqaAgent.name, "messages": msgs}
    elif args.agent == "poet":
        msgs, meta = PoetAgent().build_prompt(args.query, lang=args.lang, poetry_type=args.poetry_type)
        out = {"agent": PoetAgent.name, "meta": meta, "messages": msgs}
    else:
        q_agent = QaseedaAgent()
        i_agent = IqaAgent()
        out = {
            "pipeline": ["Lahja (لَهْجَة)", "Qaseeda (قَصِيدَة)", "Iqa' (إِيقَاع)"],
            "qaseeda_prompt": q_agent.build_prompt(args.query, gender=args.gender),
            "iqa_prompt": i_agent.build_prompt(args.query),
        }

    if args.call_gemini and args.agent == "pipeline":
        used_models: list[str] = []

        def _call(sys_p: str, usr_p: str) -> str:
            txt, used = call_with_fallback(sys_p, usr_p, preferred_model=args.model)
            used_models.append(used)
            return txt

        q_res = QaseedaAgent().generate_and_verify(args.query, _call, gender=args.gender)
        i_msgs = IqaAgent().build_prompt(q_res["lyrics"], mood=args.query)
        i_res = _call(i_msgs[0]["content"], i_msgs[1]["content"])
        print(json.dumps({
            "pipeline": ["Lahja", "Qaseeda (Verified)", "Iqa'"],
            "models_used": used_models,
            "repaired": q_res["repaired"],
            "prosody_validation": q_res["validation"],
            "lyrics": q_res["lyrics"],
            "song_prompt": i_res,
        }, ensure_ascii=False, indent=2))
    elif args.call_gemini and args.agent != "pipeline":
        def _call(sys_p: str, usr_p: str) -> str:
            txt, _ = call_with_fallback(sys_p, usr_p, preferred_model=args.model)
            return txt

        if args.agent == "qaseeda":
            res = QaseedaAgent().generate_and_verify(args.query, _call, gender=args.gender)
            print(res["lyrics"])
            print("\n=== PROSODY VALIDATION (repaired=%s) ===" % res["repaired"])
            print(json.dumps(res["validation"], ensure_ascii=False, indent=2))
        elif args.agent == "poet":
            res = PoetAgent().compose(args.query, _call, lang=args.lang, poetry_type=args.poetry_type)
            print(res["poem"])
            print("\n=== 6-PILLAR POETIC EVALUATION (rewritten=%s) ===" % res["rewritten"])
            print(json.dumps(res["evaluation"], ensure_ascii=False, indent=2))
        else:
            print(_call(out["messages"][0]["content"], out["messages"][1]["content"]))
    else:
        print(json.dumps(out, ensure_ascii=False, indent=2)[:2500])


if __name__ == "__main__":
    main()

