"""6/8 smoke test: build a chart straight from synthetic onsets (no audio)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from dsai.beats import Grid  # noqa: E402
from dsai.groove import prepare, finish  # noqa: E402
from dsai.pipeline import to_chart  # noqa: E402
from dsai.transcribe import Onset  # noqa: E402

# 100 bpm dotted-quarter feel: beat = eighth note = 0.3 s, bar = 6 eighths = 1.8 s
grid = Grid(tempo=200.0, t0=0.0, beat_period=0.3, n_bars=8, downbeat_phase=0,
            beats_per_bar=6, beat_type=8)
print("bar16", grid.bar16, "per_beat16", grid.per_beat16, "bar_seconds", grid.bar_seconds)

onsets = []
for bar in range(8):
    for beat in range(6):
        t = grid.t0 + (bar * 6 + beat) * grid.beat_period
        onsets.append(Onset(time=t, cls="hihat", strength=0.8))       # 8th-note hats
        if beat in (0, 3):
            onsets.append(Onset(time=t, cls="kick", strength=0.9))    # 1 and 4
        if beat in (1, 4):
            onsets.append(Onset(time=t, cls="snare", strength=0.85))  # backbeat

bars = prepare(onsets, grid)
bars = finish(bars, grid, drums_wav=None)
chart = to_chart(bars, grid, "6/8 test", "test")
out = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out\six-eight.mscx")
chart.save(out)
print("wrote", out, "bars", len(chart.bars), "bar16", chart.bar16, "group16", chart.group16)
