#!/usr/bin/env python3
"""
Stage and deploy iraqi-songs, maqams-instrumental, and maqams-vocal to private GitHub repo
mortada-wq/iraqi-maqamat-datasets:
  1. Stages all local metadata/lyrics/scripts (.md, .json, .txt, .csv, .py, .sh, .yaml)
     into a clean scratch Git repo (SF_DATALESS-safe) and pushes to main.
  2. Chunks all local .mp3/.wav/.webm audio across the 3 folders into <1.35 GB tar archives,
     uploading one chunk at a time to GitHub Release `v1.0-audio` and deleting each temp chunk
     immediately so local disk usage never exceeds 1.35 GB.
  3. Supports `--sync-metadata-only` for fast follow-up commits once maqams-vocal/*.md finishes!
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

SF_DATALESS = 0x40000000
MQ_ROOT = Path("/Users/mortadagzar/Documents/allsahib/maqamat")
SCRATCH = Path("/Users/mortadagzar/.gemini/antigravity/brain/c31d3202-9fe2-42f5-887a-13945c49c03d/scratch")
STAGE_REPO = SCRATCH / "iraqi_maqamat_git_stage"
TEMP_TAR_DIR = SCRATCH / "temp_release_tars"

REPO_SLUG = "mortada-wq/iraqi-maqamat-datasets"
RELEASE_TAG = "v1.0-audio"
TARGET_FOLDERS = ["iraqi-songs", "maqams-instrumental", "maqams-vocal", "atwar-rifi-and-maqamat"]

SKIP_DIRS = {".git", ".venv", ".venv-whisper", ".venv-ytdlp", "__pycache__", "node_modules", "_excluded_non_vocal"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".webm"}
SKIP_EXTS = {".part", ".pyc", ".pyo", ".ds_store"}
MAX_CHUNK_BYTES = 1_350_000_000  # 1.35 GB (< 2.0 GB GitHub Release limit)


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    print("+", " ".join(cmd[:8]) + (" ..." if len(cmd) > 8 else ""), flush=True)
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=check, text=True, capture_output=False)


def sync_metadata_tree() -> tuple[int, list[str], list[tuple[str, int]]]:
    """Copy all local non-audio metadata files into STAGE_REPO and collect local audio relative paths."""
    STAGE_REPO.mkdir(parents=True, exist_ok=True)
    copied_meta = 0
    dataless_skipped: list[str] = []
    audio_files: list[tuple[str, int]] = []

    for folder in TARGET_FOLDERS:
        src_root = MQ_ROOT / folder
        dst_root = STAGE_REPO / folder
        if dst_root.exists():
            shutil.rmtree(dst_root)
        dst_root.mkdir(parents=True, exist_ok=True)

        for dirpath, dirnames, filenames in os.walk(src_root):
            dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
            for fname in sorted(filenames):
                if fname == ".DS_Store":
                    continue
                fp = Path(dirpath) / fname
                rel_to_mq = fp.relative_to(MQ_ROOT).as_posix()
                ext = fp.suffix.lower()
                if ext in SKIP_EXTS:
                    continue
                try:
                    st = os.lstat(fp)
                except OSError:
                    continue

                if getattr(st, "st_flags", 0) & SF_DATALESS:
                    dataless_skipped.append(rel_to_mq)
                    continue

                if ext in AUDIO_EXTS:
                    if st.st_size > 0:
                        audio_files.append((rel_to_mq, st.st_size))
                    continue

                # Copy local metadata/script file
                dst_fp = STAGE_REPO / rel_to_mq
                dst_fp.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(fp, dst_fp)
                copied_meta += 1

    # Write .gitignore, download_audio.sh, and README.md
    (STAGE_REPO / ".gitignore").write_text(
        "*.mp3\n*.wav\n*.flac\n*.m4a\n*.webm\n*.part\n.DS_Store\n__pycache__/\n.venv*/\n",
        encoding="utf-8",
    )

    dl_script = f"""#!/usr/bin/env bash
set -euo pipefail
# Download and extract all chunked audio archives from GitHub Release `{RELEASE_TAG}`
# Requires either `gh` CLI (authenticated) or `GITHUB_TOKEN` env var.

REPO="{REPO_SLUG}"
TAG="{RELEASE_TAG}"

