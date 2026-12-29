#!/usr/bin/env python3
"""
Before-vs-After Checkpoint Verification Suite for ACE-Step 1.5 Maqam LoRA.

Compares Base (Epoch 0) vs Fine-Tuned Checkpoints (Epoch 10, 20, ...) vs Real Eval Ground Truth across:
  1. DiArMaqAr Microtonal Intonation Fidelity (cosine, in-scale energy, gain over 12-TET)
  2. 10-Maqam Modal Discrimination (Top-1 / Top-3 template retrieval — proves prompts steer distinct modes)
  3. Anti-Memorization Check (nearest-neighbor spectral-chroma similarity against all 168 train clips)
  4. Optional Blind A/B Human Listening Sheet (shuffles Before vs After on 10 core maqamat with hidden key)

Usage:
  # 1) Establish real-audio ceiling (runs right now with no GPU):
  "/Users/mortadagzar/Documents/allsahib/maqamat/ maqams-instrumental/.venv/bin/python" \
    scripts/compare_before_after.py --real-ceiling-only

  # 2) Compare BEFORE (base ACE-Step 1.5) vs AFTER (trained LoRA checkpoint):
  python3 scripts/compare_before_after.py \
    --before-dir outputs/epoch_0_base \
    --after-dir outputs/epoch_40_lora \
    --out reports/before_vs_after_epoch40.json \
    --make-blind-sheet reports/blind_ab_epoch40.md
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy.signal import stft

from eval_microtonal_accuracy import (
    BIN_CENTS,
    DIAR_JSONL,
    MUSIC_ROOT,
    N_BINS,
    build_gaussian_template,
    compute_pitch_class_distribution,
    load_diarmaqar_templates,
    score_clip_against_maqam,
)

CORE_10_MAQAM_IDS = [
    "maqam_rast",
    "maqam_bayyat",
    "maqam_saba",
    "maqam_hijaz",
    "maqam_husayni",
    "maqam_segah",
    "maqam_nahawand",
    "maqam_lami",
    "maqam_ajam_ushayran",
    "maqam_kurd",
]

EVAL_MANIFEST = MUSIC_ROOT / "acestep_training" / "manifests" / "eval_prompts_50.json"
TRAIN_MANIFEST = MUSIC_ROOT / "acestep_training" / "manifests" / "train_pure_instrumental.json"


def compute_timbre_fingerprint(wav_path: Path) -> np.ndarray:
    """
    Time-ordered spectral-envelope + onset-energy fingerprint (32 time slices x 16 bands = 512 dims)
    z-normalized across time per band, removing universal 1/f spectral tilt.
    Different performances score ~0.05-0.35; memorized/copied clips score >0.75.
    """
    audio, sr = sf.read(str(wav_path), always_2d=True)
    mono = audio.mean(axis=1).astype(np.float64)
    if len(mono) < 2048:
        return np.zeros(512, dtype=np.float64)
    nperseg = 2048
    freqs, _, Z = stft(mono, fs=sr, nperseg=nperseg, noverlap=1024)
    power = np.log1p(np.abs(Z) ** 2 * 1e4)

    edges = np.geomspace(80.0, min(8000.0, sr / 2.0 - 1.0), 17)
    n_frames = power.shape[1]
    band_mat = np.zeros((16, n_frames), dtype=np.float64)
    for i in range(16):
        mask = (freqs >= edges[i]) & (freqs < edges[i + 1])
        if np.any(mask):
            band_mat[i] = power[mask, :].mean(axis=0)

    # Pool into 32 uniform temporal slices so identical phrasing/timing aligns
    splits = np.array_split(band_mat, 32, axis=1)
    sliced = np.stack([s.mean(axis=1) for s in splits], axis=1)  # (16, 32)
    # Remove per-band mean across time (eliminates universal spectral tilt)
    sliced = sliced - sliced.mean(axis=1, keepdims=True)
    vec = sliced.reshape(-1)
    norm = np.linalg.norm(vec)
    return vec / norm if norm > 0 else vec


def build_weighted_maqam_template(tmpl_info: dict[str, Any], sigma_cents: float = 18.0) -> np.ndarray:
    """
    Create a zero-mean, L2-normalized circular template emphasizing:
    - Tonic (0c) weight = 2.0
    - Microtonal/neutral characteristic degrees weight = 1.6
    - Other scale degrees weight = 1.0
    - Out-of-scale bins penalized negatively so 8-note scales don't beat 7-note scales unfairly.
    """
    grid = np.arange(N_BINS) * BIN_CENTS
    tmpl = np.zeros(N_BINS, dtype=np.float64)
    neutral_set = {round(c, 1) for c in tmpl_info.get("neutral_cents", [])}
    for c in tmpl_info["cents"]:
        w = 2.0 if abs(c) < 1e-3 else (1.6 if round(c, 1) in neutral_set else 1.0)
        diff = np.abs(grid - (c % 1200.0))
        circ_diff = np.minimum(diff, 1200.0 - diff)
        tmpl = np.maximum(tmpl, w * np.exp(-0.5 * (circ_diff / sigma_cents) ** 2))
    # Zero-mean centers in-scale (+) vs out-of-scale (-) so every scale has fair baseline
    tmpl = tmpl - tmpl.mean()
    norm = np.linalg.norm(tmpl)
    return tmpl / norm if norm > 0 else tmpl


def rank_among_core_10(pcd: np.ndarray, target_id: str, templates: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Score a clip against all 10 core maqam templates using zero-mean tonic-weighted correlation."""
    pcd_zm = pcd - pcd.mean()
    pcd_norm = pcd_zm / (np.linalg.norm(pcd_zm) + 1e-12)
    scores: list[tuple[str, float]] = []
    for mid in CORE_10_MAQAM_IDS:
        tmpl = build_weighted_maqam_template(templates[mid], sigma_cents=18.0)
        best_corr = max(float(np.dot(np.roll(pcd_norm, -s), tmpl)) for s in range(N_BINS))
        scores.append((mid, best_corr))
    scores.sort(key=lambda x: x[1], reverse=True)
    rank = next((idx + 1 for idx, (m, _) in enumerate(scores) if m == target_id), None)
    return {
        "target_rank_in_core10": rank,
        "top3": [{"id": m, "score": round(s, 4)} for m, s in scores[:3]],
    }


