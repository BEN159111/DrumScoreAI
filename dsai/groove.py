"""Turn raw drum onsets into a readable, repetitive drum chart.

The automatic transcription is noisy; a human transcription of a rock song is
*not* a literal list of every hit but a small set of repeated groove patterns.
This module recovers those patterns: it quantises to a 16th grid, enforces
consistent repeats, drops spurious hits and keeps the fills.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

import numpy as np

from . import config
from .beats import Grid
from .transcribe import Onset

GRID = 16  # 16th notes per bar


@dataclass
class Hit:
    pos: int
    pitch: int
    strength: float = 1.0
    cls: str = ""


@dataclass
class BarData:
    index: int
    hits: list[Hit] = field(default_factory=list)
    fill: bool = False
    pattern: int = -1
    section: str = ""
    crash: bool = False

    def positions(self, pitches: set[int]) -> set[int]:
        return {h.pos for h in self.hits if h.pitch in pitches}


def _snap(grid: Grid, o: Onset) -> tuple[int, int, float] | None:
    """Return (bar, pos16, deviation_in_16ths)."""
    k = (o.time - grid.t0) / grid.beat_period
    if k < -0.5:
        return None
    bar = int(np.floor(k / grid.beats_per_bar))
    within = k - bar * grid.beats_per_bar
    pos = int(round(within * grid.per_beat16))
    dev = abs(within * grid.per_beat16 - pos)
    if pos >= grid.bar16:
        bar += 1
        pos -= grid.bar16
    return bar, pos, dev


def quantize(onsets: list[Onset], grid: Grid) -> dict[int, BarData]:
    bars: dict[int, BarData] = defaultdict(lambda: None)  # type: ignore
    out: dict[int, BarData] = {}
    for o in onsets:
        s = _snap(grid, o)
        if s is None:
            continue
        bar, pos, dev = s
        if bar < 0 or bar >= grid.n_bars:
            continue
        if dev > 0.55:          # keep only hits that really sit on the grid
            continue
        if o.cls == "hihat" and dev > 0.35:
            continue
        b = out.setdefault(bar, BarData(index=bar))
        b.hits.append(Hit(pos=pos, pitch=_pitch_for(o), strength=o.strength, cls=o.cls))
    return out


def _pitch_for(o: Onset) -> int:
    if o.cls == "kick":
        return config.KICK
    if o.cls == "snare":
        return config.SNARE
    if o.cls == "tom":
        return config.TOM_MID
    if o.cls == "hihat":
        return config.CLOSED_HAT
    if o.cls == "crash":
        return config.CRASH
    return config.SNARE


def resolve_crashes(bars: dict[int, BarData], grid: Grid) -> None:
    """Crashes are rare and land on strong beats; everything else is a hi-hat."""
    last_crash_bar = -99
    for bar in sorted(bars):
        b = bars[bar]
        kept: list[Hit] = []
        crashes = [h for h in b.hits if h.pitch == config.CRASH]
        for h in crashes:
            ok = (h.pos == 0 and h.strength >= 0.45 and bar - last_crash_bar >= 2)
            if ok:
                last_crash_bar = bar
                h.pitch = config.CRASH
                kept.append(h)
                b.crash = True
            else:
                h.pitch = config.CLOSED_HAT
                kept.append(h)
        b.hits = [h for h in b.hits if h.pitch != config.CRASH] + kept


def merge_hits(bars: dict[int, BarData]) -> None:
    for b in bars.values():
        best: dict[tuple[int, int], Hit] = {}
        for h in b.hits:
            key = (h.pos, h.pitch)
            if key not in best or h.strength > best[key].strength:
                best[key] = h
        b.hits = list(best.values())


def _dedupe_layers(b: BarData) -> None:
    """A hi-hat under a crash is not written; snare under a tom keeps the tom."""
    crash_pos = {h.pos for h in b.hits if h.pitch == config.CRASH}
    b.hits = [h for h in b.hits if not (h.pitch == config.CLOSED_HAT and h.pos in crash_pos)]


def normalise_groove(bars: dict[int, BarData], grid: Grid) -> None:
    """Complete obviously-continuing hi-hat patterns (this is what makes a chart readable)."""
    B = grid.bar16
    for b in bars.values():
        hats = sorted(h.pos for h in b.hits if h.pitch in (config.CLOSED_HAT, config.OPEN_HAT))
        if len(hats) < 2:
            continue
        on8 = [p for p in hats if p % 2 == 0]
        on16 = hats
        if len(on8) >= 2 and len(on8) >= len(hats) - 1:
            # straight 8ths: fill the gaps
            for p in range(0, B, 2):
                if p not in hats:
                    b.hits.append(Hit(pos=p, pitch=config.CLOSED_HAT, strength=0.5, cls="hihat"))
        elif len(on16) >= max(6, B * 3 // 4):
            for p in range(B):
                if p not in hats:
                    b.hits.append(Hit(pos=p, pitch=config.CLOSED_HAT, strength=0.5, cls="hihat"))
        _dedupe_layers(b)


def detect_fills(bars: dict[int, BarData], grid: Grid) -> None:
    B = grid.bar16
    last = B - grid.per_beat16
    for b in bars.values():
        toms = sum(1 for h in b.hits if h.pitch in (config.TOM_HIGH, config.TOM_MID, config.TOM_LOW, config.TOM_FLOOR))
        last_beat = sum(1 for h in b.hits if h.pos >= last)
        if toms >= 3 or last_beat >= grid.per_beat16 + 2:
            b.fill = True


def _signature(b: BarData) -> tuple[frozenset[int], frozenset[int], frozenset[int]]:
    hat = frozenset(h.pos for h in b.hits if h.pitch in (config.CLOSED_HAT, config.OPEN_HAT, config.RIDE))
    kick = frozenset(h.pos for h in b.hits if h.pitch == config.KICK)
    snare = frozenset(h.pos for h in b.hits if h.pitch in (config.SNARE, config.SIDE_STICK))
    return hat, kick, snare


def _jaccard(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 1.0
    return len(a & b) / max(1, len(a | b))


def cluster_bars(bars: dict[int, BarData], threshold: float = 0.72) -> dict[int, int]:
    """Group bars into groove patterns and snap each bar to its group medoid."""
    sigs = {i: _signature(b) for i, b in bars.items()}
    reps: list[tuple[tuple[frozenset, ...], int]] = []  # (signature, count)
    assign: dict[int, int] = {}
    for i in sorted(bars):
        s = sigs[i]
        best, best_score = -1, 0.0
        for j, (rs, _cnt) in enumerate(reps):
            score = (_jaccard(s[0], rs[0]) + _jaccard(s[1], rs[1]) + _jaccard(s[2], rs[2])) / 3
            if score > best_score:
                best, best_score = j, score
        if best >= 0 and best_score >= threshold:
            assign[i] = best
        else:
            reps.append((s, 1))
            assign[i] = len(reps) - 1
    for i, b in bars.items():
        b.pattern = assign[i]
    return assign


def snap_to_pattern(bars: dict[int, BarData], assign: dict[int, int]) -> None:
    """Make repeated bars identical to the most complete instance of their pattern."""
    groups: dict[int, list[BarData]] = defaultdict(list)
    for i, b in bars.items():
        if not b.fill:
            groups[assign[i]].append(b)
    for pid, group in groups.items():
        if len(group) < 2:
            continue
        # medoid by average jaccard
        sigs = [_signature(b) for b in group]
        best_i, best_score = 0, -1.0
        for i, s in enumerate(sigs):
            score = np.mean([(_jaccard(s[0], t[0]) + _jaccard(s[1], t[1]) + _jaccard(s[2], t[2])) / 3
                             for t in sigs])
            if score > best_score:
                best_i, best_score = i, score
        rep = group[best_i]
        rep_sig = _signature(rep)
        for b in group:
            if b is rep:
                continue
            keep = [h for h in b.hits if h.pitch in (config.CRASH, config.OPEN_HAT, config.RIDE,
                                                     config.TOM_HIGH, config.TOM_MID,
                                                     config.TOM_LOW, config.TOM_FLOOR)]
            keep += [Hit(pos=p, pitch=config.CLOSED_HAT, strength=0.5, cls="hihat") for p in rep_sig[0]]
            keep += [Hit(pos=p, pitch=config.KICK, strength=0.7, cls="kick") for p in rep_sig[1]]
            keep += [Hit(pos=p, pitch=config.SNARE, strength=0.8, cls="snare") for p in rep_sig[2]]
            b.hits = keep


def clean_noise(bars: dict[int, BarData]) -> None:
    """Drop the one-off 16th notes that make a chart look like confetti."""
    for b in bars.values():
        hats = [h for h in b.hits if h.pitch in (config.CLOSED_HAT, config.OPEN_HAT)]
        on8 = [h for h in hats if h.pos % 2 == 0]
        if len(on8) >= 6 and len(hats) - len(on8) <= 2 and not b.fill:
            b.hits = [h for h in b.hits if not (h.pitch in (config.CLOSED_HAT, config.OPEN_HAT) and h.pos % 2)]
        # an isolated 16th kick between two empty 16ths is almost always noise
        positions = {h.pos for h in b.hits}
        drop = []
        for h in b.hits:
            if h.pitch == config.KICK and h.pos % 2 and not b.fill:
                if not any(p in positions for p in (h.pos - 1, h.pos + 1)):
                    drop.append(id(h))
        if drop:
            b.hits = [h for h in b.hits if id(h) not in drop]


def detect_sections(bars: dict[int, BarData], min_len: int = 4) -> None:
    """Label runs of the same groove pattern; short runs are absorbed."""
    if not bars:
        return
    order = sorted(bars)
    runs: list[list] = []
    for i in order:
        pid = bars[i].pattern
        if runs and runs[-1][0] == pid:
            runs[-1][1].append(i)
        else:
            runs.append([pid, [i]])
    merged: list[list] = []
    for pid, idxs in runs:
        if len(idxs) < min_len and merged:
            merged[-1][1].extend(idxs)
        else:
            merged.append([pid, list(idxs)])

    names: dict[int, str] = {}
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for pid, idxs in merged:
        if pid not in names:
            names[pid] = letters[len(names) % len(letters)]
        for i in idxs:
            bars[i].section = names[pid]

    # first / last sections are usually the intro and the outro
    if merged:
        first = merged[0]
        if len(first[1]) <= 10:
            for i in first[1]:
                bars[i].section = "Intro"
        last = merged[-1]
        if len(merged) > 2 and len(last[1]) <= 10:
            for i in last[1]:
                bars[i].section = "Outro"


def find_sections(bars: dict[int, BarData]) -> None:
    """Label runs of identical patterns as sections A, B, C, ..."""
    if not bars:
        return
    last = max(bars) + 1
    labels: dict[int, str] = {}
    letters = "ABCDEFGHIJKLMNOP"
    used: dict[int, str] = {}
    n = 0
    prev = None
    start = 0
    seq = []
    for i in range(last):
        p = bars[i].pattern if i in bars else -2
        seq.append(p)
    # run-length encode
    runs = []
    for p in seq:
        if runs and runs[-1][0] == p:
            runs[-1][1] += 1
        else:
            runs.append([p, 1])
    for pid, length in runs:
        if pid == -2:
            continue
        if pid not in used:
            used[pid] = letters[len(used) % len(letters)]
        for k in range(start, start + length):
            if k in bars:
                bars[k].section = used[pid]
        start += length


def detect_sections_simple(bars: dict[int, BarData], min_len: int = 4) -> None:
    """Label by repeated pattern id, but only mark the first bar of each run."""
    if not bars:
        return
    seq_end = max(bars) + 1
    names: dict[int, str] = {}
    letters = "ABCDEFGHIJ"
    prev = None
    for i in range(seq_end):
        b = bars.get(i)
        pid = b.pattern if b else -2
        if pid >= 0 and pid not in names:
            names[pid] = letters[len(names) % len(letters)]
        if b:
            b.section = names.get(pid, "") if pid >= 0 else ""


def fill_missing_hats(bars: dict[int, BarData], drums_wav: str, grid: Grid) -> None:
    """The model is shy on quiet hi-hats; use a high-band onset detector to fill them."""
    import librosa

    y, sr = librosa.load(drums_wav, sr=22050, mono=True)
    # keep only the cymbal band
    y = librosa.effects.preemphasis(y, coef=0.9)
    S = np.abs(librosa.stft(y, n_fft=1024, hop_length=256))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=1024)
    band = S[(freqs >= 5000) & (freqs <= 14000)].sum(axis=0)
    if band.max() <= 0:
        return
    band = band / band.max()
    times = librosa.frames_to_time(np.arange(len(band)), sr=sr, hop_length=256)
    # local peaks in the cymbal band
    peaks = []
    for i in range(1, len(band) - 1):
        if band[i] >= band[i - 1] and band[i] > band[i + 1] and band[i] > 0.008:
            peaks.append((times[i], band[i]))
    if not peaks:
        return
    bar_len = grid.bar_seconds
    by_bar: dict[int, dict[int, float]] = defaultdict(dict)
    for t, v in peaks:
        bar = int(np.floor((t - grid.t0) / bar_len))
        pos = int(round((t - grid.t0 - bar * bar_len) / grid.beat_period * grid.per_beat16))
        if 0 <= pos < grid.bar16:
            by_bar[bar][pos] = max(by_bar[bar].get(pos, 0.0), float(v))

    for bar, b in bars.items():
        hats = [h for h in b.hits if h.pitch in (config.CLOSED_HAT, config.OPEN_HAT)]
        if len(hats) >= 5 or len(hats) < 1:
            continue
        peaks_in_bar = by_bar.get(bar, {})
        if not peaks_in_bar:
            continue
        # the hi-hat is quiet in soft passages: use a per-bar relative threshold
        local_max = max(peaks_in_bar.values())
        thr = max(0.04, 0.30 * local_max)
        have = {h.pos for h in hats}
        for pos, val in peaks_in_bar.items():
            if pos % 2 == 0 and pos not in have and val >= thr:
                b.hits.append(Hit(pos=pos, pitch=config.CLOSED_HAT, strength=0.4, cls="hihat"))


def calibrate_offset(onsets: list[Onset], grid: Grid) -> float:
    """ADTOF activations peak a few tens of ms after the real hit; find and remove that lag.

    The offset is chosen to maximise the number of onsets sitting on the 16th grid.
    """
    if not onsets:
        return 0.0
    t = np.array([o.time for o in onsets])
    w = np.array([o.strength for o in onsets])
    best_shift, best_score = 0.0, -1.0
    for shift in np.arange(-0.09, 0.091, 0.002):
        k = (t + shift - grid.t0) / grid.beat_period * grid.per_beat16
        dev = np.abs(k - np.round(k))
        score = float((w[dev < 0.15]).sum())
        if score > best_score:
            best_shift, best_score = float(shift), score
    kb = (t + best_shift - grid.t0) / grid.beat_period * grid.per_beat16
    frac = (w[np.abs(kb - np.round(kb)) < 0.15]).sum() / w.sum()
    print(f"[groove] timing offset {best_shift * 1000:+.0f} ms, {frac * 100:.0f}% of onsets on the 16th grid")
    return best_shift


def prepare(onsets: list[Onset], grid: Grid) -> dict[int, BarData]:
    """Quantise raw onsets to the 16th grid and resolve crash/hi-hat ambiguity."""
    bars = quantize(onsets, grid)
    merge_hits(bars)
    resolve_crashes(bars, grid)
    merge_hits(bars)
    return bars


def finish(bars: dict[int, BarData], grid: Grid, drums_wav: str | None = None) -> dict[int, BarData]:
    """Turn a quantised hit set into a readable groove (fills, repeats, sections)."""
    if drums_wav:
        fill_missing_hats(bars, drums_wav, grid)
        merge_hits(bars)
    detect_fills(bars, grid)
    normalise_groove(bars, grid)
    merge_hits(bars)
    clean_noise(bars)
    assign = cluster_bars(bars)
    snap_to_pattern(bars, assign)
    merge_hits(bars)
    detect_sections(bars)
    return bars


def build_chart(onsets: list[Onset], grid: Grid, drums_wav: str | None = None,
                calibrate: bool = True) -> dict[int, BarData]:
    if calibrate:
        shift = calibrate_offset(onsets, grid)
        if shift:
            for o in onsets:
                o.time += shift
    bars = prepare(onsets, grid)
    return finish(bars, grid, drums_wav)


# ---------------------------------------------------------------- ensemble
# Several interpretations of the same transcription are generated (thresholds,
# smoothing and peak width are jittered slightly).  A hit is only written if a
# majority of the runs agree on it - the musical equivalent of taking the
# greatest common divisor of five to ten attempts.
VARIANT_FACTORS = [0.70, 0.85, 1.0, 1.05, 1.15, 1.30, 0.93]
VARIANT_SMOOTH = [3, 1, 3, 5, 3, 1, 5]
VARIANT_GAP = [0.045, 0.040, 0.050, 0.045, 0.055, 0.040, 0.050]
VARIANT_SHIFT = [0.0, 0.006, -0.006, 0.012, -0.012, 0.0, 0.004]


def ensemble_bars(acts, grid: Grid, n: int = 7, time_shift: float = 0.0,
                  per_act: int | None = None) -> dict[int, BarData]:
    """Vote over several interpretations (and, optionally, several separations).

    `acts` may be a single activation matrix or a list of them (one per stem
    separation).  A hit is kept only when a majority of the runs agree on it.
    """
    from .transcribe import THRESHOLDS, pick_peaks

    if isinstance(acts, np.ndarray):
        acts = [acts]
    if per_act is None:
        per_act = n
    per_act = max(1, min(per_act, len(VARIANT_FACTORS)))

    variants: list[dict[int, BarData]] = []
    for act in acts:
        for i in range(per_act):
            th = np.clip(THRESHOLDS * VARIANT_FACTORS[i], 0.05, 0.95)
            ons = pick_peaks(act, th, smooth=VARIANT_SMOOTH[i], min_gap=VARIANT_GAP[i])
            shift = time_shift + VARIANT_SHIFT[i]
            if shift:
                for o in ons:
                    o.time += shift
            variants.append(prepare(ons, grid))

    votes: Counter = Counter()
    strengths: dict[tuple[int, int, int], list[float]] = defaultdict(list)
    for bars in variants:
        for bar, b in bars.items():
            for h in b.hits:
                key = (bar, h.pos, h.pitch)
                votes[key] += 1
                strengths[key].append(h.strength)
    total_runs = len(variants)
    need = max(2, int(np.ceil(total_runs * 0.55)))
    out: dict[int, BarData] = {}
    for (bar, pos, pitch), count in votes.items():
        if count < need:
            continue
        b = out.setdefault(bar, BarData(index=bar))
        b.hits.append(Hit(pos=pos, pitch=pitch,
                          strength=float(np.mean(strengths[(bar, pos, pitch)]))))
    kept = sum(len(b.hits) for b in out.values())
    total = max(1, len({(bar, h.pos, h.pitch) for bars in variants for bar, b in bars.items() for h in b.hits}))
    print(f"[groove] ensemble {total_runs} runs ({len(acts)} stems x {per_act} params): "
          f"max {total} distinct hits -> {kept} agreed ({kept / total:.0%})")
    return out
