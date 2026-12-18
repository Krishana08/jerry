#!/usr/bin/env python3
"""
Copies the 6 cohesive 3D CG anime plates from the artifact folder into
assets/images/ at 1920x1080, runs OpenCV YuNet 5-point facial landmark detection
on portrait plates, samples exact painted skin/lip/eyelid colors around each
landmark, and saves data/face_rigs.json for seamless Rhubarb lip-sync & blinks.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = ROOT.parent.parent
YUNET_MODEL = (
    WORKSPACE_ROOT
    / "05_Projects"
    / "cleopatra_vespera"
    / "scripts"
    / "models"
    / "face_detection_yunet_2023mar.onnx"
)
BRAIN_DIR = Path(
    r"C:\Users\brije\.gemini\antigravity\brain\6851567f-6098-46f3-b03b-9cda8f6e98a7"
)
IMAGES_DIR = ROOT / "assets" / "images"
DATA_DIR = ROOT / "data"

SOURCES = {
    "plate_01_banquet_wide.jpg": BRAIN_DIR
    / "macedonian_banquet_hall_establishing_v2_1797464952134.jpg",
    "plate_02_cleopatra_speak.jpg": BRAIN_DIR
    / "plate_02_cleopatra_speak_hero_1797464872544.jpg",
    "plate_03_cleopatra_react.jpg": BRAIN_DIR
    / "cleopatra_calculating_closeup_v3_1797464961938.jpg",
    "plate_04_philip_speak.jpg": BRAIN_DIR
    / "plate_04_philip_speak_hero_1797464894322.jpg",
    "plate_05_macro_goblet.jpg": BRAIN_DIR
    / "plate_cleopatra_chalice_scroll_macro_1797464923653.jpg",
    "plate_06_cleopatra_climax.jpg": BRAIN_DIR
    / "cleopatra_climax_direct_address_v2_1797464946900.jpg",
}

PORTRAIT_PLATES = {
    "plate_02_cleopatra_speak.jpg": "cleopatra",
    "plate_03_cleopatra_react.jpg": "cleopatra",
    "plate_04_philip_speak.jpg": "king_philip_ii",
    "plate_06_cleopatra_climax.jpg": "cleopatra",
}


def sample_rgb_hex(
    img_bgr: np.ndarray, x_px: float, y_px: float, radius: int = 4
) -> str:
    h, w = img_bgr.shape[:2]
    x0 = max(0, int(round(x_px)) - radius)
    x1 = min(w, int(round(x_px)) + radius + 1)
    y0 = max(0, int(round(y_px)) - radius)
    y1 = min(h, int(round(y_px)) + radius + 1)
    patch = img_bgr[y0:y1, x0:x1]
    if patch.size == 0:
        return "#8a5a44"
    med = np.median(patch.reshape(-1, 3), axis=0)
    b, g, r = int(med[0]), int(med[1]), int(med[2])
    return f"#{r:02x}{g:02x}{b:02x}"


def darken_hex(hex_color: str, factor: float = 0.65) -> str:
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    return f"#{int(r*factor):02x}{int(g*factor):02x}{int(b*factor):02x}"


def detect_rig(img_path: Path, character: str) -> dict[str, Any]:
    img_bgr = cv2.imread(str(img_path))
    assert img_bgr is not None, f"Failed to load {img_path}"
    h, w = img_bgr.shape[:2]

    detector = cv2.FaceDetectorYN.create(
        str(YUNET_MODEL), "", (w, h), 0.45, 0.3, 5000
    )
    _, faces = detector.detect(img_bgr)
    assert faces is not None and len(faces) > 0, f"No face detected in {img_path.name}"

    # Pick largest confident face
    face = max(faces, key=lambda f: float(f[2]) * float(f[3]))
    fx, fy, fw, fh = [float(v) for v in face[0:4]]
    re_x, re_y = float(face[4]), float(face[5])
    le_x, le_y = float(face[6]), float(face[7])
    nose_x, nose_y = float(face[8]), float(face[9])
    mr_x, mr_y = float(face[10]), float(face[11])
    ml_x, ml_y = float(face[12]), float(face[13])

    mc_x = (mr_x + ml_x) * 0.5
    mc_y_raw = (mr_y + ml_y) * 0.5
    mw = abs(ml_x - mr_x)
    mh = max(14.0, mw * 0.34)
    angle_deg = float(np.degrees(np.arctan2(ml_y - mr_y, ml_x - mr_x)))

    # Refine mc_y to the exact darkest painted lip-parting seam inside [mc_y_raw - 3, mc_y_raw + 18]
    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
    sx0 = max(0, int(round(mc_x - mw * 0.22)))
    sx1 = min(w, int(round(mc_x + mw * 0.22)))
    sy0 = max(0, int(round(mc_y_raw - 2)))
    sy1 = min(h, int(round(mc_y_raw + 18)))
    strip = gray[sy0:sy1, sx0:sx1]
    if strip.size > 0:
        row_means = strip.mean(axis=1)
        mc_y = float(sy0 + int(np.argmin(row_means)))
    else:
        mc_y = mc_y_raw

    # Sample directly inside painted upper/lower lip body around refined seam
    lip_mid = sample_rgb_hex(img_bgr, mc_x, mc_y + mw * 0.02, radius=3)
    lip_upper = sample_rgb_hex(img_bgr, mc_x, mc_y - mw * 0.042, radius=2)
    lip_lower = sample_rgb_hex(img_bgr, mc_x, mc_y + mw * 0.082, radius=3)
    # Lit facial skin immediately beside corners and just under lower lip highlight
    chin_skin = sample_rgb_hex(img_bgr, mc_x, mc_y + mw * 0.16, radius=4)
    cheek_skin = sample_rgb_hex(img_bgr, mc_x - mw * 0.62, mc_y + mw * 0.04, radius=4)
    eyelid_skin = sample_rgb_hex(img_bgr, (re_x + le_x) * 0.5, min(re_y, le_y) - fh * 0.055, radius=4)

    eye_dist = abs(le_x - re_x)
    eye_w = max(24.0, eye_dist * 0.44)
    eye_h = max(14.0, eye_w * 0.48)

    return {
        "file": f"assets/images/{img_path.name}",
        "character": character,
        "width": w,
        "height": h,
        "confidence": round(float(face[14]), 4),
        "faceBox": {
            "x": round(fx / w, 4),
            "y": round(fy / h, 4),
            "w": round(fw / w, 4),
            "h": round(fh / h, 4),
        },
        "eyes": {
            "right": {
                "cx": round(re_x, 1),
                "cy": round(re_y, 1),
                "w": round(eye_w, 1),
                "h": round(eye_h, 1),
            },
            "left": {
                "cx": round(le_x, 1),
                "cy": round(le_y, 1),
                "w": round(eye_w, 1),
                "h": round(eye_h, 1),
            },
            "angleDeg": round(angle_deg, 2),
        },
        "mouth": {
            "cx": round(mc_x, 1),
            "cy": round(mc_y, 1),
            "leftX": round(mr_x, 1),
            "leftY": round(mr_y, 1),
            "rightX": round(ml_x, 1),
            "rightY": round(ml_y, 1),
            "w": round(mw, 1),
            "h": round(mh, 1),
            "angleDeg": round(angle_deg, 2),
        },
        "palette": {
            "lipMid": lip_mid,
            "lipUpper": lip_upper,
            "lipLower": lip_lower,
            "lipEdge": darken_hex(lip_mid, 0.52),
            "chinSkin": chin_skin,
            "cheekSkin": cheek_skin,
            "eyelidSkin": eyelid_skin,
        },
    }


def main() -> None:
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    assert YUNET_MODEL.exists(), f"YuNet model missing at {YUNET_MODEL}"

    for dest_name, src_path in SOURCES.items():
        assert src_path.exists(), f"Missing generated plate: {src_path}"
        dest_path = IMAGES_DIR / dest_name
        with Image.open(src_path) as im:
            rgb = im.convert("RGB")
            if rgb.size != (1920, 1080):
                rgb = rgb.resize((1920, 1080), Image.Resampling.LANCZOS)
            rgb.save(dest_path, format="JPEG", quality=95)
        print(f"[COPIED] {dest_name} <- {src_path.name} (1920x1080)")

    rigs: dict[str, Any] = {}
    for plate_name, char_id in PORTRAIT_PLATES.items():
        rig = detect_rig(IMAGES_DIR / plate_name, char_id)
        rigs[plate_name] = rig
        print(
            f"[RIG] {plate_name}: mouth=({rig['mouth']['cx']}, {rig['mouth']['cy']}) "
            f"w={rig['mouth']['w']} angle={rig['mouth']['angleDeg']}deg "
            f"lip={rig['palette']['lipMid']} skin={rig['palette']['chinSkin']}"
        )

    out_path = DATA_DIR / "face_rigs.json"
    out_path.write_text(json.dumps(rigs, indent=2), encoding="utf-8")
    print(f"Wrote face rigs -> {out_path}")


if __name__ == "__main__":
    main()
