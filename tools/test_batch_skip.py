"""Headless test: completed items are skipped, and 停止 aborts a batch."""

import sys
import time
import tkinter as tk
from pathlib import Path

ROOT = Path(r"D:\TOOLS\DrumScoreAI")
sys.path.insert(0, str(ROOT))

import dsai.pipeline as pl  # noqa: E402
import gui  # noqa: E402


class _MB:
    def showinfo(self, *a, **k): print('   [info]', a[1] if len(a) > 1 else a)
    def showwarning(self, *a, **k): print('   [warn]', a[1] if len(a) > 1 else a)
    def showerror(self, *a, **k): print('   [error]', a[1] if len(a) > 1 else a)


gui.messagebox = _MB()

calls: list[str] = []


def fake_run(src, out_dir=None, progress=None, **kw):
    calls.append(Path(src).name)
    for frac in (0.1, 0.4, 0.7, 0.95):
        time.sleep(0.1)
        if progress:
            progress(frac, "fake stage")
    return {"pdf": str(Path(out_dir or ".") / "fake.pdf"), "mscx": "fake.mscx"}


pl.run = fake_run

root = gui.TkinterDnD.Tk() if gui._HAS_DND else tk.Tk()
app = gui.App(root, 1.0)
app.open_pdf_when_done = tk.BooleanVar(value=False)
app.keep_stems = tk.BooleanVar(value=False)

A = ROOT / "work" / "fake_a.wav"
B = ROOT / "work" / "fake_b.wav"
C = ROOT / "work" / "fake_c.wav"
D = ROOT / "work" / "fake_d.wav"


def wait_idle(timeout=15.0):
    end = time.time() + timeout
    while time.time() < end:
        root.update()
        if not app.running:
            return True
        time.sleep(0.05)
    return False


def rows():
    return [app.tree.item(i, "values") for i in app.tree.get_children()]


phase = {"n": 0}


def step():
    phase["n"] += 1
    if phase["n"] == 1:
        print("== phase 1: run A+B")
        app.files = [A, B]
        app._refresh_tree()
        app.start()
        assert wait_idle(), "batch did not finish"
        print("   rows:", rows())
        assert rows() == [(A.name, "完成"), (B.name, "完成")], rows()
        assert calls == [A.name, B.name], calls
        # mimic the user adding one more song and pressing start again
        app.files.append(C)
        app._after_add()
        print("   after adding C:", rows())
        root.after(100, step)

    elif phase["n"] == 2:
        print("== phase 2: start again, only C should run")
        before = list(calls)
        app.start()
        assert wait_idle(), "second batch did not finish"
        print("   rows:", rows())
        print("   calls:", calls)
        assert calls == before + [C.name], f"re-ran finished items: {calls}"
        assert rows()[0][1] == "完成" and rows()[1][1] == "完成"
        root.after(100, step)

    elif phase["n"] == 3:
        print("== phase 3: start then press 停止")
        app.files.append(D)
        app._after_add()
        app.start()
        root.after(250, app.request_stop)
        assert wait_idle(), "cancel did not settle"
        print("   status:", app.status.cget("text"))
        print("   rows:", rows())
        assert "已停止" in app.status.cget("text"), app.status.cget("text")
        assert rows()[-1][1] == "已停止", rows()[-1]
        assert str(D) not in app.done, "cancelled song must not be marked done"
        root.after(100, step)

    elif phase["n"] == 4:
        print("== phase 4: right-click → 清除此项目")
        before = len(app.files)
        app.tree.selection_set("0")          # select the first row (fake_a)
        app._remove_selected()
        print("   rows:", rows())
        assert len(app.files) == before - 1, "row not removed"
        assert all(p.name != A.name for p in app.files), "wrong file removed"
        assert str(A) not in app.done, "removed file should leave the done set"
        print("\nALL GUI BATCH TESTS PASSED")
        root.quit()


root.after(200, step)
root.mainloop()
