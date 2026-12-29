#!/usr/bin/env python3
"""
Automated Microtonal Audio & Metadata Batch Exporter for DiArMaqAr (Ghun Dataset)
=================================================================================

Fetches structured microtonal data from the Digital Arabic Maqām Archive (DiArMaqAr)
public API (with local caching under `maqam_dataset/raw_archive/api_cache/`) and
synthesizes phase-accurate, zero-12TET-quantization 16-bit PCM WAV files paired 1:1
with rich JSON metadata and a unified `manifest.jsonl`.

Categories generated:
  maqam_dataset/
  ├── intervals/          # Complete tuning tables & microtonal interval matrices (.json)
  ├── tuning_systems/     # Single-octave & full multi-octave pitch-space sweeps (.wav + .json)
  ├── maqamat/            # Maqāmāt ascending, descending & ascending_descending (.wav + .json)
  ├── ajnas/              # Ajnās tri/tetra/pentachords (.wav + .json)
  ├── melodic_pathways/   # Suyūr documented performance pathways (.wav + .json)
  ├── modulations/        # Intiqālāt maqām-to-maqām & maqām-to-jins transitions (.wav + .json)
  └── raw_archive/        # Raw DiArMaqAr repository JSONs + cached API payloads

Supported microtonal synthesis timbres (`--timbres`):
  - synth  : Exact DiArMaqAr Web Audio zero-phase triangle PeriodicWave + ADSR + drone
  - oud    : Fretless Arabic lute (double-course shajara + woody body formants + risha pluck)
  - qanun  : Arabic trapezoidal zither (triple-course mandal unison + bright raqma bridge)
  - nay    : End-blown reed flute (cylindrical pipe harmonics + breath chiff + delayed vibrato)
  - santur : Iraqi/Eastern hammered dulcimer (quadruple-course metallic shimmer + mizrab strike)

License Notice:
  DiArMaqAr data is licensed under CC BY-NC-SA 4.0. Obtain permission before commercial use.
"""

from __future__ import annotations

import argparse
import fractions
import hashlib
import json
import math
import os
import re
import unicodedata
import urllib.parse
import urllib.request
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


API_BASE_URL = "https://digitalarabicmaqamarchive.net/api"
APP_BASE_URL = "https://digitalarabicmaqamarchive.net/en/app"

LICENSE_METADATA = {
    "spdx": "CC-BY-NC-SA-4.0",
    "name": "Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International",
    "url": "https://creativecommons.org/licenses/by-nc-sa/4.0/",
    "attribution": (
        "Digital Arabic Maqām Archive (DiArMaqAr) — Dr. Khyam Allami & Ibrahim El Khansa, "
        "Music Intelligence Lab, American University of Beirut"
    ),
    "source_repository": "https://github.com/Music-Intelligence-Lab/DiArMaqAr",
    "source_app": "https://digitalarabicmaqamarchive.net",
    "commercial_use_notice": (
        "Non-commercial license (CC BY-NC-SA 4.0). Obtain explicit written permission from "
        "DiArMaqAr / Music Intelligence Lab before incorporating into commercial Ghun training."
    ),
}

ALL_TIMBRES = ("synth", "oud", "qanun", "nay", "santur")


def standardize_text(text: str) -> str:
    """Exact port of DiArMaqAr's `standardizeText` identifier normalizer."""
    if not text:
        return ""
    s = unicodedata.normalize("NFD", text)
    s = re.sub(r"[\u0300-\u036f]", "", s)
    s = s.replace("'", "").replace("’", "").replace("ʿ", "").replace("ʾ", "")
    s = re.sub(r"[()]", "", s)
    s = s.replace("/", "_")
    s = s.replace("-", "")
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s.lower()


