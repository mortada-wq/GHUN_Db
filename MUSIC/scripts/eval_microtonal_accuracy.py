#!/usr/bin/env python3
"""
Objective DiArMaqAr Microtonal Pitch-Class Evaluator for ACE-Step 1.5 Checkpoints.

Measures how accurately a real or generated WAV clip adheres to its target
DiArMaqAr maqam's exact microtonal pitch classes (in cents) vs. Western 12-TET.

Dependencies: numpy, scipy, soundfile (no GPU required).
Run with:
  "/Users/mortadagzar/Documents/allsahib/maqamat/ maqams-instrumental/.venv/bin/python" \
    scripts/eval_microtonal_accuracy.py --eval-manifest acestep_training/manifests/eval_prompts_50.json
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from scipy.signal import stft

MUSIC_ROOT = Path(__file__).resolve().parent.parent
DIAR_JSONL = MUSIC_ROOT / "acestep_1_5_dataset" / "maqamat_acestep_prompts.jsonl"

N_BINS = 240  # 5-cent resolution over 1200 cents (1 octave)
BIN_CENTS = 1200.0 / N_BINS  # 5.0 cents


def load_diarmaqar_templates(jsonl_path: Path) -> dict[str, dict[str, Any]]:
    templates: dict[str, dict[str, Any]] = {}
    with jsonl_path.open("r", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            asc = r.get("ascending_cents_relative") or []
            desc = r.get("descending_cents_relative") or []
            all_cents = sorted({round(c % 1200.0, 2) for c in (asc + desc)})
            if not all_cents:
                continue
            # Also build a 12-TET quantized version of the exact same maqam for A/B microtonal comparison
            tet12_cents = sorted({round((round(c / 100.0) * 100.0) % 1200.0, 2) for c in all_cents})
            templates[r["id"]] = {
                "id": r["id"],
                "name": r["maqam_name"],
                "is_microtonal": bool(r.get("is_microtonal_quarter_tone")),
                "cents": all_cents,
                "tet12_cents": tet12_cents,
                "neutral_cents": [
                    c for c in all_cents
                    if abs(c - round(c / 100.0) * 100.0) >= 20.0
                ],
            }
    return templates


def build_gaussian_template(cents_list: list[float], sigma_cents: float = 18.0) -> np.ndarray:
    """Create a circular 240-bin Gaussian pitch-class template over [0, 1200) cents."""
    grid = np.arange(N_BINS) * BIN_CENTS
    tmpl = np.zeros(N_BINS, dtype=np.float64)
    for c in cents_list:
        diff = np.abs(grid - (c % 1200.0))
        circ_diff = np.minimum(diff, 1200.0 - diff)
        tmpl = np.maximum(tmpl, np.exp(-0.5 * (circ_diff / sigma_cents) ** 2))
    norm = np.linalg.norm(tmpl)
    return tmpl / norm if norm > 0 else tmpl


def build_mask(cents_list: list[float], tol_cents: float = 25.0) -> np.ndarray:
    grid = np.arange(N_BINS) * BIN_CENTS
    mask = np.zeros(N_BINS, dtype=np.float64)
    for c in cents_list:
        diff = np.abs(grid - (c % 1200.0))
        circ_diff = np.minimum(diff, 1200.0 - diff)
        mask = np.maximum(mask, (circ_diff <= tol_cents).astype(np.float64))
    return mask


def compute_pitch_class_distribution(wav_path: Path, fmin: float = 80.0, fmax: float = 1600.0) -> np.ndarray:
    """Compute a 240-bin (5-cent) octave-folded pitch-class energy distribution."""
    audio, sr = sf.read(str(wav_path), always_2d=True)
    mono = audio.mean(axis=1).astype(np.float64)
    if len(mono) == 0:
        return np.zeros(N_BINS, dtype=np.float64)

    # High-frequency-resolution STFT (~1.46 Hz bin at 48 kHz with nfft=32768)
    nperseg = min(8192, len(mono))
    nfft = 32768
    freqs, _, Z = stft(mono, fs=sr, nperseg=nperseg, noverlap=nperseg // 2, nfft=nfft)
    mag = np.abs(Z)

    # Keep melodic band and emphasize spectral peaks (harmonic-attenuated log-power)
    band = (freqs >= fmin) & (freqs <= fmax)
    f_band = freqs[band]
    m_band = mag[band, :]

    # Frame-wise spectral peak emphasis reduces broadband percussion noise
    frame_energy = m_band.sum(axis=0)
    active = frame_energy > np.percentile(frame_energy, 20)
    if np.any(active):
        m_band = m_band[:, active]

    # Mean power spectrum over active frames, local peak weighting
    spec = np.mean(m_band ** 2, axis=1)
    # Subtract local moving median/mean floor to isolate pitched partials from percussion/noise
    win = 41
    kernel = np.ones(win) / win
    floor = np.convolve(spec, kernel, mode="same")
    salience = np.maximum(spec - floor, 0.0)

    # Fold frequencies to [0, 1200) cents relative to C1 (32.70319566 Hz)
    c_ref = 32.70319566257483
    cents = (1200.0 * np.log2(f_band / c_ref)) % 1200.0
    bins = np.floor(cents / BIN_CENTS).astype(int) % N_BINS

    pcd = np.zeros(N_BINS, dtype=np.float64)
    np.add.at(pcd, bins, salience)
    # Light circular smoothing (10 cents)
    smooth_k = np.array([0.15, 0.25, 0.20, 0.25, 0.15])
    padded = np.concatenate([pcd[-2:], pcd, pcd[:2]])
    pcd = np.convolve(padded, smooth_k, mode="valid")
    total = pcd.sum()
    return pcd / total if total > 0 else pcd


def score_clip_against_maqam(pcd: np.ndarray, tmpl_info: dict[str, Any]) -> dict[str, Any]:
    """Find best transposition-invariant tonic alignment and compute microtonal metrics."""
    diar_tmpl = build_gaussian_template(tmpl_info["cents"], sigma_cents=18.0)
    diar_mask = build_mask(tmpl_info["cents"], tol_cents=25.0)
    tet12_tmpl = build_gaussian_template(tmpl_info["tet12_cents"], sigma_cents=18.0)

    pcd_norm = pcd / (np.linalg.norm(pcd) + 1e-12)

    # Circular cross-correlation over all 240 tonic shifts (5-cent steps)
    scores_diar = np.array([
        float(np.dot(np.roll(pcd_norm, -shift), diar_tmpl))
        for shift in range(N_BINS)
    ])
    best_shift = int(np.argmax(scores_diar))
    aligned_pcd = np.roll(pcd, -best_shift)
    aligned_norm = np.roll(pcd_norm, -best_shift)

    cos_diar = float(np.dot(aligned_norm, diar_tmpl))
    cos_12tet = float(np.dot(aligned_norm, tet12_tmpl))
    in_scale_ratio = float(np.sum(aligned_pcd * diar_mask))

    # Inspect neutral/quarter-tone degree energy & peak offset if microtonal
    neutral_peaks: list[dict[str, float]] = []
    for nc in tmpl_info["neutral_cents"]:
        # Look in a +-40 cent window around the expected microtonal degree
        center_bin = int(round(nc / BIN_CENTS)) % N_BINS
        offsets = np.arange(-8, 9)  # +-40 cents
        window_bins = (center_bin + offsets) % N_BINS
        vals = aligned_pcd[window_bins]
        peak_idx = int(np.argmax(vals))
        detected_c = (nc + offsets[peak_idx] * BIN_CENTS) % 1200.0
        neutral_peaks.append({
            "expected_cents": round(nc, 1),
            "detected_cents": round(detected_c, 1),
            "error_cents": round(float(offsets[peak_idx] * BIN_CENTS), 1),
            "energy": round(float(vals.sum()), 4),
        })

    return {
        "maqam_id": tmpl_info["id"],
        "maqam_name": tmpl_info["name"],
        "is_microtonal": tmpl_info["is_microtonal"],
        "estimated_tonic_cents_from_C": round(best_shift * BIN_CENTS, 1),
        "diarmaqar_cosine": round(cos_diar, 4),
        "tet12_cosine": round(cos_12tet, 4),
        "microtonal_gain_over_12tet": round(cos_diar - cos_12tet, 4),
        "in_scale_energy_ratio": round(in_scale_ratio, 4),
        "neutral_degree_peaks": neutral_peaks,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate WAV clips against DiArMaqAr microtonal maqam templates.")
    parser.add_argument("--eval-manifest", type=Path, required=True, help="Path to eval_prompts_50.json")
    parser.add_argument("--audio-dir", type=Path, default=None, help="Directory of generated NNN.wav files (defaults to reference eval WAVs)")
    parser.add_argument("--out", type=Path, default=None, help="Output JSON report path")
    parser.add_argument("--limit", type=int, default=None, help="Optional cap on number of clips to evaluate")
    args = parser.parse_args()

    templates = load_diarmaqar_templates(DIAR_JSONL)
    manifest = json.loads(args.eval_manifest.read_text(encoding="utf-8"))
    prompts = manifest.get("prompts", [])
    if args.limit:
        prompts = prompts[:args.limit]

    results: list[dict[str, Any]] = []
    skipped = 0
    for item in prompts:
        tid = item["track_id"]
        diar_ids = item.get("diarmaqar_ids") or []
        if not diar_ids or diar_ids[0] not in templates:
            skipped += 1
            continue

        if args.audio_dir:
            wav_path = args.audio_dir / f"{tid}.wav"
        else:
            wav_path = MUSIC_ROOT / "acestep_training" / item["reference_wav"]

        if not wav_path.exists():
            skipped += 1
            continue

        pcd = compute_pitch_class_distribution(wav_path)
        primary_id = diar_ids[0]
        score = score_clip_against_maqam(pcd, templates[primary_id])
        score["track_id"] = tid
        score["manual_maqam"] = item["maqam"]
        score["is_modulating"] = len(diar_ids) > 1
        results.append(score)

    micro_only = [r for r in results if r["is_microtonal"] and not r["is_modulating"]]
    summary = {
        "evaluated_clips": len(results),
        "skipped_clips": skipped,
        "mean_diarmaqar_cosine": round(float(np.mean([r["diarmaqar_cosine"] for r in results])), 4) if results else 0.0,
        "mean_in_scale_energy_ratio": round(float(np.mean([r["in_scale_energy_ratio"] for r in results])), 4) if results else 0.0,
        "microtonal_single_clips": len(micro_only),
        "mean_microtonal_gain_over_12tet": round(
            float(np.mean([r["microtonal_gain_over_12tet"] for r in micro_only])), 4
        ) if micro_only else 0.0,
        "pct_beating_12tet": round(
            100.0 * sum(1 for r in micro_only if r["microtonal_gain_over_12tet"] > 0) / len(micro_only), 1
        ) if micro_only else 0.0,
    }

    report = {"summary": summary, "per_clip": results}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print("=== DiArMaqAr Microtonal Evaluation Summary ===")
    print(json.dumps(summary, indent=2))
    print("\nSample per-clip results:")
    for r in results[:8]:
        print(
            f"  {r['track_id']} | {r['manual_maqam']:14s} ({r['maqam_id']:16s}) | "
            f"cos={r['diarmaqar_cosine']:.3f} vs 12TET={r['tet12_cosine']:.3f} "
            f"(gain={r['microtonal_gain_over_12tet']:+.4f}) | in_scale={r['in_scale_energy_ratio']:.3f}"
        )


if __name__ == "__main__":
    main()
