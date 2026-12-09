"""Look at where ADTOF onsets land on the beat grid."""

import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dsai.transcribe import pick_peaks  # noqa: E402

act = np.load(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\work\activations.npy")
ons = pick_peaks(act)

period = 60.0 / 90.0
print("total", len(ons))
for cls in ["kick", "snare", "tom", "hihat", "crash"]:
    sel = [o for o in ons if o.cls == cls]
    pos = [round((o.time % period) / period * 16) % 16 for o in sel]
    print(cls, len(sel), "16th hist:", Counter(pos).most_common(8))

# crashes per bar
bars = defaultdict(list)
for o in ons:
    if o.cls == "crash":
        bars[int(o.time // (period * 4))].append(round(o.time, 2))
print("bars with crashes:", len(bars), "of", int(ons[-1].time // (period * 4)) + 1)
print("crash times first 20:", [round(o.time, 2) for o in ons if o.cls == "crash"][:20])

# density over time
t = np.array([o.time for o in ons])
for s in range(0, 230, 20):
    print(f"{s:3d}-{s + 20:3d}s: {((t >= s) & (t < s + 20)).sum():4d} onsets")
