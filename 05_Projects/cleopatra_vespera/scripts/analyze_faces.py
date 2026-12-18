#!/usr/bin/env python3
"""
Localized Face & Subject Rig Analyzer for Cleopatra / Vespera Drive Assets.

Uses OpenCV FaceDetectorYN (YuNet ONNX with 5-point facial landmarks:
left/right eye, nose, left/right mouth corners) as primary detector, with
cel-shaded skin-tone + horizontal gradient heuristics as fallback.

Outputs:
  ./src/data/face_rig_manifest.json
  Mapping every image in ./public/drive_assets/cleopatra/ to normalized 0..1 boxes:
  { subjectBox, faceBox, eyeBox, mouthBox, isPortraitSubject, isWideEnvironment }
"""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image


PROJECT_ROOT = Path(__file__).resolve().parent.parent
YUNET_MODEL_PATH = PROJECT_ROOT / "scripts" / "models" / "face_detection_yunet_2023mar.onnx"
YUNET_URL = "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}

WIDE_ENV_KEYWORDS = (
    "map_showing",
    "tactical_historical_map",
    "conquest_map",
    "soldiers_drill",
    "war_camp_hall",
    "wild_hunt_assembly",
    "guards_rushing",
    "bodyguard_in_theater_commotion",
    "assassination_attempt",
    "exploring_dark_stone_tomb",
    "entering_subterranean",
    "terrain_fortress",
)


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


def _box(x: float, y: float, w: float, h: float) -> dict[str, float]:
    x0 = _clamp01(float(x))
    y0 = _clamp01(float(y))
    x1 = _clamp01(float(x) + float(w))
    y1 = _clamp01(float(y) + float(h))
    return {
        "x": round(float(x0), 4),
        "y": round(float(y0), 4),
        "width": round(float(max(0.01, x1 - x0)), 4),
        "height": round(float(max(0.01, y1 - y0)), 4),
    }


def _ensure_yunet_model(model_path: Path) -> Path | None:
    if model_path.exists() and model_path.stat().st_size > 1000:
        return model_path
    try:
        model_path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(YUNET_URL, str(model_path))
        if model_path.exists() and model_path.stat().st_size > 1000:
            return model_path
    except Exception:
        pass
    return None


def _default_boxes(is_map: bool, is_portrait_orientation: bool) -> dict[str, Any]:
    if is_map:
        return {
            "subjectBox": _box(0.08, 0.08, 0.84, 0.84),
            "faceBox": _box(0.42, 0.36, 0.16, 0.22),
            "eyeBox": _box(0.45, 0.42, 0.10, 0.04),
            "mouthBox": _box(0.47, 0.50, 0.06, 0.03),
            "isPortraitSubject": False,
            "isWideEnvironment": True,
            "detectionMethod": "map_fallback",
            "confidence": 0.95,
        }
    if is_portrait_orientation:
        return {
            "subjectBox": _box(0.16, 0.06, 0.68, 0.88),
            "faceBox": _box(0.35, 0.10, 0.30, 0.22),
            "eyeBox": _box(0.39, 0.17, 0.22, 0.04),
            "mouthBox": _box(0.44, 0.25, 0.12, 0.03),
            "isPortraitSubject": True,
            "isWideEnvironment": False,
            "detectionMethod": "portrait_fallback",
            "confidence": 0.5,
        }
    return {
        "subjectBox": _box(0.28, 0.12, 0.44, 0.82),
        "faceBox": _box(0.41, 0.16, 0.18, 0.24),
        "eyeBox": _box(0.44, 0.24, 0.12, 0.045),
        "mouthBox": _box(0.465, 0.325, 0.07, 0.035),
        "isPortraitSubject": False,
        "isWideEnvironment": True,
        "detectionMethod": "wide_fallback",
        "confidence": 0.35,
    }


