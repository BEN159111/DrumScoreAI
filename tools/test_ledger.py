"""Try to hide the ledger lines that MuseScore draws on the 1-line drum staff."""

import subprocess
import sys
import time
from pathlib import Path

SRC = Path(r"C:\Users\WFX\Desktop\DSH\18 and Life - Skid Row_鼓谱\18 and Life - Skid Row.mscx")
OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")
PATCHES = {
    "llA": ('<lineDistance>2</lineDistance>',
            '<lineDistance>2</lineDistance>\n          <showLedgerLinesPercussion>0</showLedgerLinesPercussion>'),
    "llB": ('<StaffType group="percussion">',
            '<StaffType group="percussion">\n          <showLedgerLinesPercussion>0</showLedgerLinesPercussion>'),
    "llC": ('<staffLineWidth>0.11</staffLineWidth>',
            '<staffLineWidth>0.11</staffLineWidth>\n      <showLedgerLinesPercussion>0</showLedgerLinesPercussion>'),
}

src = SRC.read_text(encoding="utf-8")
for tag, (old, new) in PATCHES.items():
    if old not in src:
        print("MISSING anchor for", tag)
        continue
    p = OUT / f"{tag}.mscx"
    p.write_text(src.replace(old, new, 1), encoding="utf-8")
    pdf = p.with_suffix(".pdf")
    if pdf.exists():
        pdf.unlink()
    subprocess.run([r"D:\TOOLS\MuseScore 4\bin\MuseScore4.exe", "-o", str(pdf), str(p)], check=False)
    for _ in range(40):
        if pdf.exists():
            break
        time.sleep(0.5)
    print(tag, "pdf", pdf.exists())
