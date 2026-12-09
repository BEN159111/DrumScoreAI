"""Measure where each <line> value lands on the 1-line staff (lineDistance=2)."""

import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dsai.score as S  # noqa: E402

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")
LINES = list(range(-7, 3))

# whole notes never get a stem, so each x-head is an isolated blob
DRUMS = [(40 + i, f"L{lv}", lv, "cross", 1, 1) for i, lv in enumerate(LINES)]
S.DRUMSET = DRUMS
S.VOICE_OF = {p: 1 for p, *_ in DRUMS}
w = S.ChartWriter("lines", tempo=90)
w.bars = [S.Bar(hits=[(i, 40 + i)]) for i in range(len(LINES))]
src = OUT / "lines.mscx"
w.save(src)

out = OUT / "lines.pdf"
if out.exists():
    out.unlink()
subprocess.run([r"D:\TOOLS\MuseScore 4\bin\MuseScore4.exe", "-o", str(out), str(src)], check=False)
for _ in range(40):
    if out.exists():
        break
    time.sleep(0.5)

png = OUT / "lines.png"
subprocess.run([sys.executable, str(Path(__file__).with_name("pdf2png.py")), str(out), str(OUT / "lines"), "300"], check=False)

im = np.array(Image.open(OUT / "lines_1.png").convert("L"))
dark = im < 100
rows = dark.sum(axis=1)
staff_y = int(np.argmax(rows))
lab, n = ndimage.label(dark)
objs = ndimage.find_objects(lab)
found = []
for i, sl in enumerate(objs, 1):
    h = sl[0].stop - sl[0].start
    wd = sl[1].stop - sl[1].start
    if 10 <= h <= 40 and 10 <= wd <= 40:
        ys, xs = np.where(lab[sl] == i)
        found.append((sl[1].start + xs.mean(), sl[0].start + ys.mean()))
found.sort()
print("staff line y =", staff_y)
space = None
for (x, y), lv in zip(found, LINES):
    if space is None and abs(y - staff_y) > 5:
        pass
    print(f"line {lv:3d} -> y={y:7.1f}  offset_from_line={y - staff_y:7.1f}")