def _refine_subject_box(
    gray: np.ndarray,
    fx: float,
    fy: float,
    fw: float,
    fh: float,
) -> dict[str, float]:
    """Build tight normalized subjectBox around the character anchored at normalized faceBox."""
    work_h, work_w = gray.shape[:2]
    px = fx * work_w
    py = fy * work_h
    pw = fw * work_w
    ph = fh * work_h

    sub_x0 = max(0, int(round(px - pw * 1.65)))
    sub_x1 = min(work_w, int(round(px + pw + pw * 1.65)))
    sub_y0 = max(0, int(round(py - ph * 0.35)))
    sub_y1 = min(work_h, int(round(py + ph * 4.0)))

    sub_slice = gray[sub_y0:sub_y1, sub_x0:sub_x1]
    if sub_slice.size > 0:
        col_energy = (
            np.abs(cv2.Sobel(sub_slice, cv2.CV_32F, 1, 0, ksize=3)).mean(axis=0)
            + (sub_slice > 52).mean(axis=0) * 16.0
        )
        thresh = max(8.0, float(col_energy.max()) * 0.22)
        active_cols = np.where(col_energy >= thresh)[0]
        if len(active_cols) > 10:
            c0 = int(active_cols[0])
            c1 = int(active_cols[-1])
            face_center_rel = (px + pw * 0.5) - sub_x0
            left_bound = min(c0, int(max(0, face_center_rel - pw * 1.1)))
            right_bound = max(c1, int(min(sub_x1 - sub_x0 - 1, face_center_rel + pw * 1.1)))
            if right_bound - left_bound >= pw * 1.2:
                sub_x0_new = sub_x0 + left_bound
                sub_x1_new = sub_x0 + right_bound + 1
                sub_x0, sub_x1 = sub_x0_new, sub_x1_new

    return _box(
        sub_x0 / work_w,
        sub_y0 / work_h,
        (sub_x1 - sub_x0) / work_w,
        (sub_y1 - sub_y0) / work_h,
    )


_YUNET_CACHE: dict[tuple[str, int, int], Any] = {}