def fetch_json_cached(url: str, cache_dir: Path, refresh: bool = False) -> Any:
    """Fetch JSON from DiArMaqAr API with deterministic local file caching."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-zA-Z0-9_.-]+", "_", url.replace(API_BASE_URL, "").strip("/"))
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
    cache_file = cache_dir / f"{slug[:110]}_{digest}.json"

    if cache_file.exists() and not refresh:
        with cache_file.open("r", encoding="utf-8") as f:
            return json.load(f)

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Ghun-DiArMaqAr-Dataset-Exporter/1.0 (+CC-BY-NC-SA-4.0)",
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        raw = resp.read().decode("utf-8")
    data = json.loads(raw)
    with cache_file.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data


def fetch_all_maqamat_pages(
    tuning_system: str,
    starting_note: str,
    cents_tolerance: float,
    forms: str,
    include_octave_renderings: bool,
    cache_dir: Path,
    refresh: bool = False,
) -> Dict[str, Any]:
    """Fetch all paginated items from `/api/maqamat/all`."""
    offset = 0
    combined_items: List[Dict[str, Any]] = []
    first_page: Optional[Dict[str, Any]] = None

    while True:
        params = {
            "tuningSystem": tuning_system,
            "startingNote": starting_note,
            "pitchClassDataType": "all",
            "includeIntervals": "true",
            "includeModulations": "true",
            "includeSuyur": "true",
            "includeArabic": "true",
            "centsTolerance": str(cents_tolerance),
            "forms": forms,
            "includeOctaveRenderings": "true" if include_octave_renderings else "false",
            "offset": str(offset),
        }
        url = f"{API_BASE_URL}/maqamat/all?{urllib.parse.urlencode(params)}"
        page = fetch_json_cached(url, cache_dir=cache_dir, refresh=refresh)
        if first_page is None:
            first_page = page
        items = page.get("maqamat", [])
        combined_items.extend(items)
        next_url = page.get("next")
        if not next_url or not items:
            break
        offset += len(items)

    assert first_page is not None
    first_page = dict(first_page)
    first_page["maqamat"] = combined_items
    first_page["count"] = len(combined_items)
    return first_page


def rescale_pitch_class(pc: Dict[str, Any], ref_freq: Optional[float], api_ref_freq: float) -> Dict[str, Any]:
    """Ensure exact frequency & MIDI decimal when custom `refFreq` overrides tuning default."""
    out = dict(pc)
    dec_ratio = float(out.get("decimalRatio", 1.0))
    if ref_freq is not None and ref_freq > 0 and abs(ref_freq - api_ref_freq) > 1e-9:
        freq = float(ref_freq) * dec_ratio
    else:
        freq = float(out.get("frequency", (ref_freq or api_ref_freq) * dec_ratio))
    out["frequency"] = freq
    out["decimalRatio"] = dec_ratio
    out["cents"] = float(out.get("cents", 1200.0 * math.log2(max(dec_ratio, 1e-12))))
    if freq > 0:
        out["midiNoteDecimal"] = 69.0 + 12.0 * math.log2(freq / 440.0)
    return out


def compute_interval_between(pc1: Dict[str, Any], pc2: Dict[str, Any]) -> Dict[str, Any]:
    """Compute exact microtonal interval metrics from `pc1` to `pc2`."""
    r1 = float(pc1["decimalRatio"])
    r2 = float(pc2["decimalRatio"])
    ratio = r2 / r1 if r1 > 0 else 1.0
    cents = 1200.0 * math.log2(ratio) if ratio > 0 else 0.0

    frac_str = ""
    f1_str = str(pc1.get("fraction", ""))
    f2_str = str(pc2.get("fraction", ""))
    if f1_str and f2_str and "/" in f1_str and "/" in f2_str:
        try:
            frac = fractions.Fraction(f2_str) / fractions.Fraction(f1_str)
            frac_str = f"{frac.numerator}/{frac.denominator}"
        except (ValueError, ZeroDivisionError):
            frac_str = f"{ratio:.6f}"
    else:
        try:
            frac = fractions.Fraction(f2_str or "1/1") / fractions.Fraction(f1_str or "1/1")
            frac_str = f"{frac.numerator}/{frac.denominator}"
        except (ValueError, ZeroDivisionError):
            frac_str = f"{ratio:.6f}"

    direction = "ascending" if cents > 0.01 else ("descending" if cents < -0.01 else "unison")
    return {
        "from_note": pc1["noteName"],
        "from_note_display": pc1.get("noteNameDisplay", pc1["noteName"]),
        "to_note": pc2["noteName"],
        "to_note_display": pc2.get("noteNameDisplay", pc2["noteName"]),
        "direction": direction,
        "fraction": frac_str,
        "decimal_ratio": round(ratio, 8),
        "cents": round(cents, 4),
        "abs_cents": round(abs(cents), 4),
        "from_frequency_hz": round(float(pc1["frequency"]), 6),
        "to_frequency_hz": round(float(pc2["frequency"]), 6),
    }


def shift_octave_pc(
    all_pcs: List[Dict[str, Any]], pc: Dict[str, Any], delta_octave: int
) -> Optional[Dict[str, Any]]:
    """Find the pitch class shifted by `delta_octave` within `all_pcs`."""
    target_oct = int(pc["octave"]) + delta_octave
    target_idx = int(pc["pitchClassIndex"])
    for cand in all_pcs:
        if int(cand["octave"]) == target_oct and int(cand["pitchClassIndex"]) == target_idx:
            return cand
    return None


# ==============================================================================
# Microtonal Synthesis Engine (Exact Hz, Zero 12-TET Quantization)
# ==============================================================================


@dataclass
class NoteEvent:
    pitch_class: Dict[str, Any]
    onset_sec: float
    duration_sec: float
    velocity: int = 80
    section: str = "main"
    scale_degree: str = ""


def _body_formant_gain(freq_hz: float, centers: List[Tuple[float, float, float]]) -> float:
    """ Resonant body formant multiplier: list of (center_hz, bandwidth_hz, boost_linear). """
    gain = 1.0
    for c_hz, bw_hz, boost in centers:
        diff = (freq_hz - c_hz) / max(bw_hz, 1.0)
        gain += boost * math.exp(-0.5 * diff * diff)
    return gain


def synthesize_note_waveform(
    freq_hz: float,
    duration_sec: float,
    velocity: int,
    timbre: str,
    sr: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """
    Synthesize a single note with exact floating-point microtonal fundamental `freq_hz`
    (0.0000 cents quantization error) and realistic acoustic tail.
    """
    vel_norm = max(0.05, min(1.0, velocity / 127.0))
    vel_amp = vel_norm ** 1.6
    nyquist = 0.46 * sr

    if timbre == "synth":
        release = 0.28
        total_dur = duration_sec + release
        n_samples = max(1, int(round(total_dur * sr)))
        t = np.arange(n_samples, dtype=np.float64) / sr

        # DiArMaqAr zero-phase triangle PeriodicWave (odd harmonics 1..31)
        sig = np.zeros(n_samples, dtype=np.float64)
        for k in range(1, 32, 2):
            fk = k * freq_hz
            if fk >= nyquist:
                break
            sign = 1.0 if (k % 4 == 1) else -1.0
            amp = (8.0 / (math.pi * math.pi)) * sign / (k * k)
            sig += amp * np.cos(2.0 * math.pi * fk * t)

        # DiArMaqAr ADSR: attack=0.01, decay=0.20, sustain=0.50, release=0.28
        attack = min(0.01, 0.3 * duration_sec)
        decay = min(0.20, max(0.02, duration_sec - attack))
        sustain_lvl = 0.50
        env = np.empty(n_samples, dtype=np.float64)
        for i, ti in enumerate(t):
            if ti < attack:
                env[i] = ti / max(attack, 1e-6)
            elif ti < attack + decay:
                env[i] = 1.0 - (1.0 - sustain_lvl) * ((ti - attack) / max(decay, 1e-6))
            elif ti < duration_sec:
                env[i] = sustain_lvl
            else:
                rel_pos = (ti - duration_sec) / release
                env[i] = max(0.0, sustain_lvl * (1.0 - rel_pos))
        return sig * env * vel_amp * 0.75

    elif timbre == "oud":
        # Fretless gut/nylon double-course lute with woody resonant body
        ring_tail = min(0.65, max(0.35, 0.55 * duration_sec))
        total_dur = duration_sec + ring_tail
        n_samples = max(1, int(round(total_dur * sr)))
        t = np.arange(n_samples, dtype=np.float64) / sr

        # Symmetric double-course (shajara) unison pair: [-0.55, +0.55] cents -> exact center
        course_cents = (-0.55, +0.55)
        beta = 1.0 / 7.2  # Risha pluck position
        formants = [(112.0, 35.0, 0.55), (242.0, 55.0, 0.65), (515.0, 110.0, 0.40)]

        sig = np.zeros(n_samples, dtype=np.float64)
        max_k = min(20, int(nyquist / max(freq_hz, 20.0)))
        for c_off in course_cents:
            fc = freq_hz * (2.0 ** (c_off / 1200.0))
            for k in range(1, max_k + 1):
                fk = k * fc
                if fk >= nyquist:
                    break
                pluck_profile = abs(math.sin(k * math.pi * beta)) / (k ** 1.18)
                body_gain = _body_formant_gain(fk, formants)
                decay_rate = 2.1 + 0.34 * (k ** 1.38)
                phase = rng.uniform(0.0, 0.15) if c_off > 0 else 0.0
                partial_env = np.exp(-decay_rate * t)
                sig += (0.5 * pluck_profile * body_gain) * partial_env * np.sin(2.0 * math.pi * fk * t + phase)

        # Subtle risha plectrum wood transient (first 7 ms)
        click_len = min(n_samples, int(0.007 * sr))
        if click_len > 4:
            noise = rng.normal(0.0, 1.0, click_len)
            kernel = np.hanning(7)
            kernel /= kernel.sum()
            filtered = np.convolve(noise, kernel, mode="same")
            click_env = np.linspace(1.0, 0.0, click_len) ** 2
            sig[:click_len] += 0.10 * filtered * click_env

        # Smooth attack (2.5 ms) + soft damping after note-off
        att_n = max(2, int(0.0025 * sr))
        sig[:att_n] *= np.linspace(0.0, 1.0, att_n)
        off_idx = int(round(duration_sec * sr))
        if off_idx < n_samples:
            tail_t = np.arange(n_samples - off_idx, dtype=np.float64) / sr
            sig[off_idx:] *= np.exp(-5.5 * tail_t) * np.linspace(1.0, 0.0, n_samples - off_idx)
        return sig * vel_amp * 0.62

    elif timbre == "qanun":
        # 78-string Arabic zither: triple-course mandal strings + crisp skin-bridge (raqma)
        ring_tail = min(0.80, max(0.42, 0.65 * duration_sec))
        total_dur = duration_sec + ring_tail
        n_samples = max(1, int(round(total_dur * sr)))
        t = np.arange(n_samples, dtype=np.float64) / sr

        course_cents = (-0.85, 0.0, +0.85)
        beta = 1.0 / 10.5  # Closer to the bridge -> brighter upper harmonics
        formants = [(340.0, 90.0, 0.35), (1150.0, 320.0, 0.65), (2350.0, 500.0, 0.45)]

        sig = np.zeros(n_samples, dtype=np.float64)
        max_k = min(28, int(nyquist / max(freq_hz, 20.0)))
        for idx_c, c_off in enumerate(course_cents):
            fc = freq_hz * (2.0 ** (c_off / 1200.0))
            for k in range(1, max_k + 1):
                fk = k * fc
                if fk >= nyquist:
                    break
                pluck_profile = abs(math.sin(k * math.pi * beta)) / (k ** 0.95)
                body_gain = _body_formant_gain(fk, formants)
                decay_rate = 1.45 + 0.20 * (k ** 1.28)
                phase = idx_c * 0.21
                sig += (pluck_profile * body_gain / 3.0) * np.exp(-decay_rate * t) * np.sin(2.0 * math.pi * fk * t + phase)

        # Crisp plectrum transient (4 ms)
        click_len = min(n_samples, int(0.004 * sr))
        if click_len > 2:
            sig[:click_len] += 0.12 * rng.normal(0.0, 1.0, click_len) * (np.linspace(1.0, 0.0, click_len) ** 2.2)

        att_n = max(2, int(0.0018 * sr))
        sig[:att_n] *= np.linspace(0.0, 1.0, att_n)
        off_idx = int(round(duration_sec * sr))
        if off_idx < n_samples:
            tail_t = np.arange(n_samples - off_idx, dtype=np.float64) / sr
            sig[off_idx:] *= np.exp(-4.0 * tail_t) * np.linspace(1.0, 0.0, n_samples - off_idx)
        return sig * vel_amp * 0.56

    elif timbre == "nay":
        # End-blown reed flute: warm airy pipe harmonics + breath chiff + delayed subtle vibrato
        release = 0.16
        total_dur = duration_sec + release
        n_samples = max(1, int(round(total_dur * sr)))
        t = np.arange(n_samples, dtype=np.float64) / sr

        # Delayed gentle vibrato (±3.2 cents @ 4.8 Hz after 0.16s so initial pitch is pure)
        vib_onset = np.clip((t - 0.16) / 0.15, 0.0, 1.0)
        inst_freq = freq_hz * (2.0 ** ((3.2 * vib_onset * np.sin(2.0 * math.pi * 4.8 * t)) / 1200.0))
        phase_base = 2.0 * math.pi * np.cumsum(inst_freq) / sr

        harmonic_weights = [1.0, 0.68, 0.46, 0.22, 0.14, 0.08, 0.045, 0.025, 0.012]
        sig = np.zeros(n_samples, dtype=np.float64)
        for idx_h, w in enumerate(harmonic_weights):
            k = idx_h + 1
            if k * freq_hz >= nyquist:
                break
            sig += w * np.sin(k * phase_base)

        # Airy edge-tone breath turbulence modulated around fundamental & 2nd harmonic
        raw_noise = rng.normal(0.0, 1.0, n_samples)
        win = np.hanning(11)
        win /= win.sum()
        smooth_noise = np.convolve(raw_noise, win, mode="same")
        chiff_boost = 1.0 + 1.8 * np.exp(-t / 0.045)
        breath = 0.055 * smooth_noise * chiff_boost * (0.6 + 0.4 * np.sin(phase_base))
        sig += breath

        # Smooth breath envelope
        attack = min(0.065, 0.35 * duration_sec)
        env = np.ones(n_samples, dtype=np.float64)
        att_n = max(2, int(round(attack * sr)))
        env[:att_n] = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, att_n)))
        # Gentle breath swell
        env *= 0.92 + 0.08 * np.sin(2.0 * math.pi * 1.2 * t)
        off_idx = int(round(duration_sec * sr))
        if off_idx < n_samples:
            rel_n = n_samples - off_idx
            env[off_idx:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, rel_n)))
        return sig * env * vel_amp * 0.48

    elif timbre == "santur":
        # Iraqi/Eastern hammered dulcimer: quadruple-course brass/steel strings + wooden mizrab strike
        ring_tail = min(0.95, max(0.50, 0.80 * duration_sec))
        total_dur = duration_sec + ring_tail
        n_samples = max(1, int(round(total_dur * sr)))
        t = np.arange(n_samples, dtype=np.float64) / sr

        course_cents = (-1.1, -0.35, +0.35, +1.1)
        beta = 1.0 / 8.5
        inharmonicity_b = 0.000035  # Slight metallic stiffness on upper partials (k=1 stays exact)

        sig = np.zeros(n_samples, dtype=np.float64)
        max_k = min(24, int(nyquist / max(freq_hz, 20.0)))
        for idx_c, c_off in enumerate(course_cents):
            fc = freq_hz * (2.0 ** (c_off / 1200.0))
            for k in range(1, max_k + 1):
                stiff = math.sqrt(1.0 + inharmonicity_b * (k * k - 1.0))
                fk = k * fc * stiff
                if fk >= nyquist:
                    break
                strike_amp = abs(math.sin(k * math.pi * beta)) / (k ** 1.05)
                decay_rate = 1.05 + 0.17 * (k ** 1.22)
                phase = idx_c * 0.33
                sig += (strike_amp * 0.25) * np.exp(-decay_rate * t) * np.sin(2.0 * math.pi * fk * t + phase)

        # Wooden mizrab mallet impulse (2.5 ms)
        mallet_len = min(n_samples, int(0.0025 * sr))
        if mallet_len > 2:
            mallet_t = np.linspace(0.0, 1.0, mallet_len)
            sig[:mallet_len] += 0.16 * np.sin(math.pi * mallet_t) * rng.normal(0.8, 0.2, mallet_len)

        att_n = max(2, int(0.0012 * sr))
        sig[:att_n] *= np.linspace(0.0, 1.0, att_n)
        off_idx = int(round(duration_sec * sr))
        if off_idx < n_samples:
            tail_t = np.arange(n_samples - off_idx, dtype=np.float64) / sr
            sig[off_idx:] *= np.exp(-2.8 * tail_t) * np.linspace(1.0, 0.0, n_samples - off_idx)
        return sig * vel_amp * 0.60

    else:
        raise ValueError(f"Unsupported timbre: {timbre}")


def render_drone_segment(
    drone_freq_hz: float,
    start_sec: float,
    end_sec: float,
    timbre: str,
    sr: int,
    total_samples: int,
) -> np.ndarray:
    """Render subtle microtonal qarār drone so intervals against tonic are audible."""
    buf = np.zeros(total_samples, dtype=np.float64)
    if drone_freq_hz <= 0 or end_sec <= start_sec:
        return buf

    s_idx = max(0, int(round(start_sec * sr)))
    e_idx = min(total_samples, int(round(end_sec * sr)))
    n = e_idx - s_idx
    if n <= 10:
        return buf

    t = np.arange(n, dtype=np.float64) / sr
    # Soft warm fundamental + 2nd + 3rd harmonic drone
    wave_sig = (
        1.0 * np.sin(2.0 * math.pi * drone_freq_hz * t)
        + 0.35 * np.sin(2.0 * math.pi * 2.0 * drone_freq_hz * t)
        + 0.12 * np.sin(2.0 * math.pi * 3.0 * drone_freq_hz * t)
    )
    fade_n = min(n // 3, int(0.06 * sr))
    env = np.ones(n, dtype=np.float64)
    if fade_n > 1:
        env[:fade_n] = np.linspace(0.0, 1.0, fade_n)
        env[-fade_n:] = np.linspace(1.0, 0.0, fade_n)

    drone_gain = 0.095 if timbre == "synth" else 0.055
    buf[s_idx:e_idx] = wave_sig * env * drone_gain
    return buf


def render_events_to_wav(
    events: List[NoteEvent],
    wav_path: Path,
    timbre: str,
    sr: int,
    drone_segments: Optional[List[Tuple[float, float, float]]] = None,
    seed: int = 42,
) -> float:
    """Mix `NoteEvent` list + optional `(start_sec, end_sec, freq_hz)` drones and write 16-bit PCM WAV."""
    rng = np.random.default_rng(seed)
    if not events:
        raise ValueError(f"Cannot render empty event sequence for {wav_path}")

    max_end_sec = max(ev.onset_sec + ev.duration_sec for ev in events) + 0.75
    total_samples = max(int(round(max_end_sec * sr)), 1)
    mix = np.zeros(total_samples, dtype=np.float64)

    for ev in events:
        freq = float(ev.pitch_class["frequency"])
        if not math.isfinite(freq) or freq <= 0:
            continue
        note_audio = synthesize_note_waveform(
            freq_hz=freq,
            duration_sec=ev.duration_sec,
            velocity=ev.velocity,
            timbre=timbre,
            sr=sr,
            rng=rng,
        )
        start_idx = max(0, int(round(ev.onset_sec * sr)))
        end_idx = start_idx + len(note_audio)
        if end_idx > len(mix):
            mix = np.pad(mix, (0, end_idx - len(mix)))
        mix[start_idx:end_idx] += note_audio

    if drone_segments:
        for d_start, d_end, d_freq in drone_segments:
            mix += render_drone_segment(d_freq, d_start, d_end, timbre=timbre, sr=sr, total_samples=len(mix))

    # Trim trailing near-silence cleanly while keeping a natural decay cushion
    abs_mix = np.abs(mix)
    non_silent = np.where(abs_mix > 1e-4)[0]
    if len(non_silent) > 0:
        keep_end = min(len(mix), int(non_silent[-1]) + int(0.08 * sr))
        mix = mix[:keep_end]

    # Peak normalize safely to -1.5 dBFS (0.841) with zero clipping
    peak = float(np.max(np.abs(mix))) if len(mix) > 0 else 0.0
    if peak > 1e-8:
        mix = mix * (0.84 / peak)

    pcm16 = np.clip(np.round(mix * 32767.0), -32768, 32767).astype("<i2")
    wav_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm16.tobytes())

    return round(len(pcm16) / float(sr), 4)


# ==============================================================================
# Sequence & Metadata Builders
# ==============================================================================


def serialize_pitch_events(events: List[NoteEvent]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Serialize `NoteEvent` list into JSON-ready `pitch_sequence` and `microtonal_intervals`."""
    seq: List[Dict[str, Any]] = []
    intervals: List[Dict[str, Any]] = []

    for idx, ev in enumerate(events):
        pc = ev.pitch_class
        seq.append(
            {
                "event_index": idx,
                "section": ev.section,
                "onset_sec": round(ev.onset_sec, 4),
                "duration_sec": round(ev.duration_sec, 4),
                "velocity": ev.velocity,
                "scale_degree": ev.scale_degree or pc.get("scaleDegree", ""),
                "note_name": pc["noteName"],
                "note_name_display": pc.get("noteNameDisplay", pc["noteName"]),
                "note_name_ar": pc.get("noteNameDisplayAr", ""),
                "english_name": pc.get("englishName", ""),
                "solfege": pc.get("solfege", ""),
                "octave": int(pc["octave"]),
                "pitch_class_index": int(pc["pitchClassIndex"]),
                "frequency_hz": round(float(pc["frequency"]), 6),
                "fraction": pc.get("fraction", ""),
                "decimal_ratio": round(float(pc["decimalRatio"]), 8),
                "cents_from_starting_note": round(float(pc["cents"]), 4),
                "cents_deviation_12edo": round(float(pc.get("centsDeviation", 0.0)), 4),
                "ipn_reference_note": pc.get("ipnReferenceNoteName", ""),
                "midi_note_decimal": round(float(pc.get("midiNoteDecimal", 0.0)), 4),
            }
        )
        if idx > 0:
            step = compute_interval_between(events[idx - 1].pitch_class, pc)
            step["step_index"] = idx - 1
            intervals.append(step)

    return seq, intervals


