import json, os, sys, time
from faster_whisper import WhisperModel

BASE = "/Users/mortadagzar/Documents/allsahib/chun/112 songs _temp"
RAW = os.path.join(BASE, ".tools", "raw")

def transcribe(path, model):
    name = os.path.basename(path)
    out = os.path.join(RAW, name + ".raw.json")
    if os.path.exists(out):
        print(f"SKIP (exists): {name}"); return
    t0 = time.time()
    # initial prompt biases toward Iraqi singing vocabulary + title/singer from filename
    stem = name.rsplit(" - ", 2)
    title = stem[0] if len(stem) >= 1 else name
    singer = stem[1] if len(stem) >= 2 else ""
    prompt = f"أغنية عراقية شعبية بعنوان {title} يغنيها {singer}. كلمات باللهجة العراقية."
    segments, info = model.transcribe(
        path, language="ar", initial_prompt=prompt,
        beam_size=5, word_timestamps=True, vad_filter=False,
        condition_on_previous_text=False,
    )
    segs = []
    for s in segments:
        words = [{"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)} for w in (s.words or []) if w.word.strip()]
        segs.append({"start": round(s.start, 3), "end": round(s.end, 3), "text": s.text.strip(), "words": words})
    data = {"source": name, "duration": info.duration, "language": info.language, "segments": segs}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"DONE {name}: {len(segs)} segs, {sum(len(s['words']) for s in segs)} words, {time.time()-t0:.0f}s -> {out}")

if __name__ == "__main__":
    model_name = sys.argv[1] if len(sys.argv) > 1 else "large-v3-turbo"
    files = sys.argv[2:]
    print(f"Loading model {model_name} (cpu/int8)...")
    model = WhisperModel(model_name, device="cpu", compute_type="int8", num_workers=4)
    for f in files:
        transcribe(f, model)