def _detect_with_yunet(
    bgr_small: np.ndarray,
    model_path: Path,
    character: str,
) -> dict[str, Any] | None:
    """Detect primary character face + exact eyeBox & mouthBox from YuNet 5-point landmarks."""
    sh, sw = bgr_small.shape[:2]
    cache_key = (str(model_path), sw, sh)
    det = _YUNET_CACHE.get(cache_key)
    if det is None:
        det = cv2.FaceDetectorYN_create(
            str(model_path),
            "",
            (sw, sh),
            score_threshold=0.55,
            nms_threshold=0.30,
            top_k=40,
        )
        _YUNET_CACHE[cache_key] = det
    _, faces = det.detect(bgr_small)
    if faces is None or len(faces) == 0:
        return None

    # Score candidate detections by prominence (area * confidence * center/position sanity)
    candidates: list[tuple[float, np.ndarray]] = []
    gray = cv2.cvtColor(bgr_small, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(bgr_small, cv2.COLOR_BGR2HSV)

    for f in faces:
        fx, fy, fw, fh = f[0] / sw, f[1] / sh, f[2] / sw, f[3] / sh
        score = float(f[14])
        if fw <= 0.015 or fh <= 0.025:
            continue
        cx = fx + fw * 0.5
        cy = fy + fh * 0.5
        # Reject extreme bottom/edge artifacts unless very large
        if cy > 0.78 and fh < 0.15:
            continue
        edge_penalty = 0.35 if (cx < 0.04 or cx > 0.96) else 1.0
        center_bonus = 1.25 - 0.5 * abs(cx - 0.5)
        upper_bonus = 1.15 if 0.10 <= cy <= 0.50 else 0.85

        # If image specifically belongs to Olympias or Pausanias in a multi-character scene,
        # avoid locking onto bright white-robed Cleopatra when a clear dark-robed match exists.
        char_bonus = 1.0
        if character in ("queen_olympias", "pausanias") and len(faces) >= 2:
            bx0 = max(0, int((fx - fw * 0.6) * sw))
            bx1 = min(sw, int((fx + fw * 1.6) * sw))
            by0 = max(0, int((fy + fh * 0.9) * sh))
            by1 = min(sh, int((fy + fh * 2.4) * sh))
            if by1 > by0 and bx1 > bx0:
                torso_v = float(hsv[by0:by1, bx0:bx1, 2].mean())
                # Dark-robed characters (Olympias / Pausanias) have lower torso brightness
                if torso_v < 95:
                    char_bonus = 2.6

        rank_score = (fw * fh) * (score ** 4.0) * edge_penalty * center_bonus * upper_bonus * char_bonus
        candidates.append((rank_score, f))

    if not candidates:
        return None

    candidates.sort(key=lambda item: item[0], reverse=True)
    _, best = candidates[0]

    fx, fy, fw, fh = best[0] / sw, best[1] / sh, best[2] / sw, best[3] / sh
    re_x, re_y = best[4] / sw, best[5] / sh
    le_x, le_y = best[6] / sw, best[7] / sh
    rm_x, rm_y = best[10] / sw, best[11] / sh
    lm_x, lm_y = best[12] / sw, best[13] / sh
    conf = float(best[14])

    # Build tight eyeBox around both detected eye landmarks
    eye_left = min(re_x, le_x)
    eye_right = max(re_x, le_x)
    eye_span = max(fw * 0.42, eye_right - eye_left)
    eye_pad_x = max(fw * 0.18, eye_span * 0.38)
    eye_cy = (re_y + le_y) * 0.5
    eye_h = max(fh * 0.14, 0.022)
    eye_box = _box(
        (eye_left + eye_right) * 0.5 - (eye_span * 0.5 + eye_pad_x),
        eye_cy - eye_h * 0.52,
        eye_span + eye_pad_x * 2.0,
        eye_h,
    )

    # Build tight mouthBox around both detected mouth corner landmarks
    m_left = min(rm_x, lm_x)
    m_right = max(rm_x, lm_x)
    m_span = max(fw * 0.28, m_right - m_left)
    m_pad_x = max(fw * 0.10, m_span * 0.30)
    m_cy = (rm_y + lm_y) * 0.5
    m_h = max(fh * 0.13, 0.020)
    mouth_box = _box(
        (m_left + m_right) * 0.5 - (m_span * 0.5 + m_pad_x),
        m_cy - m_h * 0.48,
        m_span + m_pad_x * 2.0,
        m_h,
    )

    # Slightly expand faceBox horizontally for cheeks/jaw & hairline
    face_pad_x = fw * 0.14
    face_box = _box(fx - face_pad_x, fy, fw + face_pad_x * 2.0, fh)
    subject_box = _refine_subject_box(gray, fx, fy, fw, fh)

    return {
        "subjectBox": subject_box,
        "faceBox": face_box,
        "eyeBox": eye_box,
        "mouthBox": mouth_box,
        "faceHeightNorm": fh,
        "detectionMethod": "opencv_yunet_5pt",
        "confidence": round(conf, 3),
    }


def _detect_with_skin_fallback(bgr_small: np.ndarray) -> dict[str, Any] | None:
    """Fallback cel-shaded skin + horizontal ink gradient detector when YuNet returns no match."""
    work_h, work_w = bgr_small.shape[:2]
    ycrcb = cv2.cvtColor(bgr_small, cv2.COLOR_BGR2YCrCb)
    hsv = cv2.cvtColor(bgr_small, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(bgr_small, cv2.COLOR_BGR2GRAY)
    b_ch, g_ch, r_ch = cv2.split(bgr_small)
    y_ch, cr_ch, cb_ch = cv2.split(ycrcb)
    h_ch, s_ch, v_ch = cv2.split(hsv)

    skin_ycrcb = (
        (cr_ch >= 134) & (cr_ch <= 178) & (cb_ch >= 78) & (cb_ch <= 130) & (y_ch >= 45) & (y_ch <= 235)
    )
    skin_hsv = (
        ((h_ch <= 25) | (h_ch >= 168)) & (s_ch >= 28) & (s_ch <= 190) & (v_ch >= 52) & (v_ch <= 238)
    )
    flame_mask = ((r_ch > 224) & (g_ch > 125) & (b_ch < 95)) | ((v_ch > 230) & (s_ch > 165))
    skin_mask = ((skin_ycrcb & skin_hsv) & (~flame_mask)).astype(np.uint8) * 255

    k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    skin_clean = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, k_open)
    skin_clean = cv2.morphologyEx(skin_clean, cv2.MORPH_CLOSE, k_close)

    sobel_y = np.abs(cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3))
    dark_ink = (gray < 72).astype(np.float32)

    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(skin_clean, connectivity=8)
    best_score = -1.0
    best_cand: dict[str, Any] | None = None

    for lbl in range(1, num_labels):
        x, y, w, h, _ = stats[lbl]
        cx, cy = centroids[lbl]
        nx, ny, nw, nh = x / work_w, y / work_h, w / work_w, h / work_h
        ncx, ncy = cx / work_w, cy / work_h
        if nw < 0.03 or nh < 0.03 or nw > 0.35 or nh > 0.50 or ncy > 0.70 or ncy < 0.06:
            continue
        aspect = nh / max(nw, 1e-4)
        if aspect < 0.45 or aspect > 2.6:
            continue
        head_h = min(h, int(round(w * 1.28))) if aspect > 1.5 else h
        roi_ink = dark_ink[y : y + head_h, x : x + w]
        roi_sobel = sobel_y[y : y + head_h, x : x + w]
        # Require strong eye/brow ink features (rejects smooth stone walls & wood ceilings)
        ink_density = float(roi_ink.mean())
        if ink_density < 0.04:
            continue
        pos_w = (1.15 - 0.55 * abs(ncx - 0.5)) * (1.2 if 0.12 <= ncy <= 0.48 else 0.75)
        area_w = min(1.0, (nw * (head_h / work_h)) / 0.018) ** 0.75
        score = area_w * (float(roi_sobel.mean()) * 0.03 + ink_density * 4.0) * pos_w
        if score > best_score:
            best_score = score
            best_cand = {"x": x, "y": y, "w": w, "h": head_h}

    if best_cand is None:
        return None

    fx, fy, fw, fh = best_cand["x"], best_cand["y"], best_cand["w"], best_cand["h"]
    eye_cy = fy + int(round(fh * 0.38))
    eye_h = max(4, int(round(fh * 0.15)))
    eye_w = max(8, int(round(fw * 0.68)))
    mouth_cy = fy + int(round(fh * 0.74))
    mouth_h = max(4, int(round(fh * 0.14)))
    mouth_w = max(6, int(round(fw * 0.40)))

    nfx, nfy, nfw, nfh = fx / work_w, fy / work_h, fw / work_w, fh / work_h
    return {
        "subjectBox": _refine_subject_box(gray, nfx, nfy, nfw, nfh),
        "faceBox": _box(nfx, nfy, nfw, nfh),
        "eyeBox": _box((fx + (fw - eye_w) / 2) / work_w, (eye_cy - eye_h / 2) / work_h, eye_w / work_w, eye_h / work_h),
        "mouthBox": _box((fx + (fw - mouth_w) / 2) / work_w, (mouth_cy - mouth_h / 2) / work_h, mouth_w / work_w, mouth_h / work_h),
        "faceHeightNorm": nfh,
        "detectionMethod": "opencv_cel_skin_fallback",
        "confidence": round(min(0.85, max(0.35, best_score / 2.0)), 3),
    }


