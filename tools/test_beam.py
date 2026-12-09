"""Minimal 2-bar notation check: beams, voices, vertical placement."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dsai.score import Bar, ChartWriter  # noqa: E402

hits = []
for i in range(0, 16, 2):
    hits.append((i, 42))
hits += [(0, 36), (8, 36), (4, 38), (12, 38)]
hits.append((0, 49))

w = ChartWriter("Beam test", tempo=90)
w.bars = [Bar(hits=hits), Bar(hits=hits)]
p = w.save(Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out\beam_test.mscx"))
print("wrote", p)
