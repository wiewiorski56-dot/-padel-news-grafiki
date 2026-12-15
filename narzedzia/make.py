#!/usr/bin/env python3
"""padel_newspl – generator grafik z szablonów (styl: granat + limonka, wąskie pochylone nagłówki).
Użycie: python3 make.py spec.json  -> tworzy JPG w grafiki/
spec (obiekt lub lista): {"type": "wynik|news|transfer|zapowiedz|cytat|story", "file": "nazwa", ...pola}
W polu "tytul" słowa w *gwiazdkach* są podświetlane na limonkowo.
Pola wspólne: "etykieta" (mała pigułka), "stopka" (pasek na dole, np. "MEXICO MAJOR • FINAŁ"), "zrodlo".
wynik: "pary": [{"gracz1","gracz2","sety":["6","7(5)"],"kraj1":"ESP","kraj2":"ARG","rozstawienie":"1"}, ...], "zwyciezca": 0
transfer: "stara": [a,b], "nowa": [a,b], "tekst"
zapowiedz: "mecze": [{"godz","mecz", opcjonalnie "pod" (2. linia, mniejsza)}], "turniej"
cytat: "cytat", "autor", "kontekst"
story: "tytul", "tekst", opcjonalnie "opcje": [A,B,C] (quiz) i "poprawna": indeks (relacja z rozwiązaniem)
"""
import re, pathlib, json, sys, subprocess, html
D = pathlib.Path(__file__).resolve().parent
NAVY, DEEP, LIME, BLUE = "#0B1F3A", "#071428", "#D7F205", "#1B4FD8"

def e(s): return html.escape(str(s or ""))
def hl(s):
    return re.sub(r"\*(.+?)\*", lambda m: f'<span style="color:{LIME}">{m.group(1)}</span>', e(s))

F = D / "fonts"
# Zakres podstawowych krojów BEZ znaków łączących (U+0300–036F): inaczej Chrome rozkłada „ć/ś/ź/ń” na literę
# + akcent z kroju podstawowego i akcent ląduje źle albo znika. Polskie litery biorą się wtedy z wersji -ext.
LATIN = ("U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+2000-206F,U+20AC,U+2122,"
         "U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD")
FONTS = "".join(f"@font-face{{font-family:{n};src:url({F}/{f}){';unicode-range:' + LATIN if not n.endswith('X') else ''}}}" for n, f in [
    ("AN", "anton.woff2"), ("ANX", "anton-ext.woff2"), ("SG", "space-grotesk-700.woff2"),
    ("SGX", "space-grotesk-700-ext.woff2"), ("IN", "inter-500.woff2"), ("INX", "inter-500-ext.woff2")])
CSS = """
*{box-sizing:border-box}html,body{margin:0}
.h{font-family:AN,ANX,sans-serif;text-transform:uppercase;line-height:.92;letter-spacing:.5px}
.i{transform:skewX(-8deg);transform-origin:left bottom}
.s{font-family:SG,SGX,sans-serif;font-weight:700}
.b{font-family:IN,INX,sans-serif;font-weight:500}
.pill{display:inline-block;padding:12px 24px;border-radius:999px;font-size:28px;letter-spacing:1.5px;text-transform:uppercase}
sup{font-size:.45em;vertical-align:top;margin-left:2px}
"""

def ball(s, bg, fg):
    return (f'<svg viewBox="0 0 40 40" width="{s}" height="{s}"><circle cx="20" cy="20" r="18" fill="{bg}"/>'
            f'<path d="M7 9 C 15 16 15 24 7 31" stroke="{fg}" stroke-width="2.4" fill="none"/>'
            f'<path d="M33 9 C 25 16 25 24 33 31" stroke="{fg}" stroke-width="2.4" fill="none"/></svg>')

def court(h=620, op=.16):
    # kort padla w perspektywie – tło zamiast zdjęć
    return f'''<svg viewBox="0 0 1080 {h}" width="1080" height="{h}" style="position:absolute;left:0;top:0" aria-hidden="true">
<g fill="none" stroke="#FFFFFF" stroke-opacity="{op}" stroke-width="4">
<path d="M300 90 L780 90 L1010 {h-40} L70 {h-40} Z"/>
<path d="M540 90 L540 {h-40}"/>
<path d="M245 {int(h*.30)} L835 {int(h*.30)}"/><path d="M160 {int(h*.62)} L920 {int(h*.62)}"/>
<path d="M205 {int(h*.46)} L875 {int(h*.46)}" stroke="{LIME}" stroke-opacity=".55" stroke-width="7"/>
</g></svg>'''

