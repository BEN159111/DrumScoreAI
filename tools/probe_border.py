"""Probe: is the window outline controlled by DWMWA_BORDER_COLOR?"""

import ctypes
import tkinter as tk
from pathlib import Path

from PIL import ImageGrab

root = tk.Tk()
root.title("BORDER PROBE")
root.geometry("420x200+320+320")
root.configure(bg="#17181c")
root.attributes("-topmost", True)
root.update()

hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
dwm = ctypes.windll.dwmapi
for attr, val in [(20, 1), (35, 0x00201F1C), (36, 0x000000FF), (33, 2)]:
    v = ctypes.c_int(val)
    dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), 4)

root.update()
root.after(1200, lambda: ImageGrab.grab().save(
    r"C:\Users\WFX\Desktop\DSH\DrumScoreAI\out\probe2.png"))
root.after(2500, root.destroy)
root.mainloop()
print("saved")