def analyze_single_image(
    image_path: Path,
    asset_meta: dict[str, Any] | None = None,
    yunet_path: Path | None = None,
) -> dict[str, Any]:
    """Detect localized subjectBox, faceBox, eyeBox, and mouthBox in normalized 0..1 coords."""
    meta = asset_meta or {}
    fname_lower = image_path.name.lower()
    character = str(meta.get("character", "unknown")).lower()
    is_map = bool(meta.get("is_map", False)) or any(
        fname_lower.startswith(k) for k in ("map_", "tactical_historical_map_", "conquest_map_")
    )

    with Image.open(image_path) as pil_img:
        orig_w, orig_h = pil_img.size
        rgb = np.array(pil_img.convert("RGB"))

    is_portrait_orientation = orig_h > orig_w
    if is_map:
        out = _default_boxes(is_map=True, is_portrait_orientation=is_portrait_orientation)
        out["imageWidth"] = orig_w
        out["imageHeight"] = orig_h
        return out

    # Downscale to 960px width (or 540px for portrait) for YuNet + fast gradient processing
    work_w = 960 if orig_w >= orig_h else 540
    scale = work_w / float(orig_w)
    work_h = max(64, int(round(orig_h * scale)))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    small = cv2.resize(bgr, (work_w, work_h), interpolation=cv2.INTER_AREA)

    detected: dict[str, Any] | None = None
    if yunet_path is not None:
        detected = _detect_with_yunet(small, yunet_path, character=character)
    if detected is None:
        detected = _detect_with_skin_fallback(small)

    if detected is None:
        out = _default_boxes(is_map=False, is_portrait_orientation=is_portrait_orientation)
        out["imageWidth"] = orig_w
        out["imageHeight"] = orig_h
        return out

    face_norm_h = float(detected.pop("faceHeightNorm"))
    is_wide_kw = any(kw in fname_lower for kw in WIDE_ENV_KEYWORDS)
    is_portrait_subject = (not is_wide_kw) and (face_norm_h >= 0.085)
    is_wide_environment = is_wide_kw or (face_norm_h < 0.095)

    return {
        **detected,
        "isPortraitSubject": bool(is_portrait_subject),
        "isWideEnvironment": bool(is_wide_environment),
        "imageWidth": orig_w,
        "imageHeight": orig_h,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze faces and subject rigs for all Drive images.")
    parser.add_argument("--project-root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--debug-sheet", type=Path, default=None, help="Optional contact sheet path for visual QA.")
    args = parser.parse_args()

    assets_dir = args.project_root / "public" / "drive_assets" / "cleopatra"
    manifest_path = args.project_root / "src" / "data" / "asset_manifest.json"
    output_path = args.project_root / "src" / "data" / "face_rig_manifest.json"

    yunet_path = _ensure_yunet_model(YUNET_MODEL_PATH)

    asset_meta_by_filename: dict[str, dict[str, Any]] = {}
    if manifest_path.exists():
        am = json.loads(manifest_path.read_text(encoding="utf-8"))
        for item in am.get("assets", []):
            asset_meta_by_filename[item["filename"]] = item

    image_files = sorted(
        p for p in assets_dir.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS
    )
    if not image_files:
        raise FileNotFoundError(f"No images found in {assets_dir}")

    by_public_path: dict[str, dict[str, Any]] = {}
    by_filename: dict[str, dict[str, Any]] = {}

    for img_path in image_files:
        meta = asset_meta_by_filename.get(img_path.name, {})
        rig = analyze_single_image(img_path, meta, yunet_path=yunet_path)
        pub_path = meta.get("public_path") or f"drive_assets/cleopatra/{img_path.name}"
        rig_entry = {
            "publicPath": pub_path,
            "filename": img_path.name,
            "character": meta.get("character", "unknown"),
            "hasAura": bool(meta.get("has_aura", False)),
            **rig,
        }
        by_public_path[pub_path] = rig_entry
        by_filename[img_path.name] = rig_entry

    portrait_count = sum(1 for v in by_public_path.values() if v["isPortraitSubject"])
    wide_count = sum(1 for v in by_public_path.values() if v["isWideEnvironment"])
    yunet_count = sum(1 for v in by_public_path.values() if v["detectionMethod"] == "opencv_yunet_5pt")

    output_payload = {
        "version": "2.0",
        "totalImages": len(by_public_path),
        "portraitSubjects": portrait_count,
        "wideEnvironments": wide_count,
        "yunetDetections": yunet_count,
        "byPublicPath": by_public_path,
        "byFilename": by_filename,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(
        f"Wrote {output_path} ({len(by_public_path)} images: "
        f"{portrait_count} portraitSubjects, {wide_count} wideEnvironments, {yunet_count} YuNet 5-pt)"
    )

    if args.debug_sheet is not None:
        sample_names = [
            "Cleopatra_speaking_to_viewer_a18a6f7f.jpg",
            "Cleopatra_speaking_with_half-smirk_039f54ee.jpg",
            "King_Philip_holding_wine_goblet_41440616.jpg",
            "Prince_Alexander_stepping_forward_5be88c6e.jpg",
            "Queen_Olympias_emerges_from_shadow_01f64501.jpg",
            "Queen_at_tense_banquet_table_9140412e.jpg",
            "Noblewoman_in_Pella_court_cadeec02.jpg",
            "Bodyguard_lunges_at_king_940b6da2.jpg",
            "Map_showing_Macedonia_and_Egypt_bc680428.jpg",
        ]
        tiles: list[np.ndarray] = []
        tw, th = 480, 270
        for name in sample_names:
            p = assets_dir / name
            if not p.exists():
                continue
            rig = by_filename[name]
            img = cv2.imread(str(p))
            tile = cv2.resize(img, (tw, th))
            for key, color in (
                ("subjectBox", (255, 200, 0)),
                ("faceBox", (0, 255, 0)),
                ("eyeBox", (255, 80, 80)),
                ("mouthBox", (0, 120, 255)),
            ):
                b = rig[key]
                x0 = int(b["x"] * tw)
                y0 = int(b["y"] * th)
                x1 = int((b["x"] + b["width"]) * tw)
                y1 = int((b["y"] + b["height"]) * th)
                cv2.rectangle(tile, (x0, y0), (x1, y1), color, 2)
            label = f"{name[:20]} P={int(rig['isPortraitSubject'])} W={int(rig['isWideEnvironment'])} ({rig['confidence']:.2f})"
            cv2.putText(tile, label, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 2)
            cv2.putText(tile, label, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (20, 20, 20), 1)
            tiles.append(tile)
        if tiles:
            cols = 3
            rows = (len(tiles) + cols - 1) // cols
            while len(tiles) < rows * cols:
                tiles.append(np.zeros((th, tw, 3), dtype=np.uint8))
            grid = np.vstack([np.hstack(tiles[r * cols : (r + 1) * cols]) for r in range(rows)])
            args.debug_sheet.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(args.debug_sheet), grid)
            print(f"Wrote debug sheet: {args.debug_sheet}")


if __name__ == "__main__":
    main()
