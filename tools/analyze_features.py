"""Inspect acoustic features per ADTOF class to design re-classification rules."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dsai.features import Analyzer  # noqa: E402
from dsai.transcribe import pick_peaks  # noqa: E402

act = np.load(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\work\activations.npy")
ons = pick_peaks(act)
an = Analyzer(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\work\stems\drums.wav")

rows = []
for o in ons:
    f = an.features(o.time)
    rows.append((o.cls, o.time, o.strength, f))

for cls in ["kick", "snare", "tom", "hihat", "crash"]:
    sel = [r for r in rows if r[0] == cls]
    if not sel:
        continue
    print(f"\n=== {cls} n={len(sel)}")
    for label, idx in [("low", 0), ("mid", 1), ("high", 2), ("vhigh", 3), ("centroid", 4), ("decay", 5)]:
        vals = np.array([getattr(r[3], ["low", "mid", "high", "very_high", "centroid", "decay_ms"][idx]) for r in sel])
        if label == "decay":
            print(f"  {label:9s} p10={np.percentile(vals,10):7.0f} p50={np.percentile(vals,50):7.0f} p90={np.percentile(vals,90):7.0f}")
        else:
            print(f"  {label:9s} p10={np.percentile(vals,10):8.3f} p50={np.percentile(vals,50):8.3f} p90={np.percentile(vals,90):8.3f}")

# Inspect some "crash" hits that are suspiciously close together
cr = [r for r in rows if r[0] == "crash"]
cr.sort(key=lambda r: r[1])
print("\nfirst crashes:")
for r in cr[:15]:
    print(f"  t={r[1]:6.2f} s={r[2]:.2f} decay={r[3].decay_ms:5.0f} cent={r[3].centroid:7.0f} vh={r[3].very_high:.3f} h={r[3].high:.3f} low={r[3].low:.3f}")
