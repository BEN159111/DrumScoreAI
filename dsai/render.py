"""Export a MuseScore file to PDF / PNG via the MuseScore 4 command line."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

from . import config


def export_pdf(src: str | Path, dst: str | Path, timeout: float = 120.0) -> Path:
    src = Path(src)
    dst = Path(dst)
    if not config.MUSESCORE.exists():
        raise FileNotFoundError(
            f"找不到 MuseScore 4：{config.MUSESCORE}\n"
            "  → 装一个 MuseScore 4，或改 dsai/config.py 里的 MUSESCORE 路径"
        )
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    cmd = [str(config.MUSESCORE), "-o", str(dst), str(src)]
    subprocess.run(cmd, check=False, timeout=timeout)
    deadline = time.time() + timeout
    while time.time() < deadline:
        if dst.exists() and dst.stat().st_size > 0:
            return dst
        time.sleep(0.5)
    raise RuntimeError(f"MuseScore did not produce {dst}")


if __name__ == "__main__":
    import sys

    print(export_pdf(sys.argv[1], sys.argv[2]))
