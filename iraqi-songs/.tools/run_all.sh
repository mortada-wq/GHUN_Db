#!/bin/zsh
# Transcribe all 123 songs (descending) that lack raw output; safe to re-run / resume.
cd "/Users/mortadagzar/Documents/allsahib/chun/112 songs _temp"
files=(${(f)"$(ls -1 *.mp3 *.webm *.flv.mp3 2>/dev/null | sort -t'-' -k3,3nr)"})
echo "Total ordered files: ${#files[@]}"
for f in "${files[@]}"; do
  if [[ -f ".tools/raw/${f}.raw.json" ]]; then
    echo "SKIP $f"
  else
    echo "START $(date +%H:%M:%S) $f"
    ./.venv-whisper/bin/python .tools/transcribe_mlx.py "$f" 2>&1 | grep -E "DONE|Error|error" | tail -2
  fi
done
echo "ALL DONE $(date)"
