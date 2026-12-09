"""Compare 4/4 vs 3/4 fit on the MyGO song using downbeat hit rates."""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI")
sys.path.insert(0, str(ROOT))

from dsai.beats import estimate, find_downbeat_phase  # noqa: E402
from dsai.transcribe import pick_peaks  # noqa: E402

WORK = ROOT / "work" / "MyGO!!!!! - 春日影 (MyGO!!!!! ver_)_EM"
onsets = pick_peaks(np.load(WORK / "activations.npy"))
drums = str(WORK / "stems" / "drums.wav")


def stats(ts):
    g = estimate(drums, time_sig=ts)
    g = find_downbeat_phase(g, onsets)
    n = g.beats_per_bar
    bars_hit = 0
    bars = g.n_bars
    for b in range(bars):
        t0 = g.bar_time(b + 1)
        t1 = t0 + 0.06
        if any(o.cls in ("kick", "crash") and t0 - 0.03 <= o.time <= t1 for o in onsets):
            bars_hit += 1
    # how many kicks land exactly on the downbeat vs on the wrong beat
    on, off = 0, 0
    for o in onsets:
        if o.cls not in ("kick", "crash"):
            continue
        k = (o.time - g.t0) / g.beat_period
        pos = int(round(k)) % n
        if pos == 0:
            on += 1
        else:
            off += 1
    print(f"{ts[0]}/{ts[1]}: bars={bars} downbeat-hit-bars={bars_hit} ({bars_hit/bars:.0%})  "
          f"kick/crash on beat1={on} elsewhere={off}")
    return bars_hit / bars


for ts in [(4, 4), (3, 4)]:
    stats(ts)
