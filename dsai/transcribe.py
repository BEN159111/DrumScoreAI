"""Drum transcription: ADTOF frame-RNN activations -> onset events."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch

from . import config

FPS = 100.0
# per-class thresholds (kick, snare, tom, hihat, crash)
THRESHOLDS = np.array([0.30, 0.30, 0.32, 0.30, 0.34], dtype=np.float32)
MIN_GAP = 0.045  # seconds, closer hits of the same class are merged


@dataclass
class Onset:
    time: float
    cls: str          # kick / snare / tom / hihat / crash
    strength: float   # peak activation 0..1


def _load_model(weights: Path | None, device: str):
    from adtof_pytorch.model import (
        calculate_n_bins,
        create_frame_rnn_model,
        load_pytorch_weights,
    )
    from adtof_pytorch import get_default_weights_path

    model = create_frame_rnn_model(calculate_n_bins())
    model.eval()
    w = Path(weights) if weights else Path(get_default_weights_path())
    if w.exists():
        model = load_pytorch_weights(model, str(w), strict=False)
    model.to(device)
    return model


def _activations(model, wav_path: Path, device: str, chunk_s: float = 30.0, overlap_s: float = 2.0) -> np.ndarray:
    """Run the model in chunks and stitch activations with a linear cross-fade."""
    from adtof_pytorch.audio import process_audio_file

    spec, n_bins = process_audio_file(str(wav_path))
    x = torch.from_numpy(spec).float()  # [T, n_bins]
    total = x.shape[0]
    hop_s = 1.0 / FPS
    chunk = int(chunk_s * FPS)
    overlap = int(overlap_s * FPS)
    step = chunk - overlap
    acc = np.zeros((total, 5), dtype=np.float32)
    weight = np.zeros((total, 1), dtype=np.float32)
    starts = list(range(0, max(1, total - overlap), step))
    for si, s in enumerate(starts):
        e = min(total, s + chunk)
        seg = x[s:e][None].to(device)
        with torch.no_grad():
            pred = model(seg)[0].cpu().numpy()
        n = e - s
        w = np.ones((n, 1), dtype=np.float32)
        if s > 0:
            ramp = min(overlap, n)
            w[:ramp, 0] = np.linspace(0, 1, ramp)
        if e < total:
            ramp = min(overlap, n)
            w[-ramp:, 0] = np.minimum(w[-ramp:, 0], np.linspace(1, 0, ramp))
        acc[s:e] += pred * w
        weight[s:e] += w
        print(f"\r[transcribe] chunk {si + 1}/{len(starts)}", end="", file=sys.stderr, flush=True)
    print("", file=sys.stderr)
    return acc / np.maximum(weight, 1e-6)


def pick_peaks(act: np.ndarray, thresholds=THRESHOLDS, smooth: int = 3,
               min_gap: float = MIN_GAP) -> list[Onset]:
    from scipy.signal import find_peaks

    onsets: list[Onset] = []
    for i, name in enumerate(config.ADTOF_NAMES):
        curve = act[:, i]
        # light smoothing keeps single-frame spikes from double-triggering
        if smooth > 1:
            kernel = np.ones(smooth, dtype=np.float32) / smooth
            sm = np.convolve(curve, kernel, mode="same")
        else:
            sm = curve
        peaks, props = find_peaks(sm, height=float(thresholds[i]), distance=max(1, int(min_gap * FPS)))
        for p, h in zip(peaks, props["peak_heights"]):
            onsets.append(Onset(time=float(p) / FPS, cls=name, strength=float(h)))
    onsets.sort(key=lambda o: o.time)
    return onsets


def transcribe(
    drums_wav: str | Path,
    device: str = "cpu",
    weights: Path | None = None,
) -> np.ndarray:
    """Return the [T, 5] activation matrix at 100 fps."""
    model = _load_model(weights, device)
    act = _activations(model, Path(drums_wav), device)
    return act


if __name__ == "__main__":
    act = transcribe(sys.argv[1], device=sys.argv[2] if len(sys.argv) > 2 else "cpu")
    np.save(config.WORK / "activations.npy", act)
    ons = pick_peaks(act)
    print(f"{len(ons)} onsets, {act.shape[0] / FPS:.0f}s")
    from collections import Counter

    print(Counter(o.cls for o in ons))
