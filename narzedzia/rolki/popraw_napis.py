#!/usr/bin/env python3
"""Poprawka jednego napisu w gotowej rolce (typ z kartami, napis biały w pasie 1230–1560 px).

Użycie: python3 narzedzia/rolki/popraw_napis.py <nazwa_z_reels.json> <czas_w_napisie_s> "<nowy napis>"
Znajduje granice napisu, który jest na ekranie w podanej chwili (różnice klatek w pasie napisów),
renderuje ten sam kadr z nowym napisem (build.render_png) i nakłada pas na wideo w tych granicach.
Karta = ta z segmentu reels.json aktywnego w tej chwili (podaj --card N, jeśli trzeba).
"""
import sys, json, subprocess, pathlib, tempfile, shutil
import numpy as np
sys.path.insert(0, "/home/claude/-padel-news-grafiki/narzedzia"); sys.path.insert(0, "/home/claude/-padel-news-grafiki/narzedzia/rolki")
import build as B

REPO = pathlib.Path("/home/claude/-padel-news-grafiki")
name, t0, text = sys.argv[1], float(sys.argv[2]), sys.argv[3]
mp4 = REPO / "rolki" / f"{name}.mp4"
cfg = json.load(open(REPO / "narzedzia/rolki/reels.json", encoding="utf-8"))[name]
card_i = int(sys.argv[sys.argv.index("--card") + 1]) if "--card" in sys.argv else None

raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp4), "-vf", "crop=1080:330:0:1230,scale=270:82,format=gray",
                      "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
F = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 82, 270).astype(int)
fps = 30.0
d = [0] + [abs(F[i] - F[i - 1]).mean() for i in range(1, len(F))]
k = int(round(t0 * fps))
a = k
while a > 0 and d[a] <= 1: a -= 1
b = k + 1
while b < len(F) and d[b] <= 1: b += 1
ts, te = a / fps, b / fps
print(f"napis na ekranie: {ts:.3f}–{te:.3f} s")

if card_i is None:
    # karta widoczna w tej chwili: porównaj kadr z renderami kart
    with tempfile.TemporaryDirectory() as tmp:
        fr = f"{tmp}/fr.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t0), "-i", str(mp4), "-frames:v", "1", fr], check=True)
        best = None
        for i, c in enumerate(cfg["cards"]):
            out = pathlib.Path(f"{tmp}/c{i}.png"); B.render_png(c, "", out)
            r = subprocess.run(["compare", "-metric", "RMSE", "-extract", "1080x1100+0+0", str(out), fr, "null:"],
                               capture_output=True, text=True).stderr
            try: v = float(r.split("(")[1].split(")")[0])
            except Exception: v = 9
            if best is None or v < best[0]: best = (v, i)
        card_i = best[1]
print("karta:", card_i, cfg["cards"][card_i].get("title"))

with tempfile.TemporaryDirectory() as tmp:
    png = pathlib.Path(f"{tmp}/fix.png"); B.render_png(cfg["cards"][card_i], text, png)
    band = f"{tmp}/band.png"
    subprocess.run(["convert", str(png), "-crop", "1080x330+0+1230", "+repage", band], check=True)
    out = f"{tmp}/out.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-loop", "1", "-i", band, "-filter_complex",
                    f"[0:v][1:v]overlay=0:1230:enable='between(t,{ts - 0.005:.3f},{te - 0.02:.3f})':shortest=1,format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "copy", "-movflags", "+faststart", out], check=True)
    shutil.copy(out, mp4)
print("zapisano", mp4)
