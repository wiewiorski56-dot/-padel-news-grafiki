#!/usr/bin/env python3
"""Test synchronizacji: czy napis na ekranie odpowiada temu, co w tym czasie słychać."""
import sys, json, wave, re, unicodedata, difflib, subprocess, pathlib
import numpy as np
from faster_whisper import WhisperModel
R = pathlib.Path("/home/claude/rolki")
M = WhisperModel("/home/claude/dl/wsm/model", device="cpu", compute_type="int8", cpu_threads=2)
def norm(w):
    w = unicodedata.normalize("NFKD", w.lower()); w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", w)
def sim(a, b): return a == b or (len(a) > 2 and len(b) > 2 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.55)
def check(name):
    mp4 = R / "out" / f"{name}.mp4"; wav = f"/tmp/sync_{name}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-ac", "1", "-ar", "16000", wav], check=True)
    w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    segs, _ = M.transcribe(a, language="pl", word_timestamps=True, condition_on_previous_text=False, beam_size=5)
    W = [(x.start, x.end, norm(x.word)) for s in segs for x in s.words if norm(x.word)]
    caps = json.load(open(R / "build" / name / "captions.json", encoding="utf-8"))
    bad = []
    for c in caps:
        cw = [norm(x) for x in re.sub(r"(\d)-(\d)", r"\1 \2", c["txt"]).split() if norm(x)]
        heard = [x[2] for x in W if x[0] < c["t1"] - 0.05 and x[1] > c["t0"] + 0.05]   # słowa słyszane, gdy napis jest na ekranie
        if not cw: continue
        hit = sum(1 for x in cw if any(sim(x, h) for h in heard)) / len(cw)
        # słowa napisu, które padają zanim napis się pojawi albo długo po jego zniknięciu
        early = [x for x in W if x[0] < c["t0"] - 0.35 and x[0] > c["t0"] - 1.5 and any(sim(x[2], y) for y in cw[:1])]
        # moment: pierwsze słowo napisu słychać w oknie [t0-0.25, t0+0.7]
        first = sorted([x for x in W if sim(x[2], cw[0]) and c["t0"] - 1.2 < x[0] < c["t1"]], key=lambda x: abs(x[0] - c["t0"]))
        if first and len(cw[0]) > 2:
            d = first[0][0] - c["t0"]
            if d < -0.25: bad.append(f'{c["t0"]:5.1f} napis „{c["txt"]}” spóźniony o {-d:.2f}s')
            elif d > 0.7: bad.append(f'{c["t0"]:5.1f} napis „{c["txt"]}” za wcześnie o {d:.2f}s')
        if hit < 0.5 and len(cw) >= 2:
            bad.append(f'{c["t0"]:5.1f}-{c["t1"]:5.1f} napis „{c["txt"]}” vs słychać „{" ".join(heard)}” ({hit:.0%})')
    print(f"## {name}: {len(caps)} napisów -> {'OK' if not bad else 'NIEZGODNE: ' + str(len(bad))}")
    for b in bad: print("   -", b)
    return not bad
if __name__ == "__main__":
    ok = all([check(n) for n in sys.argv[1:]]); sys.exit(0 if ok else 1)
