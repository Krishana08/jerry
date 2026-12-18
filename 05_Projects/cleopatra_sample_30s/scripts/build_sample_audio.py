#!/usr/bin/env python3
"""
Synthesizes zero-cost Kokoro-82M dialogue lines with Cleopatra's permanently locked
voice blend (60% bf_emma + 40% af_bella) and King Philip II's locked voice (am_adam),
extracts exact frame/phoneme viseme cues via Rhubarb Lip Sync v1.14.0, and builds
subtle dark atmospheric score + Foley SFX + synced 1-line subtitle manifest.
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = ROOT.parent.parent
KOKORO_MODEL = WORKSPACE_ROOT / "tools" / "models" / "kokoro" / "kokoro-v1.0.onnx"
KOKORO_VOICES = WORKSPACE_ROOT / "tools" / "models" / "kokoro" / "voices-v1.0.bin"
RHUBARB_EXE = (
    WORKSPACE_ROOT
    / "tools"
    / "rhubarb"
    / "Rhubarb-Lip-Sync-1.14.0-Windows"
    / "rhubarb.exe"
)

AUDIO_DIR = ROOT / "assets" / "audio"
DATA_DIR = ROOT / "data"
TMP_DIR = ROOT / "tmp_audio"

LINES: list[dict[str, Any]] = [
    {
        "id": "line_01",
        "speaker": "cleopatra",
        "display_name": "CLEOPATRA VII",
        "alias": "VESPERA",
        "mode": "monologue",
        "speed": 0.94,
        "text": "Three hundred years before Alexandria fell, I woke inside Pella's poisoned feast.",
        "phrases": [
            "Three hundred years before Alexandria fell,",
            "I woke inside Pella's poisoned feast.",
        ],
    },
    {
        "id": "line_02",
        "speaker": "cleopatra",
        "display_name": "CLEOPATRA VII",
        "alias": "VESPERA",
        "mode": "monologue",
        "speed": 0.94,
        "text": "Here, Philip's courtiers watch every breath. One slip, and my bloodline ends.",
        "phrases": [
            "Here, Philip's courtiers watch every breath.",
            "One slip, and my bloodline ends.",
        ],
    },
    {
        "id": "line_03",
        "speaker": "king_philip_ii",
        "display_name": "KING PHILIP II",
        "alias": "OF MACEDON",
        "mode": "dialogue",
        "speed": 0.93,
        "text": "You have an Egyptian tongue, Vespera. Who sent you to my table?",
        "phrases": [
            "You have an Egyptian tongue, Vespera.",
            "Who sent you to my table?",
        ],
    },
    {
        "id": "line_04",
        "speaker": "cleopatra",
        "display_name": "CLEOPATRA VII",
        "alias": "VESPERA",
        "mode": "monologue",
        "speed": 0.95,
        "text": "He doesn't know he raised the dynasty that claims his crown.",
        "phrases": [
            "He doesn't know he raised the dynasty",
            "that claims his crown.",
        ],
    },
    {
        "id": "line_05",
        "speaker": "cleopatra",
        "display_name": "CLEOPATRA VII",
        "alias": "VESPERA",
        "mode": "dialogue",
        "speed": 0.98,
        "text": "Just a Macedonian exile, my King. Cleopatra never stepped foot here.",
        "phrases": [
            "Just a Macedonian exile, my King.",
            "Cleopatra never stepped foot here.",
        ],
    },
    {
        "id": "line_06",
        "speaker": "cleopatra",
        "display_name": "CLEOPATRA VII",
        "alias": "VESPERA",
        "mode": "monologue",
        "speed": 0.94,
        "text": "Let Philip drink. Tonight, history forgets his heir and learns my name.",
        "phrases": [
            "Let Philip drink.",
            "Tonight, history forgets his heir and learns my name.",
        ],
    },
]


def trim_silence(samples: np.ndarray, sr: int, threshold: float = 0.0045) -> np.ndarray:
    abs_s = np.abs(samples)
    idx = np.where(abs_s > threshold)[0]
    if len(idx) == 0:
        return samples
    pad_pre = int(0.035 * sr)
    pad_post = int(0.065 * sr)
    start = max(0, int(idx[0]) - pad_pre)
    end = min(len(samples), int(idx[-1]) + pad_post)
    return samples[start:end]


def run_ffmpeg_norm(in_wav: Path, out_audio: Path, out_mono_wav: Path) -> float:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(in_wav),
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=9,aresample=48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_audio),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(out_audio),
            "-ac",
            "1",
            "-ar",
            "16000",
            str(out_mono_wav),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(out_audio),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(probe.stdout.strip())


def run_rhubarb(mono_wav: Path, txt_file: Path, json_out: Path) -> list[dict[str, Any]]:
    subprocess.run(
        [
            str(RHUBARB_EXE),
            "-f",
            "json",
            "-r",
            "phonetic",
            "-d",
            str(txt_file),
            "-o",
            str(json_out),
            str(mono_wav),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    payload = json.loads(json_out.read_text(encoding="utf-8"))
    return payload.get("mouthCues", [])


def align_phrases(
    phrases: list[str], mouth_cues: list[dict[str, Any]], duration: float
) -> list[dict[str, Any]]:
    active = [c for c in mouth_cues if c["value"] != "X"]
    speech_start = float(active[0]["start"]) if active else 0.04
    speech_end = float(active[-1]["end"]) if active else max(0.2, duration - 0.04)

    # Prefer splitting across an interior X pause if one matches cleanly near midpoint
    interior_pauses = [
        c
        for c in mouth_cues
        if c["value"] == "X" and float(c["start"]) > speech_start + 0.5 and float(c["end"]) < speech_end - 0.5
    ]

    if len(phrases) == 2 and interior_pauses:
        total_chars = sum(len(p) for p in phrases)
        target_mid = speech_start + (speech_end - speech_start) * (len(phrases[0]) / max(1, total_chars))
        best_pause = min(
            interior_pauses,
            key=lambda c: abs(((float(c["start"]) + float(c["end"])) * 0.5) - target_mid),
        )
        split_t = (float(best_pause["start"]) + float(best_pause["end"])) * 0.5
        return [
            {"text": phrases[0], "start": round(speech_start, 3), "end": round(split_t, 3)},
            {"text": phrases[1], "start": round(split_t, 3), "end": round(speech_end + 0.06, 3)},
        ]

    weights = [max(1, len(p)) for p in phrases]
    total_w = float(sum(weights))
    span = max(0.2, speech_end - speech_start)
    cursor = speech_start
    result = []
    for i, phrase in enumerate(phrases):
        seg = span * (weights[i] / total_w)
        end_t = speech_end + 0.06 if i == len(phrases) - 1 else cursor + seg
        result.append({"text": phrase, "start": round(cursor, 3), "end": round(end_t, 3)})
        cursor = end_t
    return result


def synth_sfx_and_bgm() -> dict[str, str]:
    sr = 48000
    # 1) Dark palace atmospheric drone (30.5s) — low warm fifths + slow breath pulse
    dur = 30.5
    t = np.linspace(0.0, dur, int(sr * dur), endpoint=False)
    # D2 (73.42 Hz) + A2 (110.0 Hz) + F3 muted (174.61 Hz) + subtle fifth harmonic shimmer
    lfo = 0.65 + 0.35 * np.sin(2.0 * np.pi * 0.12 * t)
    pulse = 0.8 + 0.2 * np.sin(2.0 * np.pi * 0.85 * t)
    bgm_mono = (
        0.34 * np.sin(2.0 * np.pi * 55.0 * t)
        + 0.24 * np.sin(2.0 * np.pi * 82.41 * t) * lfo
        + 0.14 * np.sin(2.0 * np.pi * 110.0 * t) * pulse
        + 0.07 * np.sin(2.0 * np.pi * 164.81 * t) * (1.0 - 0.5 * lfo)
    )
    # Gentle low-pass / warm fade in and fade out
    fade_in = np.minimum(1.0, t / 1.2)
    fade_out = np.minimum(1.0, (dur - t) / 1.8)
    bgm_mono = bgm_mono * fade_in * fade_out
    rng = np.random.default_rng(42)
    air = rng.normal(0.0, 0.008, size=len(t))
    bgm_stereo = np.stack([bgm_mono + air, bgm_mono - air * 0.6], axis=1)
    bgm_wav = TMP_DIR / "bgm_raw.wav"
    bgm_out = AUDIO_DIR / "bgm.wav"
    sf.write(str(bgm_wav), bgm_stereo, sr)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(bgm_wav),
            "-af",
            "lowpass=f=420,loudnorm=I=-28:TP=-3",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(bgm_out),
        ],
        check=True,
        capture_output=True,
    )

    # 2) Bronze goblet clink + deep table thud (1.20s)
    gt = np.linspace(0.0, 1.2, int(sr * 1.2), endpoint=False)
    thud = 0.55 * np.sin(2.0 * np.pi * (95.0 * np.exp(-8.0 * gt) + 42.0) * gt) * np.exp(-12.0 * gt)
    clink = (
        0.22 * np.sin(2.0 * np.pi * 1420.0 * gt) * np.exp(-9.0 * gt)
        + 0.14 * np.sin(2.0 * np.pi * 2380.0 * gt) * np.exp(-14.0 * gt)
    )
    gob_wav = TMP_DIR / "sfx_goblet.wav"
    gob_out = AUDIO_DIR / "sfx_goblet.wav"
    sf.write(str(gob_wav), np.clip(thud + clink, -0.95, 0.95), sr)
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(gob_wav), "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(gob_out)],
        check=True,
        capture_output=True,
    )

    # 3) Subtle air transition whoosh (0.65s)
    wt = np.linspace(0.0, 0.65, int(sr * 0.65), endpoint=False)
    env = np.sin(np.pi * wt / 0.65) ** 1.6
    noise = rng.normal(0.0, 0.35, size=len(wt)) * env
    whoosh_wav = TMP_DIR / "sfx_whoosh.wav"
    whoosh_out = AUDIO_DIR / "sfx_whoosh.wav"
    sf.write(str(whoosh_wav), np.clip(noise, -0.9, 0.9), sr)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(whoosh_wav),
            "-af",
            "bandpass=f=480:w=420,loudnorm=I=-18:TP=-2",
            "-ac",
            "2",
            "-ar",
            "48000",
            "-c:a",
            "pcm_s16le",
            str(whoosh_out),
        ],
        check=True,
        capture_output=True,
    )

    # 4) Climax bass sting (2.40s)
    st = np.linspace(0.0, 2.4, int(sr * 2.4), endpoint=False)
    sting = (
        0.52 * np.sin(2.0 * np.pi * 48.99 * st)
        + 0.30 * np.sin(2.0 * np.pi * 73.42 * st)
        + 0.16 * np.sin(2.0 * np.pi * 146.83 * st)
    ) * np.exp(-1.55 * st)
    sting_wav = TMP_DIR / "sfx_sting.wav"
    sting_out = AUDIO_DIR / "sfx_sting.wav"
    sf.write(str(sting_wav), np.clip(sting, -0.95, 0.95), sr)
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(sting_wav), "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(sting_out)],
        check=True,
        capture_output=True,
    )

    return {
        "bgm": "assets/audio/bgm.wav",
        "sfx_goblet": "assets/audio/sfx_goblet.wav",
        "sfx_whoosh": "assets/audio/sfx_whoosh.wav",
        "sfx_sting": "assets/audio/sfx_sting.wav",
    }


def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    assert KOKORO_MODEL.exists(), f"Missing Kokoro ONNX model: {KOKORO_MODEL}"
    assert KOKORO_VOICES.exists(), f"Missing Kokoro voices bin: {KOKORO_VOICES}"
    assert RHUBARB_EXE.exists(), f"Missing Rhubarb executable: {RHUBARB_EXE}"

    kokoro = Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))
    cleopatra_voice = (
        kokoro.get_voice_style("bf_emma") * 0.60
        + kokoro.get_voice_style("af_bella") * 0.40
    )
    philip_voice = kokoro.get_voice_style("am_adam")

    manifest_lines: list[dict[str, Any]] = []
    for item in LINES:
        lid = item["id"]
        voice = cleopatra_voice if item["speaker"] == "cleopatra" else philip_voice
        samples, sr = kokoro.create(
            item["text"],
            voice=voice,
            speed=float(item["speed"]),
            lang="en-us",
        )
        samples = trim_silence(np.asarray(samples, dtype=np.float32), sr)
        raw_wav = TMP_DIR / f"{lid}_raw.wav"
        mono_wav = TMP_DIR / f"{lid}_16k.wav"
        txt_file = TMP_DIR / f"{lid}.txt"
        rhubarb_json = TMP_DIR / f"{lid}_rhubarb.json"
        out_audio = AUDIO_DIR / f"{lid}.wav"

        sf.write(str(raw_wav), samples, sr)
        txt_file.write_text(item["text"], encoding="utf-8")

        duration = run_ffmpeg_norm(raw_wav, out_audio, mono_wav)
        mouth_cues = run_rhubarb(mono_wav, txt_file, rhubarb_json)
        subtitle_cues = align_phrases(item["phrases"], mouth_cues, duration)

        manifest_lines.append(
            {
                **item,
                "audio_src": f"assets/audio/{lid}.wav",
                "duration": round(duration, 3),
                "mouthCues": mouth_cues,
                "subtitleCues": subtitle_cues,
            }
        )
        print(
            f"[OK] {lid} ({item['speaker']}): {duration:.3f}s | {len(mouth_cues)} Rhubarb cues"
        )

    sfx_map = synth_sfx_and_bgm()
    manifest = {
        "voice_locks": {
            "cleopatra": "60% bf_emma + 40% af_bella (Kokoro-82M)",
            "king_philip_ii": "100% am_adam (Kokoro-82M)",
        },
        "assets": sfx_map,
        "lines": manifest_lines,
    }
    out_manifest = DATA_DIR / "audio_manifest.json"
    out_manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Wrote audio manifest -> {out_manifest}")


if __name__ == "__main__":
    main()
