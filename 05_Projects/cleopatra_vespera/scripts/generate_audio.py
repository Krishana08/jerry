#!/usr/bin/env python3
"""
Audio pipeline V2 for Cleopatra / Vespera documentary project.

Generates:
  1. Rich 7-act evolving dark ancient-Macedonia documentary BGM (./public/audio/bgm.mp3, 400s loopable)
  2. Cinematic SFX in ./public/audio/sfx/
  3. Per-line neural TTS voiceover clips in ./public/audio/lines/ via edge-tts
     using boundary="WordBoundary" for exact word-level timestamps & subtitlePhrases[]
  4. Tight sequential scene packing (0.25s-0.55s breath gaps, 0.8s dramatic pauses after
     Scene 4 sword clash & Scene 5 dagger strike), ffprobe duration checks, 30fps RMS
     cadence envelopes, dynamically aligned sfxCues, and ./src/data/audio_manifest.json

Usage:
  python scripts/generate_audio.py --beds-only --force-beds
  python scripts/generate_audio.py --force-lines
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

FPS = 30
SCENE_DEFAULT_DURATIONS = {
    1: 45.0,
    2: 55.0,
    3: 60.0,
    4: 65.0,
    5: 70.0,
    6: 60.0,
    7: 35.0,
}

# Distinct neural voices per speaker_key / speaker
VOICE_PROFILES: dict[str, dict[str, str]] = {
    "cleopatra_vespera": {"voice": "en-GB-SoniaNeural", "rate": "+2%", "pitch": "-2Hz"},
    "cleopatra": {"voice": "en-GB-SoniaNeural", "rate": "+2%", "pitch": "-2Hz"},
    "vespera": {"voice": "en-GB-SoniaNeural", "rate": "+2%", "pitch": "-2Hz"},
    "narrator": {"voice": "en-GB-ThomasNeural", "rate": "+3%", "pitch": "-3Hz"},
    "king_philip_ii": {"voice": "en-US-ChristopherNeural", "rate": "+0%", "pitch": "-6Hz"},
    "king philip ii": {"voice": "en-US-ChristopherNeural", "rate": "+0%", "pitch": "-6Hz"},
    "philip": {"voice": "en-US-ChristopherNeural", "rate": "+0%", "pitch": "-6Hz"},
    "young_prince_alexander": {"voice": "en-GB-RyanNeural", "rate": "+4%", "pitch": "+1Hz"},
    "young prince alexander": {"voice": "en-GB-RyanNeural", "rate": "+4%", "pitch": "+1Hz"},
    "prince_alexander": {"voice": "en-GB-RyanNeural", "rate": "+4%", "pitch": "+1Hz"},
    "young_king_alexander": {"voice": "en-GB-RyanNeural", "rate": "+2%", "pitch": "-2Hz"},
    "young king alexander": {"voice": "en-GB-RyanNeural", "rate": "+2%", "pitch": "-2Hz"},
    "queen_olympias": {"voice": "en-US-AriaNeural", "rate": "-2%", "pitch": "-5Hz"},
    "queen olympias": {"voice": "en-US-AriaNeural", "rate": "-2%", "pitch": "-5Hz"},
    "olympias": {"voice": "en-US-AriaNeural", "rate": "-2%", "pitch": "-5Hz"},
    "cleopatra_eurydice": {"voice": "en-GB-LibbyNeural", "rate": "+1%", "pitch": "+1Hz"},
    "cleopatra eurydice": {"voice": "en-GB-LibbyNeural", "rate": "+1%", "pitch": "+1Hz"},
    "princess_cleopatra": {"voice": "en-US-JennyNeural", "rate": "+2%", "pitch": "+2Hz"},
    "pausanias": {"voice": "en-US-EricNeural", "rate": "+2%", "pitch": "-6Hz"},
    "noblewoman": {"voice": "en-US-AvaNeural", "rate": "+1%", "pitch": "+0Hz"},
}

FEMALE_KEYWORDS = (
    "queen",
    "princess",
    "woman",
    "noblewoman",
    "cleopatra",
    "vespera",
    "olympias",
    "eurydice",
)
SFX_NAMES = (
    "sword_draw",
    "sword_clash",
    "dagger_impact",
    "whoosh",
    "deep_thud",
    "tomb_door_rumble",
)


def run_cmd(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=check,
    )


def ffprobe_duration(path: Path) -> float:
    res = run_cmd(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ]
    )
    return max(0.05, float(res.stdout.strip()))


def compute_speech_envelope(audio_path: Path, fps: int = FPS) -> dict[str, Any]:
    """Decode audio via ffmpeg to 16kHz mono PCM and extract 30fps RMS envelope & peaks."""
    sample_rate = 16000
    proc = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(audio_path),
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "-f",
            "s16le",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    raw = proc.stdout
    total_samples = len(raw) // 2
    if total_samples == 0:
        return {
            "envelope30fps": [0.0],
            "speechPeakFrames": [],
            "activeSpeechSegmentsSec": [],
        }

    samples = struct.unpack(f"<{total_samples}h", raw[: total_samples * 2])
    samples_per_frame = sample_rate / fps
    num_frames = max(1, math.ceil(total_samples / samples_per_frame))

    rms_values: list[float] = []
    for f_idx in range(num_frames):
        s0 = int(f_idx * samples_per_frame)
        s1 = min(total_samples, int((f_idx + 1) * samples_per_frame))
        if s1 <= s0:
            rms_values.append(0.0)
            continue
        sq = sum(samples[i] * samples[i] for i in range(s0, s1))
        rms = math.sqrt(sq / (s1 - s0)) / 32768.0
        rms_values.append(rms)

    peak_rms = max(rms_values) if rms_values else 1.0
    norm = max(peak_rms, 1e-4)
    envelope = [round(min(1.0, (v / norm) ** 0.72), 3) for v in rms_values]

    peaks: list[int] = []
    for i in range(1, len(envelope) - 1):
        if (
            envelope[i] >= 0.28
            and envelope[i] >= envelope[i - 1]
            and envelope[i] >= envelope[i + 1]
            and (not peaks or i - peaks[-1] >= 4)
        ):
            peaks.append(i)

    segments: list[list[float]] = []
    in_seg = False
    seg_start = 0
    for i, val in enumerate(envelope):
        if not in_seg and val >= 0.12:
            in_seg = True
            seg_start = i
        elif in_seg and val < 0.08:
            lookahead = envelope[i : min(len(envelope), i + 4)]
            if max(lookahead, default=0.0) < 0.12:
                in_seg = False
                segments.append([round(seg_start / fps, 3), round(i / fps, 3)])
    if in_seg:
        segments.append([round(seg_start / fps, 3), round(len(envelope) / fps, 3)])

    return {
        "envelope30fps": envelope,
        "speechPeakFrames": peaks,
        "activeSpeechSegmentsSec": segments,
    }


def _bowed_string_voice(t: np.ndarray, freq: float, vibrato_hz: float = 4.3, detune: float = 0.0025) -> np.ndarray:
    """Warm bowed cello/viola voice using rolled-off harmonics + stereo-friendly detune."""
    t64 = t.astype(np.float64)
    vib_depth = 0.0022
    vib_mod = -(vib_depth * freq / max(0.1, vibrato_hz)) * np.cos(2.0 * np.pi * vibrato_hz * t64)
    phase1 = 2.0 * np.pi * (freq * (1.0 - detune) * t64 + vib_mod)
    phase2 = 2.0 * np.pi * (freq * (1.0 + detune) * t64 + vib_mod)
    sig = np.zeros_like(t64)
    for k, weight in ((1, 1.0), (2, 0.42), (3, 0.21), (4, 0.10), (5, 0.05)):
        sig += weight * 0.5 * (np.sin(k * phase1) + np.sin(k * phase2))
    return (sig * 0.55).astype(np.float32)


def generate_bgm(output_path: Path, duration: float = 400.0) -> None:
    """
    Synthesize a rich, evolving 7-act dark cinematic score (400s, loopable).
    Uses 24kHz internal numpy synthesis -> upsampled/mastered to 48kHz stereo MP3 via FFmpeg
    for fast execution (~4s) and warm orchestral cello, lyre, and organic drum textures.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sr = 24000
    raw_dur = duration + 4.0
    n_samples = int(raw_dur * sr)
    t = np.linspace(0.0, raw_dur, n_samples, endpoint=False, dtype=np.float32)

    left = np.zeros(n_samples, dtype=np.float32)
    right = np.zeros(n_samples, dtype=np.float32)

    # 7-act harmonic chord timeline: (start_s, end_s, bass_hz, fifth_hz, color_hz, lyre_scale, drum_rate, intensity)
    # Keys progress across D Dorian -> D Phrygian -> G minor -> D Phrygian Dom -> C minor/F minor -> Bb/C/Dm -> D sus2
    acts = [
        # Act 1 (0-45s): Hook & Chrono-Rewind — D Dorian mystery
        (0.0, 22.0, 73.416, 110.00, 174.614, [293.66, 349.23, 440.00, 392.00], 0.0, 0.65),
        (22.0, 45.0, 65.406, 98.00, 164.814, [261.63, 329.63, 392.00, 440.00], 2.0, 0.75),
        # Act 2 (45-100s): Pella War Camp — D Phrygian martial pulse
        (45.0, 72.0, 73.416, 110.00, 155.563, [293.66, 311.13, 440.00, 349.23], 1.5, 0.85),
        (72.0, 100.0, 82.407, 123.47, 174.614, [311.13, 349.23, 440.00, 293.66], 1.5, 0.90),
        # Act 3 (100-160s): The Name Trap — Court Intrigue (G minor / D harmonic minor)
        (100.0, 130.0, 98.000, 146.83, 233.082, [293.66, 349.23, 466.16, 440.00], 0.0, 0.72),
        (130.0, 160.0, 73.416, 110.00, 185.000, [293.66, 370.00, 440.00, 466.16], 2.5, 0.78),
        # Act 4 (160-225s): Queen Olympias & Banquet Clash — escalating tension -> sudden drop
        (160.0, 190.0, 69.296, 103.83, 164.814, [277.18, 329.63, 415.30, 349.23], 1.8, 0.85),
        (190.0, 210.0, 73.416, 110.00, 185.000, [293.66, 370.00, 466.16, 554.37], 1.0, 1.00),
        (210.0, 225.0, 73.416, 110.00, 146.832, [293.66, 349.23, 329.63, 293.66], 0.0, 0.58),
        # Act 5 (225-295s): Murder at Theater of Aigai — solemn procession -> tragic lament
        (225.0, 255.0, 65.406, 98.00, 155.563, [261.63, 311.13, 392.00, 466.16], 1.6, 0.82),
        (255.0, 275.0, 58.270, 87.31, 138.591, [233.08, 277.18, 349.23, 311.13], 0.0, 0.65),
        (275.0, 295.0, 65.406, 98.00, 155.563, [261.63, 311.13, 392.00, 349.23], 2.2, 0.75),
        # Act 6 (295-355s): Alexander's Rise & Paradox — sweeping Bb -> C -> Dm
        (295.0, 322.0, 58.270, 87.31, 174.614, [233.08, 293.66, 349.23, 440.00], 1.4, 0.92),
        (322.0, 355.0, 65.406, 98.00, 196.000, [261.63, 329.63, 392.00, 440.00], 2.0, 0.80),
        # Act 7 (355-404s): Final Dilemma & Tombs Bridge — unresolved D sus2 returning smoothly to Act 1
        (355.0, 404.0, 73.416, 110.00, 164.814, [293.66, 329.63, 440.00, 349.23], 2.5, 0.70),
    ]

    fade_s = 2.5
    rng = np.random.default_rng(337)

    for start_s, end_s, bass_hz, fifth_hz, color_hz, lyre_notes, drum_period, intensity in acts:
        i0 = max(0, int((start_s - fade_s * 0.5) * sr))
        i1 = min(n_samples, int((end_s + fade_s * 0.5) * sr))
        if i1 <= i0:
            continue
        seg_t = t[i0:i1] - t[i0]
        seg_len = len(seg_t)

        # Smooth raised-cosine envelope for seamless act crossfades
        env = np.ones(seg_len, dtype=np.float32)
        fade_n = min(seg_len // 3, int(fade_s * sr))
        if fade_n > 0:
            ramp_in = 0.5 * (1.0 - np.cos(np.pi * np.arange(fade_n, dtype=np.float32) / fade_n))
            ramp_out = 0.5 * (1.0 + np.cos(np.pi * np.arange(fade_n, dtype=np.float32) / fade_n))
            env[:fade_n] *= ramp_in
            env[-fade_n:] *= ramp_out

        # Slow breathing swell across the section
        swell = np.float32(0.78) + np.float32(0.22) * np.sin(2.0 * np.pi * seg_t / 14.0)

        bass_l = _bowed_string_voice(seg_t, bass_hz, vibrato_hz=3.6, detune=0.0020)
        bass_r = _bowed_string_voice(seg_t + np.float32(0.11), bass_hz, vibrato_hz=3.9, detune=0.0024)
        fifth_l = _bowed_string_voice(seg_t, fifth_hz, vibrato_hz=4.2, detune=0.0030)
        fifth_r = _bowed_string_voice(seg_t + np.float32(0.07), fifth_hz, vibrato_hz=4.5, detune=0.0032)
        color_pad = _bowed_string_voice(seg_t, color_hz, vibrato_hz=4.8, detune=0.0035)

        seg_l = (np.float32(0.40) * bass_l + np.float32(0.26) * fifth_l + np.float32(0.18) * color_pad)
        seg_r = (np.float32(0.40) * bass_r + np.float32(0.26) * fifth_r + np.float32(0.18) * color_pad)

        # Ancient lyre/kithara gentle plucked motifs every ~2.6s (warm low harmonics, soft attack)
        note_step_s = 2.6
        n_plucks = int((end_s - start_s) / note_step_s)
        for p_idx in range(n_plucks):
            p_time = p_idx * note_step_s + 0.4 + float(rng.uniform(0.0, 0.25))
            p_start = int(p_time * sr)
            p_dur = int(2.8 * sr)
            if p_start >= seg_len:
                break
            p_end = min(seg_len, p_start + p_dur)
            pt = np.arange(p_end - p_start, dtype=np.float32) / sr
            freq = lyre_notes[p_idx % len(lyre_notes)]
            pluck_env = np.minimum(np.float32(1.0), pt / np.float32(0.035)) * np.exp(-np.float32(1.55) * pt)
            pluck = (
                np.float32(0.65) * np.sin(2.0 * np.pi * freq * pt)
                + np.float32(0.22) * np.sin(4.0 * np.pi * freq * pt) * np.exp(-np.float32(1.2) * pt)
                + np.float32(0.08) * np.sin(6.0 * np.pi * freq * pt) * np.exp(-np.float32(2.5) * pt)
            ) * pluck_env * np.float32(0.095)
            pan = 0.35 if (p_idx % 2 == 0) else 0.65
            seg_l[p_start:p_end] += pluck * np.float32(1.0 - pan * 0.5)
            seg_r[p_start:p_end] += pluck * np.float32(0.5 + pan * 0.5)

        # Organic deep frame-drum heartbeat (low warm thump, zero harsh beep)
        if drum_period > 0.0:
            n_hits = int((end_s - start_s) / drum_period)
            for h_idx in range(n_hits):
                for sub_offset, sub_gain in ((0.0, 1.0), (0.38, 0.45)):
                    if h_idx % 2 == 1 and sub_offset > 0.0:
                        continue
                    h_start = int((h_idx * drum_period + sub_offset + 0.25) * sr)
                    h_dur = int(0.45 * sr)
                    if h_start >= seg_len:
                        break
                    h_end = min(seg_len, h_start + h_dur)
                    ht = np.arange(h_end - h_start, dtype=np.float32) / sr
                    pitch_sweep = np.float32(62.0) - np.float32(26.0) * np.minimum(np.float32(1.0), ht * np.float32(9.0))
                    drum = (
                        np.sin(2.0 * np.pi * np.cumsum(pitch_sweep) / sr)
                        * np.minimum(np.float32(1.0), ht / np.float32(0.012))
                        * np.exp(-np.float32(8.5) * ht)
                        * np.float32(0.20 * sub_gain)
                    )
                    seg_l[h_start:h_end] += drum
                    seg_r[h_start:h_end] += drum

        gain = np.float32(intensity) * env * swell
        left[i0:i1] += seg_l * gain
        right[i0:i1] += seg_r * gain

    # Add subtle warm room noise floor so silence never feels digital/sterile
    white = rng.normal(0.0, 0.0025, n_samples).astype(np.float32)
    # 1-pole lowpass on room air
    air = np.convolve(white, np.ones(18, dtype=np.float32) / 18.0, mode="same")
    left += air
    right += np.roll(air, 47)

    # Crossfade tail (400..404s) into head (0..4s) for seamless 400.0s loop
    main_n = int(duration * sr)
    tail_n = n_samples - main_n
    if tail_n > 0:
        xf = np.linspace(0.0, 1.0, tail_n, dtype=np.float32)
        left[:tail_n] = left[:tail_n] * xf + left[main_n:] * (1.0 - xf)
        right[:tail_n] = right[:tail_n] * xf + right[main_n:] * (1.0 - xf)
    left = left[:main_n]
    right = right[:main_n]

    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-4)
    scale = np.float32(0.75 / peak)
    stereo = np.column_stack((left * scale, right * scale))
    pcm = np.clip(stereo * 32767.0, -32767.0, 32767.0).astype("<i2")

    with tempfile.TemporaryDirectory() as tmpdir:
        raw_wav = Path(tmpdir) / "bgm_7act.wav"
        with wave.open(str(raw_wav), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(sr)
            wf.writeframes(pcm.tobytes())

        # Master through FFmpeg: warm lowpass + dark stone hall reverb + EBU R128 loudness
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(raw_wav),
                "-af",
                "highpass=f=30,lowpass=f=3400,aecho=0.82:0.86:55|95|150:0.35|0.24|0.16,"
                "loudnorm=I=-20:TP=-2.0:LRA=9",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "192k",
                str(output_path),
            ]
        )


