"""Bisect an mscx file to find the bar that makes MuseScore refuse it."""

import subprocess
import sys
import time
from pathlib import Path

import pymupdf  # noqa: F401  (ensures venv is used consistently)
from lxml import etree

MUSESCORE = r"D:\TOOLS\MuseScore 4\bin\MuseScore4.exe"


def truncate(src: Path, n: int, dst: Path) -> None:
    tree = etree.parse(str(src))
    root = tree.getroot()
    score = root.find("Score")
    staff = score.findall("Staff")[-1]
    measures = staff.findall("Measure")
    for m in measures[n:]:
        staff.remove(m)
    tree.write(str(dst), encoding="utf-8", xml_declaration=True)


def renders(path: Path) -> bool:
    out = path.with_suffix(".pdf")
    if out.exists():
        out.unlink()
    subprocess.run([MUSESCORE, "-o", str(out), str(path)], check=False)
    for _ in range(40):
        if out.exists() and out.stat().st_size > 0:
            return True
        time.sleep(0.5)
    return False


def main():
    src = Path(sys.argv[1])
    tmp = src.parent / "_bisect.mscx"
    lo, hi = 1, len(etree.parse(str(src)).getroot().find("Score").findall("Staff")[-1].findall("Measure"))
    print("total measures", hi)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        truncate(src, mid, tmp)
        ok = renders(tmp)
        print(f"  first {mid} bars -> {'OK' if ok else 'FAIL'}")
        if ok:
            lo = mid
        else:
            hi = mid - 1
    print("max renderable bars:", lo)


if __name__ == "__main__":
    main()
