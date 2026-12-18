#!/usr/bin/env python3
"""
Builds the 4-track audio architecture + Rhubarb 8-viseme timeline + 2-4 word
speaker-coded captions for the 1080x1920 Remotion Shorts upgrade:
  1) VO_Dialogue       -> Dry/room-matched spoken dialogue (-16 LUFS)
  2) VO_InnerMonologue -> Subtle internal chamber reverb/EQ (-17.5 LUFS)
  3) SFX_Ambience      -> Continuous hall murmur/fire crackle + frame-exact Foley + 27.75s impact
  4) Music_Score       -> Auto-ducked score under speech, swelling 23.4->27.74s, sharp cut at 27.75s
"""

from __future__ import annotations

import json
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

AUDIO_OUT_DIR = ROOT / "public" / "assets" / "audio"
DATA_DIR = ROOT / "src" / "data"
TMP_DIR = ROOT / "tmp_audio"

SR = 48000
TOTAL_SEC = 30.000
TOTAL_SAMPLES = int(SR * TOTAL_SEC)

# Map Rhubarb cues cleanly to the 8-shape visual rig enum
RHUBARB_TO_VISEME = {
    "X": "Rest",
    "A": "M_B_P",
    "B": "Smirk_Teeth",
    "C": "E",
    "D": "A_I",
    "E": "O",
    "F": "U",
    "G": "F_V",
    "H": "E",
}

SCRIPT_LINES: list[dict[str, Any]] = [
    {
        "id": "line_01",
        "speaker": "cleopatra",
        "type": "inner_monologue",
        "speed": 0.99,
        "startSec": 1.15,
        "text": "Three hundred years before Alexandria fell, I woke inside Pella's poisoned feast.",
        "chunks": [
            "Three hundred years",
            "before Alexandria fell,",
            "I woke inside",
            "Pella's poisoned feast.",
        ],
    },
    {
        "id": "line_02",
        "speaker": "cleopatra",
        "type": "inner_monologue",
        "speed": 0.96,
        "startSec": 6.45,
        "text": "Here, Philip's courtiers watch every breath. One slip, and my bloodline ends.",
        "chunks": [
            "Here, Philip's courtiers",
            "watch every breath.",
            "One slip,",
            "and my bloodline ends.",
        ],
    },
    {
        "id": "line_03",
        "speaker": "philip",
        "type": "dialogue",
        "speed": 0.93,
        "startSec": 11.20,
        "text": "You have an Egyptian tongue, Vespera. Who sent you to my table?",
        "chunks": [
            "You have an",
            "Egyptian tongue, Vespera.",
            "Who sent you",
            "to my table?",
        ],
    },
    {
        "id": "line_04",
        "speaker": "cleopatra",
        "type": "inner_monologue",
        "speed": 0.96,
        "startSec": 15.20,
        "text": "He doesn't know he raised the dynasty that claims his crown.",
        "chunks": [
            "He doesn't know",
            "he raised the dynasty",
            "that claims his crown.",
        ],
    },
    {
        "id": "line_05",
        "speaker": "cleopatra",
        "type": "dialogue",
        "speed": 0.98,
        "startSec": 18.85,
        "text": "Just a Macedonian exile, my King. Cleopatra never stepped foot here.",
        "chunks": [
            "Just a Macedonian",
            "exile, my King.",
            "Cleopatra never",
            "stepped foot here.",
        ],
    },
    {
        "id": "line_06a",
        "speaker": "cleopatra",
        "type": "inner_monologue",
        "speed": 0.94,
        "startSec": 23.38,
        "text": "Let Philip drink.",
        "chunks": [
            "Let Philip drink.",
        ],
    },
    {
        "id": "line_06b",
        "speaker": "cleopatra",
        "type": "dialogue",
        "speed": 1.04,
        "startSec": 24.72,
        "text": "Tonight, history forgets his heir, and learns my name.",
        "chunks": [
            "Tonight, history",
            "forgets his heir,",
            "and learns my name.",
        ],
    },
]