def generate_sfx(sfx_dir: Path) -> dict[str, Path]:
    """Synthesize cinematic documentary SFX using FFmpeg."""
    sfx_dir.mkdir(parents=True, exist_ok=True)
    outputs: dict[str, Path] = {}

    specs: list[tuple[str, str]] = [
        (
            "sword_draw",
            "anoisesrc=c=white:r=48000:d=1.25:a=0.45[n];"
            "[n]bandpass=f=3200:w=1800,afade=t=in:st=0:d=0.18,afade=t=out:st=0.45:d=0.75[scrape];"
            "aevalsrc='(0.28*sin(2*PI*1680*t)+0.22*sin(2*PI*2520*t)+0.14*sin(2*PI*3890*t))*exp(-3.4*t)*min(1,t*14)':s=48000:d=1.25:c=stereo[ring];"
            "[scrape][ring]amix=inputs=2:normalize=0,aecho=0.8:0.75:35|65:0.35|0.25,volume=1.15[out]",
        ),
        (
            "sword_clash",
            "anoisesrc=c=white:r=48000:d=1.5:a=0.9[n];"
            "[n]highpass=f=900,afade=t=out:st=0.01:d=0.18[hit];"
            "aevalsrc='(0.35*sin(2*PI*940*t)+0.28*sin(2*PI*1520*t)+0.22*sin(2*PI*2390*t)+0.16*sin(2*PI*3610*t))*exp(-4.2*t)+0.45*sin(2*PI*(120-75*min(1,t*8))*t)*exp(-10*t)':s=48000:d=1.5:c=stereo[clang];"
            "[hit][clang]amix=inputs=2:normalize=0,aecho=0.85:0.8:40|85:0.4|0.25,afade=t=out:st=1.0:d=0.5,volume=1.1[out]",
        ),
        (
            "dagger_impact",
            "anoisesrc=c=white:r=48000:d=1.25:a=0.85[n];"
            "[n]bandpass=f=2200:w=1600,afade=t=out:st=0.015:d=0.12[slice];"
            "aevalsrc='0.75*sin(2*PI*(145-105*min(1,t*12))*t)*exp(-7.5*t)+0.20*sin(2*PI*2950*t)*exp(-14*t)':s=48000:d=1.25:c=stereo[body];"
            "[slice][body]amix=inputs=2:normalize=0,aecho=0.8:0.75:45|90:0.35|0.2,afade=t=out:st=0.85:d=0.4,volume=1.15[out]",
        ),
        (
            "whoosh",
            "anoisesrc=c=pink:r=48000:d=0.95:a=0.85[n];"
            "[n]bandpass=f=750:w=900,afade=t=in:st=0:d=0.32,afade=t=out:st=0.38:d=0.55[w];"
            "aevalsrc='0.20*sin(2*PI*(190-110*t)*t)*sin(PI*min(1,t/0.95))':s=48000:d=0.95:c=stereo[sub];"
            "[w][sub]amix=inputs=2:normalize=0,aecho=0.8:0.7:30:0.25,volume=1.2[out]",
        ),
        (
            "deep_thud",
            "anoisesrc=c=brown:r=48000:d=1.8:a=0.8[n];"
            "[n]lowpass=f=220,afade=t=out:st=0.04:d=0.45[burst];"
            "aevalsrc='0.82*sin(2*PI*(92-58*min(1,t*6))*t)*exp(-3.2*t)+0.35*sin(2*PI*44*t)*exp(-2.2*t)':s=48000:d=1.8:c=stereo[sub];"
            "[burst][sub]amix=inputs=2:normalize=0,aecho=0.85:0.8:75|140:0.38|0.22,afade=t=out:st=1.35:d=0.45,volume=1.1[out]",
        ),
        (
            "tomb_door_rumble",
            "anoisesrc=c=brown:r=48000:d=3.5:a=0.9[n];"
            "[n]lowpass=f=170,tremolo=f=6.5:d=0.45,afade=t=in:st=0:d=0.35,afade=t=out:st=2.5:d=1.0[stone];"
            "aevalsrc='(0.32*sin(2*PI*46*t)+0.22*sin(2*PI*63*t))*(0.6+0.4*sin(2*PI*3.2*t))*min(1,t*2.5)*exp(-0.35*max(0,t-1.5))':s=48000:d=3.5:c=stereo[groan];"
            "[stone][groan]amix=inputs=2:normalize=0,aecho=0.85:0.85:90|160:0.45|0.3,volume=1.15[out]",
        ),
    ]

    for name, filter_complex in specs:
        out_path = sfx_dir / f"{name}.mp3"
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-filter_complex",
                filter_complex,
                "-map",
                "[out]",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "192k",
                "-ar",
                "48000",
                str(out_path),
            ]
        )
        outputs[name] = out_path
    return outputs


