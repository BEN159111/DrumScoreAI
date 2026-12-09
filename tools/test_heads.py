"""Render every candidate notehead so we can pick a clean 'x' for hi-hats."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dsai.score as S  # noqa: E402

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")

HEADS = ["cross", "x", "xcircle", "plus", "slash", "diamond", "triangle-up",
         "heavy-x", "xblack", "noteheadX", "normal"]

DRUMS = [(40 + i, h, -3, h, 1, 1) for i, h in enumerate(HEADS)]
S.DRUMSET = DRUMS
S.VOICE_OF = {p: 1 for p, *_ in DRUMS}

hits = [(i, 40 + i) for i in range(len(HEADS))]
w = S.ChartWriter("heads", tempo=90)
w.bars = [S.Bar(hits=hits[:8]), S.Bar(hits=hits[8:])]
w.save(OUT / "heads.mscx")
print("wrote", OUT / "heads.mscx", HEADS)
