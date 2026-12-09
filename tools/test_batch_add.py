"""Verify that adding files while a batch is running is picked up and shown."""

import sys
import time
import tkinter as tk
from pathlib import Path

ROOT = Path(r"C:\Users\WFX\Desktop\DSH\DrumScoreAI")
sys.path.insert(0, str(ROOT))

import gui  # noqa: E402

A = ROOT / "work" / "batch_test" / "01-TestA.wav"
B = ROOT / "work" / "batch_test" / "02-TestB.wav"

root = gui.TkinterDnD.Tk() if gui._HAS_DND else tk.Tk()
app = gui.App(root, 1.0)
app.files = [A]
app._refresh_tree()
app.keep_stems = tk.BooleanVar(value=False)
app.open_pdf_when_done = tk.BooleanVar(value=False)
app.start()


def add_second():
    print(">> adding second file mid-run")
    app.files.append(B)
    app._after_add()
    print(">> tree rows now:", len(app.tree.get_children()))


def report_and_quit():
    rows = [(app.tree.item(i, "values")) for i in app.tree.get_children()]
    print("FINAL rows:", rows)
    print("FINAL count label:", app.count_label.cget("text"))
    print("running:", app.running)
    root.quit()


root.after(3000, add_second)
root.after(90000, report_and_quit)
root.mainloop()