def _parse_signed_pct(val: str) -> int:
    m = re.search(r"([+-]?\d+)", val)
    return int(m.group(1)) if m else 0


def resolve_voice(speaker_key: str, speaker: str, emotion: str = "") -> dict[str, str]:
    """Resolve neural voice and apply expressive rate/pitch tuning from line emotion."""
    base = None
    for candidate in (speaker_key, speaker):
        key = re.sub(r"\s+", " ", (candidate or "").strip().lower())
        if key in VOICE_PROFILES:
            base = dict(VOICE_PROFILES[key])
            break
    if base is None:
        combined = f"{speaker_key} {speaker}".lower()
        for k, profile in VOICE_PROFILES.items():
            if k in combined:
                base = dict(profile)
                break
    if base is None:
        combined = f"{speaker_key} {speaker}".lower()
        if any(w in combined for w in FEMALE_KEYWORDS):
            base = {"voice": "en-US-AvaNeural", "rate": "+2%", "pitch": "+0Hz"}
        else:
            base = {"voice": "en-US-GuyNeural", "rate": "+2%", "pitch": "+0Hz"}

    rate_pct = _parse_signed_pct(base["rate"])
    pitch_hz = _parse_signed_pct(base["pitch"])
    emo = (emotion or "").lower()

    if any(w in emo for w in ("furious", "roaring", "explosive", "snarling", "urgent", "alarmed")):
        rate_pct += 5
        pitch_hz += 2
    elif any(w in emo for w in ("menacing", "lethal", "cold", "dread", "solemn")):
        rate_pct -= 3
        pitch_hz -= 2
    elif any(w in emo for w in ("commanding", "triumphant", "fierce", "booming")):
        rate_pct += 2
        pitch_hz -= 1
    elif any(w in emo for w in ("intrigued", "wry", "smirk", "seductive", "engaging")):
        rate_pct += 1

    rate_pct = max(-15, min(20, rate_pct))
    pitch_hz = max(-10, min(10, pitch_hz))
    return {
        "voice": base["voice"],
        "rate": f"{rate_pct:+d}%",
        "pitch": f"{pitch_hz:+d}Hz",
    }


