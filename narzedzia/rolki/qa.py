#!/usr/bin/env python3
"""Kontrola jakości rolek: powtórzenia, wtrącenia spoza scenariusza, łączenia, głośność."""
import sys, json, wave, re, unicodedata, difflib, subprocess, pathlib
import numpy as np
from faster_whisper import WhisperModel
R = pathlib.Path("/home/claude/rolki")
M = WhisperModel("/home/claude/dl/wsm/model", device="cpu", compute_type="int8", cpu_threads=2)

def norm(w):
    w = unicodedata.normalize("NFKD", w.lower()); w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", w)

def load(path):
    w = wave.open(str(path)); return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768

def words(a):
    segs, _ = M.transcribe(a, language="pl", word_timestamps=True, beam_size=5, condition_on_previous_text=False)
    return [(w.start, w.end, w.word.strip()) for s in segs for w in s.words]

FILL = {"jest","to","tak","i","w","a","z","o","no","ze","na","sa","on","one","tego","dnia"}
def similar(a, b):
    return a == b or (len(a) > 3 and len(b) > 3 and difflib.SequenceMatcher(None, a, b).ratio() >= 0.6)

def check(name):
    mp4 = R / "out" / f"{name}.mp4"; wav = R / "audio" / f"qa_{name}.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp4), "-ac", "1", "-ar", "16000", str(wav)], check=True)
    a = load(wav); sr = 16000
    tl = json.load(open(R / "build" / name / "timeline.json", encoding="utf-8"))
    cfg = json.load(open(R / "reels.json", encoding="utf-8"))[name]
    src = [w for s in json.load(open(R / "tr" / f"{cfg['tag']}.json")) for w in s["words"]]
    said = []  # co faktycznie padło w wybranych podejściach
    for sg in cfg["segs"]:
        said.append(" ".join(w[2] for w in src if sg["s"] - 0.05 <= w[0] <= sg["e"] + 0.05))
    for t, s_ in zip(tl, said): t["said"] = s_
    problems = []
    # 1) całość: powtórzenia pod rząd i wtrącenia spoza scenariusza
    W = words(a); got = [norm(w[2]) for w in W if norm(w[2])]
    exp = [norm(x) for x in " ".join(t["said"] for t in tl).split() if norm(x)]
    for i in range(1, len(got)):
        if got[i] == got[i - 1] and len(got[i]) > 2 and not (i < len(exp) and exp.count(got[i]) > 1):
            problems.append(f"powtórzone słowo „{got[i]}” ok. {W[i][0]:.1f}s")
    sm = difflib.SequenceMatcher(None, exp, got, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op in ("insert", "replace"):
            ins = got[j1:j2]; ref = exp[i1:i2]
            extra = [w for w in ins if w not in FILL and not any(similar(w, r) for r in exp) and not w.isdigit()]
            if len(extra) >= 2 or (op == "insert" and len(extra) >= 1 and len(extra[0]) > 3):
                t = W[min(j1, len(W) - 1)][0]
                problems.append(f"wtrącenie spoza scenariusza ok. {t:.1f}s: „{' '.join(ins)}”")
        if op == "delete" and i2 - i1 >= 3:
            problems.append(f"brakuje fragmentu: „{' '.join(exp[i1:i2])}”")
    # 2) każde łączenie osobno (±1,5 s)
    for k in range(1, len(tl)):
        j = tl[k]["t0"]; x = a[int(max(0, j - 1.5) * sr): int((j + 1.5) * sr)]
        g = [norm(w[2]) for w in words(x) if norm(w[2])]
        e = [norm(w) for w in (tl[k - 1]["said"] + " " + tl[k]["said"]).split() if norm(w)]
        bad = [w for w in g if w not in FILL and not w.isdigit() and not any(similar(w, r) for r in exp)]
        dup = [g[i] for i in range(1, len(g)) if g[i] == g[i - 1] and len(g[i]) > 2]
        if len(bad) >= 2 or dup:
            problems.append(f"łączenie {k} ({j:.1f}s): podejrzane {bad or dup}")
    # 3) technika: długość i głośność
    dur = len(a) / sr
    lufs = subprocess.run(["ffmpeg", "-i", str(mp4), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = re.findall(r"I:\s+(-?\d+\.\d) LUFS", lufs)
    I = float(I[-1]) if I else None
    if I is None or not (-16.5 <= I <= -12.5): problems.append(f"głośność {I} LUFS poza zakresem")
    if not (15 <= dur <= 90): problems.append(f"długość {dur:.1f}s poza zakresem")
    print(f"## {name}: {dur:.1f}s, {I} LUFS -> {'OK' if not problems else 'PROBLEMY'}")
    for p in problems: print("   -", p)
    return not problems

if __name__ == "__main__":
    ok = all([check(n) for n in sys.argv[1:]])
    sys.exit(0 if ok else 1)
