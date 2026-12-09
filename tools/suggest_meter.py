"""Score candidate time signatures for a song and report the best fit."""

import sys
from pathlib import Path

import numpy as np

ROOT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI")
sys.path.insert(0, str(ROOT))

from dsai.beats import estimate, find_downbeat_phase  # noqa: E402
from dsai.transcribe import pick_peaks  # noqa: E402

WORK = ROOT / "work" / "MyGO!!!!! - 春日影 (MyGO!!!!! ver_)_EM"


def alignment(onsets, grid) -> float:
    """How well do the accented hits land on beat 1 (and the midpoint)?"""
    total_w = 0.0
    score = 0.0
    n = grid.beats_per_bar
    for o in onsets:
        w = {"kick": 1.0, "crash": 1.2, "snare": 0.7}.get(o.cls, 0.25)
        k = (o.time - grid.t0) / grid.beat_period
        pos = int(round(k)) % n
        total_w += w
        if o.cls not in ("kick", "crash", "snare"):
            score += 0.15 * w
            continue
        if pos == 0:
            score += w
        elif n % 2 == 0 and pos == n // 2:
            score += 0.45 * w
        else:
            score -= 0.25 * w
    return score / max(1e-6, total_w)


def main() -> None:
    drums = WORK / "stems" / "drums.wav"
    if not drums.exists():
        print("no drums stem yet:", drums)
        return
    onsets = pick_peaks(np.load(WORK / "activations.npy"))
    print(f"{len(onsets)} onsets")

    results = []
    for ts in [(4, 4), (3, 4), (2, 4), (6, 8)]:
        g = estimate(str(drums), time_sig=ts)
        g = find_downbeat_phase(g, onsets)
        s = alignment(onsets, g)
        results.append((s, ts, g))
        print(f"  {ts[0]}/{ts[1]}: score={s:.3f} tempo={g.tempo:.1f} bars={g.n_bars}")

    results.sort(reverse=True, key=lambda r: r[0])
    print("best:", results[0][1], f"{results[0][0]:.3f}")


if __name__ == "__main__":
    main()