async def _synth_edge_tts_with_words(
    text: str, voice: str, rate: str, pitch: str, out_mp3: Path
) -> list[dict[str, Any]]:
    """Synthesize speech with edge-tts and collect exact WordBoundary timestamps."""
    import edge_tts

    comm = edge_tts.Communicate(
        text=text,
        voice=voice,
        rate=rate,
        pitch=pitch,
        boundary="WordBoundary",
    )
    word_events: list[dict[str, Any]] = []
    audio_bytes = bytearray()

    async for chunk in comm.stream():
        ctype = chunk.get("type")
        if ctype == "audio":
            audio_bytes.extend(chunk["data"])
        elif ctype == "WordBoundary":
            offset_sec = float(chunk.get("offset", 0)) / 10_000_000.0
            dur_sec = max(0.04, float(chunk.get("duration", 0)) / 10_000_000.0)
            w_text = str(chunk.get("text", "")).strip()
            if w_text:
                word_events.append(
                    {
                        "text": w_text,
                        "startSec": round(offset_sec, 4),
                        "endSec": round(offset_sec + dur_sec, 4),
                    }
                )

    out_mp3.write_bytes(bytes(audio_bytes))
    return word_events


def estimate_word_timings(text: str, total_dur: float) -> list[dict[str, Any]]:
    """Fallback proportional word timing estimator when WordBoundary is unavailable."""
    tokens = [tok for tok in re.split(r"\s+", text.strip()) if tok]
    if not tokens:
        return []
    weights = [max(2.0, len(re.sub(r"[^a-zA-Z0-9]", "", tok)) + (2.5 if tok[-1] in ".!?,;—" else 0.0)) for tok in tokens]
    total_w = sum(weights) or 1.0
    usable = max(0.2, total_dur - 0.12)
    cursor = 0.06
    out: list[dict[str, Any]] = []
    for tok, w in zip(tokens, weights):
        wdur = usable * (w / total_w)
        out.append({"text": tok, "startSec": round(cursor, 4), "endSec": round(cursor + wdur, 4)})
        cursor += wdur
    return out


def align_word_punctuation(raw_words: list[dict[str, Any]], original_text: str) -> list[dict[str, Any]]:
    """Attach original punctuation/quotes/em-dashes back onto edge-tts WordBoundary tokens if split."""
    if not raw_words:
        return []
    # Map punctuation from original tokens when token count matches closely; otherwise preserve clean tokens
    orig_tokens = [tok for tok in re.split(r"\s+", original_text.strip()) if tok]
    if len(orig_tokens) == len(raw_words):
        aligned: list[dict[str, Any]] = []
        for w, orig in zip(raw_words, orig_tokens):
            aligned.append({**w, "text": orig})
        return aligned
    return raw_words


def convert_to_target_audio(src_path: Path, out_path: Path) -> None:
    """Convert synthesized audio into 48kHz stereo WAV (or MP3 if .mp3 requested)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.suffix.lower() == ".wav":
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(src_path),
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "pcm_s16le",
                "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=9",
                str(out_path),
            ]
        )
    else:
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(src_path),
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "192k",
                "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=9",
                str(out_path),
            ]
        )


def synth_sapi_fallback(text: str, speaker: str, out_path: Path) -> None:
    """Offline Windows SAPI fallback converted to target format via ffmpeg."""
    is_female = any(w in speaker.lower() for w in FEMALE_KEYWORDS)
    gender = "Female" if is_female else "Male"
    with tempfile.TemporaryDirectory() as tmpdir:
        wav_path = Path(tmpdir) / "sapi.wav"
        escaped_text = text.replace("'", "''")
        ps_script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"try {{ $s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::{gender}) }} catch {{}}; "
            f"$s.SetOutputToWaveFile('{str(wav_path)}'); "
            f"$s.Speak('{escaped_text}'); "
            "$s.Dispose()"
        )
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        convert_to_target_audio(wav_path, out_path)


def synth_speech_line(
    text: str, speaker_key: str, speaker: str, emotion: str, out_path: Path
) -> tuple[str, list[dict[str, Any]]]:
    """Synthesize a single spoken line and return (voice_used, raw_word_timings)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    profile = resolve_voice(speaker_key, speaker, emotion)
    clean_text = re.sub(r"\s+", " ", text).strip() or "..."

    with tempfile.TemporaryDirectory() as tmpdir:
        raw_mp3 = Path(tmpdir) / "tts.mp3"
        try:
            words = asyncio.run(
                _synth_edge_tts_with_words(
                    clean_text,
                    voice=profile["voice"],
                    rate=profile["rate"],
                    pitch=profile["pitch"],
                    out_mp3=raw_mp3,
                )
            )
            if raw_mp3.exists() and raw_mp3.stat().st_size > 256:
                convert_to_target_audio(raw_mp3, out_path)
                if not words:
                    words = estimate_word_timings(clean_text, ffprobe_duration(out_path))
                else:
                    words = align_word_punctuation(words, clean_text)
                return profile["voice"], words
        except Exception as exc:
            print(f"[warn] edge-tts failed for {out_path.name} ({exc}); falling back to SAPI", file=sys.stderr)

    try:
        synth_sapi_fallback(clean_text, f"{speaker_key} {speaker}", out_path)
        dur = ffprobe_duration(out_path)
        return f"windows-sapi:{speaker_key or speaker}", estimate_word_timings(clean_text, dur)
    except Exception as exc:
        print(f"[warn] SAPI fallback failed ({exc}); generating padded silence", file=sys.stderr)
        dur = max(1.5, len(clean_text.split()) * 0.42)
        codec = "pcm_s16le" if out_path.suffix.lower() == ".wav" else "libmp3lame"
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"anullsrc=r=48000:cl=stereo:d={dur:.3f}",
                "-c:a",
                codec,
                str(out_path),
            ]
        )
        return "silence-fallback", estimate_word_timings(clean_text, dur)


