"""Stem separation with Demucs, reusing the model weights bundled with UVR."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

from . import config


def _load_audio(path: Path, samplerate: int) -> torch.Tensor:
    data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    wav = torch.from_numpy(np.ascontiguousarray(data.T))
    if wav.shape[0] == 1:
        wav = wav.repeat(2, 1)
    if sr != samplerate:
        import torchaudio

        wav = torchaudio.functional.resample(wav, sr, samplerate)
    return wav


def separate(
    src: str | Path,
    out_dir: str | Path,
    model_name: str = "htdemucs",
    device: str = "cpu",
    shifts: int = 1,
    progress: bool = True,
) -> dict[str, Path]:
    """Separate `src` into stems and write 16-bit wav files.

    Returns a mapping stem name -> path.  The "drums" stem is the interesting one.
    """
    from demucs.apply import apply_model
    from demucs.pretrained import get_model

    src = Path(src)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    model = get_model(model_name, repo=config.MODELS / "demucs")
    model.eval()
    model.to(device)
    print(f"[separate] model {model_name} loaded in {time.time() - t0:.1f}s", file=sys.stderr)

    wav = _load_audio(src, model.samplerate)
    ref = wav.mean(0)
    wav_n = (wav - ref.mean()) / (ref.std() + 1e-8)

    t1 = time.time()
    with torch.no_grad():
        out = apply_model(
            model,
            wav_n[None],
            device=device,
            shifts=shifts,
            split=True,
            overlap=0.25,
            progress=progress,
        )[0]
    out = out * ref.std() + ref.mean()
    print(f"[separate] {wav.shape[1] / model.samplerate:.0f}s audio in {time.time() - t1:.0f}s", file=sys.stderr)

    paths: dict[str, Path] = {}
    for name, source in zip(model.sources, out):
        arr = source.clamp(-1, 1).cpu().numpy().T
        path = out_dir / f"{name}.wav"
        sf.write(str(path), arr, model.samplerate, subtype="PCM_16")
        paths[name] = path
    return paths


if __name__ == "__main__":
    res = separate(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else config.WORK / "stems")
    for k, v in res.items():
        print(k, v)
