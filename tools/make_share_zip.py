"""Build the share zip with proper UTF-8 entry names."""

import os
import sys
import time
import zipfile
from pathlib import Path

SRC = Path(r"D:\TOOLS\DrumScoreAI")
OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI_分享版.zip")
SKIP_DIRS = {".venv", "work", "out", ".git", "__pycache__"}

OUT.parent.mkdir(parents=True, exist_ok=True)
files = []
for root, dirs, names in os.walk(SRC):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for name in names:
        if name.endswith(".pyc"):
            continue
        files.append(Path(root) / name)

total = len(files)
print(f"{total} files", flush=True)
t0 = time.time()
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for i, p in enumerate(files, 1):
        arc = Path("DrumScoreAI") / p.relative_to(SRC)
        z.write(p, str(arc))
        if i % 200 == 0 or i == total:
            print(f"  {i}/{total}  {time.time() - t0:.0f}s", flush=True)

size = OUT.stat().st_size / 1024 / 1024
print(f"done: {size:.0f} MB in {time.time() - t0:.0f}s")

with zipfile.ZipFile(OUT) as z:
    roots = [n for n in z.namelist() if n.count("/") == 1 and not n.endswith("/")]
    print("root entries:", roots)
