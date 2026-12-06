#!/usr/bin/env python3
"""Rolka z twarzą -> ta sama rolka (głos bez zmian) na tle zdjęć z Premier Padel (Michał 4.12).

Użycie: python3 twarz_zdjecia.py rolki/twarz_D.mp4 wynik.mp4 plan.json
plan.json: [{"od": 0.0, "zdj": "zdjecia/x.jpg", "poz": 0.5}, ...]  (poz = środek kadru w poziomie, 0–1, dla zdjęć pionowych)

Z oryginału przenoszone są tylko elementy graficzne (wszystkie nieprzezroczyste, granatowe):
- górna belka (rzędy 0–300; poniżej ~235 przejście, zostaje tylko tekst),
- pole napisu nad limonkową kreską (wykrywane w każdej klatce),
- karty ze statystykami (prostokąt 44–1035 × 360–1289; tylko w pełni widoczne klatki, przejście dorabiane),
Ciemne piksele w belce/napisie/karcie są zastępowane czystym granatem (żeby nie prześwitywała twarz).
Pasek postępu, @odkryj_padel i „FOT. PREMIER PADEL” rysowane od nowa. Dźwięk kopiowany 1:1.
"""
import sys, json, subprocess
import numpy as np, cv2

W, H, FPS = 1080, 1920, 30
NAVY = np.array([15, 35, 63], np.float32)
LIME = np.array([216, 243, 0], np.float32)
CARD = (44, 360, 1036, 1290)  # x0, y0, x1, y1
FADE = 6  # klatek

def dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))

def frames(f):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3:
            break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)

def is_dark_navy(a):
    a = a.astype(np.int16)
    lum = a.mean(axis=2)
    return (lum < 95) & (a[..., 2] >= a[..., 0] + 8)

def clean(region):
    """Ciemne (granatowe/prześwitujące) piksele -> czysty granat; tekst zostaje."""
    r = region.astype(np.float32)
    lum = r.mean(axis=2)
    lime = (r[..., 0] > 150) & (r[..., 1] > 180) & (r[..., 2] < 110)
    # waga tekstu: jasne piksele i limonka; reszta granat
    wt = np.clip((lum - 70) / 110, 0, 1)
    wt = np.maximum(wt, lime.astype(np.float32))
    return (r * wt[..., None] + NAVY * (1 - wt[..., None]))

def rounded_mask(h, w, rad):
    m = np.ones((h, w), np.float32)
    for (cy, cx) in [(rad, rad), (rad, w - rad - 1), (h - rad - 1, rad), (h - rad - 1, w - rad - 1)]:
        ys, xs = np.ogrid[:h, :w]
        corner = ((ys < rad) if cy == rad else (ys > h - rad - 1)) & ((xs < rad) if cx == rad else (xs > w - rad - 1))
        m[corner & ((ys - cy) ** 2 + (xs - cx) ** 2 > rad ** 2)] = 0
    return m

def caption_box(a):
    """Zwraca (y0, y1, x0, x1) pola napisu z kreską albo None."""
    sub = a[1300:1600].astype(np.int16)
    lime = (sub[..., 0] > 170) & (sub[..., 1] > 200) & (sub[..., 2] < 90)
    rows = np.where(lime.sum(1) > 150)[0]
    # kreska = ostatni ciągły blok rzędów z długim limonkowym odcinkiem
    if len(rows) == 0:
        return None
    yb = rows[-1]
    ys = [y for y in rows if y >= yb - 12]
    xs = np.where(lime[yb])[0]
    x0, x1 = xs.min(), xs.max()
    if x1 - x0 < 120:
        return None
    ytop = ys[0]
    # pole napisu ma stałą wysokość (jedna linia): 1327 .. kreska; sprawdzamy lewy margines pola
    strip = a[1340:1420, x0 + 3:x0 + 12]
    if is_dark_navy(strip).mean() < 0.6:
        return None
    return (1327, 1300 + yb + 1, x0, x1 + 1)

