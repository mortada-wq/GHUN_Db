import re
p = ".venv-whisper/lib/python3.14/site-packages/mlx_whisper/decoding.py"
s = open(p, encoding="utf-8").read()
old = '        if options.beam_size > 1:'
if old in s:
    s = s.replace(old, '        if options.beam_size > 99:', 1)
    open(p, "w", encoding="utf-8").write(s)
    print("patched beam check")
else:
    print("pattern not found; showing context")
    for i, line in enumerate(s.splitlines()):
        if "Beam search" in line or "beam_size" in line:
            print(i+1, line)
