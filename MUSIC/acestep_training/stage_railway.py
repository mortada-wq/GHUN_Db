"""Stage all listed Railway recordings with captions. Requires boto3 and ffmpeg."""
import csv
import json
import os
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def plan():
    sizes = json.loads((HERE / "railway_sizes.json").read_text())
    seen = set()
    with (HERE / "railway_inventory.csv").open() as f:
        for row in csv.DictReader(f):
            for index, key in enumerate(json.loads(row["keys"]), 1):
                if key in seen or sizes[key] <= 0:
                    raise ValueError(key)
                seen.add(key)
                yield f'{row["id"]}_{index}', key, sizes[key], row["caption"]
    if seen != sizes.keys():
        raise ValueError("Refresh Railway inventory before staging")


def stage(client, folder):
    entries = list(plan())
    folder.mkdir(parents=True, exist_ok=True)
    for uid, key, size, caption in entries:
        audio = folder / (uid + Path(key).suffix)
        if not audio.exists() or audio.stat().st_size != size:
            tmp = audio.with_suffix(".part")
            client.download_file(os.environ["MAQAM_BUCKET"], key, str(tmp))
            if tmp.stat().st_size != size:
                raise ValueError(key)
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i",
                            str(tmp), "-map", "0:a:0", "-f", "null", "-"], check=True)
            tmp.replace(audio)
        audio.with_suffix(".caption.txt").write_text(caption.strip() + "\n")
    print(f"Staged {len(entries)} audio files")


if __name__ == "__main__":
    import boto3
    client = boto3.client("s3", endpoint_url="https://t3.storageapi.dev", region_name="auto")
    stage(client, Path(os.environ.get("MAQAM_STAGE_DIR", "/workspace/maqam_audio")))
