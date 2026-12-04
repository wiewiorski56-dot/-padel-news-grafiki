#!/usr/bin/env python3
"""Kontrola po zmianie tła (tlo.py): OCR napisów i kart w oryginale i w nowej wersji co 0,5 s.
Tekst musi być ten sam (dźwięk jest kopiowany bez zmian). Użycie: porownaj_ocr.py stara.mp4 nowa.mp4"""
import sys, subprocess, tempfile, pathlib, difflib
def ocr(mp4, t, crop):
    with tempfile.TemporaryDirectory() as d:
        p = f"{d}/f.png"
        # tylko jasny tekst (biały/limonkowy) – tło (zdjęcie przyciemnione) wypada
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", mp4, "-frames:v", "1", "-vf",
            f"crop={crop},format=gray,lutyuv=y='if(gt(val,150),0,255)'", p], check=True)
        return " ".join(subprocess.run(["tesseract", p, "-", "-l", "pol", "--psm", "6"], capture_output=True, text=True).stdout.split())
a, b = sys.argv[1], sys.argv[2]
d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a]))
bad, n = 0, 0
for i in range(int(d * 2)):
    t = i / 2 + 0.25
    for nm, cr in (("napis", "1000:260:40:960"), ("karta", "1000:520:40:150")):
        x, y = ocr(a, t, cr), ocr(b, t, cr)
        r = difflib.SequenceMatcher(None, x, y).ratio() if (x or y) else 1
        n += 1
        if r < 0.85:
            bad += 1; print(f"!! {t:5.2f}s {nm}: [{x}] vs [{y}] ({r:.2f})")
print(f"{pathlib.Path(b).name}: {n - bad}/{n} zgodnych odczytów")
