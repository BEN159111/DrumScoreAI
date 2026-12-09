"""Per-onset acoustic features used to refine / re-classify drum hits."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import soundfile as sf
from scipy.signal import stft


@dataclass
class AudioFeatures:
    low: float        # 30-120 Hz
    mid: float        # 120-400 Hz
    high: float       # 2-8 kHz
    very_high: float  # 8-16 kHz
    centroid: float   # Hz
    decay_ms: float   # time to fall ~18 dB
    peak_db: float


class Analyzer:
    def __init__(self, path: str, n_fft: int = 2048, hop: int = 256):
        y, sr = sf.read(path, dtype="float32", always_2d=True)
        self.y = y.mean(axis=1)
        self.sr = sr
        self.n_fft = n_fft
        self.hop = hop
        self._f, self._t, self._Z = stft(self.y, fs=sr, nperseg=n_fft, noverlap=n_fft - hop)
        self._mag = np.abs(self._Z)
        self._frame_rate = sr / hop

    def _band(self, f0: float, f1: float) -> np.ndarray:
        idx = np.where((self._f >= f0) & (self._f < f1))[0]
        return self._mag[idx].mean(axis=0) if len(idx) else np.zeros(self._mag.shape[1])

    def features(self, t: float) -> AudioFeatures:
        i = int(t * self._frame_rate)
        i = max(0, min(i, self._mag.shape[1] - 2))
        # include a couple of frames to be robust to small timing errors
        lo = max(0, i - 1)
        hi = min(self._mag.shape[1], i + 2)
        frame = self._mag[:, lo:hi].max(axis=1)

        low = float(self._band(30, 120)[lo:hi].max())
        mid = float(self._band(120, 400)[lo:hi].max())
        high = float(self._band(2000, 8000)[lo:hi].max())
        very_high = float(self._band(8000, 16000)[lo:hi].max())
        total = frame.sum() + 1e-9
        centroid = float((self._f * frame).sum() / total)

        # decay: track broadband energy after the onset
        env = self._mag[:, i:i + int(0.6 * self._frame_rate)].sum(axis=0)
        if env.size < 3:
            decay_ms = 0.0
        else:
            peak = env[0]
            target = peak * 10 ** (-18 / 20)
            below = np.where(env < target)[0]
            decay_ms = float(below[0] / self._frame_rate * 1000) if below.size else 600.0
        peak_db = float(20 * np.log10(env[0] + 1e-9)) if env.size else -120.0
        return AudioFeatures(low, mid, high, very_high, centroid, decay_ms, peak_db)
