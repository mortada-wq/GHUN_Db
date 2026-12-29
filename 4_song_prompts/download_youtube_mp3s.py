#!/usr/bin/env python3
"""Resolve YouTube *search* URLs in youtube_links.csv to their top video
and download each as MP3 into بنك الاغاني/, named "<song_id> - <title_ar>.mp3".

Resumable: skips files that already exist and appends one row per song to
youtube_downloads_manifest.csv (flushed after every row), so re-running
continues where the previous run stopped. The yt-dlp download archive is
intentionally not used because different songs can share one video id.

Usage:
  python3 download_youtube_mp3s.py                    # all rows
  python3 download_youtube_mp3s.py --limit 3          # smoke test
  python3 download_youtube_mp3s.py --start 100        # from row index 100
  python3 download_youtube_mp3s.py --cookies cookies.txt
"""
import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

BASE = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(BASE, "youtube_links.csv")
OUT_DIR = os.path.join(BASE, "بنك الاغاني")
MANIFEST_PATH = os.path.join(BASE, "youtube_downloads_manifest.csv")
ARCHIVE_PATH = os.path.join(OUT_DIR, "download_archive.txt")

MANIFEST_FIELDS = [
    "song_id", "title_ar", "search_url", "matched_video_url", "video_title",
    "uploader", "duration_s", "status", "file_path", "error",
]

ILLEGAL_CHARS = re.compile(r'[/\\:*?"<>|\x00-\x1f]')


def sanitize(name: str) -> str:
    name = unicodedata.normalize("NFC", name)
    name = ILLEGAL_CHARS.sub("", name)
    return re.sub(r"\s+", " ", name).strip().strip(".") or "untitled"


def target_path(song_id: str, title_ar: str) -> str:
    return os.path.join(OUT_DIR, f"{sanitize(song_id)} - {sanitize(title_ar)}.mp3")


def run(cmd, timeout=300):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def resolve_top_video(search_url: str, title_ar: str, cookies: str | None):
    """Return dict(id, title, uploader, duration, url) for the #1 search hit."""
    base = ["yt-dlp", "--flat-playlist", "--dump-single-json", "--playlist-items", "1", "--no-warnings",
            "--remote-components", "ejs:github"]
    if cookies:
        base += ["--cookies", cookies]
    for query in (search_url, f"ytsearch1:{title_ar} اغنية عراقية"):
        try:
            proc = run(base + [query], timeout=120)
        except subprocess.TimeoutExpired:
            continue
        if proc.returncode != 0 or not proc.stdout.strip():
            continue
        try:
            data = json.loads(proc.stdout)
        except json.JSONDecodeError:
            continue
        entries = [e for e in (data.get("entries") or []) if e.get("id")]
        if not entries:
            continue
        e = entries[0]
        url = e.get("url") or f"https://www.youtube.com/watch?v={e['id']}"
        if "/watch?v=" not in url and "youtu.be" not in url:
            url = f"https://www.youtube.com/watch?v={e['id']}"
        return {
            "id": e.get("id"),
            "title": e.get("title") or "",
            "uploader": e.get("uploader") or "",
            "duration": e.get("duration"),
            "url": url,
        }
    return None


def download_mp3(video_url: str, dest_without_ext: str, cookies: str | None) -> tuple[bool, str]:
    cmd = [
        "yt-dlp", "--js-runtimes", "deno", "--remote-components", "ejs:github",
        "-x", "--audio-format", "mp3", "--audio-quality", "0",
        "--embed-metadata", "--embed-thumbnail",
        "--retries", "10", "--fragment-retries", "10", "--extractor-retries", "5",
        "--socket-timeout", "30", "--sleep-requests", "1",
        "--no-overwrite",
        "-o", dest_without_ext + ".%(ext)s", video_url,
    ]
    if cookies:
        cmd[1:1] = ["--cookies", cookies]
    try:
        proc = run(cmd, timeout=900)
    except subprocess.TimeoutExpired:
        return False, "timeout after 900s"
    if proc.returncode == 0:
        return True, ""
    err = (proc.stderr or proc.stdout or "").strip().splitlines()
    return False, (" | ".join(err[-3:])[:500] if err else "yt-dlp failed")


def suspicious(title_ar: str, video_title: str) -> bool:
    """Heuristic: no shared word (>=2 chars, diacritic-insensitive) -> flag."""
    def norm(s):
        s = unicodedata.normalize("NFKD", s)
        s = "".join(c for c in s if not unicodedata.combining(c))
        s = s.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه")
        return {w for w in re.split(r"[^\w]+", s.lower()) if len(w) >= 2}
    return not (norm(title_ar) & norm(video_title))


