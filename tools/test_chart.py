"""Render a synthetic 4-bar chart to check the notation pipeline."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dsai.score import Bar, ChartWriter  # noqa: E402

bars = []
for b in range(8):
    hits = []
    # hi-hat 8ths
    for i in range(0, 16, 2):
        hits.append((i, 42))
    # kick on 1 and 3, extra 8th before 3
    hits += [(0, 36), (8, 36)]
    if b % 4 == 3:
        hits += [(12, 36)]
    # snare on 2 and 4
    hits += [(4, 38), (12, 38)]
    # crash on section start
    if b in (0, 4):
        hits.append((0, 49))
    # fill at the end of the phrase
    if b == 3:
        hits += [(13, 48), (14, 47), (15, 45)]
    label = "intro" if b == 0 else ("verse" if b == 4 else None)
    bars.append(Bar(hits=hits, label=label, break_system=(b % 4 == 3)))

w = ChartWriter("18 And Life", composer="Skid Row", tempo=90,
                subtitle="drum chart test")
w.bars = bars
p = w.save(Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out\chart_test.mscx"))
print("wrote", p)
