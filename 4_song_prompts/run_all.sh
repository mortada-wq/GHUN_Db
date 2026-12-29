#!/bin/bash
# Resumable supervisor for download_youtube_mp3s.py.
# Runs passes over youtube_links.csv, retrying recorded failures, and stops when
# every song has an MP3, when free disk space is too low, or when two consecutive
# passes add no new files (persistent failures).
cd "$(dirname "$0")" || exit 1
LOG="download_supervisor.log"
MIN_FREE_GB=1.0
MAX_PASSES=20
pass=0
prev_count=$(ls "بنك الاغاني"/*.mp3 2>/dev/null | wc -l | tr -d ' ')
stale=0

while [ "$pass" -lt "$MAX_PASSES" ]; do
  pass=$((pass + 1))
  echo "=== pass $pass started $(date '+%Y-%m-%d %H:%M:%S') (mp3s: $prev_count) ===" >> "$LOG"
  python3 download_youtube_mp3s.py --min-free-gb "$MIN_FREE_GB" >> "$LOG" 2>&1
  rc=$?
  count=$(ls "بنك الاغاني"/*.mp3 2>/dev/null | wc -l | tr -d ' ')
  echo "=== pass $pass ended rc=$rc (mp3s: $count) ===" >> "$LOG"

  free_gb=$(python3 -c "import shutil; print(round(shutil.disk_usage('.').free/1e9, 2))")
  if python3 - "$free_gb" <<'EOF'
import sys
sys.exit(0 if float(sys.argv[1]) < 1.0 else 1)
EOF
  then
    echo "STOPPING: free space ${free_gb} GB is below the guard." >> "$LOG"
    break
  fi

  missing=$(python3 - <<'EOF'
import csv, os
rows = list(csv.DictReader(open('youtube_links.csv', encoding='utf-8-sig')))
files = set(os.listdir('بنك الاغاني'))
need = [r['song_id'] for r in rows if r.get('song_id','').strip()
        and not any(f.startswith(r['song_id'].strip() + ' - ') and f.endswith('.mp3') for f in files)]
print(len(need))
EOF
)
  echo "=== pass $pass: rows still without MP3: $missing ===" >> "$LOG"
  if [ "$missing" = "0" ]; then
    echo "ALL SONGS HAVE MP3 FILES." >> "$LOG"
    break
  fi

  if [ "$count" -le "$prev_count" ]; then
    stale=$((stale + 1))
  else
    stale=0
  fi
  prev_count=$count
  if [ "$stale" -ge 2 ]; then
    echo "STOPPING: two consecutive passes added no files." >> "$LOG"
    break
  fi

  sleep 60
done
echo "=== supervisor finished $(date '+%Y-%m-%d %H:%M:%S') ===" >> "$LOG"
