"""Compare two ways of avoiding cross-voice notehead displacement."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dsai.score as S  # noqa: E402

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")

hits = []
for p in range(0, 16, 2):
    hits.append((p, 42))
hits += [(0, 36), (8, 36), (4, 38), (12, 38)]


def build(path: Path, one_voice: bool, all_stems_up: bool) -> None:
    if one_voice:
        S.VOICE_OF = {p: 1 for p in S.PITCHES}
    else:
        S.VOICE_OF = {p: v for p, _n, _l, _h, v, _s in S.DRUMSET}
    if all_stems_up:
        S.DRUMSET = [(p, n, l, h, v, 1) for p, n, l, h, v, s in S.DRUMSET]
    else:
        S.DRUMSET = [(p, n, l, h, v, s) for p, n, l, h, v, s in S.DRUMSET]
    w = S.ChartWriter("align " + path.stem, tempo=90)
    w.bars = [S.Bar(hits=hits)] * 2
    w.save(path)
    print("wrote", path)


build(OUT / "align_onevoice.mscx", one_voice=True, all_stems_up=False)
build(OUT / "align_upstems.mscx", one_voice=False, all_stems_up=True)
