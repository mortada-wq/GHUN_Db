"""Build an all-track training inventory. Optionally compare an AWS CLI list-objects-v2 JSON export."""
import argparse
import csv
import json
import re
import unicodedata
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[1] / "maqams-instrumental"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--listing", type=Path)
args = parser.parse_args()
rows = {}

def add(filename, uid, source, caption, split="", vocal="unknown"):
    if filename in rows:
        raise ValueError(filename)
    rows[filename] = dict(id=uid, audio_file=filename, source=source, split="train",
                          original_split=split, vocal=vocal, caption=caption)

for path in sorted(root.glob("*.md")):
    body = path.read_text(encoding="utf8")
    fields = dict(re.findall(r'^([a-z_]+): (.+)$', body, re.M))
    if "audio_file" not in fields:
        continue
    caption = body.split("## 3. Description & Caption", 1)[1].split("## 4.")[0].strip()
    add(fields["audio_file"].strip('"'), fields["track_id"].strip('"'), path.name,
        caption, fields["split"].strip('"'), fields["vocal"])

for item in json.loads((root / "mp3/sources.json").read_text()):
    name = item["stem"] + ".mp3"
    if name not in rows:
        add(name, f"source-{item['index']:02}", "mp3/sources.json", item["title"])

for path in sorted(root.glob("*.reason.json")):
    item = json.loads(path.read_text())
    uid = item["clip_id"]
    add(uid, uid, path.name, item["notes"], item["clip_disposition"],
        "false" if item["clip_disposition"] == "instrumental_only" else "unknown")
    rows[uid]["audio_file"] = ""  # Only the clip stem is documented.

if args.listing:
    listing = json.loads(args.listing.read_text())
    if listing.get("IsTruncated") or listing.get("NextToken"):
        parser.error("Export all pages before comparing")
    objects = listing["Contents"]
    unmatched = {o["Key"] for o in objects if o["Key"].lower().endswith((".wav", ".mp3"))}
    for key, row in rows.items():
        expected = [key] if row["audio_file"] else [key + ext for ext in (".wav", ".mp3")]
        matches = [o["Key"] for o in objects if o["Size"] > 0 and
                   unicodedata.normalize("NFC", Path(o["Key"]).name) in expected]
        row["status"] = "missing" if not matches else "listed" if len(matches)==1 else "ambiguous"
        unmatched.difference_update(matches)
        row["keys"] = json.dumps(matches, ensure_ascii=False)
    print("Unmatched or ambiguous records:", sum(r["status"] != "listed" for r in rows.values()))

    for key in sorted(unmatched):
        rows[("extra", key)] = dict(status="unmatched_audio", keys=json.dumps([key], ensure_ascii=False))
    print("Additional or empty audio objects:", len(unmatched))

out = here / ("railway_inventory.csv" if args.listing else "full_training_inventory.csv")
with out.open("w", newline="", encoding="utf8") as f:
    writer = csv.DictWriter(f, fieldnames=next(iter(rows.values())), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows.values())
print(out, len(rows))