def rescale_audio_tempo(audio_path: Path, tempo: float) -> None:
    """Apply subtle FFmpeg atempo scaling in-place when a scene's speech exceeds its duration."""
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_out = Path(tmpdir) / f"scaled{audio_path.suffix}"
        filters: list[str] = []
        t = tempo
        while t > 2.0:
            filters.append("atempo=2.0")
            t /= 2.0
        while t < 0.5:
            filters.append("atempo=0.5")
            t /= 0.5
        filters.append(f"atempo={t:.5f}")
        codec_args = (
            ["-c:a", "pcm_s16le"]
            if audio_path.suffix.lower() == ".wav"
            else ["-c:a", "libmp3lame", "-b:a", "192k"]
        )
        run_cmd(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(audio_path),
                "-filter:a",
                ",".join(filters),
                *codec_args,
                "-ar",
                "48000",
                str(tmp_out),
            ]
        )
        shutil.move(str(tmp_out), str(audio_path))


def extract_scenes_and_lines(script_data: Any) -> list[dict[str, Any]]:
    """Normalize movie_script.json into ordered scenes and dialogue lines."""
    raw_scenes = script_data.get("scenes", []) if isinstance(script_data, dict) else script_data
    normalized_scenes: list[dict[str, Any]] = []
    running_sec = 0.0

    for idx, scene in enumerate(raw_scenes, start=1):
        scene_num = int(scene.get("scene_number") or scene.get("sceneNumber") or idx)
        scene_dur = float(
            scene.get("duration_sec")
            or scene.get("durationSec")
            or SCENE_DEFAULT_DURATIONS.get(scene_num, 55.0)
        )
        scene_start = float(scene.get("start_sec") if scene.get("start_sec") is not None else running_sec)
        scene_end = float(scene.get("end_sec") if scene.get("end_sec") is not None else scene_start + scene_dur)

        raw_lines = scene.get("dialogue") or scene.get("lines") or []
        lines: list[dict[str, Any]] = []
        for l_idx, item in enumerate(raw_lines, start=1):
            text = str(item.get("text") or "").strip()
            if not text:
                continue
            line_id = str(item.get("line_id") or item.get("id") or f"s{scene_num:02d}_{l_idx:02d}")
            speaker = str(item.get("speaker") or "NARRATOR").strip()
            speaker_key = str(item.get("speaker_key") or speaker).strip().lower()
            has_aura = bool(item.get("has_aura", speaker_key == "cleopatra_vespera"))

            audio_public_path = str(item.get("audio_public_path") or f"audio/lines/{line_id}.wav").lstrip("/")
            lines.append(
                {
                    "lineId": line_id,
                    "speaker": speaker,
                    "speakerKey": speaker_key,
                    "aliasOrRole": item.get("alias_or_role"),
                    "emotion": str(item.get("emotion") or ""),
                    "hasAura": has_aura,
                    "text": text,
                    "audioPath": audio_public_path,
                    "slotStartGlobalSec": float(item.get("start_sec") if item.get("start_sec") is not None else scene_start),
                    "slotEndGlobalSec": float(item.get("end_sec") if item.get("end_sec") is not None else scene_end),
                }
            )

        normalized_scenes.append(
            {
                "sceneNumber": scene_num,
                "sceneId": scene.get("scene_id") or f"scene_{scene_num:02d}",
                "title": scene.get("title") or f"Scene {scene_num}",
                "startSec": scene_start,
                "endSec": scene_end,
                "durationSec": scene_dur,
                "startFrame": round(scene_start * FPS),
                "endFrame": round(scene_end * FPS),
                "durationFrames": round(scene_dur * FPS),
                "lines": lines,
            }
        )
        running_sec = scene_end

    return normalized_scenes


def group_subtitle_phrases(
    words: list[dict[str, Any]],
    line_id: str,
    speaker: str,
    speaker_key: str,
    has_aura: bool,
    scene_number: int,
    scene_start_frame: int,
) -> list[dict[str, Any]]:
    """Group word timestamps into crisp 6-11 word or natural-punctuation subtitle phrases."""
    if not words:
        return []

    raw_groups: list[list[dict[str, Any]]] = []
    buf: list[dict[str, Any]] = []

    for idx, w in enumerate(words):
        buf.append(w)
        tok = w["text"]
        has_major_punct = tok.endswith((".", "!", "?", "—", ";", ":"))
        has_comma = tok.endswith(",")
        next_pause = (
            (words[idx + 1]["startSec"] - w["endSec"]) >= 0.30
            if idx + 1 < len(words)
            else False
        )

        should_break = False
        if len(buf) >= 10:
            should_break = True
        elif has_major_punct and len(buf) >= 4:
            should_break = True
        elif (has_comma or next_pause) and len(buf) >= 6:
            should_break = True
        elif len(buf) >= 8 and (has_comma or tok.endswith(("…", "–"))):
            should_break = True

        if should_break:
            raw_groups.append(buf)
            buf = []

    if buf:
        # Merge tiny 1-3 word leftover tail onto previous phrase if combined <= 11 words
        if raw_groups and len(buf) <= 3 and len(raw_groups[-1]) + len(buf) <= 11:
            raw_groups[-1].extend(buf)
        else:
            raw_groups.append(buf)

    phrases: list[dict[str, Any]] = []
    for p_idx, grp in enumerate(raw_groups, start=1):
        start_sec = grp[0]["startSec"]
        end_sec = grp[-1]["endSec"]
        start_frame_in_scene = grp[0]["startFrameInScene"]
        end_frame_in_scene = max(start_frame_in_scene + 3, grp[-1]["endFrameInScene"])
        phrases.append(
            {
                "id": f"{line_id}_p{p_idx:02d}",
                "lineId": line_id,
                "sceneNumber": scene_number,
                "speaker": speaker,
                "speaker_key": speaker_key,
                "has_aura": has_aura,
                "text": " ".join(x["text"] for x in grp),
                "startSec": round(start_sec, 3),
                "endSec": round(end_sec, 3),
                "startFrameInScene": start_frame_in_scene,
                "endFrameInScene": end_frame_in_scene,
                "globalStartFrame": scene_start_frame + start_frame_in_scene,
                "globalEndFrame": scene_start_frame + end_frame_in_scene,
                "words": grp,
            }
        )
    return phrases