mkdir -p _release_downloads
echo "Downloading audio archives from $REPO ($TAG)..."
gh release download "$TAG" --repo "$REPO" --pattern "*.tar" --dir _release_downloads --clobber

for tarfile in _release_downloads/*.tar; do
  echo "Extracting $tarfile..."
  tar -xf "$tarfile"
  rm -f "$tarfile"
done
rmdir _release_downloads 2>/dev/null || true
echo "All audio files restored into iraqi-songs/, maqams-instrumental/, and maqams-vocal/!"
"""
    dl_fp = STAGE_REPO / "download_audio.sh"
    dl_fp.write_text(dl_script, encoding="utf-8")
    dl_fp.chmod(0o755)

    (STAGE_REPO / "ICLOUD_DATALESS_SKIPPED.json").write_text(
        json.dumps(
            {
                "note": "Files currently evicted to iCloud Drive (SF_DATALESS) on source Mac at packaging time.",
                "count": len(dataless_skipped),
                "files": dataless_skipped,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )

    total_audio_gb = sum(sz for _, sz in audio_files) / 1e9
    readme = f"""# Iraqi Maqāmāt & Authentic Songs Datasets

Private repository consolidating the three Iraqi music & maqām training folders:

1. **`iraqi-songs/`** — Iraqi Tarab, Reefi, and Authentic Song recordings & time-mapped Iraqi Case C tashkīl prompts (`4_song_*.md`, `.lyrics.json`, manifests).
2. **`maqams-instrumental/`** — Traditional Iraqi Maqām instrumental recordings (`.wav`) and musicological Markdown sidecars (`.md`).
3. **`maqams-vocal/`** — Classical Baghdadi Maqām, *Pesteh*/*Basta*, *Rīfī*, and Iraqi Vocal recordings (`001`–`407`) with Markdown metadata and validated Arabic/Iraqi tashkīl lyrics.

## Restoring Audio (`{len(audio_files)}` local audio files, `{total_audio_gb:.2f} GB`)

All metadata, Markdown lyrics, JSONs, and CSV manifests live directly in Git.
Audio files (`.mp3` / `.wav`) are attached as chunked `<1.35 GB` tar archives on GitHub Release **`{RELEASE_TAG}`** (zero Git LFS quota fees, fast streaming download onto RunPod):

