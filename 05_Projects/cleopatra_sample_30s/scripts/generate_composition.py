#!/usr/bin/env python3
"""
Generates clean, modular HyperFrames compositions (<180 lines each) with:
  - 8 non-overlapping timed visual scenes mounted sequentially on track 0
  - Zero duplicate media tags per composition & non-overlapping .clip sub-cuts
  - Rhubarb phoneme visemes (A-H, X) locked to YuNet landmarks with immediateRender:false
  - Mobile-safe >=28px typography, 2.32s closing title sting, and synced bottom captions
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
COMP_DIR = ROOT / "compositions"

AUDIO_MANIFEST = json.loads((DATA_DIR / "audio_manifest.json").read_text(encoding="utf-8"))
FACE_RIGS = json.loads((DATA_DIR / "face_rigs.json").read_text(encoding="utf-8"))

# Tight 30.000s timeline: ends speech at 27.679s so closing title sting holds 2.32s >= 2.00s
LINE_STARTS = {
    "line_01": 0.800,   # ends 5.963s
    "line_02": 6.300,   # ends 10.865s
    "line_03": 11.350,  # ends 14.932s (King Philip II)
    "line_04": 15.250,  # ends 18.369s
    "line_05": 18.650,  # ends 23.109s
    "line_06": 23.400,  # ends 27.679s
}


def get_line(lid: str) -> dict[str, Any]:
    for item in AUDIO_MANIFEST["lines"]:
        if item["id"] == lid:
            return item
    raise KeyError(lid)


def build_viseme_svg(rig_key: str, uid: str, aura: bool = False) -> str:
    rig = FACE_RIGS[rig_key]
    m = rig["mouth"]
    e = rig["eyes"]
    pal = rig["palette"]
    is_philip = rig["character"] == "king_philip_ii"

    cx, cy = m["cx"], m["cy"]
    ang = m["angleDeg"]
    # Exact corner-to-corner half-width so animated lips stay 1:1 with painted mouth
    rx = round(m["w"] * 0.43, 1)
    re = e["right"]
    le = e["left"]

    teeth_fill = "#a89382" if is_philip else "#cab7a5"
    teeth_opacity = "0.70" if is_philip else "0.78"
    blend_color = pal["cheekSkin"] if is_philip else pal["chinSkin"]

    shapes = {
        "A": {
            "mask_rx": rx * 0.86,
            "mask_ry": rx * 0.20,
            "cavity": f"M {-rx*0.86:.1f} 0 Q 0 {rx*0.07:.1f} {rx*0.86:.1f} 0 Q 0 {-rx*0.03:.1f} {-rx*0.86:.1f} 0 Z",
            "upper": f"M {-rx*0.92:.1f} 0 Q {-rx*0.32:.1f} {-rx*0.18:.1f} 0 {-rx*0.10:.1f} Q {rx*0.32:.1f} {-rx*0.18:.1f} {rx*0.92:.1f} 0 Q 0 {rx*0.03:.1f} {-rx*0.92:.1f} 0 Z",
            "lower": f"M {-rx*0.78:.1f} {rx*0.02:.1f} Q 0 {rx*0.24:.1f} {rx*0.78:.1f} {rx*0.02:.1f} Q 0 {rx*0.05:.1f} {-rx*0.78:.1f} {rx*0.02:.1f} Z",
            "teeth": "",
            "tongue": "",
        },
        "B": {
            "mask_rx": rx * 0.88,
            "mask_ry": rx * 0.28,
            "cavity": f"M {-rx*0.80:.1f} {-rx*0.03:.1f} Q 0 {-rx*0.08:.1f} {rx*0.80:.1f} {-rx*0.03:.1f} Q 0 {rx*0.20:.1f} {-rx*0.80:.1f} {-rx*0.03:.1f} Z",
            "upper": f"M {-rx*0.92:.1f} 0 Q {-rx*0.32:.1f} {-rx*0.21:.1f} 0 {-rx*0.12:.1f} Q {rx*0.32:.1f} {-rx*0.21:.1f} {rx*0.92:.1f} 0 Q 0 {-rx*0.06:.1f} {-rx*0.92:.1f} 0 Z",
            "lower": f"M {-rx*0.76:.1f} {rx*0.07:.1f} Q 0 {rx*0.30:.1f} {rx*0.76:.1f} {rx*0.07:.1f} Q 0 {rx*0.18:.1f} {-rx*0.76:.1f} {rx*0.07:.1f} Z",
            "teeth": f"M {-rx*0.56:.1f} {-rx*0.04:.1f} Q 0 {-rx*0.07:.1f} {rx*0.56:.1f} {-rx*0.04:.1f} L {rx*0.48:.1f} {rx*0.06:.1f} Q 0 {rx*0.08:.1f} {-rx*0.48:.1f} {rx*0.06:.1f} Z",
            "tongue": "",
        },
        "C": {
            "mask_rx": rx * 0.90,
            "mask_ry": rx * 0.36,
            "cavity": f"M {-rx*0.82:.1f} {-rx*0.03:.1f} Q 0 {-rx*0.10:.1f} {rx*0.82:.1f} {-rx*0.03:.1f} Q {rx*0.54:.1f} {rx*0.32:.1f} 0 {rx*0.34:.1f} Q {-rx*0.54:.1f} {rx*0.32:.1f} {-rx*0.82:.1f} {-rx*0.03:.1f} Z",
            "upper": f"M {-rx*0.94:.1f} {-rx*0.01:.1f} Q {-rx*0.32:.1f} {-rx*0.23:.1f} 0 {-rx*0.13:.1f} Q {rx*0.32:.1f} {-rx*0.23:.1f} {rx*0.94:.1f} {-rx*0.01:.1f} Q 0 {-rx*0.08:.1f} {-rx*0.94:.1f} {-rx*0.01:.1f} Z",
            "lower": f"M {-rx*0.78:.1f} {rx*0.12:.1f} Q 0 {rx*0.46:.1f} {rx*0.78:.1f} {rx*0.12:.1f} Q 0 {rx*0.32:.1f} {-rx*0.78:.1f} {rx*0.12:.1f} Z",
            "teeth": f"M {-rx*0.56:.1f} {-rx*0.06:.1f} Q 0 {-rx*0.09:.1f} {rx*0.56:.1f} {-rx*0.06:.1f} L {rx*0.48:.1f} {rx*0.06:.1f} Q 0 {rx*0.08:.1f} {-rx*0.48:.1f} {rx*0.06:.1f} Z",
            "tongue": f"M {-rx*0.42:.1f} {rx*0.25:.1f} Q 0 {rx*0.14:.1f} {rx*0.42:.1f} {rx*0.25:.1f} Q 0 {rx*0.33:.1f} {-rx*0.42:.1f} {rx*0.25:.1f} Z",
        },
        "D": {
            "mask_rx": rx * 0.90,
            "mask_ry": rx * 0.44,
            "cavity": f"M {-rx*0.80:.1f} {-rx*0.04:.1f} Q 0 {-rx*0.12:.1f} {rx*0.80:.1f} {-rx*0.04:.1f} Q {rx*0.56:.1f} {rx*0.46:.1f} 0 {rx*0.49:.1f} Q {-rx*0.56:.1f} {rx*0.46:.1f} {-rx*0.80:.1f} {-rx*0.04:.1f} Z",
            "upper": f"M {-rx*0.92:.1f} {-rx*0.02:.1f} Q {-rx*0.32:.1f} {-rx*0.24:.1f} 0 {-rx*0.14:.1f} Q {rx*0.32:.1f} {-rx*0.24:.1f} {rx*0.92:.1f} {-rx*0.02:.1f} Q 0 {-rx*0.10:.1f} {-rx*0.92:.1f} {-rx*0.02:.1f} Z",
            "lower": f"M {-rx*0.74:.1f} {rx*0.18:.1f} Q 0 {rx*0.60:.1f} {rx*0.74:.1f} {rx*0.18:.1f} Q 0 {rx*0.46:.1f} {-rx*0.74:.1f} {rx*0.18:.1f} Z",
            "teeth": f"M {-rx*0.56:.1f} {-rx*0.07:.1f} Q 0 {-rx*0.11:.1f} {rx*0.56:.1f} {-rx*0.07:.1f} L {rx*0.48:.1f} {rx*0.06:.1f} Q 0 {rx*0.09:.1f} {-rx*0.48:.1f} {rx*0.06:.1f} Z",
            "tongue": f"M {-rx*0.46:.1f} {rx*0.34:.1f} Q 0 {rx*0.20:.1f} {rx*0.46:.1f} {rx*0.34:.1f} Q 0 {rx*0.47:.1f} {-rx*0.46:.1f} {rx*0.34:.1f} Z",
        },
        "E": {
            "mask_rx": rx * 0.84,
            "mask_ry": rx * 0.34,
            "cavity": f"M {-rx*0.60:.1f} {rx*0.01:.1f} Q 0 {-rx*0.10:.1f} {rx*0.60:.1f} {rx*0.01:.1f} Q {rx*0.48:.1f} {rx*0.26:.1f} 0 {rx*0.28:.1f} Q {-rx*0.48:.1f} {rx*0.26:.1f} {-rx*0.60:.1f} {rx*0.01:.1f} Z",
            "upper": f"M {-rx*0.76:.1f} {rx*0.01:.1f} Q {-rx*0.24:.1f} {-rx*0.18:.1f} 0 {-rx*0.11:.1f} Q {rx*0.24:.1f} {-rx*0.18:.1f} {rx*0.76:.1f} {rx*0.01:.1f} Q 0 {-rx*0.07:.1f} {-rx*0.76:.1f} {rx*0.01:.1f} Z",
            "lower": f"M {-rx*0.66:.1f} {rx*0.10:.1f} Q 0 {rx*0.36:.1f} {rx*0.66:.1f} {rx*0.10:.1f} Q 0 {rx*0.24:.1f} {-rx*0.66:.1f} {rx*0.10:.1f} Z",
            "teeth": "",
            "tongue": f"M {-rx*0.34:.1f} {rx*0.20:.1f} Q 0 {rx*0.12:.1f} {rx*0.34:.1f} {rx*0.20:.1f} Q 0 {rx*0.26:.1f} {-rx*0.34:.1f} {rx*0.20:.1f} Z",
        },
        "F": {
            "mask_rx": rx * 0.80,
            "mask_ry": rx * 0.28,
            "cavity": f"M {-rx*0.44:.1f} {rx*0.02:.1f} Q 0 {-rx*0.08:.1f} {rx*0.44:.1f} {rx*0.02:.1f} Q {rx*0.36:.1f} {rx*0.20:.1f} 0 {rx*0.22:.1f} Q {-rx*0.36:.1f} {rx*0.20:.1f} {-rx*0.44:.1f} {rx*0.02:.1f} Z",
            "upper": f"M {-rx*0.64:.1f} {rx*0.02:.1f} Q 0 {-rx*0.16:.1f} {rx*0.64:.1f} {rx*0.02:.1f} Q 0 {-rx*0.05:.1f} {-rx*0.64:.1f} {rx*0.02:.1f} Z",
            "lower": f"M {-rx*0.56:.1f} {rx*0.08:.1f} Q 0 {rx*0.32:.1f} {rx*0.56:.1f} {rx*0.08:.1f} Q 0 {rx*0.20:.1f} {-rx*0.56:.1f} {rx*0.08:.1f} Z",
            "teeth": "",
            "tongue": "",
        },
        "G": {
            "mask_rx": rx * 0.86,
            "mask_ry": rx * 0.26,
            "cavity": f"M {-rx*0.74:.1f} {-rx*0.01:.1f} Q 0 {-rx*0.07:.1f} {rx*0.74:.1f} {-rx*0.01:.1f} Q 0 {rx*0.14:.1f} {-rx*0.74:.1f} {-rx*0.01:.1f} Z",
            "upper": f"M {-rx*0.88:.1f} {-rx*0.01:.1f} Q {-rx*0.28:.1f} {-rx*0.20:.1f} 0 {-rx*0.12:.1f} Q {rx*0.28:.1f} {-rx*0.20:.1f} {rx*0.88:.1f} {-rx*0.01:.1f} Q 0 {-rx*0.06:.1f} {-rx*0.88:.1f} {-rx*0.01:.1f} Z",
            "lower": f"M {-rx*0.74:.1f} {rx*0.05:.1f} Q 0 {rx*0.28:.1f} {rx*0.74:.1f} {rx*0.05:.1f} Q 0 {rx*0.13:.1f} {-rx*0.74:.1f} {rx*0.05:.1f} Z",
            "teeth": f"M {-rx*0.52:.1f} {-rx*0.03:.1f} L {rx*0.52:.1f} {-rx*0.03:.1f} L {rx*0.46:.1f} {rx*0.08:.1f} Q 0 {rx*0.10:.1f} {-rx*0.46:.1f} {rx*0.08:.1f} Z",
            "tongue": "",
        },
        "H": {
            "mask_rx": rx * 0.88,
            "mask_ry": rx * 0.34,
            "cavity": f"M {-rx*0.76:.1f} {-rx*0.02:.1f} Q 0 {-rx*0.10:.1f} {rx*0.76:.1f} {-rx*0.02:.1f} Q {rx*0.50:.1f} {rx*0.30:.1f} 0 {rx*0.32:.1f} Q {-rx*0.50:.1f} {rx*0.30:.1f} {-rx*0.76:.1f} {-rx*0.02:.1f} Z",
            "upper": f"M {-rx*0.90:.1f} 0 Q {-rx*0.30:.1f} {-rx*0.21:.1f} 0 {-rx*0.12:.1f} Q {rx*0.30:.1f} {-rx*0.21:.1f} {rx*0.90:.1f} 0 Q 0 {-rx*0.07:.1f} {-rx*0.90:.1f} 0 Z",
            "lower": f"M {-rx*0.74:.1f} {rx*0.10:.1f} Q 0 {rx*0.42:.1f} {rx*0.74:.1f} {rx*0.10:.1f} Q 0 {rx*0.30:.1f} {-rx*0.74:.1f} {rx*0.10:.1f} Z",
            "teeth": f"M {-rx*0.52:.1f} {-rx*0.05:.1f} Q 0 {-rx*0.07:.1f} {rx*0.52:.1f} {-rx*0.05:.1f} L {rx*0.44:.1f} {rx*0.05:.1f} Q 0 {rx*0.07:.1f} {-rx*0.44:.1f} {rx*0.05:.1f} Z",
            "tongue": f"M {-rx*0.40:.1f} {rx*0.22:.1f} Q 0 {rx*0.03:.1f} {rx*0.40:.1f} {rx*0.22:.1f} Q 0 {rx*0.30:.1f} {-rx*0.40:.1f} {rx*0.22:.1f} Z",
        },
    }

    viseme_groups = []
    for code, s in shapes.items():
        teeth_el = f'<path d="{s["teeth"]}" fill="{teeth_fill}" opacity="{teeth_opacity}" />' if s["teeth"] else ""
        tongue_el = f'<path d="{s["tongue"]}" fill="#6e2e28" opacity="0.86" />' if s["tongue"] else ""
        # Tight, soft-feathered inner cover ONLY behind lower moving jaw (never a halo outside lips)
        cover_el = (
            f'<ellipse cx="0" cy="{rx*0.12:.1f}" rx="{s["mask_rx"]:.1f}" ry="{s["mask_ry"]:.1f}" fill="url(#{uid}-skin-blend)" />'
            if code in ("C", "D", "E", "H")
            else ""
        )
        viseme_groups.append(
            f'<g id="{uid}-v-{code}" opacity="0">'
            f'{cover_el}'
            f'<path d="{s["cavity"]}" fill="#190807" />'
            f'{tongue_el}{teeth_el}'
            f'<path d="{s["upper"]}" fill="{pal["lipUpper"]}" opacity="0.90" />'
            f'<path d="{s["lower"]}" fill="{pal["lipLower"]}" opacity="0.94" />'
            f'</g>'
        )

    aura_svg = ""
    if aura:
        fb = rig["faceBox"]
        acx = (fb["x"] + fb["w"] * 0.5) * 1920
        acy = (fb["y"] + fb["h"] * 0.72) * 1080
        arx = fb["w"] * 1920 * 1.45
        ary = fb["h"] * 1080 * 1.35
        aura_svg = f'<g id="{uid}-aura" opacity="0.48"><ellipse cx="{acx:.1f}" cy="{acy:.1f}" rx="{arx:.1f}" ry="{ary:.1f}" fill="url(#{uid}-royal-aura)" /></g>'

    return (
        f'<svg class="rig-overlay" data-layout-ignore viewBox="0 0 1920 1080" width="1920" height="1080" aria-hidden="true">'
        f'<defs>'
        f'<radialGradient id="{uid}-skin-blend" cx="50%" cy="42%" r="52%">'
        f'<stop offset="0%" stop-color="{blend_color}" stop-opacity="0.88" />'
        f'<stop offset="55%" stop-color="{blend_color}" stop-opacity="0.55" />'
        f'<stop offset="100%" stop-color="{blend_color}" stop-opacity="0" />'
        f'</radialGradient>'
        f'<radialGradient id="{uid}-eye-lid" cx="50%" cy="50%" r="55%">'
        f'<stop offset="0%" stop-color="{pal["eyelidSkin"]}" stop-opacity="0.98" />'
        f'<stop offset="85%" stop-color="{pal["lipEdge"]}" stop-opacity="0.92" />'
        f'<stop offset="100%" stop-color="{pal["eyelidSkin"]}" stop-opacity="0" />'
        f'</radialGradient>'
        f'<radialGradient id="{uid}-royal-aura" cx="50%" cy="50%" r="50%">'
        f'<stop offset="0%" stop-color="#c9953b" stop-opacity="0.28" />'
        f'<stop offset="48%" stop-color="#7c4dff" stop-opacity="0.16" />'
        f'<stop offset="100%" stop-color="#7c4dff" stop-opacity="0" />'
        f'</radialGradient>'
        f'</defs>'
        f'{aura_svg}'
        f'<g id="{uid}-blinks" opacity="0">'
        f'<ellipse cx="{re["cx"]:.1f}" cy="{re["cy"]:.1f}" rx="{re["w"]*0.60:.1f}" ry="{re["h"]*0.56:.1f}" fill="url(#{uid}-eye-lid)" />'
        f'<path d="M {re["cx"]-re["w"]*0.55:.1f} {re["cy"]+2:.1f} Q {re["cx"]:.1f} {re["cy"]+re["h"]*0.45:.1f} {re["cx"]+re["w"]*0.55:.1f} {re["cy"]+2:.1f}" stroke="#120908" stroke-width="3.2" fill="none" stroke-linecap="round" />'
        f'<ellipse cx="{le["cx"]:.1f}" cy="{le["cy"]:.1f}" rx="{le["w"]*0.60:.1f}" ry="{le["h"]*0.56:.1f}" fill="url(#{uid}-eye-lid)" />'
        f'<path d="M {le["cx"]-le["w"]*0.55:.1f} {le["cy"]+2:.1f} Q {le["cx"]:.1f} {le["cy"]+le["h"]*0.45:.1f} {le["cx"]+le["w"]*0.55:.1f} {le["cy"]+2:.1f}" stroke="#120908" stroke-width="3.2" fill="none" stroke-linecap="round" />'
        f'</g>'
        f'<g transform="translate({cx:.1f}, {cy:.1f}) rotate({ang:.2f})">{"".join(viseme_groups)}</g>'
        f'</svg>'
    )


def build_viseme_data(
    line_id: str, scene_start: float, cut_local_start: float, cut_local_end: float
) -> list[list[Any]]:
    """Returns compact JSON-ready [val, t0, t1] arrays so inline JS stays <20 lines."""
    line = get_line(line_id)
    abs_line_start = LINE_STARTS[line_id]
    cut_abs0 = scene_start + cut_local_start
    cut_abs1 = scene_start + cut_local_end
    out: list[list[Any]] = []
    for cue in line["mouthCues"]:
        val = cue["value"]
        if val == "X":
            continue
        c0 = abs_line_start + float(cue["start"])
        c1 = abs_line_start + float(cue["end"])
        if c1 <= cut_abs0 or c0 >= cut_abs1:
            continue
        t0 = round(max(cut_local_start, c0 - scene_start), 3)
        t1 = round(min(cut_local_end - 0.02, c1 - scene_start), 3)
        if t1 - t0 >= 0.030:
            out.append([val, t0, t1])
    return out


SHARED_CSS = """
  * { margin: 0; padding: 0; box-sizing: border-box; }
  #root { position: absolute; inset: 0; overflow: hidden; background: #090707; font-family: 'Inter', sans-serif; }
  .stage-clip { position: absolute; inset: 0; overflow: hidden; }
  .cam-stage { position: absolute; inset: 0; transform-origin: center center; }
  .plate-img { position: absolute; inset: 0; width: 1920px; height: 1080px; object-fit: cover; display: block; }
  .rig-overlay { position: absolute; inset: 0; width: 1920px; height: 1080px; pointer-events: none; }
  .vignette { position: absolute; inset: 0; background: radial-gradient(ellipse at center, rgba(10,6,6,0) 54%, rgba(7,4,4,0.68) 100%); pointer-events: none; }
  .ember { position: absolute; width: 8px; height: 8px; border-radius: 50%; background: radial-gradient(circle, rgba(255,214,130,0.92) 0%, rgba(226,130,45,0) 72%); pointer-events: none; }
  .nameplate {
    position: absolute; left: 64px; top: 96px;
    border-left: 4px solid #d4a64a; padding: 10px 22px;
    background: linear-gradient(90deg, rgba(12,9,8,0.86) 0%, rgba(12,9,8,0.16) 100%);
    pointer-events: none;
  }
  .tag-main { font-family: 'Playfair Display', serif; font-size: 38px; font-weight: 700; letter-spacing: 0.12em; color: #f5e2ba; line-height: 1.15; }
  .tag-sub { font-family: 'Inter', sans-serif; font-size: 28px; font-weight: 600; letter-spacing: 0.14em; color: #d4a64a; margin-top: 4px; }
"""

JS_CUES_HELPER = """
    function bindRig(tl, uid, cues, blinks) {
      const seen = {};
      for (const [val, t0, t1] of cues) {
        const sel = "#" + uid + "-v-" + val;
        const fi = Math.min(0.025, (t1 - t0) * 0.35);
        const fo = Math.min(0.028, (t1 - t0) * 0.35);
        const first = !seen[sel];
        seen[sel] = true;
        tl.fromTo(sel, { opacity: 0 }, { opacity: 1, duration: fi, ease: "none", immediateRender: first }, t0);
        tl.fromTo(sel, { opacity: 1 }, { opacity: 0, duration: fo, ease: "none", immediateRender: false }, Math.max(t0 + fi, t1 - fo));
      }
      blinks.forEach((bt, i) => {
        const sel = "#" + uid + "-blinks";
        tl.fromTo(sel, { opacity: 0 }, { opacity: 1, duration: 0.08, ease: "power2.in", immediateRender: i === 0 }, bt);
        tl.fromTo(sel, { opacity: 1 }, { opacity: 0, duration: 0.10, ease: "power2.out", immediateRender: false }, bt + 0.10);
      });
    }
"""


def write_scene_file(filename: str, comp_id: str, start: float, duration: float, extra_css: str, body: str, script: str) -> None:
    html = f"""<template>
  <style>
{SHARED_CSS}
{extra_css}
  </style>
  <div id="root" data-composition-id="{comp_id}" data-start="{start:.3f}" data-duration="{duration:.3f}" data-width="1920" data-height="1080">
{body}
    <div class="vignette" data-layout-ignore></div>
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{JS_CUES_HELPER}
{script}
    window.__timelines["{comp_id}"] = tl;
    tl.seek(0);
  </script>
</template>
"""
    (COMP_DIR / filename).write_text(html, encoding="utf-8")


def build_all_scenes() -> list[tuple[str, str, float, float]]:
    # Modular sequential scenes: 1 distinct image per scene file (zero duplicate_media_discovery_risk, <180 lines each!)
    scenes_meta: list[tuple[str, str, float, float]] = []

    # 1. Macro goblet cold open (0.00 -> 1.80)
    write_scene_file(
        "s01_goblet_open.html",
        "s01_goblet_open",
        0.00,
        1.80,
        "",
        """    <div class="stage-clip" data-layout-allow-overflow>
      <div id="cam-01" class="cam-stage">
        <img class="plate-img" src="assets/images/plate_05_macro_goblet.jpg" alt="Wine goblet and map" />
      </div>
      <div id="emb-01" class="ember" data-layout-ignore></div>
    </div>""",
        """    tl.fromTo("#cam-01", { scale: 1.05, x: 24, y: 10 }, { scale: 1.15, x: -16, y: -6, duration: 1.80, ease: "sine.inOut" }, 0);
    tl.fromTo("#emb-01", { x: 340, y: 880, opacity: 0.35 }, { x: 400, y: 380, opacity: 0.72, duration: 1.80, ease: "none" }, 0);""",
    )
    scenes_meta.append(("s01_goblet_open", "compositions/s01_goblet_open.html", 0.00, 1.80))

    # 2. Wide Banquet Hall (1.80 -> 4.10, dur 2.30)
    write_scene_file(
        "s02_banquet_wide.html",
        "s02_banquet_wide",
        1.80,
        2.30,
        "",
        """    <div class="stage-clip" data-layout-allow-overflow>
      <div id="cam-02" class="cam-stage">
        <img class="plate-img" src="assets/images/plate_01_banquet_wide.jpg" alt="Macedonian banquet hall" />
      </div>
      <div id="emb-02" class="ember" data-layout-ignore></div>
    </div>""",
        """    tl.fromTo("#cam-02", { scale: 1.08, x: 46, y: -6 }, { scale: 1.01, x: -30, y: 6, duration: 2.30, ease: "sine.inOut" }, 0);
    tl.fromTo("#emb-02", { x: 1460, y: 920, opacity: 0.28 }, { x: 1400, y: 360, opacity: 0.65, duration: 2.30, ease: "none" }, 0);""",
    )
    scenes_meta.append(("s02_banquet_wide", "compositions/s02_banquet_wide.html", 1.80, 2.30))

    # 3. Cleopatra Speaking Hero + Entrance Tag (4.10 -> 6.50, dur 2.40)
    c03_cues = build_viseme_data("line_01", 4.10, 0.0, 2.00) + build_viseme_data("line_02", 4.10, 2.15, 2.40)
    write_scene_file(
        "s03_cleo_speak.html",
        "s03_cleo_speak",
        4.10,
        2.40,
        "",
        f"""    <div class="stage-clip" data-layout-allow-overflow>
      <div id="cam-03" class="cam-stage">
        <img class="plate-img" src="assets/images/plate_02_cleopatra_speak.jpg" alt="Cleopatra Vespera" />
        {build_viseme_svg("plate_02_cleopatra_speak.jpg", "r03", aura=True)}
      </div>
      <div id="np-cleo" class="nameplate">
        <div class="tag-main">CLEOPATRA VII</div>
        <div class="tag-sub">VESPERA · 337 BC</div>
      </div>
    </div>""",
        f"""    tl.fromTo("#cam-03", {{ scale: 1.02, x: -8, y: 4 }}, {{ scale: 1.07, x: 6, y: -4, duration: 2.40, ease: "sine.inOut" }}, 0);
    tl.fromTo("#np-cleo", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.28, ease: "power3.out" }}, 0.12);
    tl.fromTo("#np-cleo", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.22, ease: "power2.in", immediateRender: false }}, 2.10);
    bindRig(tl, "r03", {json.dumps(c03_cues)}, [1.10]);""",
    )
    scenes_meta.append(("s03_cleo_speak", "compositions/s03_cleo_speak.html", 4.10, 2.40))

    # 4. Cleopatra Calculating Side-Angle (6.50 -> 8.80, dur 2.30)
    c04_cues = build_viseme_data("line_02", 6.50, 0.0, 2.30)
    write_scene_file(
        "s04_cleo_react.html",
        "s04_cleo_react",
        6.50,
        2.30,
        "",
        f"""    <div class="stage-clip" data-layout-allow-overflow>
      <div id="cam-04" class="cam-stage">
        <img class="plate-img" src="assets/images/plate_03_cleopatra_react.jpg" alt="Cleopatra calculating" />
        {build_viseme_svg("plate_03_cleopatra_react.jpg", "r04", aura=True)}
      </div>
    </div>""",
        f"""    tl.fromTo("#cam-04", {{ scale: 1.03, x: 8, y: 0 }}, {{ scale: 1.08, x: -8, y: -5, duration: 2.30, ease: "sine.inOut" }}, 0);
    bindRig(tl, "r04", {json.dumps(c04_cues)}, [1.15]);""",
    )
    scenes_meta.append(("s04_cleo_react", "compositions/s04_cleo_react.html", 6.50, 2.30))

    # 5. Macro Serpent Ring & Scroll (8.80 -> 11.15, dur 2.35)
    write_scene_file(
        "s05_macro_map.html",
        "s05_macro_map",
        8.80,
        2.35,
        "",
        """    <div class="stage-clip" data-layout-allow-overflow>
      <div id="cam-05" class="cam-stage">
        <img class="plate-img" src="assets/images/plate_05_macro_goblet.jpg" alt="Serpent ring and map scroll" />
      </div>
      <div id="emb-05" class="ember" data-layout-ignore></div>
    </div>""",
        """    tl.fromTo("#cam-05", { scale: 1.18, x: -64, y: -22 }, { scale: 1.28, x: -94, y: -34, duration: 2.35, ease: "sine.inOut" }, 0);
    tl.fromTo("#emb-05", { x: 1180, y: 820, opacity: 0.30 }, { x: 1240, y: 240, opacity: 0.65, duration: 2.35, ease: "none" }, 0);""",
    )
    scenes_meta.append(("s05_macro_map", "compositions/s05_macro_map.html", 8.80, 2.35))

    # 6. King Philip II Challenge + Punch-In Cut on same plate (11.15 -> 15.05, dur 3.90)
    c06_cues = build_viseme_data("line_03", 11.15, 0.0, 3.90)
    write_scene_file(
        "s06_philip_speak.html",
        "s06_philip_speak",
        11.15,
        3.90,
        "",
        f"""    <div class="stage-clip" data-layout-allow-overflow>
      <div id="cam-06" class="cam-stage">
        <img class="plate-img" src="assets/images/plate_04_philip_speak.jpg" alt="King Philip II" />
        {build_viseme_svg("plate_04_philip_speak.jpg", "r06", aura=False)}
      </div>
      <div id="np-philip" class="nameplate">
        <div class="tag-main">KING PHILIP II</div>
        <div class="tag-sub">OF MACEDON</div>
      </div>
    </div>""",
        f"""    tl.fromTo("#cam-06", {{ scale: 1.02, x: 10, y: 2 }}, {{ scale: 1.07, x: -6, y: -4, duration: 2.15, ease: "sine.inOut" }}, 0);
    tl.fromTo("#cam-06", {{ scale: 1.13, x: -12, y: 18 }}, {{ scale: 1.19, x: -22, y: 24, duration: 1.75, ease: "power1.out", immediateRender: false }}, 2.15);
    tl.fromTo("#np-philip", {{ opacity: 0, x: -24 }}, {{ opacity: 1, x: 0, duration: 0.28, ease: "power3.out" }}, 0.14);
    tl.fromTo("#np-philip", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.24, ease: "power2.in", immediateRender: false }}, 1.92);
    bindRig(tl, "r06", {json.dumps(c06_cues)}, [0.95, 2.85]);""",
    )
    scenes_meta.append(("s06_philip_speak", "compositions/s06_philip_speak.html", 11.15, 3.90))

    # 7. Cleopatra Internal Retort ("He doesn't know he raised the dynasty...") (15.05 -> 17.10, dur 2.05)
    c07_cues = build_viseme_data("line_04", 15.05, 0.0, 2.05)
    write_scene_file(
        "s07_cleo_thought.html",
        "s07_cleo_thought",
        15.05,
        2.05,
        "",
        f"""    <div class="stage-clip" data-layout-allow-overflow>
      <div id="cam-07" class="cam-stage">
        <img class="plate-img" src="assets/images/plate_03_cleopatra_react.jpg" alt="Cleopatra reaction" />
        {build_viseme_svg("plate_03_cleopatra_react.jpg", "r07", aura=True)}
      </div>
    </div>""",
        f"""    tl.fromTo("#cam-07", {{ scale: 1.05, x: -10, y: 4 }}, {{ scale: 1.11, x: 8, y: -4, duration: 2.05, ease: "sine.inOut" }}, 0);
    bindRig(tl, "r07", {json.dumps(c07_cues)}, [0.95]);""",
    )
    scenes_meta.append(("s07_cleo_thought", "compositions/s07_cleo_thought.html", 15.05, 2.05))

    # 8. Wide Hall Re-Frame ("that claims his crown.") (17.10 -> 18.55, dur 1.45)
    write_scene_file(
        "s08_hall_tension.html",
        "s08_hall_tension",
        17.10,
        1.45,
        "",
        """    <div class="stage-clip" data-layout-allow-overflow>
      <div id="cam-08" class="cam-stage">
        <img class="plate-img" src="assets/images/plate_01_banquet_wide.jpg" alt="Hall tension" />
      </div>
    </div>""",
        """    tl.fromTo("#cam-08", { scale: 1.14, x: -42, y: 12 }, { scale: 1.22, x: -16, y: -4, duration: 1.45, ease: "sine.inOut" }, 0);""",
    )
    scenes_meta.append(("s08_hall_tension", "compositions/s08_hall_tension.html", 17.10, 1.45))

    # 9. Cleopatra Spoken Reply ("Just a Macedonian exile, my King.") (18.55 -> 21.15, dur 2.60)
    c09_cues = build_viseme_data("line_05", 18.55, 0.0, 2.60)
    write_scene_file(
        "s09_cleo_reply.html",
        "s09_cleo_reply",
        18.55,
        2.60,
        "",
        f"""    <div class="stage-clip" data-layout-allow-overflow>
      <div id="cam-09" class="cam-stage">
        <img class="plate-img" src="assets/images/plate_02_cleopatra_speak.jpg" alt="Cleopatra dialogue" />
        {build_viseme_svg("plate_02_cleopatra_speak.jpg", "r09", aura=True)}
      </div>
    </div>""",
        f"""    tl.fromTo("#cam-09", {{ scale: 1.03, x: 8, y: 2 }}, {{ scale: 1.09, x: -6, y: -4, duration: 2.60, ease: "sine.inOut" }}, 0);
    bindRig(tl, "r09", {json.dumps(c09_cues)}, [1.10]);""",
    )
    scenes_meta.append(("s09_cleo_reply", "compositions/s09_cleo_reply.html", 18.55, 2.60))

    # 10. Climax Direct Address ("Cleopatra never stepped foot here. Let Philip drink...") (21.15 -> 27.68, dur 6.53)
    c10_cues = build_viseme_data("line_05", 21.15, 0.0, 2.15) + build_viseme_data("line_06", 21.15, 2.15, 6.53)
    write_scene_file(
        "s10_cleo_climax.html",
        "s10_cleo_climax",
        21.15,
        6.53,
        "",
        f"""    <div class="stage-clip" data-layout-allow-overflow>
      <div id="cam-10" class="cam-stage">
        <img class="plate-img" src="assets/images/plate_06_cleopatra_climax.jpg" alt="Cleopatra climax" />
        {build_viseme_svg("plate_06_cleopatra_climax.jpg", "r10", aura=True)}
      </div>
      <div id="emb-10" class="ember" data-layout-ignore></div>
    </div>""",
        f"""    tl.fromTo("#cam-10", {{ scale: 1.02, x: 10, y: 0 }}, {{ scale: 1.08, x: 24, y: -6, duration: 2.25, ease: "sine.inOut" }}, 0);
    tl.fromTo("#cam-10", {{ scale: 1.12, x: 36, y: 12 }}, {{ scale: 1.22, x: 54, y: 20, duration: 4.28, ease: "power1.inOut", immediateRender: false }}, 2.25);
    tl.fromTo("#emb-10", {{ x: 1460, y: 940, opacity: 0.25 }}, {{ x: 1410, y: 220, opacity: 0.65, duration: 6.53, ease: "none" }}, 0);
    bindRig(tl, "r10", {json.dumps(c10_cues)}, [1.15, 3.60, 5.55]);""",
    )
    scenes_meta.append(("s10_cleo_climax", "compositions/s10_cleo_climax.html", 21.15, 6.53))

    # 11. Closing Obsidian & Gold Title Sting Card (27.68 -> 30.00, dur 2.32 >= 2.00s readable floor!)
    sting_css = """
  #s11-sting {
    position: absolute; inset: 0;
    background: radial-gradient(circle at 50% 45%, #1d1410 0%, #090707 72%);
    display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center;
  }
  #s11-kicker { font-family: 'Inter', sans-serif; font-size: 28px; font-weight: 600; letter-spacing: 0.34em; color: #d4a64a; margin-bottom: 18px; }
  #s11-title { font-family: 'Playfair Display', serif; font-size: 76px; font-weight: 700; letter-spacing: 0.08em; color: #f7ead0; line-height: 1.12; }
  #s11-rule { width: 380px; height: 3px; background: linear-gradient(90deg, rgba(212,166,74,0), #d4a64a, rgba(212,166,74,0)); margin: 26px auto 24px; }
  #s11-sub { font-family: 'Inter', sans-serif; font-size: 28px; font-weight: 500; letter-spacing: 0.16em; color: #cbb99e; }
