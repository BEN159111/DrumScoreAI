"""Check that the pipeline still produces mscx+midi when MuseScore is missing."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import dsai.config as cfg

cfg.MUSESCORE = Path(r"D:\TOOLS\NoSuchMuseScore\bin\MuseScore4.exe")

from dsai.pipeline import run  # noqa: E402

res = run(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\work\clip30.wav",
          out_dir=r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\work\noms_out",
          title="no muse", cleanup=False)
print("RESULT", {k: (Path(v).name if v else None) for k, v in res.items()})
