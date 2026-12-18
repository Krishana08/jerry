#!/usr/bin/env python3
"""局部放大对比（左设计稿 / 右矢量渲染），自查最有用的一张图。
python3 side_by_side.py ref.png render.png out.png x0,y0,x1,y1 [x0,y0,x1,y1 ...] [--h 380]
两张图需同尺寸同构图（例如用 Compare/Overlay 合成把角色摆在设计稿同一位置渲染）。"""
import argparse
from PIL import Image
ap = argparse.ArgumentParser(); ap.add_argument('ref'); ap.add_argument('render'); ap.add_argument('out')
ap.add_argument('boxes', nargs='+'); ap.add_argument('--h', type=int, default=380)
a = ap.parse_args()
A = Image.open(a.ref).convert('RGB'); B = Image.open(a.render).convert('RGB').resize(A.size)
rows = []
for bx in a.boxes:
    x0, y0, x1, y1 = map(int, bx.split(',')); k = a.h / (y1 - y0); sz = (int((x1 - x0) * k), a.h)
    r = Image.new('RGB', (sz[0] * 2 + 10, a.h), 'white')
    r.paste(A.crop((x0, y0, x1, y1)).resize(sz, Image.LANCZOS), (0, 0))
    r.paste(B.crop((x0, y0, x1, y1)).resize(sz, Image.LANCZOS), (sz[0] + 10, 0)); rows.append(r)
W = max(r.width for r in rows); o = Image.new('RGB', (W, sum(r.height + 10 for r in rows)), 'white'); y = 0
for r in rows: o.paste(r, (0, y)); y += r.height + 10
o.save(a.out); print(a.out, o.size)
