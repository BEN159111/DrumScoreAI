"""Try three vertical placements for the cymbal line and compare visually."""

import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dsai.score as S  # noqa: E402

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")

hits = [(p, 42) for p in range(0, 16, 2)]
hits += [(0, 36), (8, 36), (4, 38), (12, 38)]
hits += [(0, 49)]

for tag, hat, crash in [("A", -2, -3), ("B", -3, -4), ("C", -4, -5)]:
    D = [
        (36, "Bass Drum", 1, "normal", 2, 2),
        (38, "Snare", 0, "normal", 1, 1),
        (42, "Closed Hi-Hat", hat, "cross", 1, 1),
        (49, "Crash", crash, "cross", 1, 1),
    ]
    S.DRUMSET = D
    S.VOICE_OF = {p: v for p, _n, _l, _h, v, _s in D}
    w = S.ChartWriter(f"pos {tag}", tempo=90)
    w.bars = [S.Bar(hits=hits)] * 2
    src = OUT / f"pos_{tag}.mscx"
    w.save(src)
    pdf = OUT / f"pos_{tag}.pdf"
    if pdf.exists():
        pdf.unlink()
    subprocess.run([r"D:\TOOLS\MuseScore 4\bin\MuseScore4.exe", "-o", str(pdf), str(src)], check=False)
    for _ in range(40):
        if pdf.exists():
            break
        time.sleep(0.5)
    subprocess.run([sys.executable, str(Path(__file__).with_name("pdf2png.py")),
                    str(pdf), str(OUT / f"pos_{tag}"), "300"], check=False)
print("done")
