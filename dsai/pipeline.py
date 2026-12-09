"""End-to-end pipeline: audio file -> PDF chart (+ MIDI)."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np

from . import config
from .beats import estimate, find_downbeat_phase
from .groove import (BarData, Hit, build_chart, calibrate_offset, ensemble_bars,
                     finish, merge_hits, quantize)
from .render import export_pdf
from .score import Bar, ChartWriter
from .separate import separate
from .transcribe import pick_peaks, transcribe

# two bars per system keeps every measure narrower than half the page
BARS_PER_SYSTEM = 4
ENSEMBLE_RUNS = 7


def _log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def analyse(
    src: Path,
    work: Path,
    model_name: str = "htdemucs",
    device: str = "cpu",
    force: bool = False,
    ensemble: int = ENSEMBLE_RUNS,
    audio_runs: int = 1,
    progress=None,
    time_sig: tuple[int, int] | str = "auto",
):
    work.mkdir(parents=True, exist_ok=True)

    def emit(frac: float, msg: str) -> None:
        if progress:
            progress(min(1.0, max(0.0, frac)), msg)

    t0 = time.time()
    # --- stage 1: stem separation (one or more independent runs) -------------
    stems: list[Path] = []
    for i in range(max(1, audio_runs)):
        sdir = work / (f"stems{i}" if audio_runs > 1 else "stems")
        d = sdir / "drums.wav"
        emit(0.02 + 0.30 * i / max(1, audio_runs), f"分轨 {i + 1}/{audio_runs}（Demucs）…")
        if force or not d.exists():
            _log(f"[1/4] separating stems #{i} (demucs, shifts={i}) ...")
            res = separate(src, sdir, model_name=model_name, device=device, shifts=i)
            d = res["drums"]
        stems.append(d)
    drums = stems[0]

    # --- stage 2: transcription ---------------------------------------------
    acts: list[np.ndarray] = []
    for i, wav in enumerate(stems):
        ap = work / (f"activations{i}.npy" if audio_runs > 1 else "activations.npy")
        emit(0.34 + 0.30 * i / max(1, audio_runs), f"鼓点识别 {i + 1}/{len(stems)}（ADTOF）…")
        if force or not ap.exists():
            _log(f"[2/4] transcribing #{i} (ADTOF) ...")
            act = transcribe(wav, device=device)
            np.save(ap, act)
        else:
            _log(f"[2/4] reusing activations #{i}")
            act = np.load(ap)
        acts.append(act)

    _log("[3/4] beat grid + groove inference ...")
    emit(0.66, "节拍 / 小节网格…")
    onsets = pick_peaks(acts[0])
    if isinstance(time_sig, str):
        from .beats import suggest_meter
        num, den, _detail = suggest_meter(str(drums), onsets)
        time_sig = (num, den)
        _log(f"      auto meter -> {num}/{den}")
    grid = estimate(str(drums), time_sig=time_sig)
    grid = find_downbeat_phase(grid, onsets)

    # Charts normally show two bars of rest before the drums come in; if the
    # first hit is later than that, move the bar lines so the entry lands on bar 3.
    if onsets:
        bar = grid.bar_seconds
        first_bar = int(np.floor((onsets[0].time - grid.t0) / bar))
        if first_bar >= 3:
            shift = (first_bar - 2) * bar
            grid.t0 += shift
            grid.n_bars = max(1, grid.n_bars - int(round(shift / bar)))
            _log(f"      first hit was bar {first_bar + 1}, shifted grid by {shift:.1f}s")

    timing = calibrate_offset(onsets, grid)
    if ensemble > 1 or len(acts) > 1:
        # deep voting runs 3 independent stems; each one is interpreted with a
        # few different parameter sets (3 is enough, the 7-wide set is for the
        # single-stem case)
        per_act = 3 if len(acts) > 1 else ensemble
        emit(0.80, f"多轮投票（{len(acts)} 次分轨 × {per_act} 组参数 = {len(acts) * per_act} 份）…")
        bars = ensemble_bars(acts, grid, n=ensemble, time_shift=timing, per_act=per_act)
    else:
        emit(0.80, "整理律动…")
        bars = build_chart(onsets, grid, calibrate=False)
    emit(0.88, "整理律动 / 段落…")
    bars = finish(bars, grid, drums_wav=str(drums))

    # section markers come from the full mix (vocals/guitars define the form)
    sections: dict[int, str] = {}
    try:
        from . import structure
        cuts = structure.segment(str(src), grid)
        sections = structure.label_sections(grid, cuts)
        for i, b in bars.items():
            if i in sections:
                b.section = sections[i]
        _log(f"      sections at bars {[c + 1 for c in cuts]}")
    except Exception as exc:  # section detection is a nice-to-have
        _log(f"      section detection skipped: {exc}")

    _log(f"      {len(onsets)} onsets -> {len(bars)} bars, {grid.tempo:.1f} bpm, "
         f"{time.time() - t0:.0f}s")
    return bars, grid, sections


def to_chart(bars: dict[int, BarData], grid, title: str, composer: str = "",
             sections: dict[int, str] | None = None) -> ChartWriter:
    w = ChartWriter(title, composer=composer, tempo=round(grid.tempo, 1),
                    subtitle="drums",
                    time_sig=(grid.beats_per_bar, grid.beat_type))
    last_bars = max(bars) + 1 if bars else 1
    last_sections = (max(sections) + 1) if sections else 0
    # stop at the last bar that actually has notes; trailing empty bars are clutter
    last = min(last_sections, last_bars) if last_sections else last_bars
    last = max(1, last)
    prev_section = None
    chart_bars: list[Bar] = []
    for i in range(last):
        b = bars.get(i)
        hits = [(h.pos, h.pitch) for h in b.hits] if b else []
        label = None
        name = sections.get(i) if sections else (b.section if b else None)
        if name and name != prev_section:
            # a marker on bar 1 would collide with the tempo marking
            if i > 0:
                label = name
            prev_section = name
        chart_bars.append(
            Bar(hits=hits, label=label, break_system=(i % BARS_PER_SYSTEM == BARS_PER_SYSTEM - 1))
        )
    w.bars = chart_bars
    return w


def run(
    src: str | Path,
    out_dir: str | Path = None,
    work: str | Path = None,
    title: str | None = None,
    composer: str = "",
    model_name: str = "htdemucs",
    device: str = "cpu",
    force: bool = False,
    ensemble: int = ENSEMBLE_RUNS,
    audio_runs: int = 1,
    cleanup: bool = False,
    progress=None,
    time_sig: tuple[int, int] | str = "auto",
) -> dict[str, Path]:
    src = Path(src)
    out_dir = Path(out_dir or (config.OUT / src.stem))
    work = Path(work or (config.WORK / src.stem))
    out_dir.mkdir(parents=True, exist_ok=True)

    bars, grid, sections = analyse(src, work, model_name=model_name, device=device,
                                   force=force, ensemble=ensemble,
                                   audio_runs=audio_runs, progress=progress,
                                   time_sig=time_sig)
    if progress:
        progress(0.92, "排版 / 导出 PDF…")
    chart = to_chart(bars, grid, title or src.stem, composer, sections)
    mscx = out_dir / f"{src.stem}.mscx"
    chart.save(mscx)
    _log(f"[4/4] writing score -> {mscx}")

    pdf = None
    try:
        pdf = export_pdf(mscx, out_dir / f"{src.stem}.pdf")
    except Exception as exc:
        _log(f"[!] PDF 导出失败：{exc}")
        _log("    已生成 .mscx 和 .mid；装好 MuseScore 4 后可以再导一次 PDF。")
    midi = write_midi(bars, grid, out_dir / f"{src.stem}.mid")
    if progress:
        progress(1.0, "完成")
    if cleanup:
        import shutil
        shutil.rmtree(work, ignore_errors=True)
    return {"mscx": mscx, "pdf": pdf, "midi": midi}


def write_midi(bars: dict[int, BarData], grid, path: Path) -> Path:
    import mido

    mid = mido.MidiFile(ticks_per_beat=480)
    track = mido.MidiTrack()
    mid.tracks.append(track)
    track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(round(grid.tempo, 1)), time=0))
    track.append(mido.Message("program_change", program=0, channel=9, time=0))

    events = []
    for i, b in bars.items():
        for h in b.hits:
            tick = int(round((i * grid.bar16 + h.pos) * 120))
            events.append((tick, h.pitch))
    events.sort()
    now = 0
    for tick, pitch in events:
        track.append(mido.Message("note_on", note=pitch, velocity=100, channel=9, time=max(0, tick - now)))
        track.append(mido.Message("note_off", note=pitch, velocity=0, channel=9, time=60))
        now = tick + 60
    mid.save(str(path))
    return path