PHOTO = {}  # ustawiane w render(): {"src": ścieżka/URL zdjęcia, "fot": podpis, "poz": object-position, "jasnosc": 0–1}

def photo_bg(h):
    src = PHOTO.get("src")
    if not src: return ""
    if not re.match(r"^(https?|file):", src): src = pathlib.Path(src).resolve().as_uri()
    op = PHOTO.get("jasnosc", 0.72)  # ile zdjęcia widać na górze (reszta przykryta granatem pod tabelkami)
    return f'''<img src="{e(src)}" style="position:absolute;left:0;top:0;width:1080px;height:{h}px;object-fit:cover;object-position:{e(PHOTO.get("poz","50% 20%"))}">
<div style="position:absolute;inset:0;background:linear-gradient(180deg,{NAVY}{int((1-op)*255):02X} 0%,{NAVY}{int((1-op*0.6)*255):02X} 38%,{NAVY}EB 62%,{NAVY}F7 100%)"></div>
<div style="position:absolute;inset:0;background:radial-gradient(120% 60% at 50% 0%,transparent 40%,{NAVY}66 100%)"></div>
<div class="s" style="position:absolute;right:64px;{'bottom:300px' if h == 1920 else 'top:66px'};font-size:22px;color:#FFFFFF;opacity:.8;letter-spacing:1px;text-transform:uppercase">Fot. {e(PHOTO.get("fot",""))}</div>'''

def frame(body, h=1350, top=620, deco=True):
    deco_html = photo_bg(h) if PHOTO.get("src") else (court(top) if deco else "")
    return f'''<div style="position:relative;width:1080px;height:{h}px;background:{NAVY};overflow:hidden">
{deco_html}
<div style="position:absolute;left:64px;{'bottom:286px' if h == 1920 else 'top:56px'};display:flex;align-items:center;gap:14px">{ball(48, "#FFFFFF", NAVY)}<div class="s" style="font-size:32px;color:#FFFFFF">odkryj_padel</div></div>
{body}</div>'''

def footer(p, default=""):
    txt = p.get("stopka", default)
    src = p.get("zrodlo", "Źródło: FIP / Premier Padel")
    return f'''<div style="position:absolute;left:0;right:0;bottom:0;height:96px;background:{DEEP};display:flex;align-items:center;justify-content:space-between;padding:0 64px">
<div class="h i" style="font-size:40px;color:#FFFFFF">{e(txt)}</div>
<div class="b" style="font-size:24px;color:#8FA0BC">{e(src)}</div></div>'''

def pill(p, default):
    t = p.get("etykieta", default)
    return f'<div class="pill s" style="background:{LIME};color:{NAVY};align-self:flex-start">{e(t)}</div>' if t else ""

def sets_html(sety, win):
    out = ""
    for x in sety:
        m = re.match(r"^(\d+)\((\d+)\)$", str(x))
        val = f"{m.group(1)}<sup>{m.group(2)}</sup>" if m else e(x)
        out += f'<div class="h" style="width:78px;text-align:center;font-size:84px;color:{"#FFFFFF" if win else "#7E8FAD"}">{val}</div>'
    return out

def wynik(p):
    rows = ""
    for i, t in enumerate(p["pary"]):
        win = i == p.get("zwyciezca", 0)
        seed = f'<div class="s" style="width:52px;height:52px;border-radius:8px;background:{"#FFFFFF" if win else "#2A3F63"};color:{NAVY if win else "#C9D1DE"};display:flex;align-items:center;justify-content:center;font-size:26px">{e(t.get("rozstawienie",""))}</div>' if t.get("rozstawienie") else ""
        def nm(n, k):
            kc = f'<span class="s" style="font-size:22px;color:{LIME};margin-right:14px;letter-spacing:1px">{e(k)}</span>' if k else ""
            return f'<div style="display:flex;align-items:center">{kc}<span class="h" style="font-size:50px;color:#FFFFFF">{e(n)}</span></div>'
        rows += f'''<div style="display:flex;align-items:center;gap:24px;padding:22px 30px;border-radius:18px;background:{BLUE if win else "#14294A"};border:4px solid {LIME if win else "transparent"}">
{seed}<div style="flex:1;display:flex;flex-direction:column;gap:6px">{nm(t["gracz1"], t.get("kraj1"))}{nm(t["gracz2"], t.get("kraj2"))}</div>
<div style="display:flex">{sets_html(t["sety"], win)}</div></div>'''
    body = f'''<div style="position:absolute;left:64px;right:64px;bottom:136px;display:flex;flex-direction:column;gap:22px">
{pill(p, "Wynik")}
<div class="h i" style="font-size:118px;color:#FFFFFF">{hl(p["tytul"])}</div>
<div style="display:flex;flex-direction:column;gap:14px;margin-top:8px">{rows}</div></div>'''
    return frame(body + footer(p, p.get("turniej", "")), top=560)

