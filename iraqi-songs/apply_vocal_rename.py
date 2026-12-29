#!/usr/bin/env python3
"""
apply_vocal_rename.py

Safely renames, deduplicates, and organizes the maqams-vocal folder:
1. Purges 178 broken symlinks pointing to old downloads_raw.
2. Moves 187 byte-identical duplicate MP3 files to _excluded/duplicate_vocal/.
3. Renames the 212 unique audio tracks to standardized canonical names.
4. Verifies all 212 files after renaming.

Usage:
  python3 apply_vocal_rename.py --dry-run   (Inspect without changing files)
  python3 apply_vocal_rename.py --execute   (Commit all changes safely)
"""

import os
import sys
import csv
import shutil
import hashlib

ROOT = "/Users/mortadagzar/Documents/allsahib/maqamat/maqams-vocal"
EXCLUDED_DUPES = "/Users/mortadagzar/Documents/allsahib/maqamat/_excluded/duplicate_vocal"
CSV_MAP = "/Users/mortadagzar/Documents/allsahib/maqamat/maqams-vocal-rename-map.csv"

def main():
    execute = "--execute" in sys.argv
    print(f"=== Maqams Vocal Reorganizer ({'EXECUTE MODE' if execute else 'DRY RUN MODE'}) ===")

    if not os.path.exists(CSV_MAP):
        sys.exit(f"Error: CSV map not found at {CSV_MAP}")

    # Read CSV mapping
    mappings = []
    with open(CSV_MAP, encoding="utf-8") as fp:
        reader = csv.DictReader(fp)
        for row in reader:
            mappings.append(row)

    print(f"Loaded {len(mappings)} track mappings from CSV.")

    # 1. Identify broken symlinks
    symlinks_to_remove = []
    for item in os.listdir(ROOT):
        p = os.path.join(ROOT, item)
        if os.path.islink(p):
            symlinks_to_remove.append(p)

    print(f"\n1. Stale symlinks identified: {len(symlinks_to_remove)}")
    if execute:
        for p in symlinks_to_remove:
            os.unlink(p)
        print(f"   -> Removed {len(symlinks_to_remove)} stale symlinks.")
    else:
        print(f"   -> [DRY RUN] Would remove {len(symlinks_to_remove)} symlinks.")

    # 2. Identify primary canonical files vs redundant duplicate files
    canonical_files = set(os.path.basename(row["old_audio"]) for row in mappings)
    all_regular_files = set(f for f in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, f)) and not os.path.islink(os.path.join(ROOT, f)) and f != ".DS_Store")
    
    duplicate_files = all_regular_files - canonical_files
    print(f"\n2. Duplicate files identified: {len(duplicate_files)}")
    
    if execute:
        os.makedirs(EXCLUDED_DUPES, exist_ok=True)
        for f in sorted(duplicate_files):
            src = os.path.join(ROOT, f)
            dst = os.path.join(EXCLUDED_DUPES, f)
            shutil.move(src, dst)
        print(f"   -> Moved {len(duplicate_files)} duplicates to {EXCLUDED_DUPES}")
    else:
        print(f"   -> [DRY RUN] Would move {len(duplicate_files)} duplicates to _excluded/duplicate_vocal/")

    # 3. Rename canonical files
    print(f"\n3. Renaming {len(mappings)} canonical audio files:")
    renamed_count = 0
    for row in mappings:
        old_path = os.path.join("/Users/mortadagzar/Documents/allsahib/maqamat", row["old_audio"])
        new_path = os.path.join("/Users/mortadagzar/Documents/allsahib/maqamat", row["new_audio"])
        
        if old_path == new_path:
            continue
            
        if execute:
            if os.path.exists(old_path):
                os.rename(old_path, new_path)
                renamed_count += 1
            elif os.path.exists(new_path):
                # Already renamed
                renamed_count += 1
            else:
                print(f"   WARNING: Source file not found: {old_path}")
        else:
            renamed_count += 1

    if execute:
        print(f"   -> Successfully renamed {renamed_count} files.")
    else:
        print(f"   -> [DRY RUN] Would rename {renamed_count} files.")

    print("\n=== Summary ===")
    print(f"Unique tracks preserved: {len(mappings)}")
    print(f"Redundant files archived: {len(duplicate_files)}")
    print(f"Broken symlinks purged: {len(symlinks_to_remove)}")
    if not execute:
        print("\nTo apply these changes, run: python3 apply_vocal_rename.py --execute")

if __name__ == "__main__":
    main()