def card_full(a):
    x0, y0, x1, y1 = CARD
    pts = [(x0 + 30, y0 + 30), (x1 - 30, y0 + 30), (x0 + 30, y1 - 30), (x1 - 30, y1 - 30), (x0 + 30, (y0 + y1) // 2), (x1 - 30, (y0 + y1) // 2)]
    v = np.array([a[y, x] for x, y in pts], np.float32)
    return bool((np.abs(v - NAVY).max(axis=1) < 14).all())

def load_bg(path, poz):
    img = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
    h, w = img.shape[:2]
    S = 1.12
    BW, BH = int(W * S), int(H * S)
    if w / h > 1.0:  # poziome: rozmyte tło + całe zdjęcie na szerokość
        sc = max(BW / w, BH / h)
        bg = cv2.resize(img, (int(w * sc) + 1, int(h * sc) + 1))
        ox = (bg.shape[1] - BW) // 2; oy = (bg.shape[0] - BH) // 2
        bg = cv2.GaussianBlur(bg[oy:oy + BH, ox:ox + BW], (0, 0), 28)
        bg = (bg * 0.55).astype(np.uint8)
        fh = int(BH * 0.52); fw = int(w * fh / h)
        fg = cv2.resize(img, (fw, fh))
        ox = int((fw - BW) * poz) if fw > BW else 0
        fg = fg[:, ox:ox + BW] if fw > BW else fg
        y = int(BH * 0.47 - fh / 2)
        bg[y:y + fh] = fg
        return bg
    sc = max(BW / w, BH / h)
    big = cv2.resize(img, (int(w * sc) + 1, int(h * sc) + 1))
    ox = int((big.shape[1] - BW) * poz); oy = (big.shape[0] - BH) // 2
    return big[oy:oy + BH, ox:ox + BW]

def main():
    src, out, plan = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
    d = dur(src)
    n = int(round(d * FPS))
    # 1. przebieg: które klatki mają w pełni widoczną kartę (zapamiętujemy tylko obraz karty z każdej serii)
    x0, y0, x1, y1 = CARD
    full, snap = [], {}
    for k, a in enumerate(frames(src)):
        ok = card_full(a)
        full.append(ok)
        if ok and (k == 0 or not full[k - 1]):
            start = k
        if ok:
            if start not in snap or k - start == 3:  # karta z 4. pełnej klatki (po animacji wejścia)
                snap[start] = [clean(a[y0:y1, x0:x1]).astype(np.uint8), k]
    n = len(full)
    cards = [None] * n
    i = 0
    while i < n:
        if full[i]:
            j = i
            while j + 1 < n and full[j + 1]:
                j += 1
            img = snap[i][0]
            for k in range(i, j + 1):
                cards[k] = (1.0, img)
            for k in range(1, FADE + 1):
                if i - k >= 0 and cards[i - k] is None:
                    cards[i - k] = (1 - k / (FADE + 1), img)
                if j + k < n and not full[j + k]:
                    cards[j + k] = (1 - k / (FADE + 1), img)
            i = j + 1
        else:
            i += 1
    cmask = rounded_mask(CARD[3] - CARD[1], CARD[2] - CARD[0], 26)
    # tła
    segs = []
    for k, s in enumerate(plan):
        a = s["od"]; b = plan[k + 1]["od"] if k + 1 < len(plan) else d
        segs.append((a, b, load_bg(s["zdj"], s.get("poz", 0.5)) if s.get("zdj") else None, s.get("ciemnosc", 0.22)))
    XF = 0.4
    def bg_at(t, orig):
        """Zwraca (klatka, waga zdjęcia 0–1). Segment z "zdj": null = oryginalne ujęcie twarzy."""
        def render(seg, t):
            a, b, img, dark = seg
            if img is None:
                return orig.astype(np.float32), 0.0
            p = (t - a) / max(b - a, 0.1)
            z = 1.0 + 0.10 * p if segs.index(seg) % 2 == 0 else 1.10 - 0.10 * p
            BH, BW = img.shape[:2]
            cw, ch = int(BW / 1.12 * (1.12 / z)), int(BH / 1.12 * (1.12 / z))
            ox, oy = (BW - cw) // 2, (BH - ch) // 2
            fr = cv2.resize(img[oy:oy + ch, ox:ox + cw], (W, H)).astype(np.float32)
            return fr * (1 - dark) + NAVY * dark, 1.0
        for k, seg in enumerate(segs):
            if seg[0] <= t < seg[1] or k == len(segs) - 1:
                f, w = render(seg, t)
                if k + 1 < len(segs) and t > seg[1] - XF:
                    al = (t - (seg[1] - XF)) / XF
                    f2, w2 = render(segs[k + 1], t)
                    f = f * (1 - al) + f2 * al; w = w * (1 - al) + w2 * al
                return f, w
    # górny gradient (czytelność belki) i dolny
    grad = np.ones((H, 1), np.float32) * 0
    ys = np.arange(H)
    grad[:, 0] = np.clip((380 - ys) / 140, 0, 1) * 0.9 + np.clip((ys - 1700) / 220, 0, 1) * 0.6
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                            "-i", "-", "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                            "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", "-shortest", out + ".tmp.mp4"], stdin=subprocess.PIPE)
    topw = np.ones((340, 1), np.float32)
    topw[235:, 0] = np.linspace(1, 0, 105)
    for k, a in enumerate(frames(src)):
        if k >= n:
            break
        t = k / FPS
        f, wph = bg_at(t, a)
        g = grad * wph
        f = f * (1 - g[..., None]) + NAVY * g[..., None]
        # belka: do 235 całość, niżej tylko tekst
        top = clean(a[:340])
        r = a[:340].astype(np.float32)
        txt = np.clip((r.mean(axis=2) - 120) / 80, 0, 1)
        lime = ((r[..., 0] > 150) & (r[..., 1] > 180) & (r[..., 2] < 110)).astype(np.float32)
        al = np.maximum(topw, np.maximum(txt, lime) * (np.arange(340)[:, None] < 330))
        f[:340] = top * al[..., None] + f[:340] * (1 - al[..., None])
        # karta
        if cards[k] is not None:
            alpha, img = cards[k]
            x0, y0, x1, y1 = CARD
            m = (cmask * alpha)[..., None]
            f[y0:y1, x0:x1] = img.astype(np.float32) * m + f[y0:y1, x0:x1] * (1 - m)
        # napis
        cb = caption_box(a)
        if cb:
            y0, y1, x0, x1 = cb
            reg = clean(a[y0:y1, x0:x1])
            m = rounded_mask(y1 - y0, x1 - x0, 14)[..., None]
            f[y0:y1, x0:x1] = reg * m + f[y0:y1, x0:x1] * (1 - m)
        # pasek postępu
        pw = int(W * (k + 1) / n)
        f[1906:1920, :pw] = LIME
        enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait()
    FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
    ph = [(a, b) for (a, b, img, _) in segs if img is not None]
    en = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in ph) or "0"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out + ".tmp.mp4", "-vf",
                    f"drawtext=fontfile={FONT}:text='@odkryj_padel':fontsize=30:fontcolor=white@0.9:x=w-tw-42:y=1818:enable='{en}',"
                    f"drawtext=fontfile={FONT}:text='FOT. PREMIER PADEL':fontsize=22:fontcolor=white@0.75:x=44:y=1824:enable='{en}'",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out], check=True)
    subprocess.run(["rm", "-f", out + ".tmp.mp4"])
    print(out, f"{d:.1f}s", "klatki z kartą:", sum(1 for c in cards if c))

if __name__ == "__main__":
    main()
