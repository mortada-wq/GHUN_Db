"""Audit staged audio, then optionally split entire tracks for ACE-Step on a larger disk."""
import argparse
import csv
import hashlib
import json
import subprocess
import wave
from pathlib import Path

from stage_railway import HERE, plan


def duration(path):
    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path)) as stream:
                if stream.getnframes():
                    return stream.getnframes() / stream.getframerate()
        except wave.Error:
            pass
    seconds = float(subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
        "format=duration", "-of", "csv=p=0", str(path)
    ]))
    if not seconds > 0:
        raise ValueError(path)
    return seconds


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def prepare(folder, chunks):
    with (HERE / "railway_inventory.csv").open() as f:
        labels = {key: row["vocal"] for row in csv.DictReader(f) for key in json.loads(row["keys"])}
    records = []
    for uid, key, size, caption in plan():
        src = folder / (uid + Path(key).suffix)
        if src.stat().st_size != size:
            raise ValueError(key)
        records.append((src, key, duration(src), caption, labels[key]))
    with (folder / "verified.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["filename", "key", "seconds", "vocal", "sha256"])
        for src, key, seconds, _, vocal in records:
            writer.writerow([src.name, key, seconds, vocal, digest(src)])
    print(len(records), "objects,", sum(r[2] for r in records) / 3600, "hours")
    if not chunks:
        return
    chunks.mkdir(parents=True, exist_ok=False)
    samples = []
    for src, key, seconds, caption, vocal in records:
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-xerror", "-i", str(src),
                        "-map", "0:a:0", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le",
                        "-f", "segment", "-segment_time", "30", "-reset_timestamps", "1",
                        str(chunks / (src.stem + "-%05d.wav"))], check=True)
        total = 0
        for clip in sorted(chunks.glob(src.stem + "-*.wav")):
            length = duration(clip)
            total += length
            samples.append(dict(id=clip.stem, filename=clip.name, audio_path=str(clip.resolve()),
                                caption=caption, duration=length, is_instrumental=vocal == "false",
                                lyrics="[Instrumental]" if vocal == "false" else "",
                                language="unknown", custom_tag="iraqi maqam", labeled=True))
        if not total or abs(total - seconds) > max(1, seconds * .01):
            raise ValueError(f"Duration mismatch for {key}")
    metadata = dict(name="maqam_railway", num_samples=len(samples), custom_tag="iraqi maqam",
                    all_instrumental=False)
    (chunks / "dataset.json").write_text(json.dumps(dict(metadata=metadata, samples=samples),
                                                   ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--chunks", type=Path)
    args = parser.parse_args()
    prepare(args.folder, args.chunks)
