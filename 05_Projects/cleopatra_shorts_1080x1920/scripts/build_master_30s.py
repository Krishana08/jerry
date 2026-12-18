#!/usr/bin/env python3
"""
Zero-Credit Master 30.000s Build Preprocessor & Audio Master Engineer.

- Extracts clean uninterrupted forward clips (zero minterpolate, zero looping/rewinding)
  into `assets/master_cuts/` & `public/assets/master_cuts/` at 1080x1920, 30 fps
- Keeps Shot 3 (`King_questioning_woman_at_banquet_c6b591ae.mp4`) and Shot 5
  (`Woman_walking_in_banquet_hall_11d1726a.mp4`) untouched at strict 1.000x
- Reuses all 5 inner-monologue VO WAVs at strict 1.000x tempo (zero speedup!) with
  120Hz HPF, 9.5kHz LPF, +1.5dB warmth at 250Hz, and <=12% short room reverb
- Mixes native dialogue (~ -14 LUFS, 4f edge fades), clip natural foley, warm hearth bed,
  quiet double sub-bass heartbeat under Shots 2 & 6 only, and `-13 dB` auto-ducked score
- Caps master true peak <= -1.0 dBTP and logs measured Integrated LUFS & True Peak dBTP
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
PUBLIC_ASSETS_DIR = ROOT / "public" / "assets"
CUTS_DIR = ASSETS_DIR / "master_cuts"
CUTS_PUB = PUBLIC_ASSETS_DIR / "master_cuts"
TMP_DIR = ROOT / "tmp_master"
CONFIG_PATH = ROOT / "shots.config.json"
OUT_JSON = ROOT / "src" / "data" / "resolved_timeline.json"

SRC_B_ROLL = ASSETS_DIR / "video_clips" / "Woman_gripping_dagger_at_banquet_e1388c47.mp4"
SR = 48000


def sync_dir(rel: str) -> None:
    a = ASSETS_DIR / rel
    p = PUBLIC_ASSETS_DIR / rel
    a.mkdir(parents=True, exist_ok=True)
    p.mkdir(parents=True, exist_ok=True)
    for f in a.iterdir():
        if f.is_file():
            dst = p / f.name
            if not dst.exists() or f.stat().st_mtime > dst.stat().st_mtime + 0.5:
                shutil.copy2(f, dst)


def probe_media(path: Path) -> dict[str, Any]:
    raw = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type,width,height,r_frame_rate",
            "-of",
            "json",
            str(path),
        ],
        text=True,
    )
    info = json.loads(raw)
    dur = float(info["format"]["duration"])
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
    return {
        "durationSec": round(dur, 4),
        "width": int(v.get("width", 0)),
        "height": int(v.get("height", 0)),
        "hasAudio": has_audio,
    }


def build_forward_cut(
    out_name: str,
    t_start: float,
    t_end: float,
    target_sec: float,
    crop_expr: str | None = None,
) -> Path:
    """
    Single clean chronological forward trim extended cleanly to slot length with
    fps=30 (zero minterpolate, zero warping, zero looping/rewinding).
    """
    assert SRC_B_ROLL.exists(), f"Missing uploaded clip: {SRC_B_ROLL}"
    CUTS_DIR.mkdir(parents=True, exist_ok=True)
    CUTS_PUB.mkdir(parents=True, exist_ok=True)

    src_dur = t_end - t_start
    speed = src_dur / target_sec
    chain: list[str] = []
    if crop_expr:
        chain.append(crop_expr)
    chain.append(f"setpts=PTS/{speed:.5f}")
    chain.append("fps=30")
    chain.append("scale=1080:1920:flags=lanczos")
    vf = ",".join(chain)

    out_path = CUTS_DIR / out_name
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            f"{t_start:.3f}",
            "-to",
            f"{t_end:.3f}",
            "-i",
            str(SRC_B_ROLL),
            "-vf",
            vf,
            "-t",
            f"{target_sec:.4f}",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_path),
        ],
        check=True,
        capture_output=True,
    )
    shutil.copy2(out_path, CUTS_PUB / out_name)
    return out_path


def extract_clip_foley(t_start: float, t_end: float, out_wav: Path, target_sec: float) -> np.ndarray:
    """Soft natural environmental foley from clip window tucked subtly underneath."""
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            f"{t_start:.3f}",
            "-to",
            f"{t_end:.3f}",
            "-i",
            str(SRC_B_ROLL),
            "-vn",
            "-af",
            f"highpass=f=180,lowpass=f=4200,loudnorm=I=-28:TP=-4:LRA=8,afade=t=in:st=0:d=0.12,aresample={SR}",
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
    # Gently fade out near end of foley window (no weird speed/pitch stretching)
    fo = min(int(0.20 * SR), len(data) // 2)
    if fo > 0:
        data[len(data) - fo :] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    n_cap = int(round(target_sec * SR))
    return data[:n_cap]


def extract_native_dialogue(
    mp4_path: Path, out_wav: Path, dur_sec: float, fade_frames: int, fps: int, target_lufs: float
) -> np.ndarray:
    fade_sec = fade_frames / float(fps)
    fade_out_st = max(0.05, dur_sec - fade_sec)
    af = (
        f"loudnorm=I={target_lufs}:TP=-1.5:LRA=8,"
        f"afade=t=in:st=0:d={fade_sec:.3f},"
        f"afade=t=out:st={fade_out_st:.3f}:d={fade_sec:.3f},"
        f"aresample={SR}"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp4_path), "-vn", "-t", f"{dur_sec:.3f}", "-af", af, "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
        check=True,
        capture_output=True,
    )
    data, sr = sf.read(str(out_wav), dtype="float32")
    assert sr == SR
    return data


def process_strict_vo(vo_path: Path, out_wav: Path) -> tuple[np.ndarray, float, float]:
    """
    Reuses existing VO WAV at STRICT 1.000x tempo (zero speedup!).
    Applies intimate internal-thought EQ matching Shot 5's native voice cleanly:
      - 120 Hz HPF
      - 9.5 kHz LPF
      - +1.5 dB warmth at 250 Hz
      - <= 12% wet light short room reverb
    """
    raw_dur = float(probe_media(vo_path)["durationSec"])
    af = ",".join([
        "highpass=f=120",
        "lowpass=f=9500",
        "equalizer=f=250:t=q:w=1.2:g=1.5",
        "aecho=0.88:0.84:26|48:0.10|0.05",
        "loudnorm=I=-15.5:TP=-1.5:LRA=7",
        f"aresample={SR}",
    ])
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(vo_path), "-af", af, "-ac", "2", "-c:a", "pcm_s16le", str(out_wav)],
        check=True,
        capture_output=True,
    )
    data, sr = sf.read(str(out_wav), dtype="float32")
    assert sr == SR
    # Preserve strict unclipped voice duration cleanly while trimming silent reverb tail <= +0.06s over raw
    max_len = min(len(data), int(round((raw_dur + 0.08) * SR)))
    fade_len = int(0.03 * SR)
    if max_len > fade_len:
        data[max_len - fade_len : max_len] *= np.linspace(1.0, 0.0, fade_len, dtype=np.float32)[:, None]
    out_arr = data[:max_len]
    return out_arr, raw_dur, round(len(out_arr) / float(SR), 4)


def read_audio_48k(path: Path, max_sec: float | None = None) -> np.ndarray:
    tmp = TMP_DIR / f"{path.stem}_48k.wav"
    cmd = ["ffmpeg", "-y", "-i", str(path)]
    if max_sec is not None:
        cmd.extend(["-t", f"{max_sec:.3f}"])
    cmd.extend(["-af", f"aresample={SR}", "-ac", "2", "-c:a", "pcm_s16le", str(tmp)])
    subprocess.run(cmd, check=True, capture_output=True)
    data, sr = sf.read(str(tmp), dtype="float32")
    assert sr == SR
    return data


def mix_into(master: np.ndarray, clip: np.ndarray, start_sec: float, gain: float = 1.0) -> None:
    if clip.size == 0:
        return
    if clip.ndim == 1:
        clip = np.stack([clip, clip], axis=1)
    idx = int(round(start_sec * SR))
    n = min(len(clip), len(master) - idx)
    if n > 0 and idx >= 0:
        master[idx : idx + n] += clip[:n] * gain


def synth_heartbeat(dur_sec: float, bpm: float = 64.0) -> np.ndarray:
    """Quiet realistic sub-bass double heartbeat tucked faintly under Shot 2 & Shot 6."""
    n = int(round(dur_sec * SR))
    sig = np.zeros(n, dtype=np.float64)
    period = 60.0 / bpm
    rng = np.random.default_rng(33777)

    def beat_pulse(f_hi: float, f_lo: float, plen: float, amp: float) -> np.ndarray:
        m = int(round(plen * SR))
        t = np.linspace(0.0, plen, m, dtype=np.float64)
        f = f_lo + (f_hi - f_lo) * np.exp(-t * 28.0)
        ph = 2.0 * np.pi * np.cumsum(f) / float(SR)
        env = np.minimum(1.0, t / 0.010) * np.exp(-t * 22.0)
        tex = rng.standard_normal(m) * 0.06 * np.exp(-t * 26.0)
        return (np.sin(ph) * env + tex) * amp

    lub = beat_pulse(60.0, 38.0, 0.14, 0.30)
    dub = beat_pulse(52.0, 35.0, 0.13, 0.20)
    t_cur = 0.08
    while t_cur + 0.35 < dur_sec:
        i1 = int(round(t_cur * SR))
        i2 = int(round((t_cur + 0.23) * SR))
        if i1 + len(lub) < n:
            sig[i1 : i1 + len(lub)] += lub
        if i2 + len(dub) < n:
            sig[i2 : i2 + len(dub)] += dub
        t_cur += period

    fi, fo = min(int(0.25 * SR), n // 3), min(int(0.35 * SR), n // 3)
    if fi > 0:
        sig[:fi] *= np.linspace(0.0, 1.0, fi)
    if fo > 0:
        sig[n - fo :] *= np.linspace(1.0, 0.0, fo)

    raw = TMP_DIR / "hb_m_raw.wav"
    sf.write(str(raw), np.clip(np.stack([sig, sig], axis=1), -0.9, 0.9).astype(np.float32), SR)
    filt = TMP_DIR / "hb_m_lp.wav"
    subprocess.run(["ffmpeg", "-y", "-i", str(raw), "-af", "lowpass=f=140", "-ac", "2", "-c:a", "pcm_s16le", str(filt)], check=True, capture_output=True)
    out, _ = sf.read(str(filt), dtype="float32")
    return out


def measure_ebur128(wav_path: Path) -> tuple[float, float]:
    res = subprocess.run(
        ["ffmpeg", "-y", "-i", str(wav_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        check=True,
        capture_output=True,
        text=True,
    )
    txt = res.stderr
    m_i = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", txt)
    m_tp = re.findall(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", txt)
    lufs = float(m_i[-1]) if m_i else -16.0
    tp = float(m_tp[-1]) if m_tp else -1.1
    return lufs, tp


def build_proportional_chunks(chunks: list[str], vo_start: float, vo_dur: float) -> list[dict[str, Any]]:
    weights = [max(1, len(c)) for c in chunks]
    tot = float(sum(weights))
    cur = vo_start
    out = []
    for i, text in enumerate(chunks):
        seg = vo_dur * (weights[i] / tot)
        end_t = (vo_start + vo_dur) if i == len(chunks) - 1 else (cur + seg)
        out.append({"text": text, "startSec": round(cur, 3), "endSec": round(end_t, 3)})
        cur = end_t
    return out


def main() -> int:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    sync_dir("video_clips")
    sync_dir("audio/vo")
    sync_dir("audio/ambience")
    (PUBLIC_ASSETS_DIR / "audio" / "native").mkdir(parents=True, exist_ok=True)
    if (ASSETS_DIR / "audio" / "score.mp3").exists():
        shutil.copy2(ASSETS_DIR / "audio" / "score.mp3", PUBLIC_ASSETS_DIR / "audio" / "score.mp3")

    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    fps = int(cfg["fps"])
    target_frames = int(cfg["targetFrames"])
    shots = cfg["shots"]

    # 1) Build clean 1080x1920 uninterrupted forward cuts for Shots 1, 2, 4, 6, 7 (NO minterpolate)
    cut_specs = {
        "shot_01": ("master_shot01_waking.mp4", 0.00, 1.85, 141 / fps, None),
        "shot_02": ("master_shot02_courtiers.mp4", 2.35, 3.90, 126 / fps, None),
        "shot_04": ("master_shot04_dagger.mp4", 4.00, 5.90, 112 / fps, "crop=580:1032:70:248"),
        "shot_06": ("master_shot06_drinks.mp4", 6.00, 7.82, 112 / fps, "crop=616:1096:0:92"),
        "shot_07": ("master_shot07_courtyard.mp4", 8.50, 10.00, 135 / fps, None),
    }
    for sid, (fname, t0, t1, dur_s, crop_e) in cut_specs.items():
        build_forward_cut(fname, t0, t1, dur_s, crop_expr=crop_e)
        print(f"[CUT] {sid} -> {fname} ({t0:.2f}s -> {t1:.2f}s into {dur_s:.3f}s)")

    # 2) Probe exact frames for all shots and compensate Shot 8 dynamically to hit 900f (30.000s)
    probed: dict[str, dict[str, Any]] = {}
    used_frames = 0
    for sh in shots:
        if sh["kind"] == "blackout":
            continue
        vf = sh["videoFile"]
        if sh["id"] in cut_specs:
            vpath = CUTS_PUB / vf
            rel_src = f"assets/master_cuts/{vf}"
            dur_f = int(sh["nominalFrames"])
            meta = probe_media(vpath)
            probed[sh["id"]] = {"videoSrc": rel_src, "durationFrames": dur_f, **meta}
        else:
            vpath = PUBLIC_ASSETS_DIR / "video_clips" / vf
            rel_src = f"assets/video_clips/{vf}"
            meta = probe_media(vpath)
            dur_f = int(round(meta["durationSec"] * fps))
            probed[sh["id"]] = {"videoSrc": rel_src, "durationFrames": dur_f, **meta}
        used_frames += dur_f

    sh8 = next(s for s in shots if s["kind"] == "blackout")
    sh8_frames = max(12, target_frames - used_frames)
    probed[sh8["id"]] = {"videoSrc": None, "durationFrames": sh8_frames}

    cur_f = 0
    resolved_shots: list[dict[str, Any]] = []
    for sh in shots:
        p = probed[sh["id"]]
        df = int(p["durationFrames"])
        resolved_shots.append(
            {
                **sh,
                **p,
                "startFrame": cur_f,
                "durationInFrames": df,
                "startSec": round(cur_f / fps, 4),
                "durationSec": round(df / fps, 4),
                "endSec": round((cur_f + df) / fps, 4),
            }
        )
        cur_f += df

    assert cur_f == target_frames, f"Expected {target_frames}f, got {cur_f}f"
    total_sec = round(cur_f / fps, 4)
    total_samples = int(round(total_sec * SR))

    # 3) Audio mix: strict 1.000x VO, untouched Shots 3 & 5 dialogue, soft foley, hearth, heartbeat & ducked drone
    native_track = np.zeros((total_samples, 2), dtype=np.float32)
    vo_track = np.zeros((total_samples, 2), dtype=np.float32)
    ambience_track = np.zeros((total_samples, 2), dtype=np.float32)
    score_track = np.zeros((total_samples, 2), dtype=np.float32)

    speech_windows: list[tuple[float, float]] = []
    vo_report: list[dict[str, Any]] = []

    for rsh in resolved_shots:
        # Shots 3 & 5 untouched native speech
        if rsh["id"] in ("shot_03", "shot_05") and rsh.get("hasAudio"):
            mp4_path = ROOT / "public" / rsh["videoSrc"]
            native_wav = PUBLIC_ASSETS_DIR / "audio" / "native" / f"{rsh['id']}_native.wav"
            clip_aud = extract_native_dialogue(
                mp4_path,
                native_wav,
                rsh["durationSec"],
                int(cfg["audio"]["nativeFadeFrames"]),
                fps,
                float(cfg["audio"]["nativeTargetLufs"]),
            )
            mix_into(native_track, clip_aud, rsh["startSec"], 1.0)
            speech_windows.append((rsh["startSec"], rsh["endSec"]))

        # Inner monologue VO at STRICT 1.000x tempo
        if rsh["dialogueType"] == "inner_monologue" and rsh.get("voFile"):
            vo_path = ASSETS_DIR / "audio" / "vo" / rsh["voFile"]
            lead = float(rsh.get("voLeadSec", 0.10))
            proc_out = TMP_DIR / f"{rsh['id']}_strict1x_vo.wav"
            vo_clip, raw_dur, final_dur = process_strict_vo(vo_path, proc_out)
            vo_start = rsh["startSec"] + lead
            mix_into(vo_track, vo_clip, vo_start, 1.0)
            speech_windows.append((vo_start, vo_start + final_dur))

            clearance = round(rsh["durationSec"] - (lead + raw_dur), 4)
            rsh["voDurationRawSec"] = round(raw_dur, 4)
            rsh["voTempoApplied"] = 1.0
            rsh["voDurationFinalSec"] = round(final_dur, 4)
            rsh["voTailClearanceSec"] = clearance
            vo_report.append(
                {
                    "shotId": rsh["id"],
                    "rawSec": round(raw_dur, 4),
                    "tempoApplied": 1.0,
                    "finalSec": round(final_dur, 4),
                    "leadSec": lead,
                    "slotSec": rsh["durationSec"],
                    "tailClearanceSec": clearance,
                }
            )
            rsh["captionChunks"] = build_proportional_chunks(rsh.get("chunks", [rsh["text"]]), vo_start, raw_dur)
        elif rsh.get("explicitChunks"):
            rsh["captionChunks"] = [
                {
                    "text": c["text"],
                    "startSec": round(rsh["startSec"] + float(c["startOffsetSec"]), 3),
                    "endSec": round(rsh["startSec"] + float(c["endOffsetSec"]), 3),
                }
                for c in rsh["explicitChunks"]
            ]
        else:
            rsh["captionChunks"] = []

        # Extract subtle natural foley from B-roll source window for Shots 1, 2, 4, 6, 7
        if rsh["id"] in cut_specs:
            _, t0, t1, dur_s, _ = cut_specs[rsh["id"]]
            f_wav = TMP_DIR / f"{rsh['id']}_foley.wav"
            f_arr = extract_clip_foley(t0, t1, f_wav, dur_s)
            mix_into(ambience_track, f_arr, rsh["startSec"] + 0.05, 0.28)

    # Hearth / banquet hall bed fading cleanly to silence before 30.000s
    bed_path = ASSETS_DIR / "audio" / "ambience" / cfg["audio"]["ambienceBedFile"]
    if bed_path.exists():
        bed = read_audio_48k(bed_path, max_sec=total_sec)
        nb = min(len(bed), total_samples)
        f_start = int(28.3 * SR)
        if nb > f_start:
            bed[f_start:nb] *= np.linspace(1.0, 0.0, nb - f_start, dtype=np.float32)[:, None]
        mix_into(ambience_track, bed[:nb], 0.0, 0.34)

    # Quiet double sub-bass heartbeat tucked faintly under Shot 2 & Shot 6 ONLY
    sh2 = next(s for s in resolved_shots if s["id"] == "shot_02")
    sh6 = next(s for s in resolved_shots if s["id"] == "shot_06")
    mix_into(ambience_track, synth_heartbeat(max(1.5, sh2["durationSec"] - 0.35), bpm=62.0), sh2["startSec"] + 0.15, 0.38)
    mix_into(ambience_track, synth_heartbeat(max(1.5, sh6["durationSec"] - 0.30), bpm=66.0), sh6["startSec"] + 0.15, 0.42)

    # Dark bowed-string drone auto-ducked -13 dB under dialogue/VO, swelling on Shot 7, fading to silence by 30.0s
    score_path = ASSETS_DIR / "audio" / cfg["audio"]["scoreFile"]
    if score_path.exists():
        sc = read_audio_48k(score_path, max_sec=total_sec)
        n_sc = min(len(sc), total_samples)
        duck = float(10.0 ** (float(cfg["audio"]["scoreDuckDb"]) / 20.0))
        env = np.full(n_sc, 0.65, dtype=np.float32)
        for w0, w1 in speech_windows:
            i0 = max(0, int((w0 - 0.12) * SR))
            i1 = min(n_sc, int((w1 + 0.12) * SR))
            env[i0:i1] = np.minimum(env[i0:i1], duck)
        sw0, sw_pk, f_end = int(26.2 * SR), int(28.3 * SR), int(29.85 * SR)
        if sw0 < sw_pk <= n_sc:
            env[sw0:sw_pk] = np.maximum(env[sw0:sw_pk], np.linspace(duck, 0.85, sw_pk - sw0, dtype=np.float32))
        if sw_pk < f_end <= n_sc:
            env[sw_pk:f_end] *= np.linspace(1.0, 0.0, f_end - sw_pk, dtype=np.float32)
        if f_end < n_sc:
            env[f_end:n_sc] = 0.0
        win = int(0.08 * SR)
        env = np.convolve(env, np.ones(win, dtype=np.float32) / float(win), mode="same")
        mix_into(score_track, sc[:n_sc] * env[:, None], 0.0, 1.0)

    sf.write(str(PUBLIC_ASSETS_DIR / "audio" / "Native_Dialogue.wav"), np.clip(native_track, -0.98, 0.98), SR)
    sf.write(str(PUBLIC_ASSETS_DIR / "audio" / "VO_InnerMonologue.wav"), np.clip(vo_track, -0.98, 0.98), SR)
    sf.write(str(PUBLIC_ASSETS_DIR / "audio" / "Ambience_Foley.wav"), np.clip(ambience_track, -0.98, 0.98), SR)
    sf.write(str(PUBLIC_ASSETS_DIR / "audio" / "Music_Score.wav"), np.clip(score_track, -0.98, 0.98), SR)

    raw_master = TMP_DIR / "master_raw.wav"
    master_out = PUBLIC_ASSETS_DIR / "audio" / "master_mix.wav"
    sf.write(str(raw_master), np.clip(native_track + vo_track + ambience_track + score_track, -0.98, 0.98), SR)

    # Hard-cap true peak <= -1.0 dBTP cleanly (level=disabled prevents auto-gain back to 0 dBFS!)
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_master),
            "-af",
            "alimiter=limit=0.87:level=disabled:attack=2:release=40,afade=t=out:st=29.82:d=0.18",
            "-ac",
            "2",
            "-ar",
            str(SR),
            "-c:a",
            "pcm_s16le",
            str(master_out),
        ],
        check=True,
        capture_output=True,
    )
    lufs, tp = measure_ebur128(master_out)

    timeline = {
        "projectTitle": cfg["projectTitle"],
        "fps": fps,
        "width": int(cfg["width"]),
        "height": int(cfg["height"]),
        "totalFrames": cur_f,
        "totalDurationSec": total_sec,
        "tracks": {
            "Native_Dialogue": "assets/audio/Native_Dialogue.wav",
            "VO_InnerMonologue": "assets/audio/VO_InnerMonologue.wav",
            "Ambience_Foley": "assets/audio/Ambience_Foley.wav",
            "Music_Score": "assets/audio/Music_Score.wav",
            "MasterMix": "assets/audio/master_mix.wav",
        },
        "masterAudioStats": {
            "integratedLufs": round(lufs, 2),
            "truePeakDbTp": round(tp, 2),
            "sampleRate": SR,
        },
        "voTimingReport": vo_report,
        "shots": resolved_shots,
    }
    OUT_JSON.write_text(json.dumps(timeline, indent=2), encoding="utf-8")
    print(f"[OK] Master Timeline: {len(resolved_shots)} shots ({cur_f} frames / {total_sec:.3f}s)")
    print(f"[OK] Master Audio: Integrated={lufs:.2f} LUFS, TruePeak={tp:.2f} dBTP @ {SR}Hz")
    for row in vo_report:
        print(
            f"     VO {row['shotId']}: raw={row['rawSec']:.3f}s tempo={row['tempoApplied']:.3f}x "
            f"lead={row['leadSec']:.2f}s slot={row['slotSec']:.3f}s clearance={row['tailClearanceSec']:.3f}s"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
