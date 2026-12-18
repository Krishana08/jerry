#!/usr/bin/env python3
"""抽帧拼图审片：python3 contact_sheet.py out/sheet.png out/Full_*.png [--cols 4] [--w 480]
每格左上角标文件名，方便对照帧号挑问题。"""
import argparse
from PIL import Image, ImageDraw
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('imgs', nargs='+')
ap.add_argument('--cols', type=int, default=4); ap.add_argument('--w', type=int, default=480)
a = ap.parse_args()
ims = [Image.open(p).convert('RGB') for p in a.imgs]
H = int(a.w * ims[0].height / ims[0].width) + 20
rows = (len(ims) + a.cols - 1) // a.cols
S = Image.new('RGB', (a.w * a.cols, H * rows), 'white'); d = ImageDraw.Draw(S)
for i, (p, im) in enumerate(zip(a.imgs, ims)):
    im.thumbnail((a.w - 6, H - 22)); x, y = (i % a.cols) * a.w, (i // a.cols) * H
    S.paste(im, (x, y + 20)); d.text((x + 4, y + 4), f'{i} {p.split("/")[-1]}', fill='red')
S.save(a.out); print(a.out, S.size)