def trim_silence(samples: np.ndarray, sr: int, threshold: float = 0.0045) -> np.ndarray:
    idx = np.where(np.abs(samples) > threshold)[0]
    if len(idx) == 0:
        return samples
    s = max(0, int(idx[0]) - int(0.03 * sr))
    e = min(len(samples), int(idx[-1]) + int(0.05 * sr))
    return samples[s:e]


def process_vo_line(in_wav: Path, out_wav: Path, mode: str) -> tuple[np.ndarray, float]:
    if mode == "inner_monologue":
        # Internal mind timbre: gentle warmth trim + delicate chamber reflection
        af = (
            "highpass=f=185,lowpass=f=3900,"
            "aecho=0.82:0.74:42|78:0.20|0.10,"
            "loudnorm=I=-17.5:TP=-1.5:LRA=8,aresample=48000"
        )
    else:
        # Spoken room dialogue: crisp presence, dry/tight
        af = (
            "highpass=f=85,equalizer=f=3100:t=q:w=1.2:g=1.8,"
            "loudnorm=I=-16.0:TP=-1.5:LRA=8,aresample=48000"
        )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(in_wav),
            "-af",
            af,
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        check=True,
        capture_output=True,
    )
    data, sr = sf.read(str(out_wav), dtype="float32")
    assert sr == SR
    return data, len(data) / float(SR)


def run_rhubarb(stereo_wav: Path, txt_file: Path, json_out: Path) -> list[dict[str, Any]]:
    mono_wav = TMP_DIR / f"{stereo_wav.stem}_16k.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(stereo_wav), "-ac", "1", "-ar", "16000", str(mono_wav)],
        check=True,
        capture_output=True,
    )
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
    )
    cues = json.loads(json_out.read_text(encoding="utf-8")).get("mouthCues", [])
    return [
        {
            "start": round(float(c["start"]), 3),
            "end": round(float(c["end"]), 3),
            "rhubarb": c["value"],
            "viseme": RHUBARB_TO_VISEME.get(c["value"], "Rest"),
        }
        for c in cues
    ]


def align_chunks(
    chunks: list[str], cues: list[dict[str, Any]], duration: float, abs_start: float
) -> list[dict[str, Any]]:
    active = [c for c in cues if c["rhubarb"] != "X"]
    s0 = float(active[0]["start"]) if active else 0.04
    s1 = float(active[-1]["end"]) if active else max(0.2, duration - 0.04)
    weights = [max(1, len(c)) for c in chunks]
    total_w = float(sum(weights))
    span = max(0.2, s1 - s0)
    cur = s0
    out = []
    for i, text in enumerate(chunks):
        seg = span * (weights[i] / total_w)
        end_t = (s1 + 0.05) if i == len(chunks) - 1 else (cur + seg)
        out.append(
            {
                "text": text,
                "startSec": round(abs_start + cur, 3),
                "endSec": round(abs_start + end_t, 3),
            }
        )
        cur = end_t
    return out


def mix_into(master: np.ndarray, clip: np.ndarray, start_sec: float, gain: float = 1.0) -> None:
    idx = int(round(start_sec * SR))
    if clip.ndim == 1:
        clip = np.stack([clip, clip], axis=1)
    n = min(len(clip), len(master) - idx)
    if n > 0 and idx >= 0:
        master[idx : idx + n] += clip[:n] * gain


