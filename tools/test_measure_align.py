"""Measure horizontal centres of noteheads in a rendered bar."""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dsai.score as S  # noqa: E402

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")


def build(path: Path, mode: str) -> None:
    if mode == "two":
        S.VOICE_OF = {p: v for p, _n, _l, _h, v, _s in S.DRUMSET}
    elif mode == "one":
        S.VOICE_OF = {p: 1 for p in S.PITCHES}
    else:  # up
        S.DRUMSET = [(p, n, l, h, v, 1) for p, n, l, h, v, s in S.DRUMSET]
        S.VOICE_OF = {p: v for p, _n, _l, _h, v, _s in S.DRUMSET}
    w = S.ChartWriter("m " + mode, tempo=90)
    # beat 1: hat + kick ; beat 3: hat + snare
    w.bars = [S.Bar(hits=[(0, 42), (0, 36), (8, 42), (8, 38), (4, 42), (12, 42)])] * 2
    w.save(path)


for mode in ("two", "one", "up"):
    build(OUT / f"m_{mode}.mscx", mode)
print("built")
