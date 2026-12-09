"""Generate two small test scores to learn how MuseScore renders drum notation.

test3.musicxml : MusicXML with real GM pitches in a "Drumset" part.
test4.mscx     : hand-written native MuseScore file with a 1-line percussion staff.
"""

from pathlib import Path

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- MusicXML
def note(pitch, dur, voice, typ, stem, beam=None):
    b = f"<beam number=\"1\">{beam}</beam>" if beam else ""
    return (
        f"<note><pitch><step>{(pitch - 12) // 12 and 'C' or 'C'}</step><octave>4</octave></pitch>"
        f"<duration>{dur}</duration><voice>{voice}</voice><type>{typ}</type>"
        f"<stem>{stem}</stem>{b}</note>"
    )


def measure_notes():
    # 8 eighths of hihat, snare on 2 & 4, kick on 1 & 3
    out = []
    for i in range(8):
        t = i * 0.5  # beat position
        if i % 2 == 0:
            out.append(("42", 1, "1", "eighth", "up"))
        if i in (0, 4):
            out.append(("36", 1, "2", "eighth", "down"))
        if i in (2, 6):
            out.append(("38", 1, "2", "eighth", "down"))
    return out


def build_musicxml():
    # group notes by time position so voices stay sequential
    events = []  # (time_eighths, pitch, voice, type, stem)
    for i in range(8):
        if i % 2 == 0:
            events.append((i, 42, 1, "eighth", "up"))
        if i in (0, 4):
            events.append((i, 36, 2, "eighth", "down"))
        if i in (2, 6):
            events.append((i, 38, 2, "eighth", "down"))
    events.sort(key=lambda e: (e[2], e[0]))

    body = []
    for voice in (1, 2):
        evs = [e for e in events if e[2] == voice]
        # insert rests for gaps
        t = 0
        for (tt, pitch, v, typ, stem) in evs:
            if tt > t:
                gap = tt - t
                body.append(
                    f'<note><rest/><duration>{gap}</duration><voice>{voice}</voice>'
                    f'<type>{"eighth" if gap == 1 else "quarter"}</type></note>'
                )
            body.append(
                f'<note><pitch><step>C</step><octave>{4 + (pitch - 60) // 12}</octave></pitch>'
                f"<duration>1</duration><voice>{voice}</voice><type>{typ}</type>"
                f"<stem>{stem}</stem></note>"
            )
            t = tt + 1
        if t < 8:
            body.append(
                f'<note><rest/><duration>{8 - t}</duration><voice>{voice}</voice>'
                f'<type>{"half" if 8 - t == 4 else "whole"}</type></note>'
            )

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">
<score-partwise version="4.0">
  <work><work-title>GM pitch test</work-title></work>
  <part-list>
    <score-part id="P1"><part-name>Drumset</part-name>
      <score-instrument id="P1-I1"><instrument-name>Drumset</instrument-name></score-instrument>
      <midi-instrument id="P1-I1"><midi-channel>10</midi-channel><midi-program>1</midi-program></midi-instrument>
    </score-part>
  </part-list>
  <part id="P1">
    <measure number="1">
      <attributes>
        <divisions>2</divisions>
        <time><beats>4</beats><beat-type>4</beat-type></time>
        <clef><sign>percussion</sign><line>2</line></clef>
      </attributes>
      {"".join(body)}
    </measure>
  </part>
</score-partwise>
"""
    (OUT / "test3.musicxml").write_text(xml, encoding="utf-8")
    print("wrote test3.musicxml")


# ---------------------------------------------------------------- native mscx
DRUMS = [
    # pitch, name, line, head, voice, stem
    (36, "Bass Drum 1", 2, "normal", 2, 2),
    (38, "Snare", 0, "normal", 1, 1),
    (42, "Closed Hi-Hat", -2, "cross", 1, 1),
    (46, "Open Hi-Hat", -2, "xcircle", 1, 1),
    (49, "Crash", -3, "cross", 1, 1),
    (51, "Ride", -2, "cross", 1, 1),
    (45, "Low Tom", 1, "normal", 1, 1),
    (47, "Mid Tom", 0.5, "normal", 1, 1),
    (48, "High Tom", 0, "normal", 1, 1),
]


def drum_table():
    rows = []
    for p, name, line, head, voice, stem in DRUMS:
        rows.append(
            f"""        <Drum pitch="{p}">
          <head>{head}</head>
          <line>{line}</line>
          <voice>{voice}</voice>
          <name>{name}</name>
          <stem>{stem}</stem>
          </Drum>"""
        )
    return "\n".join(rows)


def chord(pitch, dtype, stem=None, beam=None):
    sd = f"<StemDirection>{stem}</StemDirection>" if stem else ""
    bm = f"<BeamMode>{beam}</BeamMode>" if beam else ""
    return f"""          <Chord>
            {bm}
            <durationType>{dtype}</durationType>
            {sd}
            <Note>
              <pitch>{pitch}</pitch>
              </Note>
            </Chord>"""


def rest(dtype):
    return f"""          <Rest><durationType>{dtype}</durationType></Rest>"""


def build_mscx():
    # one bar: hats 8ths on all, snare on 2/4, kick on 1/3
    v1 = []
    for i in range(8):
        v1.append(chord(42, "eighth"))
    v2 = [chord(36, "eighth", "down"), rest("quarter"), chord(38, "eighth", "down"), rest("quarter")]
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<museScore version="4.60">
  <programVersion>4.6.5</programVersion>
  <Score>
    <Division>480</Division>
    <Part>
      <Staff id="1">
        <StaffType group="percussion">
          <name>perc1</name>
          <lines>1</lines>
          </StaffType>
        </Staff>
      <trackName>Drumset</trackName>
      <Instrument id="drumset">
        <longName>Drumset</longName>
        <trackName>Drumset</trackName>
        <instrumentId>drum.group.set</instrumentId>
        <useDrumset>1</useDrumset>
{drum_table()}
        <clef>PERC</clef>
        </Instrument>
      </Part>
    <Staff id="1">
      <VBox>
        <height>10</height>
        <Text>
          <style>title</style>
          <text>mscx drum test</text>
          </Text>
        </VBox>
      <Measure>
        <voice>
          <Clef>
            <concertClefType>PERC</concertClefType>
            <transposingClefType>PERC</transposingClefType>
            <isHeader>1</isHeader>
            </Clef>
          <TimeSig><sigN>4</sigN><sigD>4</sigD></TimeSig>
          <Tempo><tempo>1.5</tempo><text><sym>metNoteQuarterUp</sym> = 90</text></Tempo>
{"".join(v1)}
          </voice>
        <voice>
{"".join(v2)}
          </voice>
        </Measure>
      </Staff>
    </Score>
  </museScore>
"""
    (OUT / "test4.mscx").write_text(xml, encoding="utf-8")
    print("wrote test4.mscx")


if __name__ == "__main__":
    build_musicxml()
    build_mscx()
