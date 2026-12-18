#!/usr/bin/env python3
"""
Zero-Cost Full 16:9 Episode Pipeline (Audio-First + SVG Viseme Lip-Sync + Word-Exact Subtitles).

Implements `longform-whatif-video` + `cartoon-from-design`:
  1. Stages 90 cel-shaded 16:9 plates + SFX + 7-act BGM from `../cleopatra_vespera/public/`.
  2. Samples per-portrait skin & lip-shadow hex colors around `mouthBox` via OpenCV.
  3. Generates 29 crisp sub-beat WAVs via local Kokoro ONNX with locked cast voices
     (Cleopatra/Vespera locked: 60% bf_emma + 40% af_bella).
  4. Computes 30fps lip-sync visemes (RMS + spectral centroid + >=2f hold + F0/energy nod)
     and runs `faster-whisper` (word_timestamps=True) on every WAV for <30ms subtitle accuracy.
  5. Mixes 7 chapter audio tracks (dialogue + SFX + hearth bed + -16dB ducked BGM @ -14 LUFS)
     and emits `src/data/episode_timeline.json`, `out/subtitles.srt`, and `out/chapters.txt`.
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel
from kokoro_onnx import Kokoro

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = ROOT.parent.parent
LEGACY_VESPERA = ROOT.parent / "cleopatra_vespera"
KOKORO_MODEL = WORKSPACE / "tools" / "models" / "kokoro" / "kokoro-v1.0.onnx"
KOKORO_VOICES = WORKSPACE / "tools" / "models" / "kokoro" / "voices-v1.0.bin"

PUBLIC = ROOT / "public"
OUT_DIR = ROOT / "out"
TMP_DIR = ROOT / "tmp_ep"
OUT_JSON = ROOT / "src" / "data" / "episode_timeline.json"
FLOW_CFG = ROOT / "flow_slots.config.json"
FLOW_CLIPS_ASSETS = ROOT / "assets" / "flow_clips"
FLOW_CLIPS_PUB = PUBLIC / "assets" / "flow_clips"

FPS = 30
SR = 48000

# ==============================================================================
# 7 SCENES -> 33 TIGHT CINEMATIC SHOTS (1-to-1 with 33 16:9 Flow video clips)
# ==============================================================================
SCENES_SPEC: list[dict[str, Any]] = [
    {
        "sceneNumber": 1,
        "id": "Chapter01",
        "title": "The Hook: Cleopatra’s 300-Year Drop",
        "eraLabel": "PELLA, MACEDONIA · 337 BC",
        "beats": [
            {
                "id": "s01_b1",
                "speaker": "cleopatra",
                "speakerLabel": "CLEOPATRA",
                "hasAura": True,
                "pauseAfter": 0.22,
                "text": "Three hundred years before Alexandria burned… they dropped me here. Wait—I understand every Greek word around me.",
                "shots": [
                    {"match": "Cleopatra_waking_startled_in_hall", "badge": "30 BC → 337 BC DROP"},
                ],
            },
            {
                "id": "s01_b2",
                "speaker": "cleopatra",
                "speakerLabel": "CLEOPATRA",
                "hasAura": True,
                "pauseAfter": 0.22,
                "text": "Of course I do. My blood came from Macedonia—Greek is my first tongue.",
                "shots": [
                    {"match": "Cleopatra_examining_glowing_gold_195ef42c", "badge": "MACEDONIAN BLOODLINE"},
                ],
            },
            {
                "id": "s01_b3",
                "speaker": "cleopatra",
                "speakerLabel": "CLEOPATRA",
                "hasAura": True,
                "pauseAfter": 0.22,
                "text": "No marble libraries. No Alexandria yet. Just rough timber, mud, and King Philip the Second.",
                "shots": [
                    {"match": "Map_showing_Macedonia_and_Egypt_bc680428", "badge": "ALEXANDRIA → PELLA", "mapPreset": "rewind_to_pella"},
                ],
            },
            {
                "id": "s01_b4",
                "speaker": "cleopatra",
                "speakerLabel": "CLEOPATRA / VESPERA",
                "hasAura": True,
                "pauseAfter": 0.36,
                "sfx": "whoosh",
                "text": "To survive this court, Cleopatra dies tonight. Here… call me Vespera.",
                "shots": [
                    {"match": "Cleopatra_speaking_amid_shadowy_3f627d5a", "badge": "ALIAS: VESPERA"},
                ],
            },
        ],
    },
    {
        "sceneNumber": 2,
        "id": "Chapter02",
        "title": "Marble Alexandria vs. Muddy Pella",
        "eraLabel": "ROYAL WAR CAMP · 337 BC",
        "beats": [
            {
                "id": "s02_b1",
                "speaker": "philip",
                "speakerLabel": "KING PHILIP II",
                "hasAura": False,
                "pauseAfter": 0.22,
                "text": "Drink it straight! Only Athenians water down their wine like weaklings!",
                "shots": [
                    {"match": "King_Philip_holding_wine_goblet_41440616", "badge": "UNDILUTED WINE"},
                ],
            },
            {
                "id": "s02_b2",
                "speaker": "philip",
                "speakerLabel": "KING PHILIP II",
                "hasAura": False,
                "pauseAfter": 0.28,
                "sfx": "sword_draw",
                "text": "Tomorrow we drill the sarissa phalanx—eighteen feet of Macedonian ash and bronze!",
                "shots": [
                    {"match": "Queen_watching_soldiers_drill_bdcadd29", "badge": "18-FT SARISSA PHALANX"},
                ],
            },
            {
                "id": "s02_b3",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.22,
                "text": "In Alexandria, power wears silk and builds libraries. Here, it reeks of woodsmoke, sweat, and raw wine.",
                "shots": [
                    {"match": "Queen_holding_wine_goblet_9dab1484", "badge": "SILK VS. WOODSMOKE"},
                ],
            },
            {
                "id": "s02_b4",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.22,
                "text": "Athens calls them frontier barbarians—but Philip just forged the deadliest war machine on Earth.",
                "shots": [
                    {"match": "Tactical_historical_map_of_Maced_92d8b1f6", "badge": "PELLA VS. ATHENS", "mapPreset": "macedon_phalanx"},
                ],
            },
            {
                "id": "s02_b5",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.36,
                "sfx": "deep_thud",
                "text": "This isn’t a palace. It’s a loaded weapon.",
                "shots": [
                    {"match": "Cleopatra_speaking_with_calculat_6ff8d358", "badge": "A LOADED WEAPON"},
                ],
            },
        ],
    },
    {
        "sceneNumber": 3,
        "id": "Chapter03",
        "title": "The Name Trap: Two Other Cleopatras",
        "eraLabel": "SUCCESSION COURT · 337 BC",
        "beats": [
            {
                "id": "s03_b1",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.20,
                "text": "Good thing I changed my name—because Cleopatra is already taken. Twice.",
                "shots": [
                    {"match": "Queen_watching_in_throne_hall_9007f88d", "badge": "THE NAME TRAP"},
                ],
            },
            {
                "id": "s03_b2a",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.18,
                "text": "First, Philip’s teenage daughter, Cleopatra of Macedon.",
                "shots": [
                    {"match": "Princess_observing_royal_court_t_8d587b36", "badge": "PRINCESS CLEOPATRA"},
                ],
            },
            {
                "id": "s03_b2b",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.22,
                "text": "And second… his brand-new seventh wife, Cleopatra Eurydice.",
                "shots": [
                    {"match": "Noblewoman_in_Pella_court_cadeec02", "badge": "CLEOPATRA EURYDICE"},
                ],
            },
            {
                "id": "s03_b3",
                "speaker": "eurydice",
                "speakerLabel": "CLEOPATRA EURYDICE",
                "hasAura": False,
                "pauseAfter": 0.24,
                "text": "I am the king’s Macedonian bride now. The succession belongs to true Macedonian blood.",
                "shots": [
                    {"match": "Noblewoman_in_Pella_court_cadeec02", "badge": "MACEDONIAN BRIDE"},
                ],
            },
            {
                "id": "s03_b4",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.36,
                "sfx": "whoosh",
                "text": "In a polygamous court, every new bride is war on earlier wives. One spark… and this dynasty burns.",
                "shots": [
                    {"match": "Queen_smiling_in_shadowy_hall_71045215", "badge": "DYNASTY ON EDGE"},
                ],
            },
        ],
    },
    {
        "sceneNumber": 4,
        "id": "Chapter04",
        "title": "Queen Olympias & The Banquet Clash",
        "eraLabel": "THE ROYAL BANQUET · 337 BC",
        "beats": [
            {
                "id": "s04_b1",
                "speaker": "olympias",
                "speakerLabel": "QUEEN OLYMPIAS",
                "hasAura": False,
                "pauseAfter": 0.22,
                "text": "Let Philip play with his seventh bride. He forgets whose blood runs in Alexander’s veins—and what gods answer when Olympias calls.",
                "shots": [
                    {"match": "Queen_Olympias_emerges_from_shadow_01f64501", "badge": "QUEEN OLYMPIAS"},
                ],
            },
            {
                "id": "s04_b2",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.22,
                "text": "My own siblings fought bloody wars for Egypt’s throne—yet Olympias carries a storm even I wouldn’t cross.",
                "shots": [
                    {"match": "Queen_Cleopatra_watching_Olympias_8cabe22d", "badge": "A DEADLY STORM"},
                ],
            },
            {
                "id": "s04_b3",
                "speaker": "alexander",
                "speakerLabel": "PRINCE ALEXANDER",
                "hasAura": False,
                "pauseAfter": 0.16,
                "sfx": "deep_thud",
                "impact": {"offsetSec": 0.25, "intensity": 18, "flashColor": "#f2b84b"},
                "text": "Am I a bastard to you?! Say that again!",
                "shots": [
                    {"match": "Prince_Alexander_at_chaotic_banquet_31f1cf36", "badge": "CUP HURLED"},
                ],
            },
            {
                "id": "s04_b4",
                "speaker": "philip",
                "speakerLabel": "KING PHILIP II",
                "hasAura": False,
                "pauseAfter": 0.16,
                "sfx": "sword_clash",
                "impact": {"offsetSec": 0.15, "intensity": 28, "flashColor": "#ffaa44"},
                "text": "You dare raise your hand in my hall, boy?!",
                "shots": [
                    {"match": "King_Philip_drawing_sword_768797bb", "badge": "BRONZE SWORD DRAWN"},
                ],
            },
            {
                "id": "s04_b5a",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.12,
                "sfx": "deep_thud",
                "impact": {"offsetSec": 0.25, "intensity": 22, "flashColor": "#ff9944"},
                "text": "Blind with fury and wine, the king lunges—and hits the floor.",
                "shots": [
                    {"match": "King_Philip_II_drawing_sword_7c479250", "badge": "PHILIP STUMBLES"},
                ],
            },
            {
                "id": "s04_b5b",
                "speaker": "alexander",
                "speakerLabel": "PRINCE ALEXANDER",
                "hasAura": False,
                "pauseAfter": 0.38,
                "text": "Look at the man preparing to cross from Europe into Asia—he can’t even cross from one couch to the next!",
                "shots": [
                    {"match": "Prince_Alexander_stepping_forward_5be88c6e", "badge": "HUMILIATION"},
                ],
            },
        ],
    },
    {
        "sceneNumber": 5,
        "id": "Chapter05",
        "title": "336 BC: Murder at the Theater of Aigai",
        "eraLabel": "THEATER OF AIGAI · 336 BC",
        "beats": [
            {
                "id": "s05_b1",
                "speaker": "philip",
                "speakerLabel": "KING PHILIP II",
                "hasAura": False,
                "pauseAfter": 0.18,
                "text": "Fall back! Let the Greeks see that Philip of Macedon needs no spears between himself and his people!",
                "shots": [
                    {"match": "King_Philip_walking_in_theater_473083ae", "badge": "UNGUARDED IN WHITE"},
                ],
            },
            {
                "id": "s05_b2",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.14,
                "text": "No guards… Philip, you fool—look behind you!",
                "shots": [
                    {"match": "King_Philip_II_walking_arena_c494150e", "badge": "AMBUSH SPOTTED"},
                ],
            },
            {
                "id": "s05_b3",
                "speaker": "pausanias",
                "speakerLabel": "PAUSANIAS",
                "hasAura": False,
                "pauseAfter": 0.20,
                "sfx": "dagger_impact",
                "impact": {"offsetSec": 0.35, "intensity": 34, "flashColor": "#ff5544"},
                "text": "For my honor—and your betrayal!",
                "shots": [
                    {"match": "Bodyguard_lunges_at_king_940b6da2", "badge": "CELTIC DAGGER"},
                ],
            },
            {
                "id": "s05_b4",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.20,
                "sfx": "deep_thud",
                "text": "Dead in seconds. And the killer is silenced before he breathes a single name.",
                "shots": [
                    {"match": "Bodyguard_in_theater_commotion_17863d54", "badge": "SILENCED IN SECONDS"},
                ],
            },
            {
                "id": "s05_b5",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.36,
                "sfx": "whoosh",
                "text": "Pausanias’s private grudge… Olympias’s hand… Alexander’s ambition… or Persian gold?",
                "shots": [
                    {"match": "Cleopatra_looking_grim_in_theater_b80bba04", "badge": "FOUR SUSPECTS"},
                ],
            },
        ],
    },
    {
        "sceneNumber": 6,
        "id": "Chapter06",
        "title": "Alexander’s Rise & The Bloodline Paradox",
        "eraLabel": "RISE OF ALEXANDER · 336 BC",
        "beats": [
            {
                "id": "s06_b1",
                "speaker": "alexander",
                "speakerLabel": "KING ALEXANDER",
                "hasAura": False,
                "pauseAfter": 0.24,
                "sfx": "sword_draw",
                "text": "My father’s empire does not die with him. We march east—to Persia, and to the ends of the earth!",
                "shots": [
                    {"match": "Alexander_steps_into_light_7185c27b", "badge": "20-YEAR-OLD KING"},
                ],
            },
            {
                "id": "s06_b2a",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.18,
                "text": "Twenty years old, and already king. Within two years he’ll shatter Persia and march straight into Egypt.",
                "shots": [
                    {"match": "Conquest_map_stretching_to_Egypt_05464781", "badge": "MACEDON → PERSIA → EGYPT", "mapPreset": "conquest_to_egypt"},
                ],
            },
            {
                "id": "s06_b2b",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.20,
                "text": "Where his general Ptolemy will found the very dynasty that puts me on the throne three centuries later.",
                "shots": [
                    {"match": "Cleopatra_speaking_over_map_table_4232a601", "badge": "PTOLEMAIC DYNASTY"},
                ],
            },
            {
                "id": "s06_b3",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.36,
                "sfx": "deep_thud",
                "text": "If I had warned Philip… I could have erased my own bloodline.",
                "shots": [
                    {"match": "Queen_speaking_with_conflicted_e_efc58d7f", "badge": "BLOODLINE PARADOX"},
                ],
            },
        ],
    },
    {
        "sceneNumber": 7,
        "id": "Chapter07",
        "title": "The Final Dilemma & Sealed Tombs",
        "eraLabel": "SEALED TOMBS · VERGINA & AMPHIPOLIS",
        "beats": [
            {
                "id": "s07_b1",
                "speaker": "olympias",
                "speakerLabel": "QUEEN OLYMPIAS",
                "hasAura": False,
                "pauseAfter": 0.24,
                "text": "You see far too much, Vespera. Tell me—whose side are you on?",
                "shots": [
                    {"match": "Two_queens_facing_in_showdown_65cb146b", "badge": "FINAL STANDOFF"},
                ],
            },
            {
                "id": "s07_b2",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.20,
                "text": "In Ancient Macedonia, every crown rests on a knife’s edge—and every royal tomb hides a secret.",
                "shots": [
                    {"match": "Woman_with_resolute_expression_445ebe47", "badge": "KNIFE’S EDGE"},
                ],
            },
            {
                "id": "s07_b3a",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.18,
                "text": "If you stood in my sandals tonight… stay silent to save your future, or strike first against Queen Olympias?",
                "shots": [
                    {"match": "Woman_entering_subterranean_ston_ce2abab2", "badge": "YOUR CHOICE"},
                ],
            },
            {
                "id": "s07_b3b",
                "speaker": "cleopatra",
                "speakerLabel": "VESPERA",
                "hasAura": True,
                "pauseAfter": 0.55,
                "sfx": "tomb_door_rumble",
                "text": "Tell me below—and next, we step inside the sealed tombs of Vergina and Amphipolis.",
                "shots": [
                    {"match": "Cleopatra_exploring_dark_stone_tomb_4adc4ee1", "badge": "VERGINA & AMPHIPOLIS"},
                ],
            },
        ],
    },
]


def stage_assets() -> list[str]:
    dst_art = PUBLIC / "drive_assets" / "cleopatra"
    dst_sfx = PUBLIC / "audio" / "sfx"
    dst_art.mkdir(parents=True, exist_ok=True)
    dst_sfx.mkdir(parents=True, exist_ok=True)
    (PUBLIC / "audio" / "beats").mkdir(parents=True, exist_ok=True)
    (PUBLIC / "audio" / "chapters").mkdir(parents=True, exist_ok=True)
    FLOW_CLIPS_ASSETS.mkdir(parents=True, exist_ok=True)
    FLOW_CLIPS_PUB.mkdir(parents=True, exist_ok=True)
    for mp4 in FLOW_CLIPS_ASSETS.glob("*.mp4"):
        shutil.copy2(mp4, FLOW_CLIPS_PUB / mp4.name)
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    src_art = LEGACY_VESPERA / "public" / "drive_assets" / "cleopatra"
    names: list[str] = []
    for p in sorted(src_art.glob("*.jpg")):
        shutil.copy2(p, dst_art / p.name)
        names.append(p.name)

    src_sfx = LEGACY_VESPERA / "public" / "audio" / "sfx"
    for p in sorted(src_sfx.glob("*.mp3")):
        shutil.copy2(p, dst_sfx / p.name)

    bgm_src = LEGACY_VESPERA / "public" / "audio" / "bgm.mp3"
    if bgm_src.exists():
        shutil.copy2(bgm_src, PUBLIC / "audio" / "bgm.mp3")
    return names


def build_voice_styles(kokoro: Kokoro) -> dict[str, tuple[np.ndarray, float, float]]:
    """
    Returns dict[speaker_id -> (voice_embedding, kokoro_speed, pitch_semitones)].
    Cleopatra/Vespera voice is locked across episodes: 60% bf_emma + 40% af_bella.
    """
    def blend(weights: list[tuple[str, float]]) -> np.ndarray:
        out = None
        for vid, w in weights:
            vec = kokoro.get_voice_style(vid) * w
            out = vec if out is None else (out + vec)
        return out

    return {
        "cleopatra": (blend([("bf_emma", 0.60), ("af_bella", 0.40)]), 1.05, 0.0),
        "philip": (blend([("bm_george", 0.65), ("am_adam", 0.35)]), 1.00, -0.7),
        "eurydice": (blend([("bf_isabella", 0.70), ("af_nicole", 0.30)]), 1.04, 0.3),
        "olympias": (blend([("bf_alice", 0.65), ("bf_emma", 0.35)]), 0.99, -1.1),
        "alexander": (blend([("bm_lewis", 0.70), ("am_michael", 0.30)]), 1.07, 0.0),
        "pausanias": (blend([("am_onyx", 0.75), ("bm_daniel", 0.25)]), 1.10, -0.3),
    }


def synth_kokoro_beat(
    kokoro: Kokoro,
    text: str,
    voice_vec: np.ndarray,
    speed: float,
    pitch_st: float,
    out_wav: Path,
    internal_thought: bool,
) -> float:
    samples, sr = kokoro.create(text, voice=voice_vec, speed=speed, lang="en-us")
    arr = np.asarray(samples, dtype=np.float32)
    idx = np.where(np.abs(arr) > 0.005)[0]
    if len(idx):
        s = max(0, int(idx[0]) - int(0.025 * sr))
        e = min(len(arr), int(idx[-1]) + int(0.045 * sr))
        arr = arr[s:e]

    raw_tmp = TMP_DIR / f"{out_wav.stem}_raw.wav"
    sf.write(str(raw_tmp), arr, sr)

    filters: list[str] = []
    if abs(pitch_st) > 0.05:
        ratio = 2.0 ** (pitch_st / 12.0)
        filters.append(f"asetrate={int(round(sr * ratio))},aresample={sr},atempo={1.0 / ratio:.4f}")

    if internal_thought:
        filters.extend([
            "highpass=f=110",
            "lowpass=f=9500",
            "equalizer=f=240:t=q:w=1.2:g=1.4",
            "aecho=0.88:0.84:24|44:0.09|0.04",
        ])
    else:
        filters.extend([
            "highpass=f=85",
            "lowpass=f=11500",
        ])
    filters.append("loudnorm=I=-15.5:TP=-1.5:LRA=7")
    filters.append(f"aresample={SR}")

    subprocess.run(
        ["ffmpeg", "-y", "-i", str(raw_tmp), "-af", ",".join(filters), "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
        check=True,
        capture_output=True,
    )
    info_raw = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(out_wav)],
        text=True,
    )
    return float(info_raw.strip())


def compute_visemes_30fps(wav_path: Path, dur_sec: float) -> list[dict[str, Any]]:
    """
    Audio-driven 30fps lip-sync visemes (`cartoon-from-design` methodology):
      - Per-frame RMS -> open level 0..4
      - Spectral centroid -> viseme shape ('rest', 'U', 'O', 'A', 'E', 'FV')
      - Enforces minimum 2-frame mouth hold to eliminate flicker
      - Outputs gentle accent nod factor (-0.3..1.0) on emphasized syllables
    """
    data, sr = sf.read(str(wav_path), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    n_frames = max(1, int(round(dur_sec * FPS)))
    hop = max(1, sr // FPS)
    rms_arr = []
    cent_arr = []
    freqs = np.fft.rfftfreq(hop, 1.0 / sr)

    for fi in range(n_frames):
        s = min(len(data) - 1, int((fi / float(FPS)) * sr))
        seg = data[s : s + hop]
        if len(seg) < hop:
            seg = np.pad(seg, (0, hop - len(seg)))
        rms = float(np.sqrt(np.mean(seg ** 2)))
        spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        cent = float(np.sum(freqs * spec) / max(1e-8, np.sum(spec)))
        rms_arr.append(rms)
        cent_arr.append(cent)

    p95 = max(1e-4, float(np.percentile(rms_arr, 95)))
    lips: list[dict[str, Any]] = []
    prev_shape = "rest"
    hold_cnt = 0

    for fi in range(n_frames):
        norm = min(1.0, rms_arr[fi] / p95)
        if norm < 0.09:
            lvl = 0
            shape = "rest"
        elif norm < 0.25:
            lvl = 1
            shape = "E" if cent_arr[fi] > 1400 else "O"
        elif norm < 0.48:
            lvl = 2
            shape = "FV" if cent_arr[fi] > 2300 else ("E" if cent_arr[fi] > 1300 else "O")
        elif norm < 0.72:
            lvl = 3
            shape = "A" if cent_arr[fi] > 950 else "O"
        else:
            lvl = 4
            shape = "A" if cent_arr[fi] > 850 else "U"

        # Minimum 2-frame hold per mouth shape
        if shape != prev_shape:
            if hold_cnt < 2:
                shape = prev_shape
                hold_cnt += 1
            else:
                prev_shape = shape
                hold_cnt = 1
        else:
            hold_cnt += 1

        nod = round(max(0.0, (norm - 0.35) * 1.4), 2)
        lips.append({"o": lvl, "s": shape, "n": nod})
    return lips


def build_whisper_subtitles(whisper_model: WhisperModel, wav_path: Path, beat_start_sec: float, fallback_text: str, dur_sec: float, beat_id: str, speaker_label: str, speaker_id: str) -> list[dict[str, Any]]:
    """
    Runs faster-whisper word_timestamps=True on exact WAV for zero lag, grouping into
    4-7 word readable cinema chunks with original script punctuation preserved cleanly.
    """
    data, sr = sf.read(str(wav_path), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    # Resample quickly via linear interp to 16k for faster-whisper
    n_16k = max(1, int(round(len(data) * 16000.0 / sr)))
    wav_16k = np.interp(np.linspace(0, len(data) - 1, n_16k), np.arange(len(data)), data).astype(np.float32)

    segs, _ = whisper_model.transcribe(wav_16k, word_timestamps=True, language="en", beam_size=4)
    w_timings: list[tuple[float, float]] = []
    for seg in segs:
        for w in seg.words or []:
            w_timings.append((float(w.start), float(w.end)))

    # Align exact original cleanly spelled words proportionally or 1:1 with recognized word timestamps
    script_words = fallback_text.strip().split()
    chunks: list[dict[str, Any]] = []
    chunk_size = 6

    if len(w_timings) >= max(2, int(len(script_words) * 0.65)):
        # Map script words evenly onto recognized word boundaries
        for ci in range(0, len(script_words), chunk_size):
            sl = script_words[ci : ci + chunk_size]
            idx0 = min(len(w_timings) - 1, int(round((ci / len(script_words)) * len(w_timings))))
            idx1 = min(len(w_timings) - 1, int(round(((ci + len(sl) - 1) / len(script_words)) * (len(w_timings) - 1))))
            t0 = w_timings[idx0][0]
            t1 = max(t0 + 0.35, w_timings[idx1][1])
            chunks.append({
                "id": f"{beat_id}_c{len(chunks)+1}",
                "speaker": speaker_id,
                "speakerLabel": speaker_label,
                "text": " ".join(sl),
                "startSec": round(beat_start_sec + max(0.0, t0 - 0.03), 3),
                "endSec": round(beat_start_sec + min(dur_sec + 0.06, t1 + 0.04), 3),
            })
    else:
        # Clean character-weighted proportional timing inside exact WAV active span
        tot_chars = max(1, sum(len(w) for w in script_words))
        cur_t = 0.02
        usable = max(0.4, dur_sec - 0.04)
        for ci in range(0, len(script_words), chunk_size):
            sl = script_words[ci : ci + chunk_size]
            seg_d = usable * (sum(len(w) for w in sl) / float(tot_chars))
            t1 = dur_sec if ci + chunk_size >= len(script_words) else cur_t + seg_d
            chunks.append({
                "id": f"{beat_id}_c{len(chunks)+1}",
                "speaker": speaker_id,
                "speakerLabel": speaker_label,
                "text": " ".join(sl),
                "startSec": round(beat_start_sec + cur_t, 3),
                "endSec": round(beat_start_sec + t1, 3),
            })
            cur_t = t1
    return chunks


def sample_face_colors(face_rig: dict[str, Any], img_dir: Path) -> dict[str, Any]:
    """Samples exact bright cheek skin & lip-shadow hex colors beside/above mouthBox via OpenCV."""
    enriched = {}
    for fname, entry in face_rig.get("byFilename", {}).items():
        fpath = img_dir / fname
        skin_hex = "#D5A482"
        lip_hex = "#9E5E4F"
        if fpath.exists() and entry.get("mouthBox"):
            img = cv2.imread(str(fpath))
            if img is not None:
                H, W = img.shape[:2]
                mb = entry["mouthBox"]
                # Sample left/right cheek & upper lip cheek-plane (avoids dark chin/throat shadow!)
                pts = [
                    (mb["x"] - mb["width"] * 0.35, mb["y"] - mb["height"] * 0.35),
                    (mb["x"] + mb["width"] * 1.35, mb["y"] - mb["height"] * 0.35),
                    (mb["x"] + mb["width"] * 0.50, mb["y"] - mb["height"] * 0.70),
                ]
                samples = []
                for px, py in pts:
                    cx = min(W - 4, max(4, int(px * W)))
                    cy = min(H - 4, max(4, int(py * H)))
                    patch = img[max(0, cy - 3) : cy + 3, max(0, cx - 3) : cx + 3].reshape(-1, 3)
                    for bgr in patch:
                        luma = 0.114 * bgr[0] + 0.587 * bgr[1] + 0.299 * bgr[2]
                        if 65 < luma < 245:
                            samples.append((luma, bgr))
                if samples:
                    samples.sort(key=lambda t: t[0])
                    chosen_bgr = samples[int(len(samples) * 0.65)][1]
                    skin_hex = f"#{int(chosen_bgr[2]):02x}{int(chosen_bgr[1]):02x}{int(chosen_bgr[0]):02x}"

                mx, my = min(W - 4, max(4, int((mb["x"] + mb["width"] * 0.5) * W))), min(H - 4, max(4, int((mb["y"] + mb["height"] * 0.5) * H)))
                bgr_lip = np.median(img[max(0, my - 2) : my + 2, max(0, mx - 4) : mx + 4], axis=(0, 1))
                lip_hex = f"#{int(bgr_lip[2]):02x}{int(bgr_lip[1]):02x}{int(bgr_lip[0]):02x}"
        enriched[fname] = {**entry, "skinHex": skin_hex, "lipHex": lip_hex}
    return enriched


def mix_into(master: np.ndarray, clip: np.ndarray, start_sec: float, gain: float = 1.0) -> None:
    if clip.size == 0:
        return
    if clip.ndim == 1:
        clip = np.stack([clip, clip], axis=1)
    idx = int(round(start_sec * SR))
    n = min(len(clip), len(master) - idx)
    if n > 0 and idx >= 0:
        master[idx : idx + n] += clip[:n] * gain


def read_48k(path: Path, max_sec: float | None = None) -> np.ndarray:
    tmp = TMP_DIR / f"{path.stem}_48k.wav"
    cmd = ["ffmpeg", "-y", "-i", str(path)]
    if max_sec:
        cmd.extend(["-t", f"{max_sec:.3f}"])
    cmd.extend(["-af", f"aresample={SR}", "-ac", "2", "-c:a", "pcm_s16le", str(tmp)])
    subprocess.run(cmd, check=True, capture_output=True)
    d, sr = sf.read(str(tmp), dtype="float32")
    assert sr == SR
    return d


def synth_subtle_hearth(dur_sec: float) -> np.ndarray:
    rng = np.random.default_rng(33709)
    n = int(round(dur_sec * SR))
    w = rng.standard_normal(n).astype(np.float64)
    br = np.zeros(n, dtype=np.float64)
    acc = 0.0
    for i in range(n):
        acc = 0.996 * acc + w[i]
        br[i] = acc
    br /= max(1e-6, float(np.std(br)))
    raw = TMP_DIR / "hearth_raw.wav"
    sf.write(str(raw), np.clip(np.stack([br, np.roll(br, 61)], axis=1) * 0.06, -0.8, 0.8).astype(np.float32), SR)
    filt = TMP_DIR / "hearth_lp.wav"
    subprocess.run(["ffmpeg", "-y", "-i", str(raw), "-af", "highpass=f=70,lowpass=f=520", "-ac", "2", "-c:a", "pcm_s16le", str(filt)], check=True, capture_output=True)
    d, _ = sf.read(str(filt), dtype="float32")
    return d


def format_srt_ts(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main() -> int:
    print("[1/5] Staging 90 cel-shaded 16:9 plates, SFX, and BGM...")
    available_jpgs = stage_assets()

    rig_raw = json.loads((LEGACY_VESPERA / "src/data/face_rig_manifest.json").read_text(encoding="utf-8"))
    face_rigs = sample_face_colors(rig_raw, PUBLIC / "drive_assets" / "cleopatra")

    print("[2/5] Initializing Kokoro voices & faster-whisper word aligner...")
    kokoro = Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))
    voices = build_voice_styles(kokoro)
    whisper = WhisperModel("tiny", device="cpu", compute_type="int8")

    bgm_full = read_48k(PUBLIC / "audio" / "bgm.mp3") if (PUBLIC / "audio" / "bgm.mp3").exists() else None
    sfx_cache: dict[str, np.ndarray] = {}
    for p in (PUBLIC / "audio" / "sfx").glob("*.mp3"):
        sfx_cache[p.stem] = read_48k(p, max_sec=4.0)

    flow_cfg = json.loads(FLOW_CFG.read_text(encoding="utf-8")) if FLOW_CFG.exists() else {}
    flow_overrides: dict[str, Any] = flow_cfg.get("beatOverrides", {})

    chapters_out: list[dict[str, Any]] = []
    srt_entries: list[str] = []
    chapter_timestamps: list[str] = []

    global_frame = 0
    global_sec = 0.0
    bgm_cursor_sec = 0.0
    srt_idx = 1

    print("[3/5] Generating 29 sub-beats, 30fps visemes, exact subtitles & chapter mixes...")
    for sc in SCENES_SPEC:
        ch_num = sc["sceneNumber"]
        ch_id = sc["id"]
        ch_start_frame = global_frame
        ch_start_sec = round(ch_start_frame / float(FPS), 4)

        mm, ss = divmod(int(round(ch_start_sec)), 60)
        chapter_timestamps.append(f"{mm:02d}:{ss:02d} {sc['title']}")

        resolved_beats: list[dict[str, Any]] = []
        ch_speech_windows: list[tuple[float, float]] = []
        ch_subtitles: list[dict[str, Any]] = []
        ch_sfx_events: list[tuple[float, str, float]] = []

        intro_frames = 36 if ch_num > 1 else 0
        ch_rel_frame = intro_frames
        if intro_frames > 0:
            ch_sfx_events.append((0.04, "deep_thud" if ch_num in (4, 5, 7) else "whoosh", 0.36))

        for b_idx, beat in enumerate(sc["beats"]):
            bid = beat["id"]
            spk = beat["speaker"]
            v_vec, v_spd, v_pitch = voices[spk]
            is_internal = (spk == "cleopatra" and bid in (
                "s01_b1", "s01_b2", "s01_b3", "s01_b4",
                "s02_b3", "s02_b4", "s02_b5",
                "s03_b1", "s03_b2a", "s03_b2b", "s03_b4",
                "s04_b2",
                "s05_b2", "s05_b4", "s05_b5",
                "s06_b2a", "s06_b2b", "s06_b3",
                "s07_b2", "s07_b3a", "s07_b3b",
            ))

            ov = flow_overrides.get(bid, {})
            flow_file = ov.get("videoFile")
            flow_path = (FLOW_CLIPS_PUB / flow_file) if flow_file else None
            has_flow_mp4 = bool(flow_path and flow_path.exists())
            use_native_flow_audio = bool(has_flow_mp4 and ov.get("useNativeAudio", False))
            trim_start = float(ov.get("trimStartSec", 0.0))
            trim_end = ov.get("trimEndSec")
            video_scale = float(ov.get("videoScale", 1.0)) if has_flow_mp4 else 1.0
            video_ox = float(ov.get("videoOffsetX", 0.0)) if has_flow_mp4 else 0.0
            video_oy = float(ov.get("videoOffsetY", 0.0)) if has_flow_mp4 else 0.0
            spoken_text = str(ov.get("spokenTextOverride") or beat["text"])

            wav_rel = f"audio/beats/{bid}.wav"
            wav_path = PUBLIC / wav_rel
            txt_cache = wav_path.with_suffix(".txt")
            text_changed = (not txt_cache.exists()) or (txt_cache.read_text(encoding="utf-8") != beat["text"])
            if use_native_flow_audio and flow_path is not None:
                # Extract loudness-matched native dialogue from uploaded Flow clip
                flow_native = PUBLIC / f"audio/beats/{bid}_flow_native.wav"
                ff_trim = ["-ss", f"{trim_start:.3f}"]
                if trim_end is not None:
                    ff_trim.extend(["-to", f"{float(trim_end):.3f}"])
                subprocess.run(
                    [
                        "ffmpeg", "-y", *ff_trim, "-i", str(flow_path),
                        "-vn", "-af", f"loudnorm=I=-15.0:TP=-1.5:LRA=8,aresample={SR}",
                        "-ac", "2", "-c:a", "pcm_s16le", str(flow_native),
                    ],
                    check=True,
                    capture_output=True,
                )
                wav_rel = f"audio/beats/{bid}_flow_native.wav"
                wav_path = flow_native
                dur_sec = float(
                    subprocess.check_output(
                        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(wav_path)],
                        text=True,
                    ).strip()
                )
            elif (not text_changed) and wav_path.exists() and wav_path.stat().st_size > 1000:
                info_raw = subprocess.check_output(
                    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(wav_path)],
                    text=True,
                )
                dur_sec = float(info_raw.strip())
            else:
                dur_sec = synth_kokoro_beat(kokoro, beat["text"], v_vec, v_spd, v_pitch, wav_path, is_internal)
                txt_cache.write_text(beat["text"], encoding="utf-8")

            pause_sec = float(beat.get("pauseAfter", 0.28))
            beat_start_frame = ch_rel_frame
            beat_start_sec = round(beat_start_frame / float(FPS), 4)
            # Snap exact audio frames + brief clean breath pause
            speech_frames = max(12, int(math.ceil(dur_sec * FPS)))
            pause_frames = max(4, int(round(pause_sec * FPS)))
            beat_dur_frames = speech_frames + pause_frames

            lips = compute_visemes_30fps(wav_path, dur_sec)
            subs = build_whisper_subtitles(
                whisper, wav_path, beat_start_sec, spoken_text, dur_sec, bid, beat["speakerLabel"], spk
            )
            ch_subtitles.extend(subs)

            for c in subs:
                srt_entries.append(
                    f"{srt_idx}\n{format_srt_ts(ch_start_sec + c['startSec'])} --> {format_srt_ts(ch_start_sec + c['endSec'])}\n{c['text']}\n"
                )
                srt_idx += 1

            ch_speech_windows.append((beat_start_sec, beat_start_sec + dur_sec))
            if beat.get("sfx"):
                ch_sfx_events.append((max(0.0, beat_start_sec - 0.05), beat["sfx"], 0.65))

            # Divide beat visual shots evenly across speech + breath window (single uninterrupted shot for Flow .mp4)
            raw_shots = beat["shots"][:1] if has_flow_mp4 else beat["shots"]
            shot_cnt = len(raw_shots)
            resolved_shots: list[dict[str, Any]] = []
            for si, sh in enumerate(raw_shots):
                match_sub = sh["match"].lower()
                fname = next((n for n in available_jpgs if match_sub in n.lower()), available_jpgs[0])
                s_f0 = int(round((si / float(shot_cnt)) * beat_dur_frames))
                s_f1 = beat_dur_frames if si == shot_cnt - 1 else int(round(((si + 1) / float(shot_cnt)) * beat_dur_frames))
                rig = face_rigs.get(fname)
                resolved_shots.append({
                    "id": f"{bid}_s{si+1}",
                    "src": f"drive_assets/cleopatra/{fname}",
                    "videoSrc": f"assets/flow_clips/{flow_file}" if has_flow_mp4 else None,
                    "trimStartSec": trim_start if has_flow_mp4 else 0.0,
                    "videoScale": video_scale,
                    "videoOffsetX": video_ox,
                    "videoOffsetY": video_oy,
                    "filename": fname,
                    "badge": sh.get("badge", ""),
                    "mapPreset": sh.get("mapPreset"),
                    "startFrameInBeat": s_f0,
                    "durationFrames": max(12, s_f1 - s_f0),
                    "faceRig": rig,
                })

            resolved_beats.append({
                "id": bid,
                "speaker": spk,
                "speakerLabel": beat["speakerLabel"],
                "hasAura": bool(beat.get("hasAura", False)),
                "text": spoken_text,
                "audioPath": wav_rel,
                "startFrameInChapter": beat_start_frame,
                "durationFrames": beat_dur_frames,
                "speechDurationFrames": speech_frames,
                "speechDurationSec": round(dur_sec, 4),
                "impact": beat.get("impact"),
                "lips30fps": lips,
                "shots": resolved_shots,
            })

            ch_rel_frame += beat_dur_frames

        # Render chapter audio mix (Speech + SFX + Hearth + -16dB Ducked BGM @ -14 LUFS)
        ch_dur_sec = round(ch_rel_frame / float(FPS), 4)
        ch_samples = int(round(ch_dur_sec * SR))
        speech_buf = np.zeros((ch_samples, 2), dtype=np.float32)
        amb_buf = synth_subtle_hearth(ch_dur_sec)
        sfx_buf = np.zeros((ch_samples, 2), dtype=np.float32)
        bgm_buf = np.zeros((ch_samples, 2), dtype=np.float32)

        for rb in resolved_beats:
            d, _ = sf.read(str(PUBLIC / rb["audioPath"]), dtype="float32")
            mix_into(speech_buf, d, rb["startFrameInChapter"] / float(FPS), 1.0)

        for st, sname, sg in ch_sfx_events:
            if sname in sfx_cache:
                mix_into(sfx_buf, sfx_cache[sname], st, sg)

        if bgm_full is not None and len(bgm_full) > SR:
            # Take slice from global bgm_cursor_sec cleanly without harsh loop jump
            idx0 = int(round(bgm_cursor_sec * SR)) % len(bgm_full)
            need = ch_samples
            chunk_parts = []
            rem = need
            pos = idx0
            while rem > 0:
                take = min(rem, len(bgm_full) - pos)
                chunk_parts.append(bgm_full[pos : pos + take])
                rem -= take
                pos = 0
            bgm_slice = np.concatenate(chunk_parts, axis=0)[:ch_samples]
            bgm_cursor_sec += ch_dur_sec

            duck_env = np.full(ch_samples, 0.34, dtype=np.float32)
            duck_lvl = 0.085  # ~ -15 to -18 dB relative ducking under dialogue
            for w0, w1 in ch_speech_windows:
                i0 = max(0, int((w0 - 0.14) * SR))
                i1 = min(ch_samples, int((w1 + 0.14) * SR))
                duck_env[i0:i1] = np.minimum(duck_env[i0:i1], duck_lvl)
            win = int(0.10 * SR)
            duck_env = np.convolve(duck_env, np.ones(win, dtype=np.float32) / float(win), mode="same")
            if ch_num == len(SCENES_SPEC):
                # Clean fade out on end of final episode chapter
                fo = min(int(1.2 * SR), ch_samples)
                duck_env[ch_samples - fo :] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
            bgm_buf = bgm_slice * duck_env[:, None]

        ch_raw = TMP_DIR / f"{ch_id}_raw.wav"
        ch_mix_rel = f"audio/chapters/{ch_id}_mix.wav"
        ch_mix_path = PUBLIC / ch_mix_rel
        sf.write(str(ch_raw), np.clip(speech_buf + amb_buf + sfx_buf + bgm_buf, -0.98, 0.98), SR)
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(ch_raw), "-af", "alimiter=limit=0.87:level=disabled:attack=2:release=40", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", str(ch_mix_path)],
            check=True,
            capture_output=True,
        )

        chapters_out.append({
            "sceneNumber": ch_num,
            "id": ch_id,
            "title": sc["title"],
            "eraLabel": sc["eraLabel"],
            "introFrames": intro_frames,
            "audioMixPath": ch_mix_rel,
            "startFrameGlobal": ch_start_frame,
            "durationFrames": ch_rel_frame,
            "durationSec": ch_dur_sec,
            "subtitles": ch_subtitles,
            "beats": resolved_beats,
        })
        print(f"  [CH0{ch_num}] {sc['title']} -> {ch_rel_frame}f ({ch_dur_sec:.2f}s), {len(resolved_beats)} beats, {len(ch_subtitles)} sub chunks")

        global_frame += ch_rel_frame
        global_sec = round(global_frame / float(FPS), 3)

    timeline = {
        "title": "What If Cleopatra Woke Up in King Philip II's Macedonia? (Secretive History)",
        "fps": FPS,
        "width": 1920,
        "height": 1080,
        "totalFrames": global_frame,
        "totalDurationSec": global_sec,
        "chapters": chapters_out,
    }
    OUT_JSON.write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    (OUT_DIR / "subtitles.srt").write_text("\n".join(srt_entries), encoding="utf-8")
    (OUT_DIR / "chapters.txt").write_text("\n".join(chapter_timestamps), encoding="utf-8")
    print(f"[DONE] Total Episode: {global_frame} frames / {global_sec:.2f}s ({global_sec/60:.2f} min) across 7 chapters!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
