"""Dodaje na ostatnie 3 s rolki planszę „Obserwuj @odkryj_padel – padel po polsku” (Michał 8.12).
Użycie: obserwuj.py wej.mp4 wyj.mp4"""
import subprocess, sys
src, out = sys.argv[1], sys.argv[2]
d = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]))
st = max(0, d - 3.0)
B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
en = f"gte(t,{st:.2f})"
vf = (f"drawbox=x=90:y=1110:w=900:h=170:color=0x14294A@0.92:t=fill:enable='{en}',"
      f"drawbox=x=90:y=1110:w=12:h=170:color=0xD7F205:t=fill:enable='{en}',"
      f"drawtext=fontfile={B}:text='OBSERWUJ @odkryj_padel':fontsize=54:fontcolor=0xD7F205:x=(w-tw)/2:y=1135:enable='{en}',"
      f"drawtext=fontfile={B}:text='padel po polsku – codziennie':fontsize=38:fontcolor=white:x=(w-tw)/2:y=1210:enable='{en}'")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", out], check=True)