def build_sfx_track(rng: np.random.Generator) -> np.ndarray:
    sfx = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)

    # 1) Continuous low banquet hall murmur + hearth fire crackle (0.00 -> 27.75s, hard cut!)
    bed_n = int(27.75 * SR)
    t_bed = np.linspace(0.0, 27.75, bed_n, endpoint=False)
    brown = np.cumsum(rng.normal(0.0, 1.0, size=bed_n)).astype(np.float32)
    brown = (brown - np.mean(brown)) / (np.max(np.abs(brown)) + 1e-6)
    murmur = 0.045 * np.sin(2.0 * np.pi * 62.0 * t_bed) * 0.4 + 0.06 * brown
    # Subtle hearth crackle pops
    pops = (rng.random(bed_n) > 0.9994).astype(np.float32) * rng.uniform(0.04, 0.14, size=bed_n)
    fade_in = np.minimum(1.0, t_bed / 0.6)
    fade_cut = np.minimum(1.0, (27.75 - t_bed) / 0.04)
    bed_mono = (murmur + pops) * fade_in * fade_cut
    sfx[:bed_n, 0] += bed_mono
    sfx[:bed_n, 1] += bed_mono * 0.92

    # Helper to synthesize shaped foley clip
    def make_footstep(pitch: float) -> np.ndarray:
        ft = np.linspace(0.0, 0.22, int(SR * 0.22), endpoint=False)
        thump = 0.45 * np.sin(2.0 * np.pi * (pitch * np.exp(-22.0 * ft) + 48.0) * ft) * np.exp(-26.0 * ft)
        grit = rng.normal(0.0, 0.12, size=len(ft)) * np.exp(-32.0 * ft)
        return np.clip(thump + grit, -0.9, 0.9).astype(np.float32)

    # SH01: Footsteps on stone corridor (0.18s, 0.68s, 1.18s)
    for ft_t, pt in [(0.18, 130.0), (0.68, 118.0), (1.18, 136.0)]:
        mix_into(sfx, make_footstep(pt), ft_t, 0.72)

    # SH02: Wine trembling & goblet thump (1.72s)
    gt = np.linspace(0.0, 0.85, int(SR * 0.85), endpoint=False)
    ripple_hit = (
        0.52 * np.sin(2.0 * np.pi * 68.0 * gt) * np.exp(-9.0 * gt)
        + 0.16 * np.sin(2.0 * np.pi * 1120.0 * gt) * np.exp(-12.0 * gt)
    ).astype(np.float32)
    mix_into(sfx, ripple_hit, 1.72, 0.80)

    # SH05: Wooden chair scrape across stone + bronze hilt click (8.92s)
    ct = np.linspace(0.0, 0.65, int(SR * 0.65), endpoint=False)
    scrape = (
        0.22 * np.sin(2.0 * np.pi * (240.0 + 95.0 * ct) * ct) * np.sin(np.pi * ct / 0.65)
        + rng.normal(0.0, 0.10, size=len(ct)) * np.exp(-4.5 * ct)
    ).astype(np.float32)
    mix_into(sfx, scrape, 8.92, 0.85)
    # Bronze hilt click at 9.75s
    ht = np.linspace(0.0, 0.25, int(SR * 0.25), endpoint=False)
    click = (0.28 * np.sin(2.0 * np.pi * 1950.0 * ht) * np.exp(-28.0 * ht)).astype(np.float32)
    mix_into(sfx, click, 9.75, 0.70)

    # SH06: Bronze goblet clink as Philip raises chalice (10.86s)
    cl_t = np.linspace(0.0, 0.90, int(SR * 0.90), endpoint=False)
    gob_clink = (
        0.35 * np.sin(2.0 * np.pi * 88.0 * cl_t) * np.exp(-11.0 * cl_t)
        + 0.28 * np.sin(2.0 * np.pi * 1440.0 * cl_t) * np.exp(-8.5 * cl_t)
        + 0.16 * np.sin(2.0 * np.pi * 2420.0 * cl_t) * np.exp(-13.0 * cl_t)
    ).astype(np.float32)
    mix_into(sfx, gob_clink, 10.86, 0.82)

    # SH09: Parchment rustle / subtle riser whoosh (17.30s)
    wt = np.linspace(0.0, 0.60, int(SR * 0.60), endpoint=False)
    whoosh = (rng.normal(0.0, 0.20, size=len(wt)) * (np.sin(np.pi * wt / 0.60) ** 1.5)).astype(np.float32)
    mix_into(sfx, whoosh, 17.30, 0.75)

    # SH13: Sharp sub-bass impact hit on Title Card (27.75s)
    st = np.linspace(0.0, 2.20, int(SR * 2.20), endpoint=False)
    sting = (
        0.72 * np.sin(2.0 * np.pi * (86.0 * np.exp(-5.0 * st) + 42.0) * st) * np.exp(-1.75 * st)
        + 0.22 * np.sin(2.0 * np.pi * 130.8 * st) * np.exp(-2.4 * st)
        + 0.14 * rng.normal(0.0, 1.0, size=len(st)) * np.exp(-16.0 * st)
    ).astype(np.float32)
    mix_into(sfx, sting, 27.75, 0.92)

    return np.clip(sfx, -0.96, 0.96)


