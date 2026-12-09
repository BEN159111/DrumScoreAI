"""Find the accent-blue button on screen, click it, and wait for the result."""

import ctypes
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import ImageGrab

ACCENT = (76, 141, 255)


def find_button() -> tuple[int, int] | None:
    img = np.array(ImageGrab.grab().convert("RGB"))
    mask = (np.abs(img[:, :, 0].astype(int) - ACCENT[0]) < 12) & \
           (np.abs(img[:, :, 1].astype(int) - ACCENT[1]) < 12) & \
           (np.abs(img[:, :, 2].astype(int) - ACCENT[2]) < 12)
    from scipy import ndimage
    lab, n = ndimage.label(mask)
    if n == 0:
        return None
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    # the start button is by far the widest blue object
    best = int(np.argmax(sizes)) + 1
    ys, xs = np.where(lab == best)
    if len(xs) < 2000:
        return None
    return int(xs.mean()), int(ys.mean())


def click(x: int, y: int) -> None:
    ctypes.windll.user32.SetCursorPos(x, y)
    time.sleep(0.2)
    ctypes.windll.user32.mouse_event(0x0002, 0, 0, 0, 0)  # left down
    time.sleep(0.08)
    ctypes.windll.user32.mouse_event(0x0004, 0, 0, 0, 0)  # left up


if __name__ == "__main__":
    pos = find_button()
    print("button at", pos)
    if pos:
        click(*pos)
        print("clicked")