def news(p):
    body = f'''<div style="position:absolute;left:64px;right:64px;bottom:150px;display:flex;flex-direction:column;gap:30px">
{pill(p, "News")}
<div class="h i" style="font-size:{p.get("rozmiar",150)}px;color:#FFFFFF">{hl(p["tytul"])}</div>
<div class="b" style="font-size:38px;line-height:1.35;color:#D5DCE8">{e(p.get("tekst",""))}</div></div>'''
    return frame(body + footer(p, p.get("turniej", "")))

def transfer(p):
    def col(lbl, a, b, hi):
        return f'''<div style="flex:1;padding:30px;border-radius:18px;background:{BLUE if hi else "#14294A"};border:4px solid {LIME if hi else "transparent"};display:flex;flex-direction:column;gap:10px">
<div class="s" style="font-size:24px;letter-spacing:1.5px;text-transform:uppercase;color:{LIME if hi else "#8FA0BC"}">{e(lbl)}</div>
<div class="h" style="font-size:54px;color:#FFFFFF">{e(a)}</div><div class="h" style="font-size:54px;color:#FFFFFF">{e(b)}</div></div>'''
    body = f'''<div style="position:absolute;left:64px;right:64px;bottom:136px;display:flex;flex-direction:column;gap:26px">
{pill(p, "Transfer")}
<div class="h i" style="font-size:130px;color:#FFFFFF">{hl(p["tytul"])}</div>
<div style="display:flex;gap:20px;align-items:stretch">{col("Do tej pory", *p["stara"], False)}<div class="h" style="align-self:center;font-size:90px;color:{LIME}">›</div>{col("Od teraz", *p["nowa"], True)}</div>
<div class="b" style="font-size:34px;line-height:1.35;color:#D5DCE8">{e(p.get("tekst",""))}</div></div>'''
    return frame(body + footer(p, "Okienko transferowe"), top=520)

def zapowiedz(p):
    rows = "".join(f'''<div style="display:flex;gap:28px;align-items:center;padding:20px 28px;border-radius:16px;background:#14294A">
<div class="h" style="width:150px;font-size:52px;color:{LIME}">{e(m["godz"])}</div>
<div style="display:flex;flex-direction:column;gap:4px"><div class="h" style="font-size:44px;color:#FFFFFF;line-height:1.05">{e(m["mecz"])}</div>{f'<div class="h" style="font-size:34px;color:#AFC0DA;line-height:1.05">{e(m["pod"])}</div>' if m.get("pod") else ""}</div></div>''' for m in p["mecze"])
    body = f'''<div style="position:absolute;left:64px;right:64px;bottom:136px;display:flex;flex-direction:column;gap:22px">
{pill(p, "Zapowiedź")}
<div class="h i" style="font-size:124px;color:#FFFFFF">{hl(p["tytul"])}</div>
<div style="display:flex;flex-direction:column;gap:12px;margin-top:6px">{rows}</div></div>'''
    p = dict(p); p.setdefault("zrodlo", "Godziny czasu polskiego")
    return frame(body + footer(p, p.get("turniej", "")), top=520)

def cytat(p):
    body = f'''<div style="position:absolute;left:64px;right:64px;bottom:150px;display:flex;flex-direction:column;gap:26px">
<div class="h" style="font-size:150px;color:{LIME};line-height:.6">„</div>
<div class="h i" style="font-size:{p.get("rozmiar",104)}px;color:#FFFFFF">{hl(p["cytat"])}</div>
<div class="s" style="font-size:32px;color:{LIME};text-transform:uppercase;letter-spacing:1px">{e(p.get("autor",""))}</div>
<div class="b" style="font-size:30px;color:#B9C3D4">{e(p.get("kontekst",""))}</div></div>'''
    return frame(body + footer(p, p.get("turniej", "")))

