"""Check the conservative auto-meter guess on known 4/4 songs."""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI")
sys.path.insert(0, str(ROOT))

from dsai.beats import suggest_meter  # noqa: E402
from dsai.transcribe import pick_peaks  # noqa: E402

CASES = [
    ("18 and Life", ROOT / "work" / "18 and Life - Skid Row"),
    ("春日影", ROOT / "work" / "MyGO!!!!! - 春日影 (MyGO!!!!! ver_)_EM"),
]

for name, work in CASES:
    act = work / "activations.npy"
    drums = work / "stems" / "drums.wav"
    if not act.exists() or not drums.exists():
        print(name, "cache missing")
        continue
    onsets = pick_peaks(np.load(act))
    num, den, detail = suggest_meter(str(drums), onsets)
    print(f"{name}: -> {num}/{den}  {detail}\n")
