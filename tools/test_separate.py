"""Quick demucs separation test using the local UVR model weights."""

import sys
import time
from pathlib import Path

import soundfile as sf
import torch

ROOT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI")
from demucs.apply import apply_model  # noqa: E402
from demucs.pretrained import get_model  # noqa: E402


def main():
    model_name = sys.argv[1] if len(sys.argv) > 1 else "htdemucs"
    t0 = time.time()
    model = get_model(model_name, repo=ROOT / "models" / "demucs")
    print(f"loaded {model_name} in {time.time() - t0:.1f}s  sr={model.samplerate}")

    wav_path = Path(r"C:\Users\WFX\Desktop\DSH\18 and Life - Skid Row.flac")
    data, sr = sf.read(str(wav_path), dtype="float32", always_2d=True)
    wav = torch.from_numpy(data.T)  # [ch, n]
    if sr != model.samplerate:
        import torchaudio
        wav = torchaudio.functional.resample(wav, sr, model.samplerate)
    dur = wav.shape[1] / model.samplerate
    print(f"audio {dur:.1f}s {wav.shape}")

    # keep only first 30 s for the speed test
    seg = wav[:, : 30 * model.samplerate]
    ref = seg.mean(0)
    seg = (seg - ref.mean()) / (ref.std() + 1e-8)
    t1 = time.time()
    with torch.no_grad():
        out = apply_model(model, seg[None], device="cpu", shifts=0, split=True, overlap=0.25, progress=False)[0]
    print(f"separated 30s in {time.time() - t1:.1f}s -> full song ~{(time.time() - t1) * dur / 30 / 60:.1f} min")
    for name, src in zip(model.sources, out):
        print(name, float(src.abs().mean()))


if __name__ == "__main__":
    main()
