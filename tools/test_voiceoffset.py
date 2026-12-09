"""Can MuseScore align voice 2 with voice 1 via the voiceOffset style?"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dsai.score as S  # noqa: E402

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")

# two voices: hats up (voice 1), drums down (voice 2)
DRUMS = [
    (36, "Bass Drum", 1, "normal", 2, 2),
    (38, "Snare", 0, "normal", 2, 2),
    (42, "Closed Hi-Hat", -1, "cross", 1, 1),
    (49, "Crash", -2, "cross", 1, 1),
]
S.DRUMSET = DRUMS
S.VOICE_OF = {p: v for p, _n, _l, _h, v, _s in DRUMS}

hits = [(p, 42) for p in range(0, 16, 2)]
hits += [(0, 36), (8, 36), (4, 38), (12, 38)]

for val in ["0", "0.5", "2"]:
    w = S.ChartWriter(f"vo {val}", tempo=90)
    w.bars = [S.Bar(hits=hits)] * 2
    xml = w.to_mscx().replace("<Style>", f"<Style>\n      <voiceOffset>{val}</voiceOffset>", 1)
    p = OUT / f"vo_{val}.mscx"
    p.write_text(xml, encoding="utf-8")
    print("wrote", p)