def load_done_ids() -> set[str]:
    """song_ids already recorded in the manifest as ok/skipped (resume)."""
    done = set()
    if os.path.exists(MANIFEST_PATH):
        with open(MANIFEST_PATH, newline="", encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                if row.get("status") in ("ok", "skipped") and row.get("song_id"):
                    done.add(row["song_id"])
    return done


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int, default=None, help="process at most N rows")
    ap.add_argument("--start", type=int, default=0, help="skip first N rows")
    ap.add_argument("--cookies", default=None, help="path to cookies.txt (bot-check fallback)")
    ap.add_argument("--dry-run", action="store_true", help="resolve matches only, no downloads")
    ap.add_argument("--min-free-gb", type=float, default=1.0,
                    help="stop cleanly (resumable) if free disk space drops below this")
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    if not args.dry_run:
        free_gb = shutil.disk_usage(BASE).free / 1e9
        # ~8 MB/song at best quality; warn but continue (run is resumable)
        print(f"Free disk space: {free_gb:.1f} GB (full run needs ~9 GB)", flush=True)
        if free_gb < 0.5:
            print("ERROR: less than 0.5 GB free - free up space first.", file=sys.stderr)
            return 1
    with open(CSV_PATH, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    rows = [r for r in rows if r.get("song_id", "").strip()]
    total_all = len(rows)
    rows = rows[args.start:]
    if args.limit is not None:
        rows = rows[: args.limit]
    done_ids = load_done_ids()

    manifest_exists = os.path.exists(MANIFEST_PATH)
    counts = {"ok": 0, "failed": 0, "skipped": 0}
    suspicious_list = []

    with open(MANIFEST_PATH, "a", newline="", encoding="utf-8") as mf:
        writer = csv.DictWriter(mf, fieldnames=MANIFEST_FIELDS)
        if not manifest_exists:
            writer.writeheader()
            mf.flush()

        for i, row in enumerate(rows, start=args.start + 1):
            song_id = row["song_id"].strip()
            title_ar = (row.get("title_ar") or "").strip()
            search_url = (row.get("youtube_search") or "").strip()
            dest = target_path(song_id, title_ar)
            record = {k: "" for k in MANIFEST_FIELDS}
            record.update(song_id=song_id, title_ar=title_ar, search_url=search_url)

            if song_id in done_ids and not args.dry_run:
                counts["skipped"] += 1
                print(f"[{i}/{total_all}] {song_id} - {title_ar} ... SKIPPED (already done)", flush=True)
                continue

            if not args.dry_run:
                free_gb = shutil.disk_usage(BASE).free / 1e9
                if free_gb < args.min_free_gb:
                    print(f"STOP: free disk space {free_gb:.2f} GB below {args.min_free_gb} GB "
                          "(run is resumable; free space and rerun).", flush=True)
                    break

            if os.path.exists(dest) and not args.dry_run:
                record.update(status="skipped", file_path=dest)
                counts["skipped"] += 1
                writer.writerow(record); mf.flush()
                print(f"[{i}/{total_all}] {song_id} - {title_ar} ... SKIPPED (file exists)", flush=True)
                continue

            video = resolve_top_video(search_url, title_ar, args.cookies)
            if not video:
                record.update(status="failed", error="could not resolve search to a video")
                counts["failed"] += 1
                writer.writerow(record); mf.flush()
                print(f"[{i}/{total_all}] {song_id} - {title_ar} ... FAIL (no match)", flush=True)
                continue

            record.update(
                matched_video_url=video["url"], video_title=video["title"],
                uploader=video["uploader"],
                duration_s="" if video["duration"] is None else video["duration"],
            )
            flag = " [SUSPICIOUS]" if suspicious(title_ar, video["title"]) else ""
            if flag:
                suspicious_list.append((song_id, title_ar, video["title"]))

            if args.dry_run:
                print(f"[{i}/{total_all}] {song_id} - {title_ar} -> {video['title']} ({video['url']}){flag}", flush=True)
                continue

            ok, err = download_mp3(video["url"], dest[: -len(".mp3")], args.cookies)
            if ok and os.path.exists(dest):
                record.update(status="ok", file_path=dest)
                counts["ok"] += 1
                print(f"[{i}/{total_all}] {song_id} -> {video['title']}{flag} ... OK", flush=True)
            else:
                record.update(status="failed", file_path=dest, error=err or "download produced no file")
                counts["failed"] += 1
                print(f"[{i}/{total_all}] {song_id} -> {video['title']}{flag} ... FAIL: {record['error']}", flush=True)
                if "sign in to confirm" in err.lower() or "bot" in err.lower():
                    writer.writerow(record); mf.flush()
                    print("\nYouTube bot check hit. Export cookies.txt from a logged-in browser "
                          "and re-run with --cookies cookies.txt", file=sys.stderr)
                    break
            writer.writerow(record); mf.flush()

    print(f"\nDone. ok={counts['ok']} failed={counts['failed']} skipped={counts['skipped']}")
    print(f"Manifest: {MANIFEST_PATH}")
    if suspicious_list:
        print(f"\nSuspicious matches ({len(suspicious_list)} - video title shares no word with CSV title):")
        for sid, t, vt in suspicious_list:
            print(f"  {sid} | CSV: {t} | YouTube: {vt}")


if __name__ == "__main__":
    main()
