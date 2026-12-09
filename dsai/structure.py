"""Detect the song's section boundaries from the full mix (Foote novelty)."""

from __future__ import annotations

import numpy as np

from .beats import Grid


def _bar_features(mix_path: str, grid: Grid, sr: int = 22050) -> np.ndarray:
    import librosa

    y, sr = librosa.load(mix_path, sr=sr, mono=True)
    hop = 512
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13, hop_length=hop)
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop)
    rms = librosa.feature.rms(y=y, hop_length=hop)
    feats = np.vstack([mfcc, chroma, np.log1p(rms * 10)])
    times = librosa.frames_to_time(np.arange(feats.shape[1]), sr=sr, hop_length=hop)

    bar = 4 * grid.beat_period
    rows = []
    for i in range(grid.n_bars):
        t0 = grid.t0 + i * bar
        t1 = t0 + bar
        mask = (times >= t0) & (times < t1)
        if mask.sum() < 3:
            rows.append(np.zeros(feats.shape[0]))
        else:
            rows.append(feats[:, mask].mean(axis=1))
    X = np.vstack(rows)
    X = (X - X.mean(0)) / (X.std(0) + 1e-9)
    return X


def segment(mix_path: str, grid: Grid, min_bars: int = 8, threshold: float = 0.55) -> list[int]:
    """Return the bar indices (0-based) where new sections start."""
    X = _bar_features(mix_path, grid)
    n = len(X)
    Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    S = Xn @ Xn.T
    k = 8
    novelty = np.zeros(n)
    for i in range(n):
        lo1, hi1 = max(0, i - k), i
        lo2, hi2 = i, min(n, i + k)
        if hi1 - lo1 < 2 or hi2 - lo2 < 2:
            continue
        novelty[i] = ((S[lo1:hi1, lo1:hi1].mean() + S[lo2:hi2, lo2:hi2].mean())
                      - (S[lo1:hi1, lo2:hi2].mean() + S[lo2:hi2, lo1:hi1].mean()))

    # non-maximum suppression
    order = np.argsort(novelty)[::-1]
    cuts: list[int] = []
    for idx in order:
        if novelty[idx] <= threshold:
            break
        if all(abs(idx - c) >= min_bars for c in cuts):
            cuts.append(int(idx))
    return sorted(cuts)


def label_sections(grid: Grid, cuts: list[int]) -> dict[int, str]:
    """Assign section names to bars: A, B, ... by order of appearance."""
    starts = [0] + cuts
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    out: dict[int, str] = {}
    for si, s in enumerate(starts):
        e = starts[si + 1] if si + 1 < len(starts) else grid.n_bars
        name = letters[si % len(letters)]
        for b in range(s, e):
            out[b] = name
    return out
