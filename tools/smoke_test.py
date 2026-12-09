"""快速回归：确认 GUI / 命令行 / 记谱模块都能正常导入并出一小节谱."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = ROOT / ".venv" / "Scripts" / "python.exe"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(" ".join(cmd[-2:]), "->", r.returncode)
    if r.returncode:
        print(r.stderr[-800:])
    return r.returncode == 0


ok = True
ok &= run([str(PY), "-c", "import gui, drumscore, dsai.pipeline; print('imports ok')"])
ok &= run([str(PY), "-c",
           "from dsai.score import ChartWriter, Bar; w=ChartWriter('t',tempo=90);"
           "w.bars=[Bar(hits=[(0,42),(0,36),(4,38)])];"
           "print(len(w.to_mscx()))"])
print("REGRESSION", "OK" if ok else "FAILED")
