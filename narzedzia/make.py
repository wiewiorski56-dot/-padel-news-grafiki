#!/usr/bin/env python3
"""padel_newspl – generator grafik z szablonów.
Użycie: python3 make.py spec.json  -> tworzy JPG w out/
spec: {"type": "wynik|news|transfer|zapowiedz|story", "file": "nazwa", ...pola}
"""
import json, sys, subprocess, html, os, pathlib
D = pathlib.Path(__file__).resolve().parent
NAVY, LIME = "#0B1F3A", "#D7F205"
def e(s): return html.escape(str(s or ""))
FONTS = f"""
@font-face{{font-family:AB;src:url({D}/fonts/archivo-black.woff2)}}
@font-face{{font-family:ABX;src:url({D}/fonts/archivo-black-ext.woff2)}}
@font-face{{font-family:SG;src:url({D}/fonts/space-grotesk-700.woff2)}}
@font-face{{font-family:SGX;src:url({D}/fonts/space-grotesk-700-ext.woff2)}}
@font-face{{font-family:IN;src:url({D}/fonts/inter-500.woff2)}}
@font-face{{font-family:INX;src:url({D}/fonts/inter-500-ext.woff2)}}
"""
BALL = f'<svg viewBox="0 0 40 40" width="{{s}}" height="{{s}}"><circle cx="20" cy="20" r="18" fill="{{bg}}"/><path d="M7 9 C 15 16 15 24 7 31" stroke="{{fg}}" stroke-width="2.4" fill="none"/><path d="M33 9 C 25 16 25 24 33 31" stroke="{{fg}}" stroke-width="2.4" fill="none"/></svg>'
def ball(s, bg, fg): return BALL.replace("{s}", str(s)).replace("{bg}", bg).replace("{fg}", fg)
CSS = """
*{box-sizing:border-box}html,body{margin:0}
.h{font-family:AB,ABX,sans-serif;letter-spacing:-2px;line-height:.95}
.s{font-family:SG,SGX,sans-serif;font-weight:700}
.b{font-family:IN,INX,sans-serif;font-weight:500}
.tag{display:inline-block;padding:14px 26px;border-radius:999px;font-size:30px;letter-spacing:1px;text-transform:uppercase}
"""
def brand(fg, bg):
    return f'<div style="display:flex;align-items:center;gap:16px">{ball(52,fg,bg)}<div class="s" style="font-size:34px;color:{fg}">padel_newspl</div></div>'

def wynik(p):
    rows = ""
    for i, team in enumerate(p["pary"]):
        win = i == p.get("zwyciezca", 0)
        sets = "".join(f'<div class="h" style="width:90px;text-align:center;font-size:96px;color:{NAVY if win else "#8A94A6"}">{e(x)}</div>' for x in team["sety"])
        rows += f'''<div style="display:flex;align-items:center;justify-content:space-between;padding:34px 40px;background:{LIME if win else "#FFFFFF"};border-radius:28px">
<div style="display:flex;flex-direction:column;gap:6px;max-width:600px"><div class="h" style="font-size:56px;color:{NAVY}">{e(team["gracz1"])}</div><div class="h" style="font-size:56px;color:{NAVY}">{e(team["gracz2"])}</div></div>
<div style="display:flex">{sets}</div></div>'''
    return f'''<div style="width:1080px;height:1350px;background:{NAVY};padding:80px;display:flex;flex-direction:column;justify-content:space-between">
{brand("#FFFFFF", NAVY)}
<div style="display:flex;flex-direction:column;gap:28px">
<div class="tag s" style="align-self:flex-start;background:{LIME};color:{NAVY}">{e(p["etykieta"])}</div>
<div class="h" style="font-size:84px;color:#FFFFFF">{e(p["tytul"])}</div>
<div class="b" style="font-size:36px;color:#C9D1DE">{e(p["turniej"])}</div>
<div style="display:flex;flex-direction:column;gap:20px;margin-top:20px">{rows}</div></div>
<div class="b" style="font-size:28px;color:#8A94A6">{e(p.get("zrodlo","Źródło: FIP / Premier Padel"))}</div></div>'''

def news(p):
    return f'''<div style="width:1080px;height:1350px;background:{LIME};padding:80px;display:flex;flex-direction:column;justify-content:space-between">
{brand(NAVY, LIME)}
<div style="display:flex;flex-direction:column;gap:36px">
<div class="tag s" style="align-self:flex-start;background:{NAVY};color:{LIME}">{e(p["etykieta"])}</div>
<div class="h" style="font-size:{p.get("rozmiar",104)}px;color:{NAVY}">{e(p["tytul"])}</div>
<div class="b" style="font-size:40px;line-height:1.35;color:{NAVY}">{e(p["tekst"])}</div></div>
<div class="b" style="font-size:28px;color:{NAVY};opacity:.75">{e(p.get("zrodlo","Źródło: FIP / Premier Padel"))}</div></div>'''

