"""CI check: compile every module and build a tiny chart.

Deliberately avoids torch / librosa so it runs in a few seconds on a bare
Python install (the heavy stack is only needed for real transcription).
"""

import py_compile
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".venv", "vendor", "models", "work", "out", "__pycache__", ".git"}
SKIP_DIRS |= {"demucs-main", "ADTOF-pytorch-main"}   # third-party sources

failures: list[str] = []


def compile_all() -> None:
    files = []
    for p in ROOT.rglob("*.py"):
        parts = set(p.relative_to(ROOT).parts)
        if parts & SKIP_DIRS:
            continue
        files.append(p)
    print(f"compiling {len(files)} files ...")
    for p in files:
        try:
            py_compile.compile(str(p), doraise=True, quiet=1)
        except py_compile.PyCompileError as exc:
            failures.append(f"{p.relative_to(ROOT)}: {exc.msg}")


def build_chart() -> None:
    sys.path.insert(0, str(ROOT))
    from dsai.score import Bar, ChartWriter

    w = ChartWriter("CI 测试", composer="ci", tempo=100, time_sig=(4, 4))
    w.bars = [
        Bar(hits=[(0, 36), (0, 42), (4, 38), (8, 36), (8, 42), (12, 38)],
            break_system=(i % 4 == 3))
        for i in range(8)
    ]
    mscx = w.to_mscx()
    assert "<museScore" in mscx, "generated score is not MuseScore XML"
    assert mscx.count("<Measure>") == 8, f"expected 8 measures, got {mscx.count('<Measure>')}"
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "ci.mscx"
        out.write_text(mscx, encoding="utf-8")
        assert out.stat().st_size > 1000
    print(f"chart ok: {len(mscx)} chars, 8 measures")

    w68 = ChartWriter("CI 6/8", tempo=200, time_sig=(6, 8))
    w68.bars = [Bar(hits=[(0, 36), (3, 42), (6, 36), (9, 38)]) for _ in range(2)]
    assert w68.bar16 == 12, f"6/8 bar should be 12 sixteenths, got {w68.bar16}"
    assert "6/8" in w68.to_mscx() or "<6</sigN>" in w68.to_mscx()
    print(f"6/8 chart ok: bar16={w68.bar16}, group16={w68.group16}")


def main() -> int:
    compile_all()
    try:
        build_chart()
    except Exception as exc:  # noqa: BLE001
        failures.append(f"chart build: {exc!r}")

    if failures:
        print("\nFAILED:")
        for f in failures:
            print("  -", f)
        return 1
    print("\nALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
