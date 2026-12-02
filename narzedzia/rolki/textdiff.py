import sys, json, wave, re, unicodedata, difflib, subprocess
import numpy as np
from faster_whisper import WhisperModel
M = WhisperModel("/home/claude/dl/wsm/model", device="cpu", compute_type="int8", cpu_threads=2)
def norm(w):
    w = unicodedata.normalize("NFKD", w.lower()); w = "".join(c for c in w if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]", "", w)
for name in sys.argv[1:]:
    wav = f"/tmp/td_{name}.wav"
    subprocess.run(["ffmpeg","-v","error","-y","-i",f"/home/claude/rolki/out/{name}.mp4","-ac","1","-ar","16000",wav],check=True)
    w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)/32768
    tl = json.load(open(f"/home/claude/rolki/build/{name}/timeline.json", encoding="utf-8"))
    print("##", name)
    for k, t in enumerate(tl):
        x = a[int(max(0,t["t0"]-0.05)*16000):int((t["t1"]+0.05)*16000)]
        segs,_ = M.transcribe(x, language="pl", condition_on_previous_text=False, beam_size=5)
        heard = " ".join(s.text.strip() for s in segs)
        cap = [norm(v) for v in re.sub(r"(\d)-(\d)", r"\1 \2", t["txt"]).split() if norm(v)]
        hw = [norm(v) for v in heard.split() if norm(v)]
        r = difflib.SequenceMatcher(None, cap, hw).ratio()
        if r < 0.85: print(f"  [{k}] {r:.2f}\n     NAPIS: {t['txt']}\n     SŁYCH: {heard}")
