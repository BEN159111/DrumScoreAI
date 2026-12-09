"""Synthetic 6/8 click track: check the tempo/bar maths."""

import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dsai.beats import estimate  # noqa: E402

sr = 44100
eighth = 0.30                      # eighth note = 0.3 s (dotted quarter = 120 bpm)
dur = 20.0
n = int(sr * dur)
y = np.zeros(n, dtype=np.float32)
for k in range(int(dur / eighth)):
    t = k * eighth
    i = int(t * sr)
    length = int(0.04 * sr)
    env = np.exp(-np.linspace(0, 8, length)).astype(np.float32)
    click = (0.5 if k % 6 == 0 else 0.2) * env
    seg = np.zeros(length, dtype=np.float32)
    seg[: length] = click
    y[i:i + length] += seg
path = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out\click68.wav")
sf.write(str(path), y, sr)

for ts in [(6, 8), (4, 4)]:
    g = estimate(str(path), time_sig=ts)
    print(f"{ts}: tempo={g.tempo:.1f} beat={g.beat_period:.3f}s "
          f"bar={g.bar_seconds:.3f}s bar16={g.bar16} bars={g.n_bars}")
print("expected for 6/8: bar = 1.80 s (6 x 0.30)")
