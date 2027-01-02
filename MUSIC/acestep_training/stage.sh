#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${MAQAM_BUCKET:?Set MAQAM_BUCKET to your Railway bucket}"
export MAQAM_STAGE_DIR=/workspace/maqam_audio
command -v ffmpeg
command -v ffprobe
python - <<'PY'
import boto3, json, os, subprocess, sys, tempfile
from pathlib import Path
s3 = boto3.client('s3', endpoint_url='https://t3.storageapi.dev', region_name='auto')
pages = s3.get_paginator('list_objects_v2').paginate(Bucket=os.environ['MAQAM_BUCKET'])
sizes = {o['Key']:o['Size'] for page in pages for o in page.get('Contents',[])
         if o['Key'].lower().endswith(('.wav','.mp3'))}
if len(sizes) != 352 or sum(sizes.values()) != 5027634628:
    raise SystemExit('Bucket differs from verified snapshot. Refresh inventory before training.')
with tempfile.TemporaryDirectory() as tmp:
    listing = Path(tmp)/'listing.json'
    listing.write_text(json.dumps({'Contents':[dict(Key=k,Size=s) for k,s in sizes.items()]}))
    subprocess.run([sys.executable,'build_full_inventory.py','--listing',str(listing)],check=True)
Path('railway_sizes.json').write_text(json.dumps(sizes))
PY
python stage_railway.py
python prepare_full.py "$MAQAM_STAGE_DIR" --chunks /workspace/maqam_chunks
