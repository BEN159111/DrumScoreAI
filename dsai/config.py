"""Project-wide paths and constants."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "models"
OUT = ROOT / "out"
WORK = ROOT / "work"

# MuseScore is only needed to turn the .mscx into a PDF.  The portable copy that
# ships in vendor\musescore wins; otherwise fall back to a normal installation.
_BUNDLED_MUSESCORE = ROOT / "vendor" / "musescore" / "bin" / "MuseScore4.exe"
_INSTALLED_MUSESCORE = Path(r"D:\TOOLS\MuseScore 4\bin\MuseScore4.exe")
MUSESCORE = _BUNDLED_MUSESCORE if _BUNDLED_MUSESCORE.exists() else _INSTALLED_MUSESCORE

SR = 44100

# General MIDI drum pitches used by the chart
KICK = 36
SNARE = 38
SIDE_STICK = 37
CLOSED_HAT = 42
OPEN_HAT = 46
PEDAL_HAT = 44
RIDE = 51
RIDE_BELL = 53
CRASH = 49
CRASH2 = 57
TOM_HIGH = 48
TOM_MID = 47
TOM_LOW = 45
TOM_FLOOR = 41

# ADTOF class -> MIDI pitch (model output order)
ADTOF_LABELS = [35, 38, 47, 42, 49]
ADTOF_NAMES = ["kick", "snare", "tom", "hihat", "crash"]
