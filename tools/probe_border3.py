"""Measure the window outline colour for different DWMWA_BORDER_COLOR values."""

import ctypes
import tkinter as tk

from PIL import ImageGrab

ctypes.windll.shcore.SetProcessDpiAwareness(2)
W32 = ctypes.windll.user32
DWM = ctypes.windll.dwmapi
POS = (300, 300)


def make(tag, attrs):
    root = tk.Tk()
    root.title(tag)
    root.geometry(f"500x300+{POS[0]}+{POS[1]}")
    root.configure(bg="#17181c")
    root.attributes("-topmost", True)
    root.update_idletasks()
    hwnd = W32.GetParent(root.winfo_id())
    codes = []
    for attr, val in attrs:
        v = ctypes.c_int(val)
        codes.append(DWM.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), 4))
    root.update()
    root.after(800, lambda: run_measure(tag, root, codes))
    root.after(1500, root.destroy)
    root.mainloop()


def run_measure(tag, root, codes):
    img = ImageGrab.grab()
    hwnd = W32.GetParent(root.winfo_id())
    rect = ctypes.wintypes.RECT()
    ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect))
    left, top = rect.left, rect.top
    y = top + 150
    colors = [img.getpixel((x, y))[:3] for x in range(left - 4, left + 6)]
    print(f"{tag}: hwnd_left={left} codes={codes} edge={colors}")


import ctypes.wintypes  # noqa: E402

make("none", [(20, 1), (35, 0x00201F1C), (36, -2), (33, 2)])
make("dark", [(20, 1), (35, 0x00201F1C), (36, 0x00201F1C), (33, 2)])
make("red", [(20, 1), (35, 0x00201F1C), (36, 0x000000FF), (33, 2)])