def story(p):
    # opcjonalnie: "opcje": ["…","…","…"] (quiz A/B/C), "poprawna": indeks (relacja z rozwiązaniem)
    opts, ok = p.get("opcje") or [], p.get("poprawna")
    rows = ""
    for i, o in enumerate(opts):
        good = ok is not None and i == ok
        dim = ok is not None and not good
        bg, fg, bd = (LIME, NAVY, LIME) if good else ("transparent", "#FFFFFF", "rgba(255,255,255,.35)")
        rows += (f'<div class="s" style="display:flex;align-items:center;gap:28px;padding:26px 34px;border-radius:24px;'
                 f'border:3px solid {bd};background:{bg};color:{fg};font-size:46px;opacity:{.45 if dim else 1}">'
                 f'<span class="h" style="font-size:58px;color:{NAVY if good else LIME}">{"ABCDEF"[i]}</span>'
                 f'<span>{e(o)}{" ✓" if good else ""}</span></div>')
    top, size = (470, 120) if opts else (620, 150)
    body = f'''<div style="position:absolute;left:72px;right:72px;top:{top}px;display:flex;flex-direction:column;gap:36px">
{pill(p, "Pytanie")}
<div class="h i" style="font-size:{p.get("rozmiar", size)}px;color:#FFFFFF">{hl(p["tytul"])}</div>
{f'<div style="display:flex;flex-direction:column;gap:22px">{rows}</div>' if rows else ""}
<div class="b" style="font-size:44px;line-height:1.35;color:#D5DCE8">{e(p.get("tekst",""))}</div></div>'''
    return frame(body, h=1920, top=430 if opts else 560)

def zwyciezcy(p):
    # "naglowek" (domyślnie ZWYCIĘZCY), "zwyciezcy": [a,b], "przegrani": [a,b], "sety": ["6-2","4-6","6-3"] (z perspektywy zwycięzców)
    sety = p["sety"]
    def won(s):
        a, b = re.findall(r"\d+", s)[:2]
        return int(a) > int(b)
    w = sum(1 for s in sety if won(s)); l = len(sety) - w
    sets_txt = " / ".join(e(s) for s in sety)
    win = "".join(f'<div class="h i" style="font-size:118px;color:{LIME}">{e(n)}</div>' for n in p["zwyciezcy"])
    lose = "".join(f'<div class="h i" style="font-size:74px;color:#FFFFFF">{e(n)}</div>' for n in p["przegrani"])
    body = f'''<div style="position:absolute;left:0;right:0;top:150px;text-align:center">
<div class="h i" style="display:inline-block;font-size:{p.get("rozmiar",230)}px;color:#FFFFFF">{e(p.get("naglowek","Zwycięzcy"))}</div></div>
<div style="position:absolute;left:64px;right:64px;bottom:136px;display:flex;flex-direction:column;gap:18px">
<div style="display:flex;flex-direction:column">{win}</div>
<div style="display:flex;align-items:center;gap:34px;margin:6px 0">
<div class="h" style="font-size:230px;color:{LIME};line-height:.85">{w}</div>
<div class="h" style="font-size:72px;color:#FFFFFF">{sets_txt}</div>
<div class="h" style="font-size:230px;color:#FFFFFF;line-height:.85">{l}</div></div>
<div style="display:flex;flex-direction:column;align-items:flex-end">{lose}</div></div>'''
    return frame(body + footer(p, p.get("turniej", "")), top=600)

T = {"wynik": wynik, "news": news, "transfer": transfer, "zapowiedz": zapowiedz, "cytat": cytat, "story": story, "zwyciezcy": zwyciezcy}

def render(p):
    PHOTO.clear()
    if p.get("zdjecie"):
        if not p.get("fot"): raise SystemExit("zdjęcie bez podpisu 'fot' (Premier Padel / PADELFIP) – nie wolno")
        PHOTO.update(src=p["zdjecie"], fot=p["fot"], poz=p.get("zdjecie_poz", "50% 20%"), jasnosc=p.get("zdjecie_jasnosc", 0.72))
    body = T[p["type"]](p)
    w, h = (1080, 1920) if p["type"] == "story" else (1080, 1350)
    out = D.parent / "grafiki"; out.mkdir(exist_ok=True)
    hp, png, jpg = out / f'{p["file"]}.html', out / f'{p["file"]}.png', out / f'{p["file"]}.jpg'
    hp.write_text(f'<!doctype html><html lang="pl"><head><meta charset="utf-8"><style>{FONTS}{CSS}</style></head><body>{body}</body></html>', encoding="utf-8")
    subprocess.run(["google-chrome", "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                    f"--window-size={w},{h}", "--virtual-time-budget=3000", f"--screenshot={png}", f"file://{hp}"],
                   check=True, capture_output=True)
    subprocess.run(["convert", str(png), "-quality", "92", str(jpg)], check=True)
    png.unlink(); hp.unlink()
    return jpg

if __name__ == "__main__":
    specs = json.load(open(sys.argv[1], encoding="utf-8"))
    for s in (specs if isinstance(specs, list) else [specs]):
        print(render(s))
