"""Try the per-staff property placement for hiding ledger lines."""

import subprocess
import time
from pathlib import Path

SRC = Path(r"C:\Users\WFX\Desktop\DSH\18 and Life - Skid Row_鼓谱\18 and Life - Skid Row.mscx")
OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")

src = SRC.read_text(encoding="utf-8")
variants = {
    # content staff element (the one with <VBox>)
    "llD": ('    <Staff id="1">\n      <VBox>',
            '    <Staff id="1">\n      <showLedgerLinesPercussion>0</showLedgerLinesPercussion>\n      <VBox>'),
    # part's staff definition, directly under <Staff>
    "llE": ('      <Staff id="1">\n        <StaffType group="percussion">',
            '      <Staff id="1">\n        <showLedgerLines>0</showLedgerLines>\n        <StaffType group="percussion">'),
    # global style, standalone key
    "llF": ('<staffLineWidth>0.11</staffLineWidth>',
            '<staffLineWidth>0.11</staffLineWidth>\n      <showLedgerLines>0</showLedgerLines>'),
}

for tag, (old, new) in variants.items():
    if old not in src:
        print("anchor missing", tag)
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
    print(tag, pdf.exists())