def build_train_fingerprints() -> tuple[list[str], np.ndarray]:
    train_data = json.loads(TRAIN_MANIFEST.read_text(encoding="utf-8"))
    ids: list[str] = []
    vecs: list[np.ndarray] = []
    for item in train_data["items"]:
        wav = Path(item["source_wav_abs"])
        if wav.exists():
            ids.append(item["track_id"])
            vecs.append(compute_timbre_fingerprint(wav))
    return ids, np.vstack(vecs)


def evaluate_directory(
    label: str,
    audio_dir: Path | None,
    prompts: list[dict[str, Any]],
    templates: dict[str, dict[str, Any]],
    train_ids: list[str],
    train_mat: np.ndarray,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for item in prompts:
        tid = item["track_id"]
        diar_ids = item.get("diarmaqar_ids") or []
        if not diar_ids or diar_ids[0] not in templates:
            continue
        wav_path = (
            (audio_dir / f"{tid}.wav")
            if audio_dir is not None
            else (MUSIC_ROOT / "acestep_training" / item["reference_wav"])
        )
        if not wav_path.exists():
            continue

        primary_id = diar_ids[0]
        pcd = compute_pitch_class_distribution(wav_path)
        micro = score_clip_against_maqam(pcd, templates[primary_id])

        # Modal discrimination on core-10 single-maqam clips
        core10_res = None
        if primary_id in CORE_10_MAQAM_IDS and len(diar_ids) == 1:
            core10_res = rank_among_core_10(pcd, primary_id, templates)

        # Anti-memorization nearest-train similarity
        fp = compute_timbre_fingerprint(wav_path)
        sims = train_mat @ fp
        best_idx = int(np.argmax(sims))
        max_train_sim = float(sims[best_idx])
        nearest_train_id = train_ids[best_idx]

        rows.append({
            "track_id": tid,
            "manual_maqam": item["maqam"],
            "maqam_id": primary_id,
            "is_modulating": len(diar_ids) > 1,
            "is_microtonal": micro["is_microtonal"],
            "diarmaqar_cosine": micro["diarmaqar_cosine"],
            "tet12_cosine": micro["tet12_cosine"],
            "microtonal_gain_over_12tet": micro["microtonal_gain_over_12tet"],
            "in_scale_energy_ratio": micro["in_scale_energy_ratio"],
            "core10_rank": core10_res["target_rank_in_core10"] if core10_res else None,
            "core10_top3": core10_res["top3"] if core10_res else None,
            "max_train_similarity": round(max_train_sim, 4),
            "nearest_train_track_id": nearest_train_id,
        })

    micro_single = [r for r in rows if r["is_microtonal"] and not r["is_modulating"]]
    core10_rows = [r for r in rows if r["core10_rank"] is not None]

    summary = {
        "label": label,
        "clips_evaluated": len(rows),
        "mean_diarmaqar_cosine": round(float(np.mean([r["diarmaqar_cosine"] for r in rows])), 4) if rows else 0.0,
        "mean_in_scale_energy": round(float(np.mean([r["in_scale_energy_ratio"] for r in rows])), 4) if rows else 0.0,
        "mean_microtonal_gain_over_12tet": round(
            float(np.mean([r["microtonal_gain_over_12tet"] for r in micro_single])), 4
        ) if micro_single else 0.0,
        "core10_clips": len(core10_rows),
        "core10_top1_acc_pct": round(
            100.0 * sum(1 for r in core10_rows if r["core10_rank"] == 1) / len(core10_rows), 1
        ) if core10_rows else 0.0,
        "core10_top3_acc_pct": round(
            100.0 * sum(1 for r in core10_rows if r["core10_rank"] <= 3) / len(core10_rows), 1
        ) if core10_rows else 0.0,
        "mean_nearest_train_sim": round(float(np.mean([r["max_train_similarity"] for r in rows])), 4) if rows else 0.0,
        "p95_nearest_train_sim": round(float(np.percentile([r["max_train_similarity"] for r in rows], 95)), 4) if rows else 0.0,
        "high_copy_risk_clips_gt_0_75": sum(1 for r in rows if r["max_train_similarity"] > 0.75),
    }
    return {"summary": summary, "per_clip": rows}


def write_blind_listening_sheet(
    sheet_path: Path,
    before_dir: Path,
    after_dir: Path,
    prompts: list[dict[str, Any]],
    seed: int = 42,
) -> None:
    rng = random.Random(seed)
    # Pick 1 representative eval track per core-10 maqam
    picked: list[dict[str, Any]] = []
    seen_m: set[str] = set()
    for p in prompts:
        dids = p.get("diarmaqar_ids") or []
        if len(dids) == 1 and dids[0] in CORE_10_MAQAM_IDS and dids[0] not in seen_m:
            b_wav = before_dir / f"{p['track_id']}.wav"
            a_wav = after_dir / f"{p['track_id']}.wav"
            if b_wav.exists() and a_wav.exists():
                seen_m.add(dids[0])
                picked.append(p)

    lines = [
        "# Blind A/B Human Listening Scorecard (Before vs. After LoRA)",
        "",
        "Listen to Clip A and Clip B for each prompt **before looking at the Answer Key at the bottom**.",
        "Score each 1–5 on: **Intonation (quarter-tones)**, **Iraqi Timbre**, **Sayr/Phrasing**, **Audio Quality**.",
        "",
        "| # | Maqam | Track ID | Clip A | Clip B | Winner (A/B/Tie) | Notes |",
        "|---:|---|---|---|---|---|---|",
    ]
    key_lines = ["", "---", "", "## Answer Key (Unblind AFTER scoring)", ""]
    for idx, p in enumerate(picked, 1):
        tid = p["track_id"]
        b_path = str(before_dir / f"{tid}.wav")
        a_path = str(after_dir / f"{tid}.wav")
        if rng.random() < 0.5:
            clip_a, clip_b = b_path, a_path
            ans = "A = BEFORE (Base), B = AFTER (LoRA)"
        else:
            clip_a, clip_b = a_path, b_path
            ans = "A = AFTER (LoRA), B = BEFORE (Base)"
        lines.append(f"| {idx} | {p['maqam']} | `{tid}` | `{clip_a}` | `{clip_b}` | | |")
        key_lines.append(f"- **#{idx} ({p['maqam']} / `{tid}`)**: {ans}")

    sheet_path.parent.mkdir(parents=True, exist_ok=True)
    sheet_path.write_text("\n".join(lines + key_lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Before-vs-After ACE-Step 1.5 Maqam verification suite.")
    parser.add_argument("--before-dir", type=Path, default=None, help="Directory with Base (Epoch 0) NNN.wav files")
    parser.add_argument("--after-dir", type=Path, default=None, help="Directory with LoRA (After) NNN.wav files")
    parser.add_argument("--real-ceiling-only", action="store_true", help="Compute real-audio eval ceiling + train-sim baseline only")
    parser.add_argument("--out", type=Path, default=None, help="Output JSON comparison report")
    parser.add_argument("--make-blind-sheet", type=Path, default=None, help="Generate blind A/B listening sheet markdown")
    args = parser.parse_args()

    templates = load_diarmaqar_templates(DIAR_JSONL)
    prompts = json.loads(EVAL_MANIFEST.read_text(encoding="utf-8"))["prompts"]
    train_ids, train_mat = build_train_fingerprints()

    report: dict[str, Any] = {}
    real_res = evaluate_directory("real_eval_ceiling", None, prompts, templates, train_ids, train_mat)
    report["real_eval_ceiling"] = real_res

    if not args.real_ceiling_only:
        if args.before_dir:
            report["before_base"] = evaluate_directory("before_base", args.before_dir, prompts, templates, train_ids, train_mat)
        if args.after_dir:
            report["after_lora"] = evaluate_directory("after_lora", args.after_dir, prompts, templates, train_ids, train_mat)

        if "before_base" in report and "after_lora" in report:
            b = report["before_base"]["summary"]
            a = report["after_lora"]["summary"]
            report["delta_after_minus_before"] = {
                "diarmaqar_cosine_delta": round(a["mean_diarmaqar_cosine"] - b["mean_diarmaqar_cosine"], 4),
                "in_scale_energy_delta": round(a["mean_in_scale_energy"] - b["mean_in_scale_energy"], 4),
                "microtonal_gain_delta": round(a["mean_microtonal_gain_over_12tet"] - b["mean_microtonal_gain_over_12tet"], 4),
                "core10_top1_delta_pct": round(a["core10_top1_acc_pct"] - b["core10_top1_acc_pct"], 1),
                "core10_top3_delta_pct": round(a["core10_top3_acc_pct"] - b["core10_top3_acc_pct"], 1),
                "copy_risk_warning": a["high_copy_risk_clips_gt_0_75"] > 0,
            }
        if args.make_blind_sheet and args.before_dir and args.after_dir:
            write_blind_listening_sheet(args.make_blind_sheet, args.before_dir, args.after_dir, prompts)
            print(f"Saved blind A/B listening scorecard to {args.make_blind_sheet}")

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("=== Summary Table ===")
    for k in ("before_base", "after_lora", "real_eval_ceiling"):
        if k in report:
            print(json.dumps(report[k]["summary"], indent=2))
    if "delta_after_minus_before" in report:
        print("=== Delta (AFTER - BEFORE) ===")
        print(json.dumps(report["delta_after_minus_before"], indent=2))


if __name__ == "__main__":
    main()
