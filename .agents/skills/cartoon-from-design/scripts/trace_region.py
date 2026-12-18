#!/usr/bin/env python3
"""从设计稿里"取色块 → 出轮廓点"，作为逐点描摹的起点。

用法:
  python3 trace_region.py ref.png X Y [--tol 14] [--eps 1.2] [--overlay out/trace.png] [--name body]

原理: 以 (X,Y) 为种子在 Lab 色彩空间做区域生长（floodFill，容差 tol），
取最大外轮廓，用 approxPolyDP(eps) 简化，输出 ref 像素坐标的点列（TS 数组）。
这是起点不是终点：描线、阴影、高光会把色块切碎，输出后要叠回设计稿放大检查，
手工增删点（尤其是嘴角、下巴、尾巴根部这些线条交汇处）。
"""
import argparse, json, sys
import cv2, numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('img'); ap.add_argument('x', type=int); ap.add_argument('y', type=int)
ap.add_argument('--tol', type=float, default=14); ap.add_argument('--eps', type=float, default=1.2)
ap.add_argument('--close', type=int, default=3, help='形态学闭运算核大小，用来补上描线造成的缝')
ap.add_argument('--overlay'); ap.add_argument('--name', default='region')
a = ap.parse_args()

bgr = cv2.imread(a.img); h, w = bgr.shape[:2]
lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
mask = np.zeros((h + 2, w + 2), np.uint8)
t = (a.tol,) * 3
cv2.floodFill(lab.copy(), mask, (a.x, a.y), 0, t, t, 4 | cv2.FLOODFILL_FIXED_RANGE | cv2.FLOODFILL_MASK_ONLY | (255 << 8))
m = mask[1:-1, 1:-1]
if a.close > 1:
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (a.close, a.close))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k)
cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
if not cs: sys.exit('no region')
c = max(cs, key=cv2.contourArea)
pts = cv2.approxPolyDP(c, a.eps, True)[:, 0, :].tolist()
print(f'// {a.name}: seed=({a.x},{a.y}) tol={a.tol} area={int(cv2.contourArea(c))} pts={len(pts)}', file=sys.stderr)
print(f'export const {a.name}: [number, number][] = {json.dumps(pts)};')
if a.overlay:
    o = bgr.copy(); o[m > 0] = (o[m > 0] * 0.5 + np.array([255, 0, 255]) * 0.5).astype(np.uint8)
    cv2.polylines(o, [np.array(pts)], True, (0, 0, 255), 1)
    for p in pts: cv2.circle(o, tuple(p), 2, (0, 255, 255), -1)
    cv2.imwrite(a.overlay, o)
