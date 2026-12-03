#!/usr/bin/env python3
"""Kontrola gotowej rolki (Michał 3.12: napisy muszą zgadzać się z głosem, bez dodatkowych słów i powtórzeń).

Użycie: python3 narzedzia/rolki/sprawdz.py rolki/<plik>.mp4 [--out raport.txt]

1) Transkrypcja głosu gotowej rolki słowo po słowie (faster-whisper, model w /home/claude/dl/wsm/model).
2) Odczyt napisów z ekranu (OCR pasa napisów co 0,1 s, tesseract pol) -> oś czasu napisów.
3) Raport: dla każdego napisu – co słychać w czasie, gdy jest na ekranie; zgodność %;
   powtórzone słowa/frazy w mowie; słowa słyszane bez napisu; napisy bez mowy.
Wynik czyta człowiek/Claude – ASR przekręca nazwiska, więc każdą flagę rozstrzyga się odsłuchem okna.
"""
import sys, re, json, subprocess, tempfile, unicodedata, difflib, pathlib
from faster_whisper import WhisperModel

MODEL = "/home/claude/dl/wsm/model"
LIME = "--lime" in sys.argv or "twarz_" in " ".join(sys.argv)

def norm(w):
    w = unicodedata.normalize("NFKD", w.lower())
    w = "".join(c for c in w if not unicodedata.combining(c)).replace("ł", "l")
    return re.sub(r"[^a-z0-9]", "", w)

def sim(a, b):
    return a == b or (len(a) > 2 and len(b) > 2 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.7)

def transcribe(mp4, tmp):
    wav = f"{tmp}/a.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp4, "-ac", "1", "-ar", "16000", wav], check=True)
    m = WhisperModel(MODEL, device="cpu", compute_type="int8")
    import wave, numpy as np
    w_ = wave.open(wav); a = np.frombuffer(w_.readframes(w_.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(a, language="pl", word_timestamps=True, beam_size=5,
                           condition_on_previous_text=False, vad_filter=False)
    return [(w.start, w.end, w.word.strip()) for s in segs for w in s.words]

def ocr_captions(mp4, tmp, band=(0.60, 0.80), fps=10):
    d = pathlib.Path(tmp) / "fr"; d.mkdir()
    h0, h1 = band
    if LIME:  # rolki z twarzą: limonkowy napis na granatowej belce – maska koloru limonki
        subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf",
                        f"fps={fps},crop=iw*0.9:ih*{h1-h0}:iw*0.05:ih*{h0}", f"{d}/%05d.png"], check=True)
        from PIL import Image
        import numpy as np
        for f in d.glob("*.png"):
            x = np.asarray(Image.open(f).convert("RGB")).astype(int)
            out = np.full(x.shape[:2], 255, dtype="uint8")
            navy = (x[..., 0] < 60) & (x[..., 1] < 70) & (x[..., 2] > 40) & (x[..., 2] < 120) & (x[..., 2] - x[..., 0] > 15)
            rows = np.where(navy.sum(1) > 0.25 * x.shape[1])[0]
            cols = np.array([])
            if len(rows) > 10:
                cols = np.where(navy[rows.min():rows.max() + 1].sum(0) > 0.5 * (rows.max() - rows.min() + 1))[0]
            if len(rows) > 10 and len(cols) > 10:  # belka napisu: tekst biały lub limonkowy wewnątrz granatowego prostokąta
                r0, r1 = rows.min(), rows.max()
                cols = np.where(navy[r0:r1 + 1].sum(0) > 0.5 * (r1 - r0 + 1))[0]
                c0, c1 = cols.min(), cols.max()
                sub = x[r0:r1 + 1, c0:c1 + 1]
                white = (sub.min(-1) > 200)
                lime = (sub[..., 1] > 170) & (sub[..., 0] > 140) & (sub[..., 2] < 110)
                out[r0:r1 + 1, c0:c1 + 1] = np.where(white | lime, 0, 255)
            Image.fromarray(out).save(f)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-i", mp4, "-vf",
                        f"fps={fps},crop=iw*0.9:ih*{h1-h0}:iw*0.05:ih*{h0},format=gray,"
                        "lut=y='if(gt(val,200),0,255)'", f"{d}/%05d.png"], check=True)
    out = []
    for f in sorted(d.glob("*.png")):
        t = (int(f.stem) - 1) / fps
        txt = subprocess.run(["tesseract", str(f), "-", "-l", "pol", "--psm", "6"],
                             capture_output=True, text=True).stdout
        txt = " ".join(x for x in re.sub(r"[^\wĄĆĘŁŃÓŚŹŻąćęłńóśźż'\-%,.?!/ ]", " ", txt).split() if len(norm(x)) or x in "-/")
        out.append((t, txt.strip()))
    # sklej kolejne klatki z tym samym napisem
    caps = []
    for t, txt in out:
        if caps and difflib.SequenceMatcher(None, norm(caps[-1]["txt"]), norm(txt)).ratio() > 0.85:
            caps[-1]["e"] = t + 1 / fps
        else:
            caps.append({"s": t, "e": t + 1 / fps, "txt": txt})
    return [c for c in caps if len(norm(c["txt"])) >= 2 and c["e"] - c["s"] >= 0.15]

def main():
    mp4 = sys.argv[1]
    band = (0.60, 0.80)
    if "--band" in sys.argv:
        a, b = sys.argv[sys.argv.index("--band") + 1].split(","); band = (float(a), float(b))
    with tempfile.TemporaryDirectory() as tmp:
        W = transcribe(mp4, tmp)
        C = ocr_captions(mp4, tmp, band)
    L = []
    L.append(f"=== {mp4}")
    L.append("MOWA: " + " ".join(w[2] for w in W))
    # powtórzenia w mowie: to samo słowo pod rząd albo ta sama fraza 2-4 słów pod rząd
    n = [norm(w[2]) for w in W]
    for i in range(1, len(n)):
        if n[i] and n[i] == n[i - 1] and len(n[i]) > 1:
            L.append(f"!! POWTÓRZENIE słowa '{W[i][2]}' @ {W[i][0]:.1f}s")
    for k in (2, 3, 4):
        for i in range(len(n) - 2 * k + 1):
            if n[i:i + k] == n[i + k:i + 2 * k] and all(n[i:i + k]):
                L.append(f"!! POWTÓRZENIE frazy '{' '.join(w[2] for w in W[i:i+k])}' @ {W[i][0]:.1f}s")
    L.append("--- NAPISY (czas | napis | słychać | zgodność)")
    used = set()
    for c in C:
        heard = [(j, w) for j, w in enumerate(W) if w[0] < c["e"] + 0.2 and w[1] > c["s"] - 0.2]
        for j, _ in heard: used.add(j)
        cw = [norm(x) for x in c["txt"].split() if norm(x)]
        hw = [norm(w[2]) for _, w in heard]
        hit = sum(1 for x in cw if any(sim(x, y) for y in hw))
        pct = 100 * hit // max(1, len(cw))
        flag = "  " if pct >= 60 else "!!"
        L.append(f"{flag} {c['s']:5.1f}-{c['e']:5.1f} | {c['txt']} | {' '.join(w[2] for _, w in heard)} | {pct}%")
    orphan = [W[j] for j in range(len(W)) if j not in used]
    if orphan:
        L.append("!! SŁOWA BEZ NAPISU: " + ", ".join(f"{w[2]}@{w[0]:.1f}" for w in orphan))
    rep = "\n".join(L)
    print(rep)
    if "--out" in sys.argv:
        open(sys.argv[sys.argv.index("--out") + 1], "w").write(rep)

if __name__ == "__main__":
    main()
