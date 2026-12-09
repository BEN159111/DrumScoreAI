"""Test whether the light window outline can be recoloured / removed."""

import ctypes
import tkinter as tk

from PIL import ImageGrab

W32 = ctypes.windll.user32
DWM = ctypes.windll.dwmapi
X, Y = 200, 200


def make(title, attrs):
    root = tk.Tk()
    root.title(title)
    root.geometry(f"400x260+{X}+{Y}")
    root.configure(bg="#17181c")
    root.attributes("-topmost", True)
    root.update_idletasks()
    hwnd = W32.GetParent(root.winfo_id())
    for attr, val in attrs:
        v = ctypes.c_int(val)
        DWM.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), 4)
    root.update()
    root.after(900, lambda: measure(title, hwnd))
    root.after(1800, root.destroy)
    root.mainloop()


def measure(title, hwnd):
    img = ImageGrab.grab()
    # scan a row across the left edge of the window
    y = Y + 120
    edge = []
    for x in range(X - 6, X + 8):
        edge.append(img.getpixel((x, y))[:3])
    print(f"{title}: {edge}")


make("probe-none", [(20, 1), (35, 0x00201F1C), (36, -2), (33, 2)])
make("probe-dark", [(20, 1), (35, 0x00201F1C), (36, 0x00201F1C), (33, 2)])
make("probe-red", [(20, 1), (35, 0x00201F1C), (36, 0x000000FF), (33, 2)])