def get_drone_freq(all_pcs: List[Dict[str, Any]], tonic_pc: Dict[str, Any]) -> float:
    """Match DiArMaqAr's drone pitch selection: octave below tonic if in range, else tonic."""
    low = shift_octave_pc(all_pcs, tonic_pc, -1)
    chosen = low if low is not None else tonic_pc
    freq = float(chosen["frequency"])
    # Avoid sub-audible <45 Hz drone fundamentals
    if freq < 45.0:
        freq = float(tonic_pc["frequency"])
    return freq


def build_scale_events(
    pcs: List[Dict[str, Any]],
    step_sec: float,
    section: str = "scale",
    start_time: float = 0.05,
    hold_final_mult: float = 1.8,
) -> Tuple[List[NoteEvent], float]:
    """Create sequential scale NoteEvents returning `(events, next_time_sec)`."""
    events: List[NoteEvent] = []
    t = start_time
    n = len(pcs)
    for i, pc in enumerate(pcs):
        is_endpoint = i == 0 or i == n - 1
        dur = step_sec * (hold_final_mult if i == n - 1 else 1.0)
        vel = 92 if is_endpoint else 78
        events.append(
            NoteEvent(
                pitch_class=pc,
                onset_sec=t,
                duration_sec=dur * 0.94,
                velocity=vel,
                section=section,
                scale_degree=str(pc.get("scaleDegree", "")),
            )
        )
        t += dur
    return events, t