"""
    write_scene_file(
        "s11_title_sting.html",
        "s11_title_sting",
        27.68,
        2.32,
        sting_css,
        """    <div id="s11-sting">
      <div id="s11-kicker">SECRETIVE HISTORY</div>
      <div id="s11-title">CLEOPATRA IN MACEDONIA</div>
      <div id="s11-rule"></div>
      <div id="s11-sub">337 BC · SAMPLE</div>
    </div>""",
        """    tl.fromTo("#s11-sting", { opacity: 0 }, { opacity: 1, duration: 0.16, ease: "power3.out" }, 0);
    tl.fromTo("#s11-kicker", { opacity: 0, y: 12 }, { opacity: 1, y: 0, duration: 0.22, ease: "power3.out" }, 0.04);
    tl.fromTo("#s11-title", { opacity: 0 }, { opacity: 1, duration: 0.22, ease: "power2.out" }, 0.06);
    tl.fromTo("#s11-title", { scale: 0.97 }, { scale: 1.02, duration: 2.10, ease: "power1.out" }, 0.06);
    tl.fromTo("#s11-rule", { scaleX: 0 }, { scaleX: 1, duration: 0.45, ease: "power3.out" }, 0.08);
    tl.fromTo("#s11-sub", { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.26, ease: "power2.out" }, 0.14);""",
    )
    scenes_meta.append(("s11_title_sting", "compositions/s11_title_sting.html", 27.68, 2.32))
    return scenes_meta


def write_captions_overlay() -> None:
    """Uses timed .clip subtitles so inactive lines are never in layout occlusion at any frame."""
    sub_blocks: list[str] = []
    sub_tweens: list[str] = []
    idx = 0

    for line in AUDIO_MANIFEST["lines"]:
        lid = line["id"]
        l_start = LINE_STARTS[lid]
        speaker_cls = "sub-philip" if line["speaker"] == "king_philip_ii" else "sub-cleo"
        for cue in line["subtitleCues"]:
            idx += 1
            sid = f"sub-{idx}"
            t0 = round(l_start + float(cue["start"]), 3)
            t1 = round(l_start + float(cue["end"]), 3)
            dur = round(max(0.45, t1 - t0), 3)
            sub_blocks.append(
                f'<div id="{sid}" class="clip sub-slot" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="1" data-layout-allow-caption-zone>'
                f'<span id="{sid}-inner" class="sub-pill {speaker_cls}">{cue["text"]}</span></div>'
            )
            sub_tweens.append(
                f'tl.fromTo("#{sid}-inner", {{ opacity: 0, y: 8 }}, {{ opacity: 1, y: 0, duration: 0.08, ease: "power2.out" }}, {t0:.3f});'
            )

    html = f"""<template>
  <style>
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    #root {{ position: absolute; inset: 0; overflow: hidden; pointer-events: none; font-family: 'Inter', sans-serif; }}
    #brand-bug {{
      position: absolute; top: 44px; right: 56px;
      font-size: 28px; font-weight: 600; letter-spacing: 0.20em;
      color: rgba(242, 222, 180, 0.78);
      text-shadow: 0 2px 10px rgba(0,0,0,0.88);
    }}
    .sub-slot {{
      position: absolute; left: 100px; right: 100px; bottom: 56px; height: 84px;
      display: flex; align-items: center; justify-content: center;
      pointer-events: none;
    }}
    .sub-pill {{
      padding: 12px 30px; border-radius: 6px;
      background: rgba(9, 7, 7, 0.84);
      font-family: 'Inter', sans-serif; font-size: 33px; font-weight: 600;
      letter-spacing: 0.01em; color: #f7f1e6; white-space: nowrap;
      text-shadow: 0 2px 8px rgba(0,0,0,0.92);
    }}
    .sub-cleo {{ border-bottom: 3px solid rgba(212, 166, 74, 0.88); }}
    .sub-philip {{ border-bottom: 3px solid rgba(196, 69, 54, 0.92); color: #ffe8db; }}
  </style>
  <div id="root" data-composition-id="captions_overlay" data-start="0" data-duration="30" data-width="1920" data-height="1080">
    <div id="brand-bug" class="clip" data-start="0.15" data-duration="27.45" data-track-index="0">SECRETIVE HISTORY · 337 BC</div>
    {chr(10).join("    " + b for b in sub_blocks)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    {chr(10).join("    " + tw for tw in sub_tweens)}
    window.__timelines["captions_overlay"] = tl;
    tl.seek(0);
  </script>
</template>
"""
    (COMP_DIR / "captions_overlay.html").write_text(html, encoding="utf-8")


def write_index_html(scenes_meta: list[tuple[str, str, float, float]]) -> None:
    scene_hosts = []
    for cid, src, t0, dur in scenes_meta:
        scene_hosts.append(
            f'      <div id="{cid}" class="clip" data-composition-id="{cid}" data-composition-src="{src}" '
            f'data-start="{t0:.3f}" data-duration="{dur:.3f}" data-track-index="0" data-track-kind="graphics" '
            f'data-width="1920" data-height="1080"></div>'
        )

    audio_tags: list[str] = []
    for line in AUDIO_MANIFEST["lines"]:
        lid = line["id"]
        t0 = LINE_STARTS[lid]
        dur = float(line["duration"])
        audio_tags.append(
            f'      <audio id="vo-{lid}" class="clip" src="{line["audio_src"]}" data-start="{t0:.3f}" data-duration="{dur:.3f}" data-volume="1.05" data-track-index="3"></audio>'
        )

    sfx_events = [
        ("sfx-goblet-open", "assets/audio/sfx_goblet.wav", 0.15, 1.10, 0.72),
        ("sfx-whoosh-1", "assets/audio/sfx_whoosh.wav", 6.10, 0.55, 0.65),
        ("sfx-goblet-philip", "assets/audio/sfx_goblet.wav", 11.05, 1.10, 0.85),
        ("sfx-whoosh-2", "assets/audio/sfx_whoosh.wav", 18.25, 0.55, 0.65),
        ("sfx-climax-sting", "assets/audio/sfx_sting.wav", 27.68, 2.20, 0.90),
    ]
    for sid, src, t0, dur, vol in sfx_events:
        audio_tags.append(
            f'      <audio id="{sid}" class="clip" src="{src}" data-start="{t0:.2f}" data-duration="{dur:.2f}" data-volume="{vol:.2f}" data-track-index="2"></audio>'
        )

    audio_tags.append(
        '      <audio id="bgm-underscore" class="clip" src="assets/audio/bgm.wav" data-start="0" data-duration="30" data-volume="0.30" data-fade-in="0.8" data-fade-out="1.4" data-track-index="4"></audio>'
    )

    html = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      :root {{ --ground: #090707; --ink: #f7ead0; --font-display: 'Playfair Display', serif; }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1920px; height: 1080px; overflow: hidden; background: var(--ground); }}
      #root {{ position: relative; width: 1920px; height: 1080px; overflow: hidden; background: var(--ground); }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="30" data-width="1920" data-height="1080">
{chr(10).join(scene_hosts)}
      <div id="captions_overlay" class="clip" data-composition-id="captions_overlay" data-composition-src="compositions/captions_overlay.html" data-start="0" data-duration="30" data-track-index="1" data-track-kind="captions" data-width="1920" data-height="1080"></div>
{chr(10).join(audio_tags)}
    </div>
    <script>
      const tl = gsap.timeline({{ paused: true }});
      tl.to({{}}, {{ duration: 30 }}, 0);
      window.__timelines["main"] = tl;
      tl.seek(0);
    </script>
  </body>
</html>
"""
    (ROOT / "index.html").write_text(html, encoding="utf-8")


def main() -> None:
    if COMP_DIR.exists():
        shutil.rmtree(COMP_DIR)
    COMP_DIR.mkdir(parents=True, exist_ok=True)
    scenes_meta = build_all_scenes()
    write_captions_overlay()
    write_index_html(scenes_meta)
    print(f"[OK] Generated {len(scenes_meta)} modular scene files + captions_overlay + index.html")


if __name__ == "__main__":
    main()
