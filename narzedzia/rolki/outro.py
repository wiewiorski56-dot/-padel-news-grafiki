"""Dokleja na końcu rolki animowaną planszę końcową „Obserwuj @odkryj_padel” (Michał 12.12:
zamiast twarzy na końcu – ładna animacja). Tło: ostatnia klatka rolki, powolny zoom, granatowe
przyciemnienie; napisy wjeżdżają po kolei, limonkowa kreska się rozciąga. Przejście: crossfade
obrazu i dźwięku. Użycie: outro.py wej.mp4 wyj.mp4 [długość_s=3.5]"""
import subprocess, sys, tempfile, os

src, out = sys.argv[1], sys.argv[2]
L = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
XF = 0.45
BED = "/home/claude/rolki/music/bed.wav"
ANTON = "/home/claude/rolki/fonts/Anton-Regular.ttf"
INTER = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
LIME, NAVY = "0xD7F205", "0x0E1F3D"

d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]))
tmp = tempfile.mkdtemp()
last = os.path.join(tmp, "last.png")
for off in (0.1, 0.3, 0.6, 1.0):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0, d - off):.3f}", "-i", src, "-frames:v", "1", last])
    if os.path.exists(last) and os.path.getsize(last) > 0:
        break


def ease(t0, dur=0.45):  # 0→1 w czasie [t0, t0+dur], wygładzone
    return f"(1-pow(1-min(1,max(0,(t-{t0})/{dur})),3))"


n = int(L * 30)
vf = (
    f"zoompan=z='1.04+0.0006*on':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s=1080x1920:fps=30,"
    f"gblur=sigma=32,"
    f"drawbox=x=0:y=0:w=iw:h=ih:color={NAVY}@0.86:t=fill,"
    f"drawtext=fontfile={ANTON}:text='OBSERWUJ':fontsize=190:fontcolor={LIME}:"
    f"x=(w-tw)/2:y='700+80*(1-{ease(0.55)})':alpha='{ease(0.55)}',"
    f"drawtext=fontfile={INTER}:text='@odkryj_padel':fontsize=78:fontcolor=white:"
    f"x=(w-tw)/2:y='960+60*(1-{ease(0.85)})':alpha='{ease(0.85)}',"
    f"drawbox=x='540-380*{ease(1.1, 0.5)}':y=1085:w='max(2,760*{ease(1.1, 0.5)})':h=10:color={LIME}:t=fill,"
    f"drawtext=fontfile={INTER}:text='padel po polsku – codziennie':fontsize=44:fontcolor=white@0.9:"
    f"x=(w-tw)/2:y='1135+40*(1-{ease(1.35)})':alpha='{ease(1.35)}',"
    f"fade=t=out:st={L - 0.35}:d=0.35,format=yuv420p"
)
outro = os.path.join(tmp, "outro.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", f"{L}", "-i", last,
                "-ss", "20", "-t", f"{L}", "-i", BED,
                "-vf", vf, "-af", f"volume=0.30,afade=t=in:d={XF},afade=t=out:st={L - 1.0}:d=1.0",
                "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-ac", "2", "-shortest", outro], check=True)
fc = (f"[0:v][1:v]xfade=transition=fade:duration={XF}:offset={d - XF:.3f},format=yuv420p[v];"
      f"[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];[1:a]aformat=channel_layouts=stereo[a1];"
      f"[a0][a1]acrossfade=d={XF}[a]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-i", outro, "-filter_complex", fc,
                "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
print("outro ok", out)