def maqam_full_scales(
    maqam_obj: Dict[str, Any],
    pc_by_name: Dict[str, Dict[str, Any]],
    all_pcs: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Return `(ascending_pcs, descending_pcs)` with upper-octave tonic (`VIII`) included
    for 7-note octave-repeating maqāmāt (matching DiArMaqAr playback).
    """
    asc_raw = maqam_obj["pitchData"]["ascending"]
    desc_raw = maqam_obj["pitchData"]["descending"]

    asc_pcs: List[Dict[str, Any]] = []
    for item in asc_raw:
        base_pc = dict(pc_by_name.get(item["noteName"], item))
        base_pc["scaleDegree"] = item.get("scaleDegree", "")
        asc_pcs.append(base_pc)

    desc_pcs: List[Dict[str, Any]] = []
    for item in desc_raw:
        base_pc = dict(pc_by_name.get(item["noteName"], item))
        base_pc["scaleDegree"] = item.get("scaleDegree", "")
        desc_pcs.append(base_pc)

    is_oct = bool(maqam_obj.get("characteristics", {}).get("isOctaveRepeating", False))
    if is_oct and len(asc_pcs) == 7:
        upper = shift_octave_pc(all_pcs, asc_pcs[0], +1)
        if upper is not None:
            upper_pc = dict(upper)
            upper_pc["scaleDegree"] = "VIII"
            asc_pcs = asc_pcs + [upper_pc]
            desc_pcs = [upper_pc] + desc_pcs

    return asc_pcs, desc_pcs


def export_dataset(args: argparse.Namespace) -> Dict[str, Any]:
    out_dir = Path(args.output_dir).resolve()
    cache_dir = out_dir / "raw_archive" / "api_cache"
    for sub in ("intervals", "tuning_systems", "maqamat", "ajnas", "melodic_pathways", "modulations"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    timbres = [t.strip().lower() for t in args.timbres.split(",") if t.strip()]
    for t in timbres:
        if t not in ALL_TIMBRES:
            raise ValueError(f"Unknown timbre '{t}'. Valid choices: {', '.join(ALL_TIMBRES)}")

    tuning_id = standardize_text(args.tuning_system)
    starting_note = standardize_text(args.starting_note)
    cents_tol = float(args.cents_tolerance)
    step_sec = 60.0 / max(30.0, float(args.tempo)) * 0.65  # Crisp, musical melodic step (~0.325s @ 120 BPM)

    # 1. Fetch Pitch Classes (Tables view)
    pc_params: Dict[str, str] = {"includeArabic": "true"}
    if args.ref_freq and args.ref_freq > 0:
        pc_params["refFreq"] = str(args.ref_freq)
    pc_url = f"{API_BASE_URL}/tuning-systems/{tuning_id}/{starting_note}/pitch-classes?{urllib.parse.urlencode(pc_params)}"
    pc_payload = fetch_json_cached(pc_url, cache_dir=cache_dir, refresh=args.refresh_cache)

    api_ref_freq = float(pc_payload["stats"]["referenceFrequency"])
    effective_ref_freq = float(args.ref_freq) if (args.ref_freq and args.ref_freq > 0) else api_ref_freq

    all_pcs: List[Dict[str, Any]] = [
        rescale_pitch_class(pc, effective_ref_freq, api_ref_freq) for pc in pc_payload["pitchClasses"]
    ]
    pc_by_name: Dict[str, Dict[str, Any]] = {pc["noteName"]: pc for pc in all_pcs}
    # Also index by display name standardized just in case
    for pc in all_pcs:
        if pc.get("noteNameDisplay"):
            pc_by_name[standardize_text(pc["noteNameDisplay"])] = pc

    app_url = (
        f"{APP_BASE_URL}?tuningSystem={tuning_id}&startingNoteName={starting_note}"
        f"&refFreq={int(effective_ref_freq) if effective_ref_freq.is_integer() else effective_ref_freq}"
        f"&centsTolerance={int(cents_tol) if cents_tol.is_integer() else cents_tol}&view=tables"
    )

    tuning_meta = {
        "id": pc_payload["tuningSystem"]["id"],
        "id_name": pc_payload["tuningSystem"]["idName"],
        "display_name": pc_payload["tuningSystem"]["displayName"],
        "year": pc_payload["tuningSystem"].get("year", ""),
        "starting_note": pc_payload["selectedStartingNote"]["idName"],
        "starting_note_display": pc_payload["selectedStartingNote"]["displayName"],
        "starting_note_ar": pc_payload["selectedStartingNote"].get("displayNameAr", ""),
        "reference_frequency_hz": effective_ref_freq,
        "cents_tolerance": cents_tol,
        "pitch_classes_per_octave": pc_payload["stats"]["numberOfPitchClassesSingleOctave"],
        "total_pitch_classes_all_octaves": len(all_pcs),
        "app_tables_url": app_url,
    }

    # 2. Fetch Ajnās (including transpositions & octave renderings so Suyūr & Modulations resolve 100%)
    ajnas_url = (
        f"{API_BASE_URL}/tuning-systems/{tuning_id}/{starting_note}/ajnas?"
        f"includeTranspositions=true&includeOctaveRenderings=true&includeJinsDegrees=true"
        f"&includeDegreeDetails=true&includeArabic=true&centsTolerance={cents_tol}"
    )
    ajnas_payload = fetch_json_cached(ajnas_url, cache_dir=cache_dir, refresh=args.refresh_cache)

    # Map jins forms by `(jins_id, starting_note_std)` and `idName`
    jins_forms_by_id_and_tonic: Dict[Tuple[str, str], Dict[str, Any]] = {}
    jins_forms_by_token: Dict[str, Dict[str, Any]] = {}
    ajnas_to_export: List[Dict[str, Any]] = []

    roman = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII"]
    for j_entry in ajnas_payload.get("data", []):
        j_info = j_entry["jins"]
        j_id = str(j_info["id"])
        base_degrees = []
        for idx_d, deg in enumerate(j_entry.get("jinsDegrees", [])):
            n_name = deg["noteName"] if isinstance(deg, dict) else standardize_text(str(deg))
            if n_name in pc_by_name:
                pc_copy = dict(pc_by_name[n_name])
                pc_copy["scaleDegree"] = roman[idx_d] if idx_d < len(roman) else str(idx_d + 1)
                base_degrees.append(pc_copy)

        base_record = {
            "id": j_id,
            "idName": j_info["idName"],
            "displayName": j_info["displayName"],
            "displayNameAr": j_info.get("displayNameAr", ""),
            "formType": "base",
            "isBaseForm": True,
            "tonic": j_entry["tonic"],
            "pitchClasses": base_degrees,
        }
        jins_forms_by_id_and_tonic[(j_id, j_entry["tonic"]["idName"])] = base_record
        jins_forms_by_token[j_info["idName"]] = base_record
        ajnas_to_export.append(base_record)

        for extra_list_key in ("transpositions", "octaveRenderings"):
            for tr in j_entry.get(extra_list_key, []):
                tr_degrees = []
                for idx_d, deg in enumerate(tr.get("jinsDegrees", [])):
                    n_name = deg["noteName"] if isinstance(deg, dict) else standardize_text(str(deg))
                    if n_name in pc_by_name:
                        pc_copy = dict(pc_by_name[n_name])
                        pc_copy["scaleDegree"] = roman[idx_d] if idx_d < len(roman) else str(idx_d + 1)
                        tr_degrees.append(pc_copy)
                tr_rec = {
                    "id": j_id,
                    "idName": tr["idName"],
                    "displayName": tr["displayName"],
                    "displayNameAr": tr.get("displayNameAr", ""),
                    "formType": tr.get("formType", "transposition"),
                    "isBaseForm": bool(tr.get("isBaseForm", False)),
                    "tonic": tr["tonic"],
                    "pitchClasses": tr_degrees,
                }
                jins_forms_by_id_and_tonic[(j_id, tr["tonic"]["idName"])] = tr_rec
                jins_forms_by_token[tr["idName"]] = tr_rec
                if args.forms in ("transpositions", "all"):
                    if tr_rec["formType"] == "transposition" or args.include_octave_renderings:
                        ajnas_to_export.append(tr_rec)

    # 3. Fetch ALL Maqāmāt forms so modulations & suyūr can resolve transpositions, then filter export set
    all_maqamat_payload = fetch_all_maqamat_pages(
        tuning_system=tuning_id,
        starting_note=starting_note,
        cents_tolerance=cents_tol,
        forms="all",
        include_octave_renderings=True,
        cache_dir=cache_dir,
        refresh=args.refresh_cache,
    )
    tuning_meta["display_name_ar"] = (
        all_maqamat_payload.get("context", {}).get("tuningSystem", {}).get("displayNameAr", "")
    )

    maqam_by_token: Dict[str, Dict[str, Any]] = {}
    maqam_by_id_and_tonic: Dict[Tuple[str, str], Dict[str, Any]] = {}
    maqamat_to_export: List[Dict[str, Any]] = []

    for m_item in all_maqamat_payload.get("maqamat", []):
        m_info = m_item["maqam"]
        # Rescale pitchData if custom refFreq
        for dir_key in ("ascending", "descending"):
            m_item["pitchData"][dir_key] = [
                rescale_pitch_class(p, effective_ref_freq, api_ref_freq)
                for p in m_item["pitchData"].get(dir_key, [])
            ]
        token = m_info["idName"]
        maqam_by_token[token] = m_item
        maqam_by_id_and_tonic[(str(m_info["id"]), m_item["tonic"]["idName"])] = m_item

        f_type = m_info.get("formType", "base")
        if args.forms == "base" and f_type == "base":
            maqamat_to_export.append(m_item)
        elif args.forms == "transpositions" and f_type == "transposition":
            maqamat_to_export.append(m_item)
        elif args.forms == "all":
            if f_type != "octaveRendering" or args.include_octave_renderings:
                maqamat_to_export.append(m_item)

    # 4. Export Complete Microtonal Intervals & Tuning Tables (`intervals/`)
    oct1_pcs = [pc for pc in all_pcs if int(pc["octave"]) == 1]
    oct2_first = [pc for pc in all_pcs if int(pc["octave"]) == 2 and int(pc["pitchClassIndex"]) == 0]
    oct1_with_oct = oct1_pcs + oct2_first
    adjacent_oct1_intervals = [
        compute_interval_between(oct1_with_oct[i], oct1_with_oct[i + 1])
        for i in range(len(oct1_with_oct) - 1)
    ]
    pairwise_oct1_matrix = []
    for i, p_from in enumerate(oct1_with_oct):
        for j in range(i + 1, len(oct1_with_oct)):
            pairwise_oct1_matrix.append(compute_interval_between(p_from, oct1_with_oct[j]))

    tables_export_path = (
        out_dir
        / "intervals"
        / f"{tuning_id}_{starting_note}_{int(effective_ref_freq)}hz_tables_and_intervals.json"
    )
    tables_payload = {
        "license": LICENSE_METADATA,
        "tuning_system": tuning_meta,
        "pitch_classes_all_octaves": all_pcs,
        "octave_1_scale_with_octave": oct1_with_oct,
        "octave_1_adjacent_step_intervals": adjacent_oct1_intervals,
        "octave_1_pairwise_microtonal_intervals": pairwise_oct1_matrix,
        "summary": {
            "available_base_ajnas": sum(1 for a in ajnas_to_export if a["isBaseForm"]),
            "available_base_maqamat": sum(
                1 for m in all_maqamat_payload["maqamat"] if m["maqam"].get("isBaseForm")
            ),
            "total_maqam_forms_in_pitch_space": len(all_maqamat_payload["maqamat"]),
        },
    }
    with tables_export_path.open("w", encoding="utf-8") as f:
        json.dump(tables_payload, f, ensure_ascii=False, indent=2)

    manifest_entries: List[Dict[str, Any]] = []
    counts = {
        "tuning_systems": 0,
        "maqamat": 0,
        "ajnas": 0,
        "melodic_pathways": 0,
        "modulations": 0,
    }

    def save_clip_and_metadata(
        category: str,
        clip_id: str,
        events: List[NoteEvent],
        timbre: str,
        melodic_direction: str,
        extra_meta: Dict[str, Any],
        drone_segments: Optional[List[Tuple[float, float, float]]] = None,
    ) -> None:
        sub_dir = out_dir / category
        wav_path = sub_dir / f"{clip_id}.wav"
        json_path = sub_dir / f"{clip_id}.json"

        seed_val = int(hashlib.md5(clip_id.encode("utf-8")).hexdigest()[:8], 16)
        duration_sec = render_events_to_wav(
            events=events,
            wav_path=wav_path,
            timbre=timbre,
            sr=args.sample_rate,
            drone_segments=drone_segments if args.drone else None,
            seed=seed_val,
        )
        pitch_seq, step_intervals = serialize_pitch_events(events)
        rel_wav = str(wav_path.relative_to(out_dir))
        rel_json = str(json_path.relative_to(out_dir))

        meta = {
            "clip_id": clip_id,
            "category": category,
            "audio_file": rel_wav,
            "metadata_file": rel_json,
            "sample_rate_hz": args.sample_rate,
            "bit_depth": 16,
            "channels": 1,
            "duration_sec": duration_sec,
            "timbre": timbre,
            "drone_enabled": bool(args.drone and drone_segments),
            "melodic_direction": melodic_direction,
            "tuning_system": tuning_meta,
            **extra_meta,
            "pitch_sequence": pitch_seq,
            "microtonal_intervals": step_intervals,
            "license": LICENSE_METADATA,
        }
        with json_path.open("w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

        manifest_entries.append(
            {
                "clip_id": clip_id,
                "category": category,
                "audio_path": rel_wav,
                "metadata_path": rel_json,
                "duration_sec": duration_sec,
                "sample_rate_hz": args.sample_rate,
                "timbre": timbre,
                "melodic_direction": melodic_direction,
                "tuning_system_id": tuning_id,
                "starting_note": starting_note,
                "reference_frequency_hz": effective_ref_freq,
                "entity_id_name": extra_meta.get("entity_id_name", ""),
                "entity_display_name": extra_meta.get("entity_display_name", ""),
                "maqam_id_name": extra_meta.get("maqam", {}).get("id_name")
                if isinstance(extra_meta.get("maqam"), dict)
                else None,
                "license": "CC-BY-NC-SA-4.0",
            }
        )
        counts[category] += 1

    # --------------------------------------------------------------------------
    # Category A: `tuning_systems/` (Octave 1 reference scale + Full 4-Octave Diwan Sweep)
    # --------------------------------------------------------------------------
    for timbre in timbres:
        # 1) Principal octave ascending + descending
        oct1_asc_desc = oct1_with_oct + list(reversed(oct1_with_oct[:-1]))
        evs_oct1, end_t1 = build_scale_events(oct1_asc_desc, step_sec=step_sec, section="octave_1_scale")
        drone_f1 = get_drone_freq(all_pcs, oct1_with_oct[0])
        save_clip_and_metadata(
            category="tuning_systems",
            clip_id=f"{tuning_id}__{starting_note}_{int(effective_ref_freq)}hz__octave1_asc_desc__{timbre}",
            events=evs_oct1,
            timbre=timbre,
            melodic_direction="ascending_descending",
            extra_meta={
                "entity_id_name": tuning_id,
                "entity_display_name": tuning_meta["display_name"],
                "scope": "single_octave_with_octave_completion",
            },
            drone_segments=[(0.02, end_t1 + 0.15, drone_f1)],
        )

        # 2) Complete 4-octave pitch-space sweep (all 40 pitch classes)
        evs_full, end_t_full = build_scale_events(
            all_pcs, step_sec=step_sec * 0.72, section="full_diwan_pitch_space"
        )
        save_clip_and_metadata(
            category="tuning_systems",
            clip_id=f"{tuning_id}__{starting_note}_{int(effective_ref_freq)}hz__full_diwan_4oct__{timbre}",
            events=evs_full,
            timbre=timbre,
            melodic_direction="ascending",
            extra_meta={
                "entity_id_name": tuning_id,
                "entity_display_name": tuning_meta["display_name"],
                "scope": "all_octaves_pitch_space",
            },
            drone_segments=[(0.02, end_t_full + 0.15, drone_f1)],
        )

    # --------------------------------------------------------------------------
    # Category B: `ajnas/` (Tri/Tetra/Pentachords)
    # --------------------------------------------------------------------------
    for jins_rec in ajnas_to_export:
        j_pcs = jins_rec["pitchClasses"]
        if not j_pcs:
            continue
        j_token = jins_rec["idName"]
        drone_fj = get_drone_freq(all_pcs, j_pcs[0])

        j_meta = {
            "entity_id_name": j_token,
            "entity_display_name": jins_rec["displayName"],
            "jins": {
                "id": jins_rec["id"],
                "id_name": j_token,
                "display_name": jins_rec["displayName"],
                "display_name_ar": jins_rec["displayNameAr"],
                "tonic": jins_rec["tonic"],
                "form_type": jins_rec["formType"],
                "is_base_form": jins_rec["isBaseForm"],
                "chord_size": len(j_pcs),
            },
        }

        # Ascending + descending (DiArMaqAr default jins audition) across all timbres
        seq_ad = j_pcs + list(reversed(j_pcs[:-1]))
        for timbre in timbres:
            evs_ad, end_ad = build_scale_events(seq_ad, step_sec=step_sec, section="jins_asc_desc")
            save_clip_and_metadata(
                category="ajnas",
                clip_id=f"{tuning_id}__{j_token}__asc_desc__{timbre}",
                events=evs_ad,
                timbre=timbre,
                melodic_direction="ascending_descending",
                extra_meta=j_meta,
                drone_segments=[(0.02, end_ad + 0.15, drone_fj)],
            )

    # --------------------------------------------------------------------------
    # Category C: `maqamat/` (Ascending, Descending, and Full Ascending+Descending)
    # --------------------------------------------------------------------------
    for m_item in maqamat_to_export:
        m_info = m_item["maqam"]
        m_token = m_info["idName"]
        asc_pcs, desc_pcs = maqam_full_scales(m_item, pc_by_name, all_pcs)
        if not asc_pcs or not desc_pcs:
            continue

        drone_fm = get_drone_freq(all_pcs, asc_pcs[0])
        m_common_meta = {
            "entity_id_name": m_token,
            "entity_display_name": m_info["displayName"],
            "maqam": {
                "id": m_info["id"],
                "id_name": m_token,
                "display_name": m_info["displayName"],
                "display_name_ar": m_info.get("displayNameAr", ""),
                "form_type": m_info.get("formType", "base"),
                "is_base_form": bool(m_info.get("isBaseForm", True)),
                "family": m_item.get("family"),
                "tonic": m_item.get("tonic"),
                "ghammaz": m_item.get("ghammaz"),
                "primary_jins": m_item.get("primaryJins"),
                "secondary_jins": m_item.get("secondaryJins"),
                "characteristics": m_item.get("characteristics"),
                "sources": m_item.get("sources", []),
                "comments": m_item.get("comments", {}),
            },
        }

        for timbre in timbres:
            # 1) Full Ascending + Descending (canonical maqām scale presentation, preserving asymmetric descent!)
            evs_asc, t_mid = build_scale_events(
                asc_pcs, step_sec=step_sec, section="ascending", start_time=0.05, hold_final_mult=1.5
            )
            evs_desc, t_end = build_scale_events(
                desc_pcs, step_sec=step_sec, section="descending", start_time=t_mid + 0.16, hold_final_mult=2.0
            )
            save_clip_and_metadata(
                category="maqamat",
                clip_id=f"{tuning_id}__{m_token}__asc_desc__{timbre}",
                events=evs_asc + evs_desc,
                timbre=timbre,
                melodic_direction="ascending_descending",
                extra_meta=m_common_meta,
                drone_segments=[(0.02, t_end + 0.15, drone_fm)],
            )

            # 2) Standalone Ascending & Standalone Descending for `synth` and `oud` (directional training pairs)
            if timbre in ("synth", "oud"):
                evs_a_only, t_a_end = build_scale_events(
                    asc_pcs, step_sec=step_sec, section="ascending", start_time=0.05, hold_final_mult=1.9
                )
                save_clip_and_metadata(
                    category="maqamat",
                    clip_id=f"{tuning_id}__{m_token}__ascending__{timbre}",
                    events=evs_a_only,
                    timbre=timbre,
                    melodic_direction="ascending",
                    extra_meta=m_common_meta,
                    drone_segments=[(0.02, t_a_end + 0.15, drone_fm)],
                )

                evs_d_only, t_d_end = build_scale_events(
                    desc_pcs, step_sec=step_sec, section="descending", start_time=0.05, hold_final_mult=1.9
                )
                save_clip_and_metadata(
                    category="maqamat",
                    clip_id=f"{tuning_id}__{m_token}__descending__{timbre}",
                    events=evs_d_only,
                    timbre=timbre,
                    melodic_direction="descending",
                    extra_meta=m_common_meta,
                    drone_segments=[(0.02, t_d_end + 0.15, drone_fm)],
                )

    # --------------------------------------------------------------------------
    # Category D: `melodic_pathways/` (Suyūr — Documented Historical Performance Pathways)
    # --------------------------------------------------------------------------
    for m_item in maqamat_to_export:
        m_info = m_item["maqam"]
        m_token = m_info["idName"]
        asc_pcs, _ = maqam_full_scales(m_item, pc_by_name, all_pcs)
        if not asc_pcs:
            continue
        drone_fm = get_drone_freq(all_pcs, asc_pcs[0])

        for sayr in m_item.get("suyur") or []:
            sayr_id = standardize_text(sayr.get("id", "sayr"))
            pathway_events: List[NoteEvent] = []
            cur_t = 0.05
            active_dir: Optional[str] = None
            stops = sayr.get("stops", [])

            for s_idx, stop in enumerate(stops):
                s_type = stop.get("type", "")
                s_val = str(stop.get("value", "")).strip()
                s_start = standardize_text(str(stop.get("startingNote", "")))
                stop_dir = stop.get("direction") or active_dir
                is_last_stop = s_idx == len(stops) - 1

                if s_type == "direction":
                    active_dir = s_val if s_val in ("ascending", "descending") else None
                    continue

                elif s_type == "note":
                    n_std = standardize_text(s_val)
                    pc = pc_by_name.get(n_std)
                    if pc is not None:
                        dur = step_sec * (2.2 if is_last_stop else 1.25)
                        pathway_events.append(
                            NoteEvent(
                                pitch_class=pc,
                                onset_sec=cur_t,
                                duration_sec=dur * 0.94,
                                velocity=92 if is_last_stop else 82,
                                section=f"stop_{s_idx + 1}_note_{n_std}",
                            )
                        )
                        cur_t += dur + 0.04

                elif s_type == "jins":
                    j_rec = jins_forms_by_id_and_tonic.get((s_val, s_start))
                    if j_rec is None:
                        # Fallback to any form of jins `s_val`
                        for (cand_id, _), cand_rec in jins_forms_by_id_and_tonic.items():
                            if cand_id == s_val:
                                j_rec = cand_rec
                                break
                    if j_rec and j_rec["pitchClasses"]:
                        jp = j_rec["pitchClasses"]
                        if stop_dir == "ascending":
                            phrase = jp
                        elif stop_dir == "descending":
                            phrase = list(reversed(jp))
                        else:
                            phrase = jp + list(reversed(jp[:-1]))
                        evs_p, cur_t = build_scale_events(
                            phrase,
                            step_sec=step_sec * 0.92,
                            section=f"stop_{s_idx + 1}_{j_rec['idName']}",
                            start_time=cur_t,
                            hold_final_mult=1.5,
                        )
                        pathway_events.extend(evs_p)
                        cur_t += 0.12

                elif s_type == "maqam":
                    target_m = maqam_by_id_and_tonic.get((s_val, s_start))
                    if target_m is None:
                        for (cand_id, _), cand_m in maqam_by_id_and_tonic.items():
                            if cand_id == s_val:
                                target_m = cand_m
                                break
                    if target_m is not None:
                        t_asc, t_desc = maqam_full_scales(target_m, pc_by_name, all_pcs)
                        if stop_dir == "ascending":
                            phrase = t_asc
                        elif stop_dir == "descending":
                            phrase = t_desc
                        else:
                            phrase = t_asc + t_desc[1:]
                        evs_p, cur_t = build_scale_events(
                            phrase,
                            step_sec=step_sec * 0.92,
                            section=f"stop_{s_idx + 1}_{target_m['maqam']['idName']}",
                            start_time=cur_t,
                            hold_final_mult=1.6,
                        )
                        pathway_events.extend(evs_p)
                        cur_t += 0.14

            if not pathway_events:
                continue

            sayr_meta = {
                "entity_id_name": f"{m_token}__{sayr_id}",
                "entity_display_name": f"{m_info['displayName']} — {sayr.get('creatorEnglish', sayr_id)}",
                "maqam": {
                    "id": m_info["id"],
                    "id_name": m_token,
                    "display_name": m_info["displayName"],
                    "display_name_ar": m_info.get("displayNameAr", ""),
                    "tonic": m_item.get("tonic"),
                },
                "melodic_pathway": {
                    "sayr_id": sayr.get("id", ""),
                    "creator_english": sayr.get("creatorEnglish", ""),
                    "creator_arabic": sayr.get("creatorArabic", ""),
                    "source_id": sayr.get("sourceId", ""),
                    "page": sayr.get("page", ""),
                    "comments_english": sayr.get("commentsEnglish", ""),
                    "comments_arabic": sayr.get("commentsArabic", ""),
                    "stops": stops,
                },
            }

            for timbre in timbres:
                save_clip_and_metadata(
                    category="melodic_pathways",
                    clip_id=f"{tuning_id}__{m_token}__{sayr_id}__{timbre}",
                    events=pathway_events,
                    timbre=timbre,
                    melodic_direction="pathway",
                    extra_meta=sayr_meta,
                    drone_segments=[(0.02, cur_t + 0.15, drone_fm)],
                )

    # --------------------------------------------------------------------------
    # Category E: `modulations/` (Intiqālāt — Al-Shawwā 1946 Algorithmic Modulations)
    # --------------------------------------------------------------------------
    mod_timbres = [t for t in timbres if t in ("synth", "oud")] if not args.all_modulation_timbres else timbres
    if not mod_timbres:
        mod_timbres = [timbres[0]]

    degree_keys = (
        "firstDegree",
        "thirdDegree",
        "altThirdDegree",
        "fourthDegree",
        "fifthDegree",
        "sixthDegreeAsc",
        "sixthDegreeDesc",
        "sixthDegreeIfNoThird",
    )

    for m_item in maqamat_to_export:
        m_info = m_item["maqam"]
        src_token = m_info["idName"]
        src_asc, src_desc = maqam_full_scales(m_item, pc_by_name, all_pcs)
        if not src_asc or not src_desc:
            continue
        src_drone = get_drone_freq(all_pcs, src_asc[0])
        mods_root = m_item.get("modulations") or {}

        # 1) Maqām-to-Maqām modulations
        maqam_mods = mods_root.get("maqamat") or {}
        for deg_rule in degree_keys:
            targets = maqam_mods.get(deg_rule)
            if not isinstance(targets, list):
                continue
            for tgt_ref in targets:
                tgt_token = tgt_ref["idName"]
                tgt_item = maqam_by_token.get(tgt_token)
                if tgt_item is None:
                    continue
                tgt_asc, tgt_desc = maqam_full_scales(tgt_item, pc_by_name, all_pcs)
                if not tgt_asc or not tgt_desc:
                    continue

                pivot_note_std = tgt_ref["tonicIdName"]
                pivot_pc = pc_by_name.get(pivot_note_std, tgt_asc[0])
                tgt_drone = get_drone_freq(all_pcs, tgt_asc[0])

                # Build musical modulation phrase:
                #   Part 1: Establish source maqām (ascend + descend to qarār, then step to pivot cadence)
                #   Part 2: Unfold target maqām (ascend + descend to target qarār)
                evs1, t1 = build_scale_events(
                    src_asc[:5] + list(reversed(src_asc[:4])),
                    step_sec=step_sec * 0.88,
                    section="source_maqam_establishment",
                    start_time=0.05,
                    hold_final_mult=1.3,
                )
                pivot_ev = NoteEvent(
                    pitch_class=pivot_pc,
                    onset_sec=t1 + 0.08,
                    duration_sec=step_sec * 1.6,
                    velocity=94,
                    section=f"pivot_cadence_{deg_rule}",
                    scale_degree="PIVOT",
                )
                t_after_pivot = pivot_ev.onset_sec + pivot_ev.duration_sec + 0.18
                evs2, t2 = build_scale_events(
                    tgt_asc + tgt_desc[1:],
                    step_sec=step_sec * 0.88,
                    section="target_maqam_modulation",
                    start_time=t_after_pivot,
                    hold_final_mult=2.0,
                )
                mod_events = evs1 + [pivot_ev] + evs2

                mod_meta = {
                    "entity_id_name": f"{src_token}__to__{tgt_token}__via_{deg_rule}",
                    "entity_display_name": f"{m_info['displayName']} → {tgt_ref['displayName']} ({deg_rule})",
                    "maqam": {
                        "id": m_info["id"],
                        "id_name": src_token,
                        "display_name": m_info["displayName"],
                        "display_name_ar": m_info.get("displayNameAr", ""),
                    },
                    "modulation": {
                        "modulation_type": "maqam_to_maqam",
                        "al_shawwa_degree_rule": deg_rule,
                        "pivot_note_name": pivot_note_std,
                        "pivot_note_display": tgt_ref.get("tonicDisplayName", pivot_note_std),
                        "pivot_note_ar": tgt_ref.get("tonicDisplayNameAr", ""),
                        "transition_timestamp_sec": round(t_after_pivot, 4),
                        "source_maqam": {
                            "id": m_info["id"],
                            "id_name": src_token,
                            "display_name": m_info["displayName"],
                            "tonic": m_item["tonic"]["idName"],
                        },
                        "target_maqam": tgt_ref,
                    },
                }

                for timbre in mod_timbres:
                    save_clip_and_metadata(
                        category="modulations",
                        clip_id=f"{tuning_id}__m2m__{src_token}__to__{tgt_token}__{deg_rule}__{timbre}",
                        events=mod_events,
                        timbre=timbre,
                        melodic_direction="modulation_transition",
                        extra_meta=mod_meta,
                        drone_segments=[
                            (0.02, pivot_ev.onset_sec, src_drone),
                            (pivot_ev.onset_sec, t2 + 0.15, tgt_drone),
                        ],
                    )

        # 2) Maqām-to-Jins modulations
        jins_mods = mods_root.get("ajnas") or {}
        for deg_rule in degree_keys:
            targets = jins_mods.get(deg_rule)
            if not isinstance(targets, list):
                continue
            for tgt_ref in targets:
                tgt_token = tgt_ref["idName"]
                tgt_jins = jins_forms_by_token.get(tgt_token)
                if tgt_jins is None or not tgt_jins["pitchClasses"]:
                    continue
                jp = tgt_jins["pitchClasses"]
                pivot_note_std = tgt_ref["tonicIdName"]
                pivot_pc = pc_by_name.get(pivot_note_std, jp[0])
                tgt_drone = get_drone_freq(all_pcs, jp[0])

                evs1, t1 = build_scale_events(
                    src_asc[:5] + list(reversed(src_asc[:4])),
                    step_sec=step_sec * 0.88,
                    section="source_maqam_establishment",
                    start_time=0.05,
                    hold_final_mult=1.3,
                )
                pivot_ev = NoteEvent(
                    pitch_class=pivot_pc,
                    onset_sec=t1 + 0.08,
                    duration_sec=step_sec * 1.5,
                    velocity=94,
                    section=f"pivot_cadence_{deg_rule}",
                    scale_degree="PIVOT",
                )
                t_after_pivot = pivot_ev.onset_sec + pivot_ev.duration_sec + 0.16
                evs2, t2 = build_scale_events(
                    jp + list(reversed(jp[:-1])),
                    step_sec=step_sec * 0.90,
                    section="target_jins_modulation",
                    start_time=t_after_pivot,
                    hold_final_mult=2.0,
                )
                mod_events = evs1 + [pivot_ev] + evs2

                mod_meta = {
                    "entity_id_name": f"{src_token}__to__{tgt_token}__via_{deg_rule}",
                    "entity_display_name": f"{m_info['displayName']} → {tgt_ref['displayName']} ({deg_rule})",
                    "maqam": {
                        "id": m_info["id"],
                        "id_name": src_token,
                        "display_name": m_info["displayName"],
                        "display_name_ar": m_info.get("displayNameAr", ""),
                    },
                    "modulation": {
                        "modulation_type": "maqam_to_jins",
                        "al_shawwa_degree_rule": deg_rule,
                        "pivot_note_name": pivot_note_std,
                        "pivot_note_display": tgt_ref.get("tonicDisplayName", pivot_note_std),
                        "pivot_note_ar": tgt_ref.get("tonicDisplayNameAr", ""),
                        "transition_timestamp_sec": round(t_after_pivot, 4),
                        "source_maqam": {
                            "id": m_info["id"],
                            "id_name": src_token,
                            "display_name": m_info["displayName"],
                            "tonic": m_item["tonic"]["idName"],
                        },
                        "target_jins": tgt_ref,
                    },
                }

                for timbre in mod_timbres:
                    save_clip_and_metadata(
                        category="modulations",
                        clip_id=f"{tuning_id}__m2j__{src_token}__to__{tgt_token}__{deg_rule}__{timbre}",
                        events=mod_events,
                        timbre=timbre,
                        melodic_direction="modulation_transition",
                        extra_meta=mod_meta,
                        drone_segments=[
                            (0.02, pivot_ev.onset_sec, src_drone),
                            (pivot_ev.onset_sec, t2 + 0.15, tgt_drone),
                        ],
                    )

    # Append/update unified `manifest.jsonl` (deduplicated by `clip_id`)
    manifest_path = out_dir / "manifest.jsonl"
    existing_by_id: Dict[str, Dict[str, Any]] = {}
    if manifest_path.exists() and not args.overwrite_manifest:
        with manifest_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    row = json.loads(line)
                    existing_by_id[row["clip_id"]] = row

    for row in manifest_entries:
        existing_by_id[row["clip_id"]] = row

    with manifest_path.open("w", encoding="utf-8") as f:
        for row in existing_by_id.values():
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    summary = {
        "tuning_system": tuning_id,
        "starting_note": starting_note,
        "reference_frequency_hz": effective_ref_freq,
        "cents_tolerance": cents_tol,
        "timbres": timbres,
        "generated_counts": counts,
        "total_clips_this_run": sum(counts.values()),
        "total_clips_in_manifest": len(existing_by_id),
        "tables_json": str(tables_export_path.relative_to(out_dir)),
    }
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate microtonal WAV + JSON dataset from the Digital Arabic Maqām Archive (DiArMaqAr)."
    )
    parser.add_argument(
        "--tuning-system",
        default="ibnmunajjim_912",
        help="DiArMaqAr tuning system ID (e.g., ibnmunajjim_912, ronzevalle_1904, allami_2025).",
    )
    parser.add_argument(
        "--starting-note",
        default="ushayran",
        help="Tuning system starting note (e.g., ushayran, yegah, rast).",
    )
    parser.add_argument(
        "--ref-freq",
        type=float,
        default=110.0,
        help="Reference frequency in Hz for starting note (pass 0 to use tuning system's default).",
    )
    parser.add_argument(
        "--cents-tolerance",
        type=float,
        default=5.0,
        help="Cents tolerance for transpositions, suyūr, and modulations (default: 5.0).",
    )
    parser.add_argument(
        "--forms",
        choices=["base", "transpositions", "all"],
        default="base",
        help="Which modal forms to export: base (default), transpositions, or all.",
    )
    parser.add_argument(
        "--include-octave-renderings",
        action="store_true",
        help="Also export octave-shifted renderings when --forms=all.",
    )
    parser.add_argument(
        "--timbres",
        default="synth,oud,qanun,nay,santur",
        help="Comma-separated timbres to synthesize (synth,oud,qanun,nay,santur).",
    )
    parser.add_argument(
        "--all-modulation-timbres",
        action="store_true",
        help="Render modulations in all selected timbres instead of synth+oud.",
    )
    parser.add_argument(
        "--sample-rate",
        type=int,
        default=44100,
        help="Output WAV sample rate in Hz (default: 44100).",
    )
    parser.add_argument(
        "--tempo",
        type=float,
        default=120.0,
        help="Playback tempo in BPM (default: 120).",
    )
    parser.add_argument(
        "--no-drone",
        dest="drone",
        action="store_false",
        default=True,
        help="Disable tonic qarār drone.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(Path(__file__).resolve().parent / "maqam_dataset"),
        help="Dataset output directory (default: ./maqam_dataset).",
    )
    parser.add_argument(
        "--overwrite-manifest",
        action="store_true",
        help="Replace manifest.jsonl rather than merging by clip_id.",
    )
    parser.add_argument(
        "--refresh-cache",
        action="store_true",
        help="Force fresh HTTP requests to DiArMaqAr API instead of reading local cache.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    cli_args = parse_args()
    result = export_dataset(cli_args)
    print(json.dumps(result, indent=2, ensure_ascii=False))
