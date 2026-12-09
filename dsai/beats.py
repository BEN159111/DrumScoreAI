"""Tempo, beat and downbeat estimation."""

from __future__ import annotations

from dataclasses import dataclass, field

import librosa
import numpy as np


@dataclass
class Grid:
    tempo: float          # bpm of the notated beat unit
    t0: float             # time of bar 1 beat 1 (seconds)
    beat_period: float    # seconds per beat (the notated beat unit)
    n_bars: int
    downbeat_phase: int
    beats_per_bar: int = 4
    beat_type: int = 4

    # ---- derived values -------------------------------------------------
    @property
    def per_beat16(self) -> int:
        """Sixteenth notes per notated beat (4 in 4/4, 2 in 6/8)."""
        return max(1, 16 // self.beat_type)

    @property
    def bar16(self) -> int:
        """Sixteenth notes per bar."""
        return self.beats_per_bar * self.per_beat16

    @property
    def bar_seconds(self) -> float:
        return self.beats_per_bar * self.beat_period

    def beat_time(self, bar: int, beat: int) -> float:
        return self.t0 + ((bar - 1) * self.beats_per_bar + beat) * self.beat_period

    def bar_time(self, bar: int) -> float:
        return self.beat_time(bar, 0)


def _fit_constant_tempo(beats: np.ndarray) -> tuple[float, float]:
    """Least squares fit t = t0 + n * period, robust to outliers."""
    n = np.arange(len(beats))
    mask = np.ones(len(beats), dtype=bool)
    for _ in range(4):
        A = np.vstack([n[mask], np.ones(mask.sum())]).T
        period, t0 = np.linalg.lstsq(A, beats[mask], rcond=None)[0]
        resid = beats - (t0 + n * period)
        mad = np.median(np.abs(resid[mask] - np.median(resid[mask])))
        new_mask = np.abs(resid - np.median(resid[mask])) < max(0.035, 4 * mad)
        if new_mask.sum() < 8 or (new_mask == mask).all():
            break
        mask = new_mask
    return float(period), float(t0)


def estimate(drums_wav: str, start_bpm: float = 120.0,
             time_sig: tuple[int, int] = (4, 4)) -> Grid:
    y, sr = librosa.load(drums_wav, sr=22050, mono=True)
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo_val, beat_frames = librosa.beat.beat_track(
        onset_envelope=onset_env, sr=sr, start_bpm=start_bpm, tightness=100
    )
    beat_times = librosa.frames_to_time(beat_frames, sr=sr)
    period, t0 = _fit_constant_tempo(beat_times)
    tempo = 60.0 / period
    resid = beat_times - (t0 + np.arange(len(beat_times)) * period)
    print(f"[beats] librosa={float(np.atleast_1d(tempo_val)[0]):.1f} fit={tempo:.2f} "
          f"resid_std={resid.std() * 1000:.1f}ms n={len(beat_times)}")
    num, den = time_sig
    # In 6/8 (and 9/8) the notated unit is the eighth note.  Beat trackers often
    # lock onto the dotted quarter instead, which would make every bar 3x too
    # long - convert the pulse back to eighths when it looks too slow.
    if den == 8 and num % 3 == 0:
        bpm = 60.0 / period
        if bpm < 120:
            period /= 3.0
            tempo *= 3.0
    elif tempo > 140:  # guard against double-time tracking
        period *= 2
        tempo /= 2
        t0 = t0 - period / 2 if t0 > period / 2 else t0
    duration = len(y) / sr
    bar = num * period
    # bring the grid origin to the bar line just before the start of the audio
    t0 = t0 % bar
    if t0 > 1e-6:
        t0 -= bar
    n_bars = int(np.ceil((duration - t0) / bar))
    return Grid(tempo=tempo, t0=t0, beat_period=period, n_bars=max(1, n_bars),
                downbeat_phase=0, beats_per_bar=num, beat_type=den)


def find_downbeat_phase(grid: Grid, onsets, t0_search: float | None = None) -> Grid:
    """Choose the bar phase that best fits the meter's accent pattern."""
    best = (-1e9, 0)
    period = grid.beat_period
    n = grid.beats_per_bar
    for phase in range(n):
        score = 0.0
        for o in onsets:
            k = (o.time - grid.t0) / period
            pos = (int(round(k)) + phase) % n
            w = min(1.0, o.strength)
            if n == 4:
                if o.cls == "snare":
                    score += w if pos in (1, 3) else -0.6 * w
                elif o.cls == "kick":
                    score += w if pos in (0, 2) else -0.4 * w
                elif o.cls == "crash":
                    score += 0.8 * w if pos == 0 else -0.2 * w
            else:
                # generic: strong accent on beat 1, secondary on the midpoint
                if o.cls in ("kick", "crash", "snare"):
                    if pos == 0:
                        score += w
                    elif n % 2 == 0 and pos == n // 2:
                        score += 0.5 * w
                    elif o.cls == "snare":
                        score -= 0.2 * w
        if score > best[0]:
            best = (score, phase)
    grid.downbeat_phase = best[1]
    grid.t0 = grid.t0 + best[1] * period
    bar = grid.bar_seconds
    duration = grid.t0 + grid.n_bars * bar
    grid.n_bars = max(1, int(np.ceil((duration - grid.t0) / bar)))
    print(f"[beats] {grid.beats_per_bar}/{grid.beat_type} phase={best[1]} "
          f"score={best[0]:.1f} t0={grid.t0:.2f}s bars={grid.n_bars}")
    return grid


def _accent_signal(onsets, grid: Grid) -> np.ndarray:
    """Per-beat accent strength (kick/snare/crash weighted)."""
    period = grid.beat_period
    last = max(o.time for o in onsets) if onsets else grid.t0
    n = int((last - grid.t0) / period) + 2
    a = np.zeros(max(8, n))
    weights = {"kick": 1.0, "snare": 0.8, "crash": 1.2, "tom": 0.4, "hihat": 0.15}
    for o in onsets:
        idx = int(round((o.time - grid.t0) / period))
        if 0 <= idx < len(a):
            a[idx] += weights.get(o.cls, 0.2) * min(1.0, o.strength)
    a -= a.mean()
    return a


def _autocorr(x: np.ndarray, lag: int) -> float:
    if lag <= 0 or lag >= len(x):
        return 0.0
    denom = float(np.dot(x, x)) + 1e-9
    return float(np.dot(x[:-lag], x[lag:]) / denom)


def suggest_meter(drums_wav: str, onsets) -> tuple[int, int, dict]:
    """Very conservative meter guess: keep 4/4 unless 3/4 is clearly periodic.

    Drums alone cannot separate 2/4 from 4/4, so 4/4 is kept as the default and
    only a strong 3-beat periodicity switches the meter.
    """
    g44 = find_downbeat_phase(estimate(drums_wav, time_sig=(4, 4)), onsets)
    a = _accent_signal(onsets, g44)
    r4 = _autocorr(a, 4) + 0.5 * _autocorr(a, 8)
    r3 = _autocorr(a, 3) + 0.5 * _autocorr(a, 6)
    detail = {"r4": r4, "r3": r3}
    print(f"[meter] autocorrelation 4-beat={r4:+.3f}  3-beat={r3:+.3f}")
    # be very conservative: only a dominant 3-beat periodicity switches the meter
    if r3 > 0.35 and r3 > r4 * 2.0:
        print("[meter] 3-beat periodicity dominates -> 3/4")
        return 3, 4, detail
    return 4, 4, detail
