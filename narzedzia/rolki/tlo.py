#!/usr/bin/env python3
"""Ulepszenie rolek z kartami (granatowe tło): ruchome tło ze zdjęć (Fot. Premier Padel).
Użycie: python3 tlo.py rolki/ciek9.mp4 wynik.mp4 zdj1.jpg[:ostre] zdj2.jpg ...
- granatowe tło rolki (#091D39) jest wycinane kluczem koloru, pod spód idą zdjęcia:
  powolny zoom (Ken Burns), granatowe przyciemnienie, przejścia przy każdej zmianie karty,
- zdjęcia `ogolne_*` są rozmywane (nikt nie jest rozpoznawalny) – sufiks `:ostre` tylko dla zdjęć
  zawodnika, o którym jest rolka (pole `kto` w zdjecia/index.json),
- podpis „FOT. PREMIER PADEL” w prawym górnym rogu, dźwięk kopiowany bez zmian.
"""
import sys, subprocess, json, pathlib, tempfile
import numpy as np

FPS, W, H = 30, 1080, 1920
NAVY = "0x091D39"
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"

def dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))

def card_changes(f, d, min_gap=2.8):
    """Momenty zmiany karty: różnice w górnej części kadru (karta), 10 kl./s."""
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", f, "-vf",
        "fps=10,crop=1080:700:0:120,scale=108:70,format=gray", "-f", "rawvideo", "-"])
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 70, 108).astype(np.float32)
    diff = np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))
    cuts, last = [], 0.0
    for i, v in enumerate(diff):
        t = (i + 1) / 10
        if v > 6 and t - last >= min_gap and d - t >= 2.0:
            cuts.append(t); last = t
    return cuts

def main():
    src, out, photos = sys.argv[1], sys.argv[2], sys.argv[3:]
    d = dur(src)
    cuts = card_changes(src, d)
    # bez zmian karty przez >9 s – dodatkowa zmiana zdjęcia w środku
    pts = [0.0] + cuts + [d]
    bounds = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, round((b - a) / 7)) if (b - a) > 9 else 1
        for k in range(n):
            bounds.append((a + (b - a) * k / n, a + (b - a) * (k + 1) / n))
    XF = 0.45
    args = ["ffmpeg", "-v", "error", "-y", "-i", src]
    fl = []
    for i, (a, b) in enumerate(bounds):
        p = photos[i % len(photos)]
        sharp = p.endswith(":ostre")
        p = p.replace(":ostre", "")
        seg = (b - a) + (XF if i < len(bounds) - 1 else 0)
        nfr = int(seg * FPS) + 2
        args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{seg:.3f}", "-i", p]
        zin = i % 2 == 0  # na zmianę zbliżenie / oddalenie
        z = f"1.0+0.10*on/{nfr}" if zin else f"1.10-0.10*on/{nfr}"
        blur = "" if sharp else ",gblur=sigma=14"
        dark = "0.50" if sharp else "0.62"
        fl.append(f"[{i+1}]scale=2160:3840:force_original_aspect_ratio=increase,crop=2160:3840,"
                  f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}"
                  f"{blur},eq=saturation=0.85,setsar=1,format=yuv420p,"
                  f"drawbox=c={NAVY}@{dark}:t=fill,trim=duration={seg:.3f},setpts=PTS-STARTPTS[p{i}]")
    # łańcuch przejść
    cur, acc = "p0", bounds[0][1] - bounds[0][0]
    for i in range(1, len(bounds)):
        fl.append(f"[{cur}][p{i}]xfade=transition=fade:duration={XF}:offset={acc:.3f}[x{i}]")
        cur = f"x{i}"; acc += bounds[i][1] - bounds[i][0]
    fl.append(f"[{cur}]trim=duration={d:.3f},format=rgba[bg]")
    fl.append(f"[0:v]format=rgba,colorkey={NAVY}:0.06:0.10[fg]")
    fl.append(f"[bg][fg]overlay=format=auto,drawtext=fontfile={FONT}:text='FOT. PREMIER PADEL':"
              f"fontsize=22:fontcolor=white@0.75:x=w-tw-44:y=40,format=yuv420p[v]")
    args += ["-filter_complex", ";".join(fl), "-map", "[v]", "-map", "0:a", "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "20", "-r", str(FPS), "-c:a", "copy", "-movflags", "+faststart", out]
    subprocess.run(args, check=True)
    print(out, f"{d:.1f}s", "zmiany kart:", cuts, "odcinki:", len(bounds))

if __name__ == "__main__":
    main()
