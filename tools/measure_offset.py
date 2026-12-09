"""Measure the horizontal offset between voice-1 and voice-2 noteheads."""

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dsai.score as S  # noqa: E402

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")

TWO = [
    (36, "Bass Drum", 1, "normal", 2, 2),
    (38, "Snare", 0, "normal", 2, 2),
    (42, "Closed Hi-Hat", -1, "cross", 1, 1),
]
ONE = [(p, n, l, h, 1, 1) for p, n, l, h, v, s in TWO]

hits = [(0, 42), (0, 36), (4, 42), (4, 38), (8, 42), (12, 38)]

for tag, drumset in (("two", TWO), ("one", ONE)):
    S.DRUMSET = drumset
    S.VOICE_OF = {p: v for p, _n, _l, _h, v, _s in drumset}
    w = S.ChartWriter(tag, tempo=90)
    w.bars = [S.Bar(hits=hits)]
    w.save(OUT / f"off_{tag}.mscx")


def blobs(path: Path):
    im = np.array(Image.open(path).convert("L"))
    dark = im < 100
    lab, n = ndimage.label(dark)
    objs = ndimage.find_objects(lab)
    out = []
    for i, sl in enumerate(objs, start=1):
        if sl is None:
            continue
        h = sl[0].stop - sl[0].start
        w = sl[1].stop - sl[1].start
        area = (lab[sl] == i).sum()
        # noteheads are roughly 10-30px wide/tall at 400 dpi
        if 8 <= h <= 40 and 6 <= w <= 40 and area > 40:
            ys, xs = np.where(lab[sl] == i)
            out.append((sl[1].start + xs.mean(), sl[0].start + ys.mean(), w, h, area))
    return sorted(out, key=lambda t: t[0])


for tag in ("two", "one"):
    p = OUT / f"off_{tag}.png"
    if p.exists():
        print(tag, [(round(x, 1), round(y, 1), w, h) for x, y, w, h, a in blobs(p)][:12])
