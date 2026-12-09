"""Render a controlled bar to inspect cross-voice notehead alignment."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dsai.score import Bar, ChartWriter  # noqa: E402

hits = []
for p in range(0, 16, 2):
    hits.append((p, 42))
hits += [(0, 36), (8, 36), (4, 38), (12, 38)]

w = ChartWriter("align", tempo=90)
w.bars = [Bar(hits=hits)] * 2
p = w.save(Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out\align.mscx"))
print("wrote", p)
