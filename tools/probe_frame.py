"""Does a plain Tk window show the 2px light frame border, and can we kill it?"""

import ctypes
import tkinter as tk

from PIL import ImageGrab

ctypes.windll.shcore.SetProcessDpiAwareness(2)
DWM = ctypes.windll.dwmapi
BG = (0x17, 0x18, 0x1C)


def probe(tag, attrs, topmost=False):
    root = tk.Tk()
    root.title(tag)
    root.geometry("600x320+500+400")
    root.configure(bg="#17181c")
    if topmost:
        root.attributes("-topmost", True)
    root.update_idletasks()
    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
    for attr, val in attrs:
        v = ctypes.c_int(val)
        DWM.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(v), 4)
    root.update()
    root.after(700, lambda: measure(tag, root))
    root.after(1400, root.destroy)
    root.mainloop()


def measure(tag, root):
    img = ImageGrab.grab()
    W, H = img.size
    target = BG
    best = (0, 0)
    for y in range(0, H, 4):
        c = sum(1 for x in range(0, W, 4) if img.getpixel((x, y))[:3] == target)
        if c > best[1]:
            best = (y, c)
    y = best[0]
    xs = [x for x in range(W) if img.getpixel((x, y))[:3] == target]
    if not xs:
        print(f"{tag}: no body found")
        return
    x0 = min(xs)
    print(f"{tag}: left={x0} edge={[img.getpixel((x, y))[:3] for x in range(x0-4, x0+2)]}")


probe("plain", [])
probe("dark-attrs", [(20, 1), (35, 0x00201F1C), (36, 0x0000FF00), (33, 2)])
probe("topmost", [(20, 1), (35, 0x00201F1C)], topmost=True)