```bash
bash download_audio.sh
```
"""
    (STAGE_REPO / "README.md").write_text(readme, encoding="utf-8")
    return copied_meta, dataless_skipped, audio_files


def git_commit_and_push(commit_msg: str) -> None:
    if not (STAGE_REPO / ".git").is_dir():
        run(["git", "init", "-b", "main"], cwd=STAGE_REPO)
        run(["git", "config", "user.name", "Mortada Gzar"], cwd=STAGE_REPO)
        run(["git", "config", "user.email", "mortada-wq@users.noreply.github.com"], cwd=STAGE_REPO)
        run(["git", "remote", "add", "origin", f"https://github.com/{REPO_SLUG}.git"], cwd=STAGE_REPO)

    run(["git", "add", "-A"], cwd=STAGE_REPO)
    status = subprocess.run(["git", "status", "--porcelain"], cwd=str(STAGE_REPO), capture_output=True, text=True)
    if not status.stdout.strip():
        print("No git changes to commit.")
        return
    run(["git", "commit", "-m", commit_msg], cwd=STAGE_REPO)
    run(["git", "push", "-u", "origin", "main"], cwd=STAGE_REPO)


def chunk_and_upload_audio(audio_files: list[tuple[str, int]]) -> None:
    TEMP_TAR_DIR.mkdir(parents=True, exist_ok=True)

    # Ensure release exists
    chk = subprocess.run(
        ["gh", "release", "view", RELEASE_TAG, "--repo", REPO_SLUG],
        capture_output=True, text=True,
    )
    if chk.returncode != 0:
        run([
            "gh", "release", "create", RELEASE_TAG,
            "--repo", REPO_SLUG,
            "--title", "v1.0 Audio Archives (iraqi-songs, maqams-instrumental, maqams-vocal)",
            "--notes", "Chunked <1.35 GB tar archives containing all local .mp3/.wav audio for iraqi-songs/, maqams-instrumental/, and maqams-vocal/. Run `bash download_audio.sh` to extract in-place.",
        ])

    # Check already uploaded release assets so restarts skip already-uploaded tarballs!
    existing_json = subprocess.run(
        ["gh", "release", "view", RELEASE_TAG, "--repo", REPO_SLUG, "--json", "assets"],
        capture_output=True, text=True, check=True,
    ).stdout
    uploaded_names = {a["name"] for a in json.loads(existing_json).get("assets", [])}

    # Group by top-level folder so archive names are clean: iraqi-songs-part01.tar, maqams-instrumental-part01.tar, maqams-vocal-part01.tar
    by_folder: dict[str, list[tuple[str, int]]] = {f: [] for f in TARGET_FOLDERS}
    for rel, sz in audio_files:
        top = rel.split("/", 1)[0]
        by_folder[top].append((rel, sz))

    manifest_chunks = []
    for folder in TARGET_FOLDERS:
        items = by_folder[folder]
        chunks: list[list[tuple[str, int]]] = []
        cur: list[tuple[str, int]] = []
        cur_bytes = 0
        for rel, sz in items:
            if cur and (cur_bytes + sz) > MAX_CHUNK_BYTES:
                chunks.append(cur)
                cur = []
                cur_bytes = 0
            cur.append((rel, sz))
            cur_bytes += sz
        if cur:
            chunks.append(cur)

        for idx, ch in enumerate(chunks, start=1):
            tar_name = f"{folder}-audio-part{idx:02d}-of-{len(chunks):02d}.tar"
            tar_fp = TEMP_TAR_DIR / tar_name
            file_list = [r for r, _ in ch]
            raw_bytes = sum(s for _, s in ch)

            if tar_name in uploaded_names:
                print(f"Skipping already-uploaded asset: {tar_name} ({len(file_list)} files)")
                manifest_chunks.append({"asset": tar_name, "folder": folder, "num_files": len(file_list), "bytes": raw_bytes})
                continue

            t0 = time.time()
            list_fp = TEMP_TAR_DIR / f"{tar_name}.filelist.txt"
            list_fp.write_text("\n".join(file_list) + "\n", encoding="utf-8")
            # Build tar archive directly from MQ_ROOT using --no-mac-metadata / COPYFILE_DISABLE=1
            env = os.environ.copy()
            env["COPYFILE_DISABLE"] = "1"
            subprocess.run(
                ["tar", "-cf", str(tar_fp), "-C", str(MQ_ROOT), "-T", str(list_fp)],
                env=env, check=True,
            )
            tar_size = tar_fp.stat().st_size
            h = hashlib.sha256()
            with tar_fp.open("rb") as fh:
                while buf := fh.read(4 * 1024 * 1024):
                    h.update(buf)
            sha = h.hexdigest()

            print(f"Uploading {tar_name} ({tar_size / 1e6:.1f} MB, {len(file_list)} files)...", flush=True)
            run(["gh", "release", "upload", RELEASE_TAG, str(tar_fp), "--repo", REPO_SLUG, "--clobber"])
            tar_fp.unlink(missing_ok=True)
            list_fp.unlink(missing_ok=True)
            print(f"Uploaded & cleaned temp {tar_name} in {time.time() - t0:.1f}s!", flush=True)

            manifest_chunks.append({
                "asset": tar_name,
                "folder": folder,
                "num_files": len(file_list),
                "tar_bytes": tar_size,
                "sha256": sha,
            })

    (STAGE_REPO / "AUDIO_RELEASE_MANIFEST.json").write_text(
        json.dumps(
            {
                "repo": REPO_SLUG,
                "release_tag": RELEASE_TAG,
                "total_audio_files": len(audio_files),
                "chunks": manifest_chunks,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    git_commit_and_push("Add AUDIO_RELEASE_MANIFEST.json for v1.0-audio release chunks")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sync-metadata-only", action="store_true")
    parser.add_argument("--message", default="Update metadata and validated Iraqi tashkeel lyrics")
    args = parser.parse_args()

    copied_meta, dl_skipped, audio_files = sync_metadata_tree()
    print(f"Staged {copied_meta} local metadata files; {len(audio_files)} local audio files; {len(dl_skipped)} iCloud dataless stubs skipped.")
    git_commit_and_push(args.message)

    if not args.sync_metadata_only:
        chunk_and_upload_audio(audio_files)


if __name__ == "__main__":
    main()
