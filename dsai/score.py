"""Write a drum chart as a native MuseScore 4 file (.mscx).

MuseScore's own format is used (instead of MusicXML) because it gives exact
control over the percussion staff, note heads, voices and system breaks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
import xml.sax.saxutils as sx

# (pitch, name, line, head, voice, stem)  -- 5-line percussion staff:
# line 0 = top line, lines sit on even numbers, odd numbers are spaces,
# negative = above the staff (ledger lines), 8 = bottom line.
# Only the bass drum sits in voice 2 (stem down); everything else shares voice 1
# with stems up, so simultaneous snare/hi-hat hits stay vertically aligned.
DRUMSET = [
    (36, "Bass Drum", 7, "normal", 2, 2),
    (35, "Bass Drum 2", 7, "normal", 2, 2),
    (38, "Snare", 3, "normal", 1, 1),
    (37, "Side Stick", 3, "slashed1", 1, 1),
    (40, "Electric Snare", 3, "slash", 1, 1),
    (41, "Floor Tom", 6, "normal", 1, 1),
    (43, "Floor Tom 2", 6, "normal", 1, 1),
    (45, "Low Tom", 5, "normal", 1, 1),
    (47, "Mid Tom", 2, "normal", 1, 1),
    (48, "High Tom", 1, "normal", 1, 1),
    (50, "High Tom 2", 1, "normal", 1, 1),
    (42, "Closed Hi-Hat", -1, "cross", 1, 1),
    (46, "Open Hi-Hat", -1, "xcircle", 1, 1),
    (44, "Pedal Hi-Hat", 9, "cross", 2, 2),
    (51, "Ride", 0, "cross", 1, 1),
    (53, "Ride Bell", 0, "diamond", 1, 1),
    (49, "Crash", -2, "cross", 1, 1),
    (57, "Crash 2", -3, "cross", 1, 1),
    (55, "Splash", -3, "cross", 1, 1),
    (52, "China", -4, "cross", 1, 1),
]

STAFF_LINES = 5

VOICE_OF = {p: v for p, _n, _l, _h, v, _s in DRUMSET}
PITCHES = [p for p, *_ in DRUMSET]

# 16th-note durations: ticks per 16th = 1
DUR_TYPE = {1: "16th", 2: "eighth", 3: "eighth", 4: "quarter",
            6: "quarter", 8: "half", 12: "half", 16: "whole"}
DOTS = {3: 1, 6: 1, 12: 1}


@dataclass
class Bar:
    hits: list[tuple[int, int]] = field(default_factory=list)  # (pos16, pitch)
    label: str | None = None          # rehearsal mark at this bar
    break_system: bool = False


def _esc(s: str) -> str:
    return sx.escape(s)


def _dur_elem(d: int) -> str:
    d = max(1, min(16, d))
    typ = DUR_TYPE.get(d, "quarter")
    out = f"<durationType>{typ}</durationType>"
    if d in DOTS:
        out += "<dots>1</dots>"
    return out


class ChartWriter:
    def __init__(self, title: str, composer: str = "", tempo: float = 120.0,
                 artist: str = "", subtitle: str = "", time_sig: tuple[int, int] = (4, 4)):
        self.title = title
        self.composer = composer
        self.artist = artist
        self.subtitle = subtitle
        self.tempo = tempo
        self.numerator, self.denominator = time_sig
        # a bar holds numerator * (16 / denominator) sixteenth notes
        self.bar16 = int(self.numerator * 16 / self.denominator)
        # beaming group: 6/8 and 9/8 group in dotted quarters (3 eighths)
        if self.denominator == 8 and self.numerator % 3 == 0:
            self.group16 = 6
        else:
            self.group16 = int(16 / self.denominator)
        # MuseScore stores tempo as quarter notes per second
        self.tempo_qps = self.tempo * (self.denominator / 4.0) / 60.0
        self.beat_symbol = {4: "metNoteQuarterUp", 8: "metNote8thUp",
                            2: "metNoteHalfUp", 16: "metNote16thUp"}.get(
                                self.denominator, "metNoteQuarterUp")
        self.bars: list[Bar] = []

    # ------------------------------------------------------------------ notes
    def _events_for_voice(self, bar: Bar, voice: int) -> dict[int, list[int]]:
        ev: dict[int, list[int]] = {}
        for pos, pitch in bar.hits:
            v = VOICE_OF.get(pitch, 2)
            if v != voice:
                continue
            ev.setdefault(pos, []).append(pitch)
        return ev

    def _split_duration(self, gap: int) -> list[int]:
        """Split a rest gap into notatable durations."""
        seq = []
        table = [16, 12, 8, 6, 4, 3, 2, 1]
        while gap > 0:
            for d in table:
                if d <= gap:
                    seq.append(d)
                    gap -= d
                    break
            else:
                break
        return seq

    def _voice_xml(self, bar: Bar, voice: int, measure_attr: str = "") -> str:
        ev = self._events_for_voice(bar, voice)
        parts: list[str] = [measure_attr] if measure_attr else []
        positions = sorted(ev)

        # leading silence has to be skipped explicitly in voices 2..n
        if voice > 1 and positions and positions[0] > 0:
            f = Fraction(positions[0], 16)
            parts.append(f"""          <location>
            <fractions>{f.numerator}/{f.denominator}</fractions>
            </location>""")
            pos = positions[0]
        else:
            pos = 0

        # build (start, dur, pitches|None) stream; notes never overlap
        stream: list[tuple[int, int, list[int] | None]] = []
        for i, p in enumerate(positions):
            if p < pos:
                continue
            if p > pos:
                for d in self._split_duration(p - pos):
                    stream.append((pos, d, None))
                    pos += d
            nxt = positions[i + 1] if i + 1 < len(positions) else self.bar16
            dur = max(1, min(nxt - p, 4))
            stream.append((p, dur, sorted(ev[p])))
            pos = p + dur
        if pos < self.bar16:
            for d in self._split_duration(self.bar16 - pos):
                stream.append((pos, d, None))
                pos += d

        # beam groups: consecutive short notes inside one beat
        beams: dict[int, str] = {}
        i = 0
        while i < len(stream):
            start, dur, pitches = stream[i]
            if pitches is None or dur > 2:
                i += 1
                continue
            beat = start // self.group16
            j = i
            group = []
            while j < len(stream):
                s2, d2, p2 = stream[j]
                if p2 is None or d2 > 2 or s2 // self.group16 != beat:
                    break
                group.append(j)
                j += 1
            if len(group) >= 2:
                beams[group[0]] = "begin"
                for k in group[1:-1]:
                    beams[k] = "mid"
                beams[group[-1]] = "end"
            i = j

        for idx, (start, dur, pitches) in enumerate(stream):
            if pitches is None:
                parts.append(f"""          <Rest>
            {_dur_elem(dur)}
            </Rest>""")
                continue
            bm = beams.get(idx)
            bm_xml = f"<BeamMode>{bm}</BeamMode>" if bm else ""
            # force the direction: MuseScore would otherwise flip stems for
            # notes that sit low on the staff (only the bass drum may point down)
            stem_xml = "<StemDirection>up</StemDirection>" if voice == 1 else "<StemDirection>down</StemDirection>"
            notes = "\n".join(
                f"""              <Note>
                <pitch>{p}</pitch>
                <tpc>15</tpc>
                </Note>""" for p in pitches
            )
            parts.append(f"""          <Chord>
            {bm_xml}
            {_dur_elem(dur)}
            {stem_xml}
            {notes}
            </Chord>""")
        return "\n".join(parts)

    # ------------------------------------------------------------------ score
    def to_mscx(self) -> str:
        drum_rows = "\n".join(
            f"""        <Drum pitch="{p}">
          <head>{h}</head>
          <line>{l}</line>
          <voice>{v}</voice>
          <name>{_esc(n)}</name>
          <stem>{s}</stem>
          </Drum>""" for p, n, l, h, v, s in DRUMSET
        )

        measures = []
        for i, bar in enumerate(self.bars):
            head = ""
            if i == 0:
                head = f"""          <Clef>
            <concertClefType>PERC</concertClefType>
            <transposingClefType>PERC</transposingClefType>
            <isHeader>1</isHeader>
            </Clef>
          <TimeSig><sigN>{self.numerator}</sigN><sigD>{self.denominator}</sigD></TimeSig>
          <Tempo>
            <tempo>{self.tempo_qps}</tempo>
            <followText>1</followText>
            <text><sym>{self.beat_symbol}</sym> = {int(round(self.tempo))}</text>
            </Tempo>"""
            label = ""
            if bar.label:
                label = f"""          <RehearsalMark>
            <text>{_esc(bar.label)}</text>
            </RehearsalMark>"""
            brk = ""
            if bar.break_system:
                brk = """        <LayoutBreak>
          <subtype>line</subtype>
          </LayoutBreak>"""
            second_voice = self._voice_xml(bar, 2)
            has_second = self._events_for_voice(bar, 2)
            measures.append(f"""      <Measure>
        <voice>
{head}
{label}
{self._voice_xml(bar, 1)}
          </voice>
{(f'''        <voice>
{second_voice}
          </voice>''' if has_second else '')}
{brk}
        </Measure>""")

        title_block = f"""      <VBox>
        <height>12</height>
        <Text><style>title</style><text>{_esc(self.title)}</text></Text>
        <Text><style>subtitle</style><text>{_esc(self.subtitle)}</text></Text>
        <Text><style>composer</style><text>{_esc(self.composer)}</text></Text>
        </VBox>"""

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<museScore version="4.60">
  <programVersion>4.6.5</programVersion>
  <Score>
    <Division>480</Division>
    <Style>
      <showMeasureNumber>1</showMeasureNumber>
      <showMeasureNumberOne>1</showMeasureNumberOne>
      <measureNumberInterval>1</measureNumberInterval>
      <showFooter>1</showFooter>
      <footerFirstPage>0</footerFirstPage>
      <pageFillLimit>0.5</pageFillLimit>
      <staffLineWidth>0.11</staffLineWidth>
      </Style>
    <Part>
      <Staff id="1">
        <StaffType group="percussion">
          <name>perc5</name>
          <lines>5</lines>
          <lineDistance>1</lineDistance>
          </StaffType>
        </Staff>
      <trackName>Drumset</trackName>
      <Instrument id="drumset">
        <longName>Drumset</longName>
        <trackName>Drumset</trackName>
        <instrumentId>drum.group.set</instrumentId>
        <useDrumset>1</useDrumset>
{drum_rows}
        <clef>PERC</clef>
        <Articulation><velocity>100</velocity><gateTime>100</gateTime></Articulation>
        <Channel>
          <controller ctrl="0" value="0"/>
          <controller ctrl="32" value="0"/>
          <program value="0"/>
          <synti>Fluid</synti>
          </Channel>
        </Instrument>
      </Part>
    <Staff id="1">
{title_block}
{chr(10).join(measures)}
      </Staff>
    </Score>
  </museScore>
"""

    def save(self, path: str | Path) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.to_mscx(), encoding="utf-8")
        return path
