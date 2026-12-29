import json, os, sys, time
import mlx_whisper

BASE = os.getcwd()
RAW = os.path.join(BASE, ".tools", "raw")
os.makedirs(RAW, exist_ok=True)
MODEL = "mlx-community/whisper-large-v3-turbo"

def transcribe(path):
    name = os.path.basename(path)
    out = os.path.join(RAW, name + ".raw.json")
    if os.path.exists(out):
        print(f"SKIP (exists): {name}", flush=True); return
    t0 = time.time()
    stem = name.rsplit(" - ", 2)
    title = stem[0] if len(stem) >= 1 else name
    singer = stem[1] if len(stem) >= 2 else ""
    prompt = f"أغنية عراقية شعبية بعنوان {title} يغنيها {singer}. كلمات باللهجة العراقية."
    r = mlx_whisper.transcribe(
        path, path_or_hf_repo=MODEL, language="ar",
        initial_prompt=prompt, word_timestamps=True,
        condition_on_previous_text=False, temperature=0.0,
    )
    segs = []
    for s in r.get("segments", []):
        words = [{"word": w["word"].strip(), "start": round(w["start"], 3), "end": round(w["end"], 3)} for w in s.get("words", []) if w["word"].strip()]
        segs.append({"start": round(s["start"], 3), "end": round(s["end"], 3), "text": s["text"].strip(), "words": words})
    data = {"source": name, "segments": segs}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"DONE {name}: {len(segs)} segs, {sum(len(s['words']) for s in segs)} words, {time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    for f in sys.argv[1:]:
        transcribe(f)
