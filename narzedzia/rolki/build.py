#!/usr/bin/env python3
"""Montaż rolek padel_newspl: głos Michała + karty w stylu konta + napisy."""
import sys, json, subprocess, wave, re, pathlib, html, difflib, unicodedata
import numpy as np
sys.path.insert(0, "/home/claude/-padel-news-grafiki/narzedzia")
import make as M

R = pathlib.Path("/home/claude/rolki")
UP = pathlib.Path("/mnt/user-data/uploads")
SR = 48000

def load_audio(tag):
    src = next(UP.glob(f"*_{tag}_*.mov"))
    wav = R / "audio" / f"{tag}_48k.wav"
    if not wav.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-map", "0:a:0", "-ac", "1", "-ar", str(SR), str(wav)], check=True)
    w = wave.open(str(wav))
    return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768

def quietest(a, t0, t1):
    """Najcichszy punkt (okna 10 ms) w przedziale [t0, t1]."""
    best, bt, t = 9e9, (t0 + t1) / 2, t0
    while t <= t1:
        x = a[int(t * SR): int((t + 0.01) * SR)]
        r = float(np.sqrt((x ** 2).mean() + 1e-12)) if len(x) else 9e9
        if r < best: best, bt = r, t + 0.005
        t += 0.01
    return bt

VAD_CACHE = {}
def vad_regions(a, tag, thr_db=-40, min_sil=0.15, step=0.01):
    if tag in VAD_CACHE: return VAD_CACHE[tag]
    n = int(len(a) / (step * SR)); win = int(step * SR)
    r = np.sqrt((a[: n * win].reshape(n, win) ** 2).mean(axis=1) + 1e-12)
    loud = r > 10 ** (thr_db / 20)
    regs, i = [], 0
    while i < n:
        if loud[i]:
            j = i
            while j < n and (loud[j] or (j + 1 < n and not loud[j] and loud[j: j + int(min_sil / step)].any())):
                j += 1
            regs.append((i * step, j * step)); i = j
        else:
            i += 1
    VAD_CACHE[tag] = regs
    return regs

def refine(a, s, e, pre=0.35, post=0.6, tag=None):
    """Granice z dźwięku: obszary mowy oddzielone >=150 ms ciszy, pokrywające rdzeń zdania."""
    regs = vad_regions(a, tag)
    core = [r for r in regs if r[1] > s + 0.05 and r[0] < e - 0.05] or [r for r in regs if r[1] > s and r[0] < e]
    if not core: return s - 0.05, e + 0.1
    st, en = core[0][0] - 0.04, core[-1][1] + 0.08
    if st < s - pre: st = quietest(a, s - pre, s + 0.05)      # mowa ciągnie się z poprzedniego zdania
    if en > e + post: en = quietest(a, e - 0.05, e + post)    # mowa ciągnie się dalej
    return max(0, st), en

SRCW, LEAKS = {}, []
for _t in ["0321", "0322", "0323", "0324", "0325", "0326", "0327", "0328", "0330", "0331", "0332", "0333", "0334", "0335", "0336"]:
    _p = R / "tr" / f"{_t}.json"
    if _p.exists():
        SRCW[_t] = [w for s in json.load(open(_p)) for w in s["words"]]