def transfer(p):
    def col(lbl, a, b, hi):
        return f'''<div style="flex:1;padding:36px;border-radius:28px;background:{LIME if hi else "#13305A"};display:flex;flex-direction:column;gap:14px">
<div class="s" style="font-size:28px;text-transform:uppercase;color:{NAVY if hi else "#C9D1DE"}">{e(lbl)}</div>
<div class="h" style="font-size:52px;color:{NAVY if hi else "#FFFFFF"}">{e(a)}</div>
<div class="h" style="font-size:52px;color:{NAVY if hi else "#FFFFFF"}">{e(b)}</div></div>'''
    return f'''<div style="width:1080px;height:1350px;background:{NAVY};padding:80px;display:flex;flex-direction:column;justify-content:space-between">
{brand("#FFFFFF", NAVY)}
<div style="display:flex;flex-direction:column;gap:32px">
<div class="tag s" style="align-self:flex-start;background:{LIME};color:{NAVY}">{e(p.get("etykieta","Transfer"))}</div>
<div class="h" style="font-size:92px;color:#FFFFFF">{e(p["tytul"])}</div>
<div style="display:flex;gap:24px;align-items:stretch">{col("Do tej pory", p["stara"][0], p["stara"][1], False)}<div class="h" style="align-self:center;font-size:80px;color:{LIME}">→</div>{col("Od teraz", p["nowa"][0], p["nowa"][1], True)}</div>
<div class="b" style="font-size:38px;line-height:1.35;color:#C9D1DE">{e(p.get("tekst",""))}</div></div>
<div class="b" style="font-size:28px;color:#8A94A6">{e(p.get("zrodlo","Źródło: FIP / Premier Padel"))}</div></div>'''

def zapowiedz(p):
    rows = "".join(f'''<div style="display:flex;gap:30px;align-items:center;padding:26px 0;border-bottom:2px solid #13305A">
<div class="h" style="width:170px;font-size:48px;color:{LIME}">{e(m["godz"])}</div>
<div class="h" style="font-size:42px;color:#FFFFFF;line-height:1.1">{e(m["mecz"])}</div></div>''' for m in p["mecze"])
    return f'''<div style="width:1080px;height:1350px;background:{NAVY};padding:80px;display:flex;flex-direction:column;justify-content:space-between">
{brand("#FFFFFF", NAVY)}
<div style="display:flex;flex-direction:column;gap:24px">
<div class="tag s" style="align-self:flex-start;background:{LIME};color:{NAVY}">{e(p.get("etykieta","Zapowiedź"))}</div>
<div class="h" style="font-size:88px;color:#FFFFFF">{e(p["tytul"])}</div>
<div class="b" style="font-size:36px;color:#C9D1DE">{e(p["turniej"])}</div>
<div style="margin-top:10px">{rows}</div></div>
<div class="b" style="font-size:28px;color:#8A94A6">Godziny czasu polskiego</div></div>'''

def story(p):
    return f'''<div style="width:1080px;height:1920px;background:{NAVY};padding:120px 80px;display:flex;flex-direction:column;justify-content:space-between">
{brand("#FFFFFF", NAVY)}
<div style="display:flex;flex-direction:column;gap:40px">
<div class="tag s" style="align-self:flex-start;background:{LIME};color:{NAVY}">{e(p.get("etykieta","Pytanie"))}</div>
<div class="h" style="font-size:110px;color:#FFFFFF">{e(p["tytul"])}</div>
<div class="b" style="font-size:44px;line-height:1.35;color:#C9D1DE">{e(p.get("tekst",""))}</div></div>
<div style="height:420px"></div></div>'''

T = {"wynik": wynik, "news": news, "transfer": transfer, "zapowiedz": zapowiedz, "story": story}
def render(p):
    body = T[p["type"]](p)
    w, h = (1080, 1920) if p["type"] == "story" else (1080, 1350)
    out = D.parent / "grafiki"; out.mkdir(exist_ok=True)
    hp = out / f'{p["file"]}.html'; png = out / f'{p["file"]}.png'; jpg = out / f'{p["file"]}.jpg'
    hp.write_text(f'<!doctype html><html lang="pl"><head><meta charset="utf-8"><style>{FONTS}{CSS}</style></head><body>{body}</body></html>', encoding="utf-8")
    subprocess.run(["google-chrome","--headless=new","--no-sandbox","--disable-gpu","--hide-scrollbars",f"--window-size={w},{h}","--virtual-time-budget=3000",f"--screenshot={png}",f"file://{hp}"], check=True, capture_output=True)
    subprocess.run(["convert", str(png), "-quality", "92", str(jpg)], check=True)
    png.unlink(); hp.unlink()
    return jpg
if __name__ == "__main__":
    specs = json.load(open(sys.argv[1], encoding="utf-8"))
    for s in (specs if isinstance(specs, list) else [specs]): print(render(s))
