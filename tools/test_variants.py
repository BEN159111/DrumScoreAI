"""Try variations of the mscx drum definition to find what makes <line> work."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dsai.score import Bar, ChartWriter  # noqa: E402

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")

hits = []
for i in range(0, 16, 2):
    hits.append((i, 42))
hits += [(0, 36), (8, 36), (4, 38), (12, 38), (0, 49)]

w = ChartWriter("variant", tempo=90)
w.bars = [Bar(hits=hits)]
base = w.to_mscx()

variants = {
    "v_notpc": base.replace("<tpc>15</tpc>\n", ""),
    "v_intline": re.sub(r"<line>(-?\d+)\.0</line>", r"<line>\1</line>", base),
    "v_noline_dist": base.replace("<lineDistance>6</lineDistance>\n", ""),
    "v_nostyle": re.sub(r"<Style>.*?</Style>\n", "", base, flags=re.S),
}

for name, xml in variants.items():
    p = OUT / f"{name}.mscx"
    p.write_text(xml, encoding="utf-8")
    print("wrote", p)
