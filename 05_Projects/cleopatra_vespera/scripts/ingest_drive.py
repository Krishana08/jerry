#!/usr/bin/env python3
"""
Recursive Google Drive ingestion and PDF script parser for Cleopatra / Vespera.

Reads:
  - G:\\My Drive\\Cleopatra\\cleopatra\\script cleopatra.pdf (with multi-backend fallback)
  - All .png, .jpg, .jpeg, .webp, .mp4 assets under G:\\My Drive\\Cleopatra (ignoring .zip)

Writes:
  - ./src/data/script_text.txt
  - ./src/data/movie_script.json
  - ./src/data/asset_manifest.json
  - ./public/drive_assets/... (mirrored asset files)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import zlib
from pathlib import Path
from typing import Any


DEFAULT_DRIVE_ROOT = Path(r"G:\My Drive\Cleopatra")
DEFAULT_PDF_PATH = DEFAULT_DRIVE_ROOT / "cleopatra" / "script cleopatra.pdf"
PROJECT_ROOT = Path(__file__).resolve().parent.parent

MEDIA_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".mp4"}
FPS = 30
EXPECTED_TOTAL_SECONDS = 390
EXPECTED_TOTAL_FRAMES = 11700

SCENE_TIMELINE = [
    ("scene_01", 0, 45),
    ("scene_02", 45, 100),
    ("scene_03", 100, 160),
    ("scene_04", 160, 225),
    ("scene_05", 225, 295),
    ("scene_06", 295, 355),
    ("scene_07", 355, 390),
]


def extract_pdf_text(pdf_path: Path) -> tuple[str, str]:
    """Extract text from PDF using pypdf, pdfminer.six, pdfplumber, pdftotext, or raw fallback."""
    errors: list[str] = []

    # 1. pypdf
    try:
        from pypdf import PdfReader  # type: ignore

        reader = PdfReader(str(pdf_path))
        pages = [(page.extract_text() or "") for page in reader.pages]
        text = "\n".join(pages).strip()
        if text:
            return text, "pypdf"
        errors.append("pypdf extracted empty text")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"pypdf: {exc}")

    # 2. pdfminer.six
    try:
        from pdfminer.high_level import extract_text as pdfminer_extract_text  # type: ignore

        text = (pdfminer_extract_text(str(pdf_path)) or "").strip()
        if text:
            return text, "pdfminer.six"
        errors.append("pdfminer.six extracted empty text")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"pdfminer.six: {exc}")

    # 3. pdfplumber
    try:
        import pdfplumber  # type: ignore

        with pdfplumber.open(str(pdf_path)) as pdf:
            pages = [(page.extract_text() or "") for page in pdf.pages]
        text = "\n".join(pages).strip()
        if text:
            return text, "pdfplumber"
        errors.append("pdfplumber extracted empty text")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"pdfplumber: {exc}")

    # 4. pdftotext CLI
    try:
        proc = subprocess.run(
            ["pdftotext", "-layout", str(pdf_path), "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=True,
        )
        text = proc.stdout.strip()
        if text:
            return text, "pdftotext"
        errors.append("pdftotext returned empty output")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"pdftotext: {exc}")

    # 5. Raw PDF stream fallback
    try:
        raw = pdf_path.read_bytes()
        chunks: list[str] = []
        for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.DOTALL):
            stream_bytes = match.group(1)
            for candidate in (stream_bytes,):
                try:
                    decompressed = zlib.decompress(candidate)
                except Exception:
                    decompressed = candidate
                decoded = decompressed.decode("latin-1", errors="ignore")
                for str_match in re.finditer(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)\s*Tj", decoded):
                    chunks.append(str_match.group(1))
                for arr_match in re.finditer(r"\[(.*?)\]\s*TJ", decoded, re.DOTALL):
                    inner = re.findall(r"\(([^()\\]*(?:\\.[^()\\]*)*)\)", arr_match.group(1))
                    chunks.append("".join(inner))
        text = "\n".join(chunks).strip()
        if text:
            return text, "raw_pdf_fallback"
        errors.append("raw fallback extracted empty text")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"raw_pdf_fallback: {exc}")

    raise RuntimeError(f"Failed to extract text from {pdf_path}: {'; '.join(errors)}")


def _unwrap_pdf_json_string_newlines(raw_json_text: str) -> str:
    """
    Join literal newlines inserted inside JSON string values by PDF text extraction
    while preserving proper spacing between wrapped words.
    """
    out: list[str] = []
    in_string = False
    escaped = False
    i = 0
    n = len(raw_json_text)

    while i < n:
        ch = raw_json_text[i]
        if in_string:
            if escaped:
                out.append(ch)
                escaped = False
                i += 1
                continue
            if ch == "\\":
                out.append(ch)
                escaped = True
                i += 1
                continue
            if ch == '"':
                in_string = False
                out.append(ch)
                i += 1
                continue
            if ch in ("\r", "\n"):
                # Skip consecutive CR/LF characters inside the quoted string.
                while i < n and raw_json_text[i] in ("\r", "\n"):
                    i += 1
                # Look at previous non-CR/LF char and next non-space char to decide spacing.
                prev_char = out[-1] if out else ""
                # Skip leading spaces on the wrapped continuation line if prev_char already is space.
                while i < n and raw_json_text[i] == " " and prev_char == " ":
                    i += 1
                next_char = raw_json_text[i] if i < n else ""
                if (
                    prev_char
                    and prev_char not in (" ", "\t", "—", "-", "“", '"', "'")
                    and next_char
                    and next_char not in (" ", "\t", "—", ",", ".", "!", "?", ";", ":", '"', "”")
                ):
                    out.append(" ")
                continue
            out.append(ch)
            i += 1
        else:
            if ch == '"':
                in_string = True
            out.append(ch)
            i += 1

    return "".join(out)


def _extract_balanced_json_object(text: str) -> dict[str, Any] | None:
    """Locate and parse the first top-level JSON object containing 'scenes'."""
    start_idx = text.find("{")
    while start_idx != -1:
        depth = 0
        in_str = False
        esc = False
        end_idx = -1
        for idx in range(start_idx, len(text)):
            c = text[idx]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            else:
                if c == '"':
                    in_str = True
                elif c == "{":
                    depth += 1
                elif c == "}":
                    depth -= 1
                    if depth == 0:
                        end_idx = idx
                        break
        if end_idx != -1:
            candidate = text[start_idx : end_idx + 1]
            if '"scenes"' in candidate:
                cleaned = _unwrap_pdf_json_string_newlines(candidate)
                # Normalize smart whitespace artifacts from PDF wrapping (e.g. double spaces).
                parsed = json.loads(cleaned)
                if isinstance(parsed, dict) and "scenes" in parsed:
                    return parsed
        start_idx = text.find("{", start_idx + 1)
    return None


def normalize_speaker_key(speaker: str) -> str:
    s = speaker.strip().upper()
    if "CLEOPATRA / VESPERA" in s or s == "CLEOPATRA" or "VESPERA" in s:
        return "cleopatra_vespera"
    if "EURYDICE" in s:
        return "cleopatra_eurydice"
    if "PHILIP" in s:
        return "king_philip_ii"
    if "PRINCE ALEXANDER" in s:
        return "young_prince_alexander"
    if "KING ALEXANDER" in s or "ALEXANDER" in s:
        return "young_king_alexander"
    if "OLYMPIAS" in s:
        return "queen_olympias"
    if "PAUSANIAS" in s:
        return "pausanias"
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def parse_script_to_movie_json(script_text: str) -> dict[str, Any]:
    """Parse extracted script text into structured 7-scene movie_script.json."""
    parsed = _extract_balanced_json_object(script_text)
    if parsed is None:
        raise ValueError("Could not locate embedded movie script JSON inside extracted PDF text.")

    project = parsed.get("project", {})
    project["duration_seconds"] = EXPECTED_TOTAL_SECONDS
    project["fps"] = FPS
    project["total_frames"] = EXPECTED_TOTAL_FRAMES
    project.setdefault("resolution", "1920x1080")

    scenes = parsed.get("scenes", [])
    if len(scenes) != 7:
        raise ValueError(f"Expected 7 scenes, found {len(scenes)}")

    normalized_scenes: list[dict[str, Any]] = []
    for idx, scene in enumerate(scenes):
        expected_id, expected_start, expected_end = SCENE_TIMELINE[idx]
        start_sec = int(scene.get("start_sec", expected_start))
        end_sec = int(scene.get("end_sec", expected_end))
        if (start_sec, end_sec) != (expected_start, expected_end):
            start_sec, end_sec = expected_start, expected_end

        duration_sec = end_sec - start_sec
        start_frame = start_sec * FPS
        end_frame = end_sec * FPS
        duration_frames = duration_sec * FPS

        normalized_dialogue: list[dict[str, Any]] = []
        for line in scene.get("dialogue", []):
            l_start = int(line["start_sec"])
            l_end = int(line["end_sec"])
            l_dur = l_end - l_start
            speaker = line["speaker"].strip()
            speaker_key = normalize_speaker_key(speaker)
            has_aura = bool(line.get("has_aura", speaker_key == "cleopatra_vespera"))
            # Enforce royal energy aura exclusively on Cleopatra / Vespera.
            if speaker_key != "cleopatra_vespera":
                has_aura = False

            clean_text = re.sub(r"\s{2,}", " ", line["text"]).strip()
            # Clean any space accidentally inserted inside hyphenated/em-dash words if needed
            clean_text = clean_text.replace(" —", "—")

            normalized_dialogue.append(
                {
                    "line_id": line["line_id"].strip(),
                    "speaker": speaker,
                    "speaker_key": speaker_key,
                    "alias_or_role": line.get("alias_or_role", "").strip(),
                    "start_sec": l_start,
                    "end_sec": l_end,
                    "duration_sec": l_dur,
                    "start_frame": l_start * FPS,
                    "end_frame": l_end * FPS,
                    "duration_frames": l_dur * FPS,
                    "emotion": line.get("emotion", "").strip(),
                    "has_aura": has_aura,
                    "audio_file": line["audio_file"].strip(),
                    "audio_public_path": f"audio/lines/{line['audio_file'].strip()}",
                    "text": clean_text,
                }
            )

        normalized_scenes.append(
            {
                "scene_number": idx + 1,
                "scene_id": scene.get("scene_id", expected_id),
                "title": scene.get("title", "").strip(),
                "start_sec": start_sec,
                "end_sec": end_sec,
                "duration_sec": duration_sec,
                "start_frame": start_frame,
                "end_frame": end_frame,
                "duration_frames": duration_frames,
                "location_stamp": scene.get("location_stamp", "").strip(),
                "map_beat": scene.get("map_beat"),
                "dialogue": normalized_dialogue,
            }
        )

    return {
        "project": project,
        "scenes": normalized_scenes,
    }


def sanitize_relative_asset_path(rel_path: Path) -> Path:
    """Create a clean, URL-safe, collision-free relative path under public/drive_assets/."""
    parts: list[str] = []
    for part in rel_path.parts:
        clean = part.replace("\u2026", "_").replace("...", "_")
        clean = re.sub(r"\s+", "_", clean)
        clean = re.sub(r"[^A-Za-z0-9._-]", "_", clean)
        clean = re.sub(r"_+", "_", clean)
        parts.append(clean)
    return Path(*parts)


def read_image_dimensions(path: Path) -> tuple[int | None, int | None]:
    """Read width and height from PNG, JPEG, or WEBP headers without external deps."""
    ext = path.suffix.lower()
    try:
        data = path.read_bytes()
        if ext == ".png" and len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
            w, h = struct.unpack(">II", data[16:24])
            return w, h
        if ext in (".jpg", ".jpeg"):
            i = 2
            n = len(data)
            while i + 9 < n:
                if data[i] != 0xFF:
                    i += 1
                    continue
                marker = data[i + 1]
                if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    h, w = struct.unpack(">HH", data[i + 5 : i + 9])
                    return w, h
                if marker in (0xD8, 0xD9, 0x01) or (0xD0 <= marker <= 0xD7):
                    i += 2
                    continue
                seg_len = struct.unpack(">H", data[i + 2 : i + 4])[0]
                if seg_len < 2:
                    break
                i += 2 + seg_len
        if ext == ".webp" and len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            chunk = data[12:16]
            if chunk == b"VP8X":
                w = 1 + int.from_bytes(data[24:27], "little")
                h = 1 + int.from_bytes(data[27:30], "little")
                return w, h
            if chunk == b"VP8 " and len(data) >= 30:
                w = struct.unpack("<H", data[26:28])[0] & 0x3FFF
                h = struct.unpack("<H", data[28:30])[0] & 0x3FFF
                return w, h
            if chunk == b"VP8L" and len(data) >= 25:
                bits = struct.unpack("<I", data[21:25])[0]
                w = (bits & 0x3FFF) + 1
                h = ((bits >> 14) & 0x3FFF) + 1
                return w, h
    except Exception:
        pass
    return None, None


def infer_asset_tags(filename: str) -> dict[str, Any]:
    """Infer character, action tags, map flag, aura flag, and scene suitability from filename."""
    stem = Path(filename).stem
    lower = stem.lower()
    tokens = [t for t in re.split(r"[^a-z0-9]+", lower) if t]

    # Character & aura classification (aura strictly exclusive to Cleopatra / Vespera)
    character = "general"
    has_aura = False
    is_map = False

    if (
        lower.startswith("map_")
        or lower.startswith("tactical_historical_map_")
        or lower.startswith("conquest_map_")
        or ("_map_" in lower and not lower.startswith(("cleopatra_", "queen_", "woman_", "king_alexander_")))
    ):
        character = "map"
        is_map = True
    elif lower.startswith("two_queens_"):
        character = "vespera_and_olympias"
        has_aura = True
    elif lower.startswith("queen_olympias"):
        character = "queen_olympias"
    elif lower.startswith(("king_philip", "king_standing_", "king_walking_")):
        character = "king_philip_ii"
    elif lower.startswith(("prince_alexander", "king_alexander", "alexander_")):
        character = "young_king_alexander" if "king_alexander" in lower else "young_prince_alexander"
    elif lower.startswith(("bodyguard_", "assassination_")):
        character = "pausanias"
    elif lower.startswith("guards_"):
        character = "guards"
    elif lower.startswith(("princess_", "macedonian_princess_")):
        character = "princess_cleopatra"
    elif lower.startswith("noblewoman_"):
        character = "cleopatra_eurydice"
    elif lower.startswith(("cleopatra_", "queen_cleopatra_", "queen_", "woman_")):
        character = "cleopatra_vespera"
        has_aura = True
    elif lower.startswith("image"):
        character = "cleopatra_vespera"
        has_aura = True

    # Action / mood / setting tags
    action_tags: list[str] = []
    tag_rules = [
        ("speaking", ("speaking", "half_smirk", "half-smirk", "to_viewer", "urgently", "grimly")),
        ("watching", ("watching", "watches", "observing", "looking", "spotting")),
        ("waking", ("waking",)),
        ("walking", ("walking", "stepping", "steps", "entering", "turning")),
        ("standing", ("standing", "posing", "stance")),
        ("combat", ("sword", "lunging", "lunges", "stabbing", "assassination", "drill", "war")),
        ("banquet", ("banquet", "goblet", "wine")),
        ("court", ("court", "throne", "hall", "corridor", "palace")),
        ("wedding", ("wedding", "celebration")),
        ("theater", ("theater", "tiers", "arena", "commotion")),
        ("tomb", ("tomb", "subterranean")),
        ("map", ("map", "parchm", "conquest", "terrain")),
        ("lineage", ("lineage", "gold", "broken_royal")),
        ("confrontation", ("facing", "showdown", "challenging", "conflicted", "peril", "purges")),
    ]
    for tag, needles in tag_rules:
        if any(needle in lower for needle in needles):
            action_tags.append(tag)
    if not action_tags:
        action_tags.append("portrait")

    # Scene suitability scoring across Scenes 1..7
    scenes: list[str] = []
    if any(k in lower for k in ("waking", "lineage", "split_loc", "300", "macedonia_and_egypt", "parchm")):
        scenes.append("scene_01")
    if any(k in lower for k in ("war_camp", "soldiers_drill", "wild_hunt", "terrain_fortress", "tactical_historical_map", "wine_goblet")):
        scenes.append("scene_02")
    if any(k in lower for k in ("princess", "noblewoman_in_pella", "court_intrigue", "throne_hall", "palace_power", "palace_corridor", "calculated")):
        scenes.append("scene_03")
    if any(k in lower for k in ("banquet", "goblet", "drawing_sword", "olympias_emerges", "watching_olympias", "prince_alexander")):
        scenes.append("scene_04")
    if any(k in lower for k in ("theater", "bodyguard", "assassination", "guards_rushing", "spotting_danger", "tiers", "grim")):
        scenes.append("scene_05")
    if any(k in lower for k in ("king_alexander", "alexander_steps", "young_king", "conquest_map", "map_table", "reviewing_map", "conflicted", "peril", "purges")):
        scenes.append("scene_06")
    if any(k in lower for k in ("tomb", "subterranean", "two_queens", "facing_olympias", "to_viewer", "challenging", "resolute", "glowing_gold")):
        scenes.append("scene_07")

    # Broad fallback suitability for versatile Cleopatra/Vespera or King Philip shots
    if not scenes:
        if character == "king_philip_ii":
            scenes = ["scene_02", "scene_03", "scene_04"]
        elif character == "cleopatra_vespera":
            if "speaking" in action_tags:
                scenes = ["scene_01", "scene_02", "scene_03", "scene_06", "scene_07"]
            else:
                scenes = ["scene_01", "scene_03", "scene_04"]
        elif is_map:
            scenes = ["scene_01", "scene_02", "scene_06"]
        else:
            scenes = ["scene_03"]

    return {
        "character": character,
        "has_aura": has_aura,
        "is_map": is_map,
        "action_tags": action_tags,
        "scene_suitability": scenes,
        "recommended_scene": scenes[0],
        "keywords": tokens,
    }


def ingest_assets(drive_root: Path, public_assets_dir: Path) -> dict[str, Any]:
    """Recursively scan drive_root (ignoring .zip), mirror media files, and build manifest."""
    if not drive_root.exists():
        raise FileNotFoundError(f"Drive root not found: {drive_root}")

    public_assets_dir.mkdir(parents=True, exist_ok=True)
    used_rel_paths: set[str] = set()
    assets: list[dict[str, Any]] = []
    ignored_files: list[str] = []

    all_files: list[Path] = []
    for dirpath, _, filenames in os.walk(drive_root):
        for fname in sorted(filenames):
            all_files.append(Path(dirpath) / fname)
    all_files.sort(key=lambda p: str(p).lower())

    for src_path in all_files:
        ext = src_path.suffix.lower()
        rel_src = src_path.relative_to(drive_root)
        if ext == ".zip":
            ignored_files.append(rel_src.as_posix())
            continue
        if ext not in MEDIA_EXTENSIONS:
            ignored_files.append(rel_src.as_posix())
            continue

        clean_rel = sanitize_relative_asset_path(rel_src)
        clean_rel_str = clean_rel.as_posix()
        if clean_rel_str in used_rel_paths:
            digest = hashlib.sha1(rel_src.as_posix().encode("utf-8")).hexdigest()[:6]
            clean_rel = clean_rel.with_name(f"{clean_rel.stem}_{digest}{clean_rel.suffix}")
            clean_rel_str = clean_rel.as_posix()
        used_rel_paths.add(clean_rel_str)

        dst_path = public_assets_dir / clean_rel
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        src_stat = src_path.stat()
        if not dst_path.exists() or dst_path.stat().st_size != src_stat.st_size:
            shutil.copy2(src_path, dst_path)

        media_type = "video" if ext == ".mp4" else "image"
        width, height = (None, None)
        if media_type == "image":
            width, height = read_image_dimensions(dst_path)

        orientation = "unknown"
        if width and height:
            orientation = "landscape" if width >= height else "portrait"

        tags = infer_asset_tags(src_path.name)
        asset_id = clean_rel.stem.lower()
        public_path = f"drive_assets/{clean_rel_str}"

        assets.append(
            {
                "id": asset_id,
                "filename": clean_rel.name,
                "original_filename": src_path.name,
                "relative_path": clean_rel_str,
                "public_path": public_path,
                "source_path": str(src_path),
                "media_type": media_type,
                "extension": ext,
                "size_bytes": dst_path.stat().st_size,
                "width": width,
                "height": height,
                "orientation": orientation,
                **tags,
            }
        )

    # Summary counts
    by_character: dict[str, int] = {}
    by_scene: dict[str, int] = {sid: 0 for sid, _, _ in SCENE_TIMELINE}
    by_extension: dict[str, int] = {}
    for item in assets:
        ch = item["character"]
        by_character[ch] = by_character.get(ch, 0) + 1
        ex = item["extension"]
        by_extension[ex] = by_extension.get(ex, 0) + 1
        for sid in item["scene_suitability"]:
            if sid in by_scene:
                by_scene[sid] += 1

    return {
        "drive_root": str(drive_root),
        "public_dir": "drive_assets",
        "total_assets": len(assets),
        "total_images": sum(1 for a in assets if a["media_type"] == "image"),
        "total_videos": sum(1 for a in assets if a["media_type"] == "video"),
        "ignored_count": len(ignored_files),
        "by_extension": by_extension,
        "by_character": by_character,
        "by_scene_suitability": by_scene,
        "assets": assets,
    }


def _build_dialogue_entry(
    *,
    line_id: str,
    speaker: str,
    speaker_key: str,
    alias_or_role: str,
    start_sec: float,
    end_sec: float,
    emotion: str,
    has_aura: bool,
    text: str,
    audio_file: str | None = None,
) -> dict[str, Any]:
    start_s = round(float(start_sec), 2)
    end_s = round(float(end_sec), 2)
    dur_s = round(end_s - start_s, 2)
    start_f = round(start_s * FPS)
    end_f = round(end_s * FPS)
    dur_f = end_f - start_f
    fname = audio_file or f"{line_id}.wav"
    words = len(text.split())
    return {
        "line_id": line_id,
        "speaker": speaker,
        "speaker_key": speaker_key,
        "alias_or_role": alias_or_role,
        "start_sec": start_s,
        "end_sec": end_s,
        "duration_sec": dur_s,
        "start_frame": start_f,
        "end_frame": end_f,
        "duration_frames": dur_f,
        "emotion": emotion,
        "has_aura": bool(has_aura and speaker_key == "cleopatra_vespera"),
        "audio_file": fname,
        "audio_public_path": f"audio/lines/{fname}",
        "word_count": words,
        "target_wps": round(words / max(dur_s, 0.1), 2),
        "text": text,
    }


def expand_script_v2(base_script: dict[str, Any]) -> dict[str, Any]:
    """
    Expand the 7-scene movie script for V2 (~88-90% active speech, ~345-355s / 390s)
    by weaving concise Secretive History narrator and Cleopatra/Vespera internal-monologue
    lines around all 19 original character quotes preserved verbatim.
    """
    verbatim_by_id: dict[str, dict[str, Any]] = {}
    for scene in base_script["scenes"]:
        for line in scene["dialogue"]:
            verbatim_by_id[line["line_id"]] = line

    def orig(
        line_id: str,
        start_sec: float,
        end_sec: float,
    ) -> dict[str, Any]:
        src = verbatim_by_id[line_id]
        return _build_dialogue_entry(
            line_id=src["line_id"],
            speaker=src["speaker"],
            speaker_key=src["speaker_key"],
            alias_or_role=src["alias_or_role"],
            start_sec=start_sec,
            end_sec=end_sec,
            emotion=src["emotion"],
            has_aura=src["has_aura"],
            audio_file=src["audio_file"],
            text=src["text"],
        )

    def narr(
        line_id: str,
        start_sec: float,
        end_sec: float,
        emotion: str,
        text: str,
        role: str = "Secretive History Narrator",
    ) -> dict[str, Any]:
        return _build_dialogue_entry(
            line_id=line_id,
            speaker="NARRATOR",
            speaker_key="narrator",
            alias_or_role=role,
            start_sec=start_sec,
            end_sec=end_sec,
            emotion=emotion,
            has_aura=False,
            text=text,
        )

    def vespera_mono(
        line_id: str,
        start_sec: float,
        end_sec: float,
        emotion: str,
        text: str,
        role: str = "Cleopatra / Vespera (Internal Monologue)",
    ) -> dict[str, Any]:
        return _build_dialogue_entry(
            line_id=line_id,
            speaker="CLEOPATRA / VESPERA",
            speaker_key="cleopatra_vespera",
            alias_or_role=role,
            start_sec=start_sec,
            end_sec=end_sec,
            emotion=emotion,
            has_aura=True,
            text=text,
        )

    expanded_dialogue_by_scene: dict[str, list[dict[str, Any]]] = {
        "scene_01": [
            narr(
                "s01_00_narrator",
                0.0,
                8.0,
                "mysterious, gripping documentary opening",
                "Alexandria, 30 BC. Three centuries earlier, Macedonia’s capital was stone, spears, and paranoia. Now, Cleopatra wakes inside 337 BC.",
            ),
            orig("s01_01_cleopatra", 8.5, 36.2),
            narr(
                "s01_02_narrator",
                36.7,
                44.5,
                "tense, foreboding",
                "Disguised under the alias Vespera, she steps into King Philip the Second’s ruthless court—where one slip means death.",
            ),
        ],
        "scene_02": [
            narr(
                "s02_00_narrator",
                45.0,
                52.5,
                "gritty, observant documentary",
                "Inside Pella’s timbered war camp, King Philip the Second rules through raw wine, winter hunts, and iron discipline.",
            ),
            orig("s02_01_philip", 53.0, 66.2),
            orig("s02_02_vespera", 66.7, 87.2),
            narr(
                "s02_03_narrator",
                87.7,
                99.5,
                "intriguing, historical contrast",
                "Here, Macedonian nobles earn their belts only after slaying a wild boar without a net. Every banquet doubles as a loyalty test—and Philip watches everyone.",
            ),
        ],
        "scene_03": [
            narr(
                "s03_00_narrator",
                100.0,
                108.0,
                "suspenseful, sharp",
                "At Pella’s royal court, marriage is warfare. Before Vespera even speaks, a dangerous coincidence awaits her inside the hall.",
            ),
            orig("s03_01_vespera", 108.5, 124.3),
            orig("s03_02_eurydice", 124.8, 132.6),
            vespera_mono(
                "s03_03_vespera_monologue",
                133.1,
                141.5,
                "quiet, watchful, analytical",
                "Princess Cleopatra watches from the shadows while young Eurydice boasts beside the king. Two Cleopatras already—and neither expects a third.",
            ),
            orig("s03_03_vespera", 142.0, 151.8),
            narr(
                "s03_04_narrator",
                152.3,
                159.5,
                "ominous, pointed",
                "By choosing a bride of pure Macedonian blood, Philip has just insulted his fiercest queen—Olympias of Epirus.",
            ),
        ],
        "scene_04": [
            narr(
                "s04_00_narrator",
                160.0,
                168.0,
                "dark, atmospheric tension",
                "Queen Olympias—mystic, snake-charmer, and mother of Alexander—steps from the torchlit shadows. At the wedding banquet, fury boils over.",
            ),
            orig("s04_01_olympias", 168.4, 178.6),
            orig("s04_02_vespera", 179.0, 187.2),
            narr(
                "s04_02b_narrator",
                187.6,
                195.4,
                "urgent, escalating",
                "Then Attalus toasts a pure Macedonian heir. Furious, Prince Alexander hurls his wine goblet straight across the banquet table.",
            ),
            orig("s04_03_alexander", 195.8, 200.2),
            orig("s04_04_philip", 200.6, 204.6),
            narr(
                "s04_04b_narrator",
                205.4,
                211.6,
                "dramatic action beat",
                "Drunk with rage, Philip draws his bronze sword, lunges—and trips flat onto the flagstones.",
            ),
            orig("s04_05_alexander", 212.0, 218.8),
            vespera_mono(
                "s04_06_vespera_monologue",
                219.3,
                224.5,
                "grave, chilling",
                "That humiliation shattered father and son forever—and sealed the king’s fate.",
            ),
        ],
        "scene_05": [
            narr(
                "s05_00_narrator",
                225.0,
                234.2,
                "solemn, cinematic buildup",
                "Summer, 336 BC. At the packed stone Theater of Aigai, Philip celebrates his daughter’s wedding—determined to prove his Greek allies love him.",
            ),
            orig("s05_01_philip", 234.6, 242.8),
            vespera_mono(
                "s05_01b_vespera_monologue",
                243.2,
                251.4,
                "tense, hyper-alert",
                "From the upper stone tiers, I watch the crowded entrance. His guards hold back—leaving a fatal gap behind him.",
            ),
            orig("s05_02_vespera", 251.8, 256.4),
            narr(
                "s05_02b_narrator",
                256.8,
                263.2,
                "sharp, urgent action",
                "Out of the shadows sprints Pausanias, one of Philip’s own guards—a concealed Celtic blade gleaming.",
            ),
            orig("s05_03_pausanias", 263.6, 267.1),
            narr(
                "s05_03b_narrator",
                267.9,
                276.1,
                "breathless, dramatic",
                "The bronze theater erupts in panic. Guards cut Pausanias down beside the escape horses before anyone can question him alive.",
            ),
            orig("s05_04_vespera", 276.5, 289.9),
            narr(
                "s05_05_narrator",
                290.3,
                294.7,
                "cold, investigative",
                "Four suspects, zero confessions—and the throne of Macedon suddenly stands empty.",
            ),
        ],
        "scene_06": [
            narr(
                "s06_00_narrator",
                295.0,
                302.8,
                "decisive, sweeping",
                "Within hours, the Macedonian army hails twenty-year-old Alexander as king. Rival claimants vanish in swift, silent palace purges.",
            ),
            orig("s06_01_alexander", 303.2, 311.2),
            narr(
                "s06_01b_narrator",
                311.7,
                321.5,
                "awe-struck, analytical",
                "Over war maps stretching from Macedon to Persia and Egypt, Vespera sees the terrifying truth: history’s greatest conquest is about to begin.",
            ),
            orig("s06_02_vespera", 322.0, 339.5),
            vespera_mono(
                "s06_03_vespera_monologue",
                340.0,
                354.2,
                "haunted, resolute",
                "Without Alexander’s conquest, there is no Ptolemaic Egypt, no great library of Alexandria, and no Cleopatra the Seventh. To save my future, I had to stand silent while a king fell.",
            ),
        ],
        "scene_07": [
            narr(
                "s07_00_narrator",
                355.0,
                360.8,
                "tense, closing confrontation",
                "Before Vespera can vanish into the stone corridors, Queen Olympias blocks her path.",
            ),
            orig("s07_01_olympias", 361.2, 367.4),
            orig("s07_02_vespera", 367.8, 389.5),
        ],
    }

    for scene in base_script["scenes"]:
        sid = scene["scene_id"]
        if sid in expanded_dialogue_by_scene:
            scene["dialogue"] = expanded_dialogue_by_scene[sid]

    return base_script


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest Cleopatra Drive assets and PDF script.")
    parser.add_argument("--drive-root", type=Path, default=DEFAULT_DRIVE_ROOT)
    parser.add_argument("--pdf-path", type=Path, default=DEFAULT_PDF_PATH)
    parser.add_argument("--project-root", type=Path, default=PROJECT_ROOT)
    args = parser.parse_args()

    data_dir = args.project_root / "src" / "data"
    public_assets_dir = args.project_root / "public" / "drive_assets"
    data_dir.mkdir(parents=True, exist_ok=True)

    script_text, extractor_used = extract_pdf_text(args.pdf_path)
    script_text_path = data_dir / "script_text.txt"
    script_text_path.write_text(script_text, encoding="utf-8")

    base_script = parse_script_to_movie_json(script_text)
    movie_script = expand_script_v2(base_script)
    movie_script_path = data_dir / "movie_script.json"
    movie_script_path.write_text(json.dumps(movie_script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    manifest = ingest_assets(args.drive_root, public_assets_dir)
    manifest_path = data_dir / "asset_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    total_lines = sum(len(s["dialogue"]) for s in movie_script["scenes"])
    print(f"PDF extractor: {extractor_used}")
    print(f"Wrote {script_text_path} ({len(script_text)} chars)")
    print(
        f"Wrote {movie_script_path} ({len(movie_script['scenes'])} scenes, "
        f"{total_lines} dialogue lines, {movie_script['project']['total_frames']} frames)"
    )
    print(
        f"Wrote {manifest_path} ({manifest['total_assets']} assets: "
        f"{manifest['total_images']} images, {manifest['total_videos']} videos)"
    )


if __name__ == "__main__":
    main()
