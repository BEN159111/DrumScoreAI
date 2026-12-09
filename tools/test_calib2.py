"""Calibration with the exact staff settings used by the chart writer."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dsai import score  # noqa: E402

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")
LINES = list(range(-6, 7))

# patch drumset: one pitch per line value, voice 1 so they all appear up-stem
score.DRUMSET = [(40 + i, f"L{lv}", lv, "cross" if lv < 0 else "normal", 1, 1)
                 for i, lv in enumerate(LINES)]
score.VOICE_OF = {p: v for p, _n, _l, _h, v, _s in score.DRUMSET}

hits = [(i, 40 + i) for i in range(len(LINES))]
w = score.ChartWriter("line calib", tempo=90)
w.bars = [score.Bar(hits=hits[:8]), score.Bar(hits=hits[8:])]
p = w.save(OUT / "calib2.mscx")
print("wrote", p, "lines", LINES)