def build_music_score(speech_windows: list[tuple[float, float]]) -> np.ndarray:
    """Dark tense score that auto-ducks under speech, swells 23.4->27.74s, cuts at 27.75s."""
    t = np.linspace(0.0, TOTAL_SEC, TOTAL_SAMPLES, endpoint=False)
    lfo = 0.65 + 0.35 * np.sin(2.0 * np.pi * 0.18 * t)
    score_l = (
        0.34 * np.sin(2.0 * np.pi * 55.0 * t)
        + 0.24 * np.sin(2.0 * np.pi * 82.41 * t) * lfo
        + 0.15 * np.sin(2.0 * np.pi * 110.0 * t)
        + 0.08 * np.sin(2.0 * np.pi * 164.81 * t) * (1.0 - 0.4 * lfo)
    ).astype(np.float32)
    score_r = (
        0.34 * np.sin(2.0 * np.pi * 55.0 * t + 0.12)
        + 0.24 * np.sin(2.0 * np.pi * 82.41 * t - 0.08) * lfo
        + 0.15 * np.sin(2.0 * np.pi * 110.0 * t)
        + 0.08 * np.sin(2.0 * np.pi * 164.81 * t + 0.18) * (1.0 - 0.4 * lfo)
    ).astype(np.float32)
    score = np.stack([score_l, score_r], axis=1)

    # Smooth ducking envelope: 0.42 base, 0.15 during VO, swell to 0.72 over 23.4->27.72s, cut at 27.75s
    env = np.full(TOTAL_SAMPLES, 0.42, dtype=np.float32)
    for w0, w1 in speech_windows:
        i0 = max(0, int((w0 - 0.12) * SR))
        i1 = min(TOTAL_SAMPLES, int((w1 + 0.12) * SR))
        env[i0:i1] = np.minimum(env[i0:i1], 0.15)

    # Dramatic swell toward climax ending (23.40 -> 27.73s)
    sw0 = int(23.40 * SR)
    sw1 = int(27.73 * SR)
    swell = np.linspace(0.22, 0.72, max(1, sw1 - sw0), dtype=np.float32)
    env[sw0:sw1] = np.maximum(env[sw0:sw1], swell)

    # Smooth 80ms moving average on duck transitions, then razor-sharp 15ms cut at 27.75s
    win = int(0.08 * SR)
    kernel = np.ones(win, dtype=np.float32) / float(win)
    env = np.convolve(env, kernel, mode="same")
    cut_idx = int(27.75 * SR)
    gate_len = int(0.015 * SR)
    env[cut_idx : cut_idx + gate_len] *= np.linspace(1.0, 0.0, gate_len, dtype=np.float32)
    env[cut_idx + gate_len :] = 0.0

    # Fade in at start (0 -> 0.5s)
    fi = int(0.5 * SR)
    env[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)

    return np.clip(score * env[:, None] * 0.52, -0.95, 0.95)


def write_norm_wav(samples: np.ndarray, raw_path: Path, out_path: Path, filter_str: str | None = None) -> None:
    sf.write(str(raw_path), samples, SR)
    cmd = ["ffmpeg", "-y", "-i", str(raw_path)]
    if filter_str:
        cmd.extend(["-af", filter_str])
    cmd.extend(["-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", str(out_path)])
    subprocess.run(cmd, check=True, capture_output=True)