def rms_at_g(a, t, win=0.02):
    i = int(t * SR); x = a[max(0, i - int(win * SR) // 2): i + int(win * SR) // 2]
    return float(np.sqrt((x ** 2).mean() + 1e-12)) if len(x) else 0.0

_WM = None
def asr_words(audio48):
    global _WM
    if _WM is None:
        from faster_whisper import WhisperModel
        _WM = WhisperModel("/home/claude/dl/wsm/model", device="cpu", compute_type="int8", cpu_threads=2)
    x = audio48[: len(audio48) // 3 * 3].reshape(-1, 3).mean(axis=1).astype(np.float32)
    segs, _ = _WM.transcribe(x, language="pl", word_timestamps=True, condition_on_previous_text=False, beam_size=5)
    return [(w.start, w.end, w.word.strip()) for s in segs for w in s.words]

def wsim(a, b):
    if not a or not b: return 0.0
    if a == b: return 1.0
    if a.isdigit() or b.isdigit(): return 1.0 if a.lstrip("0") == b.lstrip("0") else 0.0
    return difflib.SequenceMatcher(None, a, b).ratio()

def align_nw(toks, aw, gap=-0.35):
    """Dopasowanie słów napisu do rozpoznanych słów (Needleman-Wunsch z podobieństwem)."""
    at = [norm_tok(w[2]) for w in aw]
    n, m = len(toks), len(at)
    S = np.zeros((n + 1, m + 1)); P = np.zeros((n + 1, m + 1), dtype=int)
    for i in range(1, n + 1): S[i][0] = i * gap; P[i][0] = 1
    for j in range(1, m + 1): S[0][j] = j * gap; P[0][j] = 2
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = wsim(toks[i - 1], at[j - 1]); s = s * 2 - 0.6
            opts = (S[i - 1][j - 1] + s, S[i - 1][j] + gap, S[i][j - 1] + gap)
            k = int(np.argmax(opts)); S[i][j] = opts[k]; P[i][j] = (0, 1, 2)[k]
    times = [None] * n; i, j = n, m
    while i > 0 and j > 0:
        if P[i][j] == 0:
            if wsim(toks[i - 1], at[j - 1]) >= 0.45: times[i - 1] = aw[j - 1][0]
            i -= 1; j -= 1
        elif P[i][j] == 1: i -= 1
        else: j -= 1
    return times

def norm_tok(w):
    w = unicodedata.normalize("NFKD", w.lower()); w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", w)

def chunks(text, maxw=4, maxc=24):
    words, out, cur = text.split(), [], []
    for w in words:
        if cur and (len(cur) >= maxw or len(" ".join(cur + [w])) > maxc):
            out.append(" ".join(cur)); cur = []
        cur.append(w)
        if re.search(r"[.!?…]$", w):
            out.append(" ".join(cur)); cur = []
    if cur: out.append(" ".join(cur))
    return out

CSS_EXTRA = """
.cap{font-family:AN,ANX,sans-serif;text-transform:uppercase;font-size:86px;line-height:1.02;color:#fff;
text-align:center;text-shadow:0 6px 0 rgba(0,0,0,.35)}
"""

def card_html(card, cap):
    pill, title, sub = card.get("pill", ""), card["title"], card.get("sub", "")
    pill_html = f'<div class="pill s" style="background:{M.LIME};color:{M.NAVY};align-self:center">{M.e(pill)}</div>' if pill else ""
    sub_html = f'<div class="h" style="font-size:72px;color:{M.LIME};text-align:center">{M.e(sub)}</div>' if sub else ""
    body = f'''<div style="position:absolute;left:70px;right:70px;top:400px;display:flex;flex-direction:column;align-items:center;gap:30px">
{pill_html}
<div class="h i" style="font-size:{card.get("size",150)}px;color:#FFFFFF;text-align:center;transform-origin:center">{M.hl(title)}</div>
{sub_html}</div>
<div style="position:absolute;left:60px;right:60px;top:1230px;height:330px;display:flex;align-items:center;justify-content:center">
<div class="cap">{html.escape(cap)}</div></div>
<div style="position:absolute;left:0;right:0;bottom:120px;text-align:center" class="s"><span style="font-size:34px;color:#8FA0BC">@odkryj_padel</span></div>'''
    return M.frame(body, h=1920, top=560)

def render_png(card, cap, out):
    hp = out.with_suffix(".html")
    hp.write_text(f'<!doctype html><html lang="pl"><head><meta charset="utf-8"><style>{M.FONTS}{M.CSS}{CSS_EXTRA}</style></head><body>{card_html(card, cap)}</body></html>', encoding="utf-8")
    subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    "--window-size=1080,1920", "--virtual-time-budget=2000", f"--screenshot={out}", f"file://{hp}"],
                   check=True, capture_output=True)
    hp.unlink()

def build(name, cfg, preview_only=False):
    wd = R / "build" / name; wd.mkdir(parents=True, exist_ok=True)
    pieces, timeline, t = [], [], 0.0
    gap = np.zeros(int(0.12 * SR), dtype=np.float32)
    a = load_audio(cfg["tag"])
    segs = cfg["segs"]; prev_s, prev_e = -1, -1
    for k in range(len(segs) - 1):  # ciągła mowa podzielona na karty: tniemy w środku pauzy
        g = segs[k + 1]["s"] - segs[k]["e"]
        gapwords = [w for w in SRCW.get(cfg["tag"], []) if segs[k]["e"] + 0.06 < w[0] < segs[k + 1]["s"] - 0.06]
        if 0 <= g < 1.0 and not gapwords:
            mid = quietest(a, segs[k]["e"] - 0.12, segs[k + 1]["s"] + 0.25)
            segs[k]["_e"] = mid; segs[k + 1]["_s"] = mid
    for k, seg in enumerate(segs):
        pre, post = seg.get("pad", [0.35, 0.6])
        if k + 1 < len(segs) and 0 <= segs[k+1]["s"] - seg["e"] < 1.0:
            post = min(post, (segs[k+1]["s"] - seg["e"]) / 2)
        if k > 0 and 0 <= seg["s"] - segs[k-1]["e"] < 1.0:
            pre = min(pre, (seg["s"] - segs[k-1]["e"]) / 2)
        s, e = refine(a, seg["s"], seg["e"], pre, post, cfg["tag"])
        if "maxpost" in seg: e = min(e, seg["e"] + seg["maxpost"])
        if "_e" in seg: e = seg["_e"]
        if "_s" in seg: s = seg["_s"]
        if k > 0 and s < prev_e - 1e-3 and s > prev_s:
            raise SystemExit(f"{name}: wycinek {k} nachodzi na poprzedni ({s:.2f} < {prev_e:.2f})")
        prev_s, prev_e = s, e
        # test przecieku: słowa ze źródła, które wpadają w wycinek, a nie należą do wybranego podejścia
        for w in SRCW.get(cfg["tag"], []):
            inside = w[0] > s + 0.12 and w[1] < e - 0.12
            mine = seg["s"] - 0.06 <= w[0] <= seg["e"] + 0.06
            nb = [segs[j] for j in (k - 1, k + 1) if 0 <= j < len(segs)]
            if any(("_s" in seg and j is segs[k-1] or "_e" in seg and j is segs[min(k+1,len(segs)-1)]) and j["s"] - 0.06 <= w[0] <= j["e"] + 0.06 for j in nb):
                mine = True  # słowo sąsiedniego zdania z tego samego ciągłego podejścia
            if inside and not mine:
                LEAKS.append(f"{name} wycinek {k}: przeciek słowa „{w[2].strip()}” ({w[0]:.2f}-{w[1]:.2f}) w cięciu {s:.2f}-{e:.2f}")
        # mowa bez słów w transkrypcji (ukryte urywki)
        W_ = [w for w in SRCW.get(cfg["tag"], []) if w[1] > s and w[0] < e]
        t_, run_ = s, 0.0
        while t_ < e:
            x_ = a[int(t_ * SR): int((t_ + 0.02) * SR)]
            loud = len(x_) and float(np.sqrt((x_ ** 2).mean() + 1e-12)) > 10 ** (-36 / 20)
            covered = any(w[0] - 0.15 <= t_ <= w[1] + 0.15 for w in W_)
            run_ = run_ + 0.02 if (loud and not covered) else 0.0
            if run_ >= 0.2:
                LEAKS.append(f"{name} wycinek {k}: nierozpoznana mowa ok. {t_ - 0.2:.2f}s źródła"); break
            t_ += 0.02
        for edge in [x for x, f in ((s, "_s"), (e, "_e")) if f not in seg]:
            if rms_at_g(a, edge) > 10 ** (-36 / 20):
                LEAKS.append(f"{name} wycinek {k}: cięcie w mowie przy {edge:.2f}s")
        x = a[int(s * SR): int(e * SR)].copy()
        f = int(0.012 * SR); ramp = np.linspace(0, 1, f)
        x[:f] *= ramp; x[-f:] *= ramp[::-1]
        pieces += [x, gap]
        d = len(x) / SR
        timeline.append((t, t + d, seg)); t += d + len(gap) / SR
    audio = np.concatenate(pieces)
    raw = wd / "voice_raw.wav"
    with wave.open(str(raw), "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    total = len(audio) / SR
    # klatki: karta + fragment napisu, czasy z rozpoznanych słów W GOTOWYM nagraniu
    asr = asr_words(audio)
    frames, chunk_log = [], []
    for (t0, t1, seg) in timeline:
        disp = seg["txt"].split()
        toks = [norm_tok(w) for w in disp]
        aw = [w for w in asr if t0 - 0.15 <= w[0] <= t1 + 0.1]
        times = align_nw(toks, aw)
        # uzupełnij brakujące interpolacją
        known = [(i, t) for i, t in enumerate(times) if t is not None]
        for i in range(len(times)):
            if times[i] is None:
                prev = [(k, t) for k, t in known if k < i]; nxt = [(k, t) for k, t in known if k > i]
                a_ = prev[-1] if prev else (-1, t0); b_ = nxt[0] if nxt else (len(times), t1)
                times[i] = a_[1] + (b_[1] - a_[1]) * (i - a_[0]) / (b_[0] - a_[0])
        for i in range(1, len(times)): times[i] = max(times[i], times[i - 1])
        idx, pos = [], 0
        for c in chunks(seg["txt"]):
            n = len(c.split()); idx.append((pos, pos + n, c)); pos += n
        for (i1, i2, c) in idx:
            st = max(t0, times[i1] - 0.15) if i1 > 0 else t0
            frames.append([cfg["cards"][seg["card"]], c, st, 0])
            chunk_log.append({"t0": st, "txt": c})
    for i in range(len(frames) - 1):
        frames[i][3] = max(0.04, frames[i + 1][2] - frames[i][2])
    frames[-1][3] = total - frames[-1][2] + 0.6
    for i in range(len(chunk_log)):
        chunk_log[i]["t1"] = chunk_log[i + 1]["t0"] if i + 1 < len(chunk_log) else total
    json.dump(chunk_log, open(wd / "captions.json", "w"), ensure_ascii=False)
    lst = []
    for i, (c, cap, st, du) in enumerate(frames):
        cap = cap
        png = wd / f"f{i:03d}.png"
        render_png(c, cap, png)
        lst.append(f"file '{png}'\nduration {du:.3f}")
        if preview_only and i >= 2: break
    lst.append(f"file '{wd / f'f{len(lst)-1:03d}.png'}'")
    (wd / "list.txt").write_text("\n".join(lst))
    out = R / "out" / f"{name}.mp4"; out.parent.mkdir(exist_ok=True)
    D = total + 0.6
    vf = (f"fps=30,format=yuv420p,drawbox=x=0:y=ih-14:w='iw*t/{D:.2f}':h=14:color=0xD7F205:t=fill")
    af = ("highpass=f=80,afftdn=nr=12:nf=-30:tn=1,equalizer=f=300:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=3,"
          "deesser=i=0.4,acompressor=threshold=-20dB:ratio=3:attack=10:release=120:makeup=2,"
          "loudnorm=I=-14:TP=-1.5:LRA=9,apad=pad_dur=0.6")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(wd / "list.txt"), "-i", str(raw),
                    "-vf", vf, "-af", af, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{D:.2f}", "-movflags", "+faststart", str(out)], check=True)
    json.dump([{"t0": t0, "t1": t1, "txt": seg["txt"]} for (t0, t1, seg) in timeline],
              open(wd / "timeline.json", "w"), ensure_ascii=False)
    print(name, f"{D:.1f}s", out)
    return out

if __name__ == "__main__":
    cfgs = json.load(open(R / "reels.json", encoding="utf-8"))
    for n in sys.argv[1:]:
        build(n, cfgs[n])
    print("PRZECIEKI:" if LEAKS else "PRZECIEKI: brak")
    for l in LEAKS: print("  -", l)
