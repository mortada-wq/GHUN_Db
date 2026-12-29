# -*- coding: utf-8 -*-
"""Fix ONE song's lyrics: clean raw whisper output, add full tashkeel, fill .lyrics.json.
Usage: python fix_song.py <LANG:file> <TASHKEEL:file> ...

Reads .tools/raw/<audio>.raw.json, writes <audio>.lyrics.json preserving template schema.
LANG file: lines "MM:SS<TAB>arabic text"  (timestamps used only to match words; output times come from whisper words)
TASHKEEL file: lines "MM:SS<TAB>fully vocalized text" must match LANG line count & order.
Words are re-timed from raw whisper words by proximity to segment start.
"""
import json, os, re, sys

BASE = os.getcwd()

def parse_lines(path):
    out = []
    for ln in open(path, encoding="utf-8"):
        ln = ln.rstrip("\n")
        if not ln.strip(): continue
        t, _, txt = ln.partition("\t")
        m, s = t.split(":"); sec = int(m)*60 + float(s)
        out.append((sec, txt.strip()))
    return out

def fmt(sec):
    m = int(sec // 60); s = sec - m*60
    return f"{m:02d}:{s:06.3f}"

def strip_diac(t):
    return re.sub(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06DC\u06DF-\u06E4\u06E7\u06E8\u06EA-\u06ED\u0640]", "", t)

def words_of(seg): return [w for w in seg.get("words", []) if re.search(r"[\u0600-\u06FF]", w["word"])]

def retime(words, start, end):
    """Stretch word times to fill [start,end] preserving relative gaps; returns list of (start,end)."""
    if not words: return []
    ws, we = words[0]["start"], words[-1]["end"]
    span = max(we - ws, 0.01); target = max(end - start, span)
    out = []
    for w in words:
        ns = start + (w["start"] - ws) / span * target
        ne = start + (w["end"] - ws) / span * target
        out.append((round(ns, 3), round(ne, 3)))
    return out

def build(audio, lang_lines, tash_lines):
    raw = json.load(open(os.path.join(BASE, ".tools", "raw", audio + ".raw.json"), encoding="utf-8"))
    segs = [s for s in raw["segments"] if strip_diac(s["text"]).strip() not in ("", "موسيقى")]
    assert len(lang_lines) == len(tash_lines), f"line count mismatch lang={len(lang_lines)} tash={len(tash_lines)}"
    lines = []
    for i, ((tsec, ltxt), (_, ttxt)) in enumerate(zip(lang_lines, tash_lines), 1):
        seg = min(segs, key=lambda s: abs(s["start"] - tsec)) if segs else None
        t_start = tsec; t_end = tsec + 4.0
        wt = []
        if seg:
            t_start, t_end = seg["start"], seg["end"]
            ws = words_of(seg)
            toks = ttxt.split()
            if ws and len(ws) == len(toks):
                wt = retime(ws, t_start, t_end)
            elif ws:
                # proportional split
                wt = [(t_start + (t_end-t_start)*k/len(toks), t_start + (t_end-t_start)*(k+1)/len(toks)) for k in range(len(toks))]
        words = []
        for k, tok in enumerate(ttxt.split()):
            w_start, w_end = (wt[k] if k < len(wt) else (t_start, t_start+0.3))
            words.append({"word": tok, "start": fmt(w_start), "end": fmt(w_end), "beat": None, "syllables": []})
        lines.append({
            "line_id": f"line_{i:03d}", "start": fmt(t_start), "end": fmt(t_end),
            "lyrics_arabic": ttxt, "dialect_normalized_arabic": ltxt,
            "phonetic_notes": "Iraqi dialect; full tashkeel added.",
            "performance": {"vocal_texture": "", "energy": "", "ornaments": []},
            "words": words,
        })
    return lines

def main():
    audio = sys.argv[1]; lang = parse_lines(sys.argv[2]); tash = parse_lines(sys.argv[3])
    lj_path = os.path.join(BASE, audio + ".lyrics.json")
    doc = json.load(open(lj_path, encoding="utf-8"))
    lines = build(audio, lang, tash)
    first, last = lines[0]["start"], lines[-1]["end"]
    doc["status"] = "transcribed_tashkeel_complete"
    doc["sections"] = [
        {"section_id": "intro_001", "tag": "[Intro]", "start": "00:00.000", "end": first,
         "metadata": {"bpm": None, "rhythm": "", "maqam_or_key": "", "poetic_meter": "instrumental", "performance_directives": ["[Instrumental]"]}, "lines": []},
        {"section_id": "verse_001", "tag": "[Verse]", "start": first, "end": last,
         "metadata": {"bpm": None, "rhythm": "", "maqam_or_key": "", "poetic_meter": "", "performance_directives": ["[Verse]"]}, "lines": lines},
    ]
    with open(lj_path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2)
    print(f"WROTE {lj_path}: {len(lines)} lines, {first} -> {last}")

if __name__ == "__main__":
    main()