def main() -> None:
    AUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    kokoro = Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))
    cleopatra_voice = (
        kokoro.get_voice_style("bf_emma") * 0.60
        + kokoro.get_voice_style("af_bella") * 0.40
    )
    philip_voice = kokoro.get_voice_style("am_adam")

    vo_dialogue = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    vo_inner = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    speech_windows: list[tuple[float, float]] = []
    manifest_lines: list[dict[str, Any]] = []

    for item in SCRIPT_LINES:
        lid = item["id"]
        voice = cleopatra_voice if item["speaker"] == "cleopatra" else philip_voice
        raw_s, sr = kokoro.create(item["text"], voice=voice, speed=float(item["speed"]), lang="en-us")
        trimmed = trim_silence(np.asarray(raw_s, dtype=np.float32), sr)

        raw_wav = TMP_DIR / f"{lid}_raw.wav"
        proc_wav = TMP_DIR / f"{lid}_proc.wav"
        txt_file = TMP_DIR / f"{lid}.txt"
        rhubarb_json = TMP_DIR / f"{lid}_rhubarb.json"

        sf.write(str(raw_wav), trimmed, sr)
        txt_file.write_text(item["text"], encoding="utf-8")

        clip_stereo, dur = process_vo_line(raw_wav, proc_wav, item["type"])
        cues = run_rhubarb(proc_wav, txt_file, rhubarb_json)

        start_sec = float(item["startSec"])
        end_sec = round(start_sec + dur, 3)
        speech_windows.append((start_sec, end_sec))

        if item["type"] == "dialogue":
            mix_into(vo_dialogue, clip_stereo, start_sec, 1.0)
        else:
            mix_into(vo_inner, clip_stereo, start_sec, 1.0)

        chunks = align_chunks(item["chunks"], cues, dur, start_sec)
        # Convert cues to global seconds so Remotion renders cleanly from timeline frames
        global_cues = [
            {
                "startSec": round(start_sec + c["start"], 3),
                "endSec": round(start_sec + c["end"], 3),
                "rhubarb": c["rhubarb"],
                "viseme": c["viseme"],
            }
            for c in cues
        ]
        manifest_lines.append(
            {
                "id": lid,
                "speaker": item["speaker"],
                "type": item["type"],
                "startSec": round(start_sec, 3),
                "endSec": end_sec,
                "durationSec": round(dur, 3),
                "text": item["text"],
                "mouthCues": global_cues,
                "captionChunks": chunks,
            }
        )
        print(f"[VO] {lid} ({item['speaker']}, {item['type']}): {start_sec:.2f}s->{end_sec:.2f}s ({len(global_cues)} cues)")

    rng = np.random.default_rng(337)
    sfx_track = build_sfx_track(rng)
    music_track = build_music_score(speech_windows)

    write_norm_wav(vo_dialogue, TMP_DIR / "mix_vo_dialogue.wav", AUDIO_OUT_DIR / "VO_Dialogue.wav")
    write_norm_wav(vo_inner, TMP_DIR / "mix_vo_inner.wav", AUDIO_OUT_DIR / "VO_InnerMonologue.wav")
    write_norm_wav(sfx_track, TMP_DIR / "mix_sfx.wav", AUDIO_OUT_DIR / "SFX_Ambience.wav")
    write_norm_wav(
        music_track,
        TMP_DIR / "mix_music.wav",
        AUDIO_OUT_DIR / "Music_Score.wav",
        filter_str="lowpass=f=480",
    )

    out_json = DATA_DIR / "audio_timeline.json"
    out_json.write_text(
        json.dumps(
            {
                "fps": 30,
                "durationSec": TOTAL_SEC,
                "tracks": {
                    "VO_Dialogue": "assets/audio/VO_Dialogue.wav",
                    "VO_InnerMonologue": "assets/audio/VO_InnerMonologue.wav",
                    "SFX_Ambience": "assets/audio/SFX_Ambience.wav",
                    "Music_Score": "assets/audio/Music_Score.wav",
                },
                "lines": manifest_lines,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[OK] Built 4-track audio & viseme manifest -> {out_json}")


if __name__ == "__main__":
    main()
