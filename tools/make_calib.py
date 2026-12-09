"""Calibrate where <line> values land on MuseScore's 1-line percussion staff."""

from pathlib import Path

OUT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out")

LINE_VALUES = [-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6]
BASE = 40


def drum_table():
    rows = []
    for i, lv in enumerate(LINE_VALUES):
        rows.append(
            f"""        <Drum pitch="{BASE + i}">
          <head>{'cross' if lv < 0 else 'normal'}</head>
          <line>{lv}</line>
          <voice>0</voice>
          <name>P{i}</name>
          <stem>1</stem>
          </Drum>"""
        )
    return "\n".join(rows)


def main():
    idx = 0
    measures = []
    for m in range(3):
        chords = []
        for k in range(4):
            pitch = BASE + idx
            chords.append(
                f"""          <Chord>
            <durationType>quarter</durationType>
            <Note><pitch>{pitch}</pitch><tpc>14</tpc></Note>
            </Chord>"""
            )
            idx += 1
        head = ""
        if m == 0:
            head = """          <Clef><concertClefType>PERC</concertClefType><transposingClefType>PERC</transposingClefType><isHeader>1</isHeader></Clef>
          <TimeSig><sigN>4</sigN><sigD>4</sigD></TimeSig>
"""
        measures.append(f"      <Measure>\n        <voice>\n{head}" + "\n".join(chords) + "\n          </voice>\n        </Measure>")

    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<museScore version="4.60">
  <programVersion>4.6.5</programVersion>
  <Score>
    <Division>480</Division>
    <Part>
      <Staff id="1">
        <StaffType group="percussion"><name>perc1</name><lines>1</lines></StaffType>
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
      <VBox><height>10</height><Text><style>title</style><text>line calibration</text></Text></VBox>
{chr(10).join(measures)}
      </Staff>
    </Score>
  </museScore>
"""
    p = OUT / "calib.mscx"
    p.write_text(xml, encoding="utf-8")
    print("wrote", p)


if __name__ == "__main__":
    main()