def ensure_beds_and_sfx(public_audio_dir: Path, force: bool = False) -> dict[str, Any]:
    bgm_path = public_audio_dir / "bgm.mp3"
    sfx_dir = public_audio_dir / "sfx"

    if force or not bgm_path.exists():
        print(f"Generating 400s 7-act evolving cinematic BGM at {bgm_path}...")
        generate_bgm(bgm_path, duration=400.0)
    bgm_dur = ffprobe_duration(bgm_path)

    missing_sfx = force or any(not (sfx_dir / f"{name}.mp3").exists() for name in SFX_NAMES)
    if missing_sfx:
        print(f"Generating cinematic SFX in {sfx_dir}...")
        generate_sfx(sfx_dir)

    sfx_manifest: dict[str, Any] = {}
    for name in SFX_NAMES:
        p = sfx_dir / f"{name}.mp3"
        dur = ffprobe_duration(p)
        sfx_manifest[name] = {
            "audioPath": f"audio/sfx/{name}.mp3",
            "durationSec": round(dur, 3),
            "durationFrames": math.ceil(dur * FPS),
        }

    return {
        "bgm": {
            "audioPath": "audio/bgm.mp3",
            "durationSec": round(bgm_dur, 3),
            "durationFrames": round(bgm_dur * FPS),
            "loopable": True,
            "idleVolume": 0.34,
            "duckedVolume": 0.12,
            "duckFadeFrames": 8,
        },
        "sfx": sfx_manifest,
    }


def _find_line(lines: list[dict[str, Any]], scene_num: int, speaker_substr: str, text_substr: str = "") -> dict[str, Any] | None:
    for ln in lines:
        if ln["sceneNumber"] != scene_num:
            continue
        if speaker_substr and speaker_substr not in ln["speaker_key"] and speaker_substr not in ln["speaker"].lower():
            continue
        if text_substr and text_substr.lower() not in ln["text"].lower():
            continue
        return ln
    return None


