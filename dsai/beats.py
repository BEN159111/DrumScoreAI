"""Tempo, beat and downbeat estimation."""

from __future__ import annotations

from dataclasses import dataclass

import librosa
import numpy as np


@dataclass
class Grid:
    tempo: float          # bpm
    t0: float             # time of bar 1 beat 1 (seconds)
    beat_period: float    # seconds per quarter note
    n_bars: int
    downbeat_phase: int

    def beat_time(self, bar: int, beat: int) -> float:
        return self.t0 + ((bar - 1) * 4 + beat) * self.beat_period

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


def estimate(drums_wav: str, start_bpm: float = 120.0) -> Grid:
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
    if tempo > 140:  # guard against double-time tracking
        period *= 2
        tempo /= 2
        t0 = t0 - period / 2 if t0 > period / 2 else t0
    duration = len(y) / sr
    bar = 4 * period
    # bring the grid origin to the bar line just before the start of the audio
    t0 = t0 % bar
    if t0 > 1e-6:
        t0 -= bar
    n_bars = int(np.ceil((duration - t0) / bar))
    return Grid(tempo=tempo, t0=t0, beat_period=period, n_bars=max(1, n_bars), downbeat_phase=0)


def find_downbeat_phase(grid: Grid, onsets, t0_search: float | None = None) -> Grid:
    """Pick the phase (0..3) that best matches a rock pattern: kick on 1/3, snare on 2/4."""
    best = (-1e9, 0)
    period = grid.beat_period
    for phase in range(4):
        score = 0.0
        for o in onsets:
            k = (o.time - grid.t0) / period
            b = int(round(k)) + phase
            pos = b % 4
            w = min(1.0, o.strength)
            if o.cls == "snare":
                score += w if pos in (1, 3) else -0.6 * w
            elif o.cls == "kick":
                score += w if pos in (0, 2) else -0.4 * w
            elif o.cls == "crash":
                score += 0.8 * w if pos == 0 else -0.2 * w
        if score > best[0]:
            best = (score, phase)
    grid.downbeat_phase = best[1]
    grid.t0 = grid.t0 + best[1] * period
    bar = 4 * period
    duration = grid.t0 + grid.n_bars * bar
    grid.n_bars = max(1, int(np.ceil((duration - grid.t0) / bar)))
    print(f"[beats] downbeat phase={best[1]} score={best[0]:.1f} t0={grid.t0:.2f}s bars={grid.n_bars}")
    return grid
