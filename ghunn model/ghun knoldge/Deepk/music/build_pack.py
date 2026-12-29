#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the shared Arabic music knowledge pack.

Sources live in this folder as hand-written markdown with a small front matter.
The build produces the artifacts the apps consume:

    dist/ghun-knowledge-block.md   compact block for the turn system prompt
    dist/arabic-music.jsonl        one row per heading section, with citations
    dist/manifest.json             hashes and counts, so a change is visible

Usage:
    python3 knowledge/music/build_pack.py
    python3 knowledge/music/build_pack.py --check   # fail if dist/ is stale

Standard library only. No network, no secrets, deterministic output.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"
SOURCE_FILES = sorted(p for p in HERE.glob("[0-9][0-9]-*.md"))
SOURCES_FILE = HERE / "SOURCES.md"
BLOCK_SOURCE = HERE / "00-essentials.md"

FRONT_MATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
SOURCE_ROW_RE = re.compile(r"^\|\s*([a-z0-9][a-z0-9-]*)\s*\|(.+)\|\s*$", re.M)


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_front_matter(text: str) -> tuple[dict, str]:
    """Return (metadata, body). Missing front matter is an error for a source file."""
    match = FRONT_MATTER_RE.match(text)
    if not match:
        raise SystemExit(f"missing front matter: a knowledge file must start with ---")
    meta: dict = {}
    for raw in match.group(1).splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        if key == "sources":
            value = [item.strip() for item in value.strip("[]").split(",") if item.strip()]
        meta[key] = value
    return meta, text[match.end():]


def load_sources() -> dict[str, dict]:
    """Parse the reference table in SOURCES.md: | id | name | url | license |."""
    if not SOURCES_FILE.exists():
        raise SystemExit(f"missing {SOURCES_FILE}")
    rows: dict[str, dict] = {}
    for match in SOURCE_ROW_RE.finditer(SOURCES_FILE.read_text(encoding="utf-8")):
        source_id = match.group(1)
        if source_id in {"id", "---------"}:
            continue
        cells = [cell.strip() for cell in match.group(2).split("|")]
        if len(cells) < 3:
            continue
        rows[source_id] = {
            "id": source_id,
            "name": cells[0],
            "url": cells[1],
            "license": cells[2],
        }
    return rows


def split_sections(body: str) -> list[tuple[str, str]]:
    """Split markdown on level-2 headings. The text before the first one becomes a section too."""
    parts = re.split(r"\n(?=## )", body)
    sections: list[tuple[str, str]] = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        heading = ""
        if part.startswith("## "):
            heading = part.splitlines()[0][3:].strip()
        if heading or sections:
            sections.append((heading, part))
        else:
            # A preamble before the first heading is kept under the file title.
            sections.append(("", part))
    return sections


def build() -> tuple[dict[str, str], dict]:
    sources = load_sources()
    missing: list[str] = []
    rows: list[dict] = []
    files_meta: list[dict] = []
    block_lines: list[str] = []

    for path in SOURCE_FILES:
        text = path.read_text(encoding="utf-8")
        meta, body = read_front_matter(text)
        topic = meta.get("topic", "")
        authority = meta.get("authority", "needs-review")
        lang = meta.get("lang", "ar")
        cited = meta.get("sources", [])
        for source_id in cited:
            if source_id not in sources:
                missing.append(f"{path.name}: source id '{source_id}' is not in SOURCES.md")

        sections = split_sections(body)
        for index, (heading, section_text) in enumerate(sections, start=1):
            rows.append(
                {
                    "id": f"{topic}--{path.stem}--{index:02d}",
                    "topic": topic,
                    "file": f"knowledge/music/{path.name}",
                    "heading": heading,
                    "authority": authority,
                    "lang": lang,
                    "sources": [sources[s] for s in cited if s in sources],
                    "chars": len(section_text),
                    "sha256": sha256(section_text),
                    "text": section_text,
                }
            )

        files_meta.append(
            {
                "path": f"knowledge/music/{path.name}",
                "sha256": sha256(text),
                "topic": topic,
                "authority": authority,
                "sections": len(sections),
            }
        )

        if path == BLOCK_SOURCE:
            block_lines.append(body.strip())

    if missing:
        raise SystemExit("unresolved sources:\n  " + "\n  ".join(missing))

    block = "\n\n".join(block_lines)
    block = (
        block
        + "\n\n---\n"
        + "_هذه الخلاصة من حزمة المعرفة المشتركة `knowledge/music` (sha_DB). "
        + "للتفاصيل استعمل خدمة المعرفة؛ وإن لم تتوفر معلومة موثقة فقل ذلك صراحةً._\n"
    )

    jsonl = "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n"
    manifest = {
        "schema": "sha_db.music-pack/1",
        "builder": "knowledge/music/build_pack.py",
        "block": "knowledge/music/dist/ghun-knowledge-block.md",
        "corpus": "knowledge/music/dist/arabic-music.jsonl",
        "files": files_meta,
        "counts": {
            "files": len(files_meta),
            "sections": len(rows),
            "chars": sum(row["chars"] for row in rows),
            "block_chars": len(block),
            "sources": len(sources),
        },
        "topics": sorted({row["topic"] for row in rows if row["topic"]}),
    }
    ts_block = block.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${")
    ts_module = (
        "/**\n"
        " * Generated by knowledge/music/build_pack.py — do not edit by hand.\n"
        " * Drop-in replacement for deploy/scenario3/knowledge.ts in ugun.fun-mobile:\n"
        " * it exports the same knowledgeBlock() function, with the shared, cited digest.\n"
        " */\n\n"
        "export function knowledgeBlock(): string {\n"
        "  return `" + ts_block + "`;\n"
        "}\n"
    )
    manifest["tsModule"] = "knowledge/music/dist/ghun-knowledge.ts"
    outputs = {
        "manifest.json": json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        "arabic-music.jsonl": jsonl,
        "ghun-knowledge-block.md": block,
        "ghun-knowledge.ts": ts_module,
    }
    return outputs, manifest


def main(argv: list[str]) -> int:
    check = "--check" in argv
    outputs, manifest = build()
    DIST.mkdir(parents=True, exist_ok=True)

    stale: list[str] = []
    for name, content in outputs.items():
        target = DIST / name
        current = target.read_text(encoding="utf-8") if target.exists() else None
        if check:
            if current != content:
                stale.append(name)
        else:
            if current != content:
                target.write_text(content, encoding="utf-8")
                print(f"wrote {target.relative_to(HERE.parent.parent)}")

    counts = manifest["counts"]
    summary = (
        f"{counts['files']} files, {counts['sections']} sections, "
        f"{counts['chars']} chars, block {counts['block_chars']} chars, "
        f"{counts['sources']} sources"
    )
    if check:
        if stale:
            print(f"stale artifacts: {', '.join(stale)}")
            print("run: python3 knowledge/music/build_pack.py")
            return 1
        print(f"dist/ is up to date ({summary})")
        return 0
    print(f"built dist/ ({summary})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