def build_sfx_cues(sfx_manifest: dict[str, Any], all_lines: list[dict[str, Any]], scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Dynamically align cinematic SFX cues to actual line timestamps."""
    scene_by_num = {s["sceneNumber"]: s for s in scenes}

    # Find key dramatic beat lines dynamically
    s1_dead = _find_line(all_lines, 1, "cleopatra", "stays dead") or _find_line(all_lines, 1, "cleopatra")
    s4_philip_sword = _find_line(all_lines, 4, "philip", "hand in my hall") or _find_line(all_lines, 4, "philip")
    s4_clash_nar = _find_line(all_lines, 4, "narrator", "bronze sword")
    s4_alex_mock = _find_line(all_lines, 4, "alexander", "cross from europe")
    s5_vespera_warn = _find_line(all_lines, 5, "cleopatra", "look behind you")
    s5_pausanias = _find_line(all_lines, 5, "pausanias")
    s6_paradox = _find_line(all_lines, 6, "cleopatra", "bloodline") or _find_line(all_lines, 6, "cleopatra")
    s7_tomb = _find_line(all_lines, 7, "cleopatra", "vergina") or _find_line(all_lines, 7, "cleopatra")

    # Compute exact beat timestamps (prefer word-level precision on narration when available)
    if s4_clash_nar:
        s4_draw_t = s4_clash_nar["globalStartSec"] + 1.45   # right on "draws his bronze sword"
        s4_clash_t = s4_clash_nar["globalStartSec"] + 2.90  # right on "lunges"
        s4_stumble_t = s4_clash_nar["globalStartSec"] + 4.65  # right on "flat onto the flagstones"
    elif s4_philip_sword and s4_alex_mock:
        s4_draw_t = s4_philip_sword["globalStartSec"] + 0.15
        s4_clash_t = max(s4_philip_sword["globalEndSec"] + 0.05, s4_alex_mock["globalStartSec"] - 0.55)
        s4_stumble_t = s4_clash_t + 0.35
    else:
        s4_draw_t, s4_clash_t, s4_stumble_t = 207.25, 208.70, 210.45

    if s5_pausanias:
        s5_lunge_t = max(scene_by_num[5]["startSec"] + 1.0, s5_pausanias["globalStartSec"] - 0.35)
        s5_dagger_t = s5_pausanias["globalEndSec"] + 0.05
    elif s5_vespera_warn:
        s5_lunge_t = s5_vespera_warn["globalEndSec"] + 0.1
        s5_dagger_t = s5_vespera_warn["globalEndSec"] + 1.4
    else:
        s5_lunge_t = 252.6
        s5_dagger_t = 256.8

    s1_dead_t = max(0.5, (s1_dead["globalEndSec"] - 5.0)) if s1_dead else 21.0
    s6_paradox_t = max(scene_by_num[6]["startSec"] + 2.0, (s6_paradox["globalEndSec"] - 4.0)) if s6_paradox else 345.0
    s7_tomb_t = max(scene_by_num[7]["startSec"] + 2.0, (s7_tomb["globalEndSec"] - 4.2)) if s7_tomb else 385.0

    raw_cues = [
        {"id": "sfx_s01_intro", "sfx": "whoosh", "sceneNumber": 1, "globalStartSec": 0.15, "volume": 0.50, "purpose": "300-year rewind transition into 337 BC Pella"},
        {"id": "sfx_s01_dead", "sfx": "deep_thud", "sceneNumber": 1, "globalStartSec": s1_dead_t, "volume": 0.58, "purpose": "Cleopatra stays dead — Vespera identity beat"},
        {"id": "sfx_s02_trans", "sfx": "whoosh", "sceneNumber": 2, "globalStartSec": scene_by_num[2]["startSec"], "volume": 0.48, "purpose": "Transition to Pella war camp"},
        {"id": "sfx_s03_trans", "sfx": "whoosh", "sceneNumber": 3, "globalStartSec": scene_by_num[3]["startSec"], "volume": 0.48, "purpose": "Transition to Royal Court Name Trap"},
        {"id": "sfx_s03_spark", "sfx": "deep_thud", "sceneNumber": 3, "globalStartSec": scene_by_num[3]["endSec"] - 3.5, "volume": 0.55, "purpose": "Dynasty ignition warning"},
        {"id": "sfx_s04_sword_draw", "sfx": "sword_draw", "sceneNumber": 4, "globalStartSec": s4_draw_t, "volume": 0.78, "purpose": "King Philip II draws bronze sword in banquet hall"},
        {"id": "sfx_s04_sword_clash", "sfx": "sword_clash", "sceneNumber": 4, "globalStartSec": s4_clash_t, "volume": 0.85, "purpose": "Banquet sword clash & stumble impact"},
        {"id": "sfx_s04_stumble", "sfx": "deep_thud", "sceneNumber": 4, "globalStartSec": s4_stumble_t, "volume": 0.68, "purpose": "Philip stumbles across banquet floor"},
        {"id": "sfx_s05_lunge_whoosh", "sfx": "whoosh", "sceneNumber": 5, "globalStartSec": s5_lunge_t, "volume": 0.62, "purpose": "Pausanias lunges in Theater of Aigai"},
        {"id": "sfx_s05_dagger_impact", "sfx": "dagger_impact", "sceneNumber": 5, "globalStartSec": s5_dagger_t, "volume": 0.90, "purpose": "Celtic dagger strike on King Philip II"},
        {"id": "sfx_s05_fall", "sfx": "deep_thud", "sceneNumber": 5, "globalStartSec": s5_dagger_t + 0.40, "volume": 0.72, "purpose": "Philip collapses in white robes"},
        {"id": "sfx_s06_conquest", "sfx": "whoosh", "sceneNumber": 6, "globalStartSec": scene_by_num[6]["startSec"], "volume": 0.50, "purpose": "Transition to 20-year-old King Alexander"},
        {"id": "sfx_s06_paradox", "sfx": "deep_thud", "sceneNumber": 6, "globalStartSec": s6_paradox_t, "volume": 0.58, "purpose": "Bloodline paradox realization"},
        {"id": "sfx_s07_tomb_bridge", "sfx": "tomb_door_rumble", "sceneNumber": 7, "globalStartSec": s7_tomb_t, "volume": 0.72, "purpose": "Sealed tombs of Vergina & Amphipolis cliffhanger"},
    ]

    cues: list[dict[str, Any]] = []
    for c in raw_cues:
        sfx_info = sfx_manifest[c["sfx"]]
        start_sec = round(c["globalStartSec"], 3)
        start_frame = round(start_sec * FPS)
        dur_frames = sfx_info["durationFrames"]
        cues.append(
            {
                "id": c["id"],
                "sfx": c["sfx"],
                "audioPath": sfx_info["audioPath"],
                "sceneNumber": c["sceneNumber"],
                "globalStartSec": start_sec,
                "globalStartFrame": start_frame,
                "durationSec": sfx_info["durationSec"],
                "durationFrames": dur_frames,
                "globalEndFrame": start_frame + dur_frames,
                "volume": c["volume"],
                "purpose": c["purpose"],
            }
        )
    return cues


def _is_dramatic_pause_after(scene_num: int, line: dict[str, Any]) -> bool:
    """True for Scene 4 sword clash & Scene 5 dagger strike where we want a 0.8s dramatic breath."""
    txt = line["text"].lower()
    spk = line["speakerKey"]
    if scene_num == 4 and "philip" in spk and "hand in my hall" in txt:
        return True
    if scene_num == 5 and "pausanias" in spk:
        return True
    return False


def build_audio_manifest(project_root: Path, force_beds: bool = False, force_lines: bool = False) -> Path:
    public_dir = project_root / "public"
    public_audio_dir = public_dir / "audio"
    script_path = project_root / "src" / "data" / "movie_script.json"
    manifest_path = project_root / "src" / "data" / "audio_manifest.json"
    word_cache_path = project_root / "src" / "data" / ".word_timings_cache.json"

    beds = ensure_beds_and_sfx(public_audio_dir, force=force_beds)

    if not script_path.exists():
        raise FileNotFoundError(f"Missing {script_path}; wait for @ingestor to finish updating the script.")

    script_data = json.loads(script_path.read_text(encoding="utf-8"))
    scenes = extract_scenes_and_lines(script_data)

    word_cache: dict[str, Any] = {}
    if not force_lines and word_cache_path.exists():
        try:
            word_cache = json.loads(word_cache_path.read_text(encoding="utf-8"))
        except Exception:
            word_cache = {}

    manifest_scenes: list[dict[str, Any]] = []
    all_lines: list[dict[str, Any]] = []
    all_phrases: list[dict[str, Any]] = []
    global_speech_intervals: list[dict[str, Any]] = []

    for scene in scenes:
        scene_num = scene["sceneNumber"]
        scene_start_sec = scene["startSec"]
        scene_start_frame = scene["startFrame"]
        scene_dur = scene["durationSec"]
        scene_frames = scene["durationFrames"]

        # 1. Synthesize all lines in this scene and collect raw durations + word timings
        records: list[dict[str, Any]] = []
        for line in scene["lines"]:
            out_path = public_dir / line["audioPath"]
            cache_entry = word_cache.get(line["lineId"])
            need_synth = (
                force_lines
                or not out_path.exists()
                or not cache_entry
                or cache_entry.get("text") != line["text"]
                or cache_entry.get("speakerKey") != line["speakerKey"]
            )
            if need_synth:
                voice_used, raw_words = synth_speech_line(
                    line["text"],
                    line["speakerKey"],
                    line["speaker"],
                    line["emotion"],
                    out_path,
                )
                word_cache[line["lineId"]] = {
                    "text": line["text"],
                    "speakerKey": line["speakerKey"],
                    "voice": voice_used,
                    "rawWords": raw_words,
                }
            else:
                voice_used = cache_entry["voice"]
                raw_words = cache_entry["rawWords"]

            dur = ffprobe_duration(out_path)
            records.append(
                {
                    **line,
                    "outPath": out_path,
                    "voice": voice_used,
                    "rawWords": list(raw_words),
                    "durationSec": dur,
                }
            )

        # 2. Pack lines sequentially with tight 0.25s-0.55s breath gaps (0.8s after sword clash / dagger strike)
        lead_in = 0.30
        tail_pad = 0.35
        n_lines = len(records)

        if n_lines > 0:
            desired_gaps: list[float] = []
            for idx in range(n_lines - 1):
                if _is_dramatic_pause_after(scene_num, records[idx]):
                    desired_gaps.append(0.80)
                else:
                    desired_gaps.append(0.38)

            total_speech = sum(r["durationSec"] for r in records)
            total_gaps = sum(desired_gaps)
            usable_budget = max(1.0, scene_dur - lead_in - tail_pad)

            if total_speech + total_gaps > usable_budget:
                # First tighten normal gaps down toward 0.25s (keeping dramatic 0.8s pauses >= 0.65s)
                min_gaps = [0.65 if g >= 0.75 else 0.25 for g in desired_gaps]
                min_total_gaps = sum(min_gaps)
                if total_speech + min_total_gaps <= usable_budget:
                    # Interpolate gaps cleanly to fit
                    extra = usable_budget - total_speech - min_total_gaps
                    weights = [max(0.0, dg - mg) for dg, mg in zip(desired_gaps, min_gaps)]
                    wsum = sum(weights) or 1.0
                    gaps = [round(mg + extra * (w / wsum), 3) for mg, w in zip(min_gaps, weights)]
                else:
                    gaps = min_gaps
                    target_speech = max(0.5, usable_budget - min_total_gaps)
                    tempo = min(1.22, total_speech / target_speech)
                    print(
                        f"[info] Scene {scene_num}: speech {total_speech:.2f}s + gaps {min_total_gaps:.2f}s "
                        f"exceeds {usable_budget:.2f}s -> scaling tempo {tempo:.3f}x"
                    )
                    for rec in records:
                        rescale_audio_tempo(rec["outPath"], tempo)
                        rec["durationSec"] = ffprobe_duration(rec["outPath"])
                        rec["rawWords"] = [
                            {
                                "text": w["text"],
                                "startSec": round(w["startSec"] / tempo, 4),
                                "endSec": round(w["endSec"] / tempo, 4),
                            }
                            for w in rec["rawWords"]
                        ]
            else:
                # Expand normal gaps gently up to max 0.58s if scene has slight extra room
                spare = usable_budget - total_speech - total_gaps
                normal_idxs = [i for i, g in enumerate(desired_gaps) if g < 0.75]
                gaps = list(desired_gaps)
                if spare > 0 and normal_idxs:
                    add_per = min(0.20, spare / len(normal_idxs))
                    for i in normal_idxs:
                        gaps[i] = round(min(0.58, gaps[i] + add_per), 3)
        else:
            gaps = []

        # 3. Emit packed line entries, scene-relative word timings, and subtitlePhrases[]
        cursor_in_scene = lead_in
        scene_lines_out: list[dict[str, Any]] = []
        scene_phrases_out: list[dict[str, Any]] = []
        scene_intervals: list[dict[str, Any]] = []

        for idx, rec in enumerate(records):
            dur = rec["durationSec"]
            start_in_scene_sec = round(cursor_in_scene, 3)
            end_in_scene_sec = round(min(scene_dur, start_in_scene_sec + dur), 3)
            start_frame_in_scene = max(0, round(start_in_scene_sec * FPS))
            dur_frames = max(1, math.ceil(dur * FPS))
            end_frame_in_scene = min(scene_frames, start_frame_in_scene + dur_frames)

            global_start_sec = round(scene_start_sec + start_in_scene_sec, 3)
            global_end_sec = round(scene_start_sec + end_in_scene_sec, 3)
            global_start_frame = scene_start_frame + start_frame_in_scene
            global_end_frame = scene_start_frame + end_frame_in_scene

            cadence = compute_speech_envelope(rec["outPath"], fps=FPS)

            # Map word timings into scene-relative seconds & frames
            scene_words: list[dict[str, Any]] = []
            for w in rec["rawWords"]:
                w_start = round(start_in_scene_sec + w["startSec"], 3)
                w_end = round(min(end_in_scene_sec, start_in_scene_sec + w["endSec"]), 3)
                if w_end < w_start:
                    w_end = round(w_start + 0.04, 3)
                w_sf = max(start_frame_in_scene, round(w_start * FPS))
                w_ef = min(end_frame_in_scene, max(w_sf + 1, round(w_end * FPS)))
                scene_words.append(
                    {
                        "text": w["text"],
                        "startSec": w_start,
                        "endSec": w_end,
                        "startFrameInScene": w_sf,
                        "endFrameInScene": w_ef,
                    }
                )

            phrases = group_subtitle_phrases(
                scene_words,
                line_id=rec["lineId"],
                speaker=rec["speaker"],
                speaker_key=rec["speakerKey"],
                has_aura=rec["hasAura"],
                scene_number=scene_num,
                scene_start_frame=scene_start_frame,
            )
            scene_phrases_out.extend(phrases)
            all_phrases.extend(phrases)

            entry = {
                "id": rec["lineId"],
                "line_id": rec["lineId"],
                "sceneNumber": scene_num,
                "speaker": rec["speaker"],
                "speaker_key": rec["speakerKey"],
                "aliasOrRole": rec["aliasOrRole"],
                "emotion": rec["emotion"],
                "has_aura": rec["hasAura"],
                "voice": rec["voice"],
                "text": rec["text"],
                "audioPath": rec["audioPath"],
                "audio_public_path": rec["audioPath"],
                "durationSec": round(dur, 3),
                "durationFrames": dur_frames,
                "startInSceneSec": start_in_scene_sec,
                "endInSceneSec": end_in_scene_sec,
                "startFrameInScene": start_frame_in_scene,
                "endFrameInScene": end_frame_in_scene,
                "globalStartSec": global_start_sec,
                "globalEndSec": global_end_sec,
                "globalStartFrame": global_start_frame,
                "globalEndFrame": global_end_frame,
                "words": scene_words,
                "subtitlePhrases": phrases,
                "envelope30fps": cadence["envelope30fps"],
                "speechPeakFrames": cadence["speechPeakFrames"],
                "activeSpeechSegmentsSec": cadence["activeSpeechSegmentsSec"],
            }
            scene_lines_out.append(entry)
            all_lines.append(entry)

            interval = {
                "lineId": rec["lineId"],
                "speaker_key": rec["speakerKey"],
                "startInSceneSec": start_in_scene_sec,
                "endInSceneSec": end_in_scene_sec,
                "startFrameInScene": start_frame_in_scene,
                "endFrameInScene": end_frame_in_scene,
                "globalStartFrame": global_start_frame,
                "globalEndFrame": global_end_frame,
            }
            scene_intervals.append(interval)
            global_speech_intervals.append(interval)

            gap = gaps[idx] if idx < len(gaps) else 0.0
            cursor_in_scene += dur + gap

        speech_sum = sum(l["durationSec"] for l in scene_lines_out)
        print(
            f"[scene {scene_num}] {len(scene_lines_out)} lines | speech={speech_sum:.2f}s / "
            f"{scene_dur:.1f}s ({100.0 * speech_sum / scene_dur:.1f}%) | {len(scene_phrases_out)} phrases"
        )

        manifest_scenes.append(
            {
                "sceneNumber": scene_num,
                "sceneId": scene["sceneId"],
                "title": scene["title"],
                "durationSec": round(scene_dur, 3),
                "durationFrames": scene_frames,
                "startSec": round(scene_start_sec, 3),
                "endSec": round(scene["endSec"], 3),
                "startFrame": scene_start_frame,
                "endFrame": scene_start_frame + scene_frames,
                "speechIntervals": scene_intervals,
                "subtitlePhrases": scene_phrases_out,
                "lines": scene_lines_out,
            }
        )

    total_sec = manifest_scenes[-1]["endSec"] if manifest_scenes else 390.0
    total_frames = manifest_scenes[-1]["endFrame"] if manifest_scenes else 11700

    word_cache_path.parent.mkdir(parents=True, exist_ok=True)
    word_cache_path.write_text(json.dumps(word_cache, indent=2), encoding="utf-8")

    manifest = {
        "fps": FPS,
        "totalDurationSec": round(total_sec, 3),
        "totalFrames": total_frames,
        "totalSpeechDurationSec": round(sum(l["durationSec"] for l in all_lines), 3),
        "bgm": beds["bgm"],
        "sfx": beds["sfx"],
        "sfxCues": build_sfx_cues(beds["sfx"], all_lines, manifest_scenes),
        "speechIntervals": global_speech_intervals,
        "subtitlePhrases": all_phrases,
        "scenes": manifest_scenes,
        "lines": all_lines,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        f"Wrote {manifest_path} ({len(all_lines)} lines, {len(all_phrases)} subtitlePhrases, "
        f"{manifest['totalSpeechDurationSec']:.2f}s speech across {len(manifest_scenes)} scenes)."
    )
    return manifest_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate BGM, SFX, and voiceover audio manifest.")
    parser.add_argument(
        "--project-root",
        default=str(Path(__file__).resolve().parent.parent),
        help="Remotion project root directory",
    )
    parser.add_argument("--beds-only", action="store_true", help="Only generate BGM and SFX")
    parser.add_argument("--force-beds", action="store_true", help="Regenerate BGM and SFX")
    parser.add_argument("--force-lines", action="store_true", help="Regenerate existing line audio files")
    args = parser.parse_args()

    project_root = Path(args.project_root).resolve()
    if args.beds_only:
        ensure_beds_and_sfx(public_audio_dir=project_root / "public" / "audio", force=args.force_beds)
        print("BGM and SFX ready.")
        return

    build_audio_manifest(project_root, force_beds=args.force_beds, force_lines=args.force_lines)


if __name__ == "__main__":
    main()
