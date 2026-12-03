#!/usr/bin/env python3
"""Rolki z twarzą: wycina każdy kolejny napis (limonka na granatowej belce) do jednego arkusza PNG + transkrypcja z czasami.
Użycie: python3 narzedzia/rolki/napisy_twarz.py rolki/twarz_X.mp4 <out.png>  -> arkusz do obejrzenia + wypisuje mowę z czasami."""
import sys, subprocess, numpy as np, tempfile, pathlib
from PIL import Image, ImageDraw
mp4, out = sys.argv[1], sys.argv[2]
W, H = 1080, 1920
y0, y1 = 1150, 1650
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf", f"fps=10,crop={W}:{y1-y0}:0:{y0}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     capture_output=True, check=True).stdout
F = np.frombuffer(raw, dtype=np.uint8).reshape(-1, y1 - y0, W, 3).astype(int)
M = (F[..., 1] > 170) & (F[..., 0] > 140) & (F[..., 2] < 110) & (F[..., 1] - F[..., 2] > 100)
caps, last = [], None
for i, m in enumerate(M):
    if m.sum() < 300: 
        last = None; continue
    if last is None or (m ^ M[last]).sum() > 0.25 * max(m.sum(), M[last].sum()):
        caps.append(i); last = i
tiles = []
for i in caps:
    ys, xs = np.where(M[i]); a, b = max(ys.min() - 15, 0), min(ys.max() + 15, y1 - y0)
    im = Image.fromarray(F[i, a:b].astype("uint8")).resize((540, max(1, (b - a) // 2)))
    can = Image.new("RGB", (640, im.height), (0, 0, 0)); can.paste(im, (100, 0))
    ImageDraw.Draw(can).text((5, 5), f"{i/10:.1f}s", fill=(255, 255, 0)); tiles.append(can)
sheet = Image.new("RGB", (640, sum(t.height for t in tiles) or 10)); y = 0
for t in tiles: sheet.paste(t, (0, y)); y += t.height
sheet.save(out); print(len(caps), "napisów ->", out)
