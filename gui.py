"""DrumScoreAI 图形界面（深色主题 / 高 DPI / 进度条）。

启动：双击 DrumScoreAI.exe，或 `启动鼓谱生成器.bat`。
"""

from __future__ import annotations

import ctypes
import os
import queue
import subprocess
import sys
import threading
import traceback
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

try:
    from tkinterdnd2 import DND_FILES, TkinterDnD

    _HAS_DND = True
except Exception:
    _HAS_DND = False
    TkinterDnD = None

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

AUDIO_TYPES = [
    ("音频文件", "*.mp3 *.wav *.flac *.m4a *.aac *.ogg *.wma *.aiff"),
    ("所有文件", "*.*"),
]

# ---------------------------------------------------------------- palette
BG = "#17181c"
PANEL = "#202228"
PANEL2 = "#272a32"
FG = "#e6e8ee"
MUTED = "#8b90a0"
ACCENT = "#4c8dff"
ACCENT_HI = "#6aa1ff"
OK = "#4ad08a"
ERR = "#ff6b6b"

STAGES = [
    ("分离鼓组", 0.02, 0.32),
    ("识别鼓点", 0.34, 0.64),
    ("节拍网格", 0.66, 0.80),
    ("多轮投票", 0.80, 0.90),
    ("排版导出", 0.90, 1.0),
]


def enable_dpi_awareness() -> float:
    """Make the window crisp on scaled displays; return the scale factor."""
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # per-monitor
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass
    try:
        hdc = ctypes.windll.user32.GetDC(0)
        dpi = ctypes.windll.gdi32.GetDeviceCaps(hdc, 88)  # LOGPIXELSX
        ctypes.windll.user32.ReleaseDC(0, hdc)
        return max(1.0, dpi / 96.0)
    except Exception:
        return 1.0


def enable_dark_app_mode() -> None:
    """Ask Windows to treat the whole window frame as dark (removes the light 2px border)."""
    try:
        uxtheme = ctypes.WinDLL("uxtheme.dll")
        set_mode = uxtheme[135]          # SetPreferredAppMode (Win10 1903+)
        set_mode.restype = ctypes.c_int
        set_mode.argtypes = [ctypes.c_int]
        for mode in (2, 1):              # 2 = ForceDark, 1 = AllowDark
            if set_mode(mode) != 0:
                return
        try:
            uxtheme[136]()               # FlushMenuThemes
        except Exception:
            pass
    except Exception:
        pass


def apply_dark_titlebar(root) -> None:
    """Paint the native title bar dark, drop the light border / rounded corners."""
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        if not hwnd:
            hwnd = root.winfo_id()
        dwm = ctypes.windll.dwmapi
        on = ctypes.c_int(1)
        # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE, 19 = same on older Win10 builds
        for attr in (20, 19):
            dwm.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(on), ctypes.sizeof(on))
        # 35 = caption colour (0x00BBGGRR), 34 = caption text colour
        caption = ctypes.c_int(0x00201F1C)
        text = ctypes.c_int(0x00ECEAE6)
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(caption), 4)
        dwm.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(text), 4)
        # 36 = border colour. DWMWA_COLOR_NONE (0xFFFFFFFE) is rejected on some
        # builds, so fall back to the caption colour, which hides the light line.
        none_color = ctypes.c_int(-2)
        ok = dwm.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(none_color), 4)
        if ok != 0:
            dark = ctypes.c_int(0x00201F1C)
            dwm.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(dark), 4)
        # 33 = corner preference: 2 = DWMWCP_ROUND (keep the rounded look)
        rounded = ctypes.c_int(2)
        dwm.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(rounded), 4)
        # classic non-client frame: opt this window into the dark theme, otherwise
        # Windows paints a 2px light border no matter what DWMWA_BORDER_COLOR says
        try:
            ux = ctypes.WinDLL("uxtheme.dll")
            allow = ux[133]                       # AllowDarkModeForWindow
            allow.argtypes = [ctypes.c_void_p, ctypes.c_bool]
            allow.restype = ctypes.c_bool
            allow(hwnd, True)
            set_theme = ux.SetWindowTheme
            set_theme.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p]
            set_theme(hwnd, "DarkMode_Explorer", None)
        except Exception:
            pass
        # never force the window on top
        root.attributes("-topmost", False)
    except Exception:
        pass
    except Exception:
        pass


class _Cancelled(Exception):
    """Raised inside the worker when the user presses 停止."""


class QueueWriter:
    def __init__(self, q: queue.Queue):
        self.q = q

    def write(self, text: str) -> None:
        if text:
            self.q.put(("log", text))

    def flush(self) -> None:
        pass


class Expander(tk.Frame):
    """A click-to-open settings row (like the Windows 11 settings tiles)."""

    def __init__(self, master, title: str, var, choices, scale: float = 1.0,
                 width_title: int = 9, show_hint: bool = False):
        super().__init__(master, bg=BG)
        self.var = var
        self.choices = choices
        self.scale = scale
        self.show_hint = show_hint
        self._open = False
        font = ("Microsoft YaHei UI", int(10 * scale))

        self.header = tk.Frame(self, bg=BG, cursor="hand2")
        self.header.pack(fill="x")
        self.lbl_title = tk.Label(self.header, text=title, width=width_title, anchor="w",
                                  bg=BG, fg=MUTED, font=font)
        self.lbl_title.pack(side="left")
        self.lbl_value = tk.Label(self.header, text="", anchor="w", bg=BG, fg=FG, font=font)
        self.lbl_value.pack(side="left")
        self.lbl_arrow = tk.Label(self.header, text="▾", bg=BG, fg=MUTED, font=font)
        self.lbl_arrow.pack(side="right", padx=(0, int(8 * scale)))

        self.detail = tk.Frame(self, bg=BG)
        small = ("Microsoft YaHei UI", max(8, int(8.5 * scale)))
        for choice in choices:
            value, label = choice[0], choice[1]
            hint = choice[2] if len(choice) > 2 else ""
            row = tk.Frame(self.detail, bg=BG)
            row.pack(fill="x")
            ttk.Radiobutton(row, text=label, value=value, variable=var,
                            command=self._picked).pack(anchor="w",
                                                       padx=(int(110 * scale), int(2 * scale)))
            if hint:
                tk.Label(row, text=hint, anchor="w", bg=BG, fg=MUTED,
                         font=small, justify="left").pack(
                             anchor="w", padx=(int(136 * scale), int(6 * scale)),
                             pady=(0, int(3 * scale)))

        # one-line description of the *current* choice, always visible
        self.hint = tk.Label(self, text="", anchor="w", bg=BG, fg=MUTED,
                             font=small, justify="left")
        if show_hint:
            self.hint.pack(fill="x", padx=(int(110 * scale), int(6 * scale)),
                           pady=(0, int(4 * scale)))

        for w in (self.header, self.lbl_title, self.lbl_value, self.lbl_arrow):
            w.bind("<Button-1>", self.toggle)
            w.bind("<Enter>", self._hover_on)
            w.bind("<Leave>", self._hover_off)
        var.trace_add("write", lambda *_a: self._refresh())
        self._refresh()

    def _hover_on(self, _e=None):
        for w in (self.header, self.lbl_title, self.lbl_value, self.lbl_arrow):
            w.configure(bg=PANEL2)

    def _hover_off(self, _e=None):
        for w in (self.header, self.lbl_title, self.lbl_value, self.lbl_arrow):
            w.configure(bg=BG)

    def _refresh(self):
        chosen = next((c for c in self.choices if c[0] == self.var.get()), None)
        label = chosen[1] if chosen else ""
        hint = chosen[2] if chosen and len(chosen) > 2 else ""
        self.lbl_value.configure(text=f"    {label}")
        self.hint.configure(text=hint)

    def _picked(self):
        self._refresh()
        self.after(80, self.collapse)

    def toggle(self, _e=None):
        self.collapse() if self._open else self.expand()

    def expand(self):
        if not self._open:
            if getattr(self, "on_open", None):
                self.on_open()
            self.detail.pack(fill="x", pady=(0, int(4 * self.scale)))
            self.lbl_arrow.configure(text="▴")
            self._open = True

    def collapse(self):
        if self._open:
            self.detail.pack_forget()
            self.lbl_arrow.configure(text="▾")
            self._open = False


class App:
    def __init__(self, root, scale: float = 1.0):
        self.root = root
        self.scale = scale
        self.root.title("DrumScoreAI · 一键鼓谱生成器")
        self.root.geometry(f"{int(900 * scale)}x{int(860 * scale)}")
        self.root.minsize(int(780 * scale), int(700 * scale))
        self.root.configure(bg=BG)

        self.queue: queue.Queue = queue.Queue()
        self.files: list[Path] = []
        self.done: set[str] = set()      # files that already produced a chart
        self.cancel = False
        self.current_src: Path | None = None
        self.running = False
        self.audio_path: Path | None = None
        self.result: dict[str, Path] | None = None
        self.worker: threading.Thread | None = None
        self._tick_value = 0.0
        self._target = 0.0

        self._init_style()
        self._build_ui()
        if os.environ.get("DSAI_OPEN_ALL"):
            self.quality_exp.expand()
            self.vote_exp.expand()
        self.root.after(80, self._poll_queue)
        self.root.after(200, self._tick)

    # ------------------------------------------------------------------ style
    def _init_style(self) -> None:
        st = ttk.Style(self.root)
        try:
            st.theme_use("clam")
        except Exception:
            pass
        s = self.scale
        st.configure(".", background=BG, foreground=FG, fieldbackground=PANEL2,
                     bordercolor="#3a3d47", lightcolor=PANEL2, darkcolor=PANEL2,
                     focuscolor=ACCENT, font=("Microsoft YaHei UI", int(10 * s)))
        st.configure("TFrame", background=BG)
        st.configure("Panel.TFrame", background=PANEL)
        st.configure("TLabel", background=BG, foreground=FG)
        st.configure("Muted.TLabel", background=BG, foreground=MUTED)
        st.configure("Stage.TLabel", background=BG, foreground=ACCENT,
                     font=("Microsoft YaHei UI", int(10 * s), "bold"))
        st.configure("TCheckbutton", background=BG, foreground=FG,
                     indicatorbackground=PANEL2, indicatorforeground=ACCENT,
                     indicatorcolor=PANEL2)
        st.map("TCheckbutton", background=[("active", BG)], foreground=[("disabled", MUTED)],
               indicatorbackground=[("selected", ACCENT), ("!selected", PANEL2)])
        st.configure("TRadiobutton", background=BG, foreground=FG,
                     indicatorbackground=PANEL2, indicatorforeground=ACCENT,
                     indicatorcolor=PANEL2)
        st.map("TRadiobutton", background=[("active", BG)],
               indicatorbackground=[("selected", ACCENT), ("!selected", PANEL2)])
        st.configure("TEntry", fieldbackground=PANEL2, foreground=FG,
                     insertcolor=FG, bordercolor="#3a3d47")
        st.configure("TButton", background=PANEL2, foreground=FG, borderwidth=0,
                     focusthickness=0, padding=(int(12 * s), int(7 * s)))
        st.map("TButton", background=[("active", "#333743"), ("disabled", "#23252b")],
               foreground=[("disabled", "#5b6070")])
        st.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",
                     font=("Microsoft YaHei UI", int(11 * s), "bold"))
        st.map("Accent.TButton", background=[("active", ACCENT_HI), ("disabled", "#2c3a55")],
               foreground=[("disabled", "#8ea3c8")])
        st.configure("TProgressbar", background=ACCENT, troughcolor="#2c303a",
                     bordercolor="#2c303a", lightcolor=ACCENT, darkcolor=ACCENT,
                     thickness=int(14 * s))
        st.configure("TScrollbar", background=PANEL2, troughcolor=BG,
                     bordercolor=BG, arrowcolor=MUTED)
        st.configure("TLabelframe", background=BG, foreground=MUTED, bordercolor="#343845")
        st.configure("TLabelframe.Label", background=BG, foreground=MUTED)
        st.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG,
                     borderwidth=0, rowheight=int(22 * s))
        st.map("Treeview", background=[("selected", "#2f3a4f")],
               foreground=[("selected", FG)])
        st.configure("Treeview.Heading", background=PANEL2, foreground=MUTED,
                     relief="flat", borderwidth=0)
        st.map("Treeview.Heading", background=[("active", "#333743")])

    # --------------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        s = self.scale
        pad = int(16 * s)

        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=pad, pady=(pad, 0))
        ttk.Label(header, text="DrumScoreAI", font=("Microsoft YaHei UI", int(20 * s), "bold"),
                  foreground=FG, background=BG).pack(side="left")
        ttk.Label(header, text="  丢入歌曲 → 自动鼓谱", style="Muted.TLabel").pack(side="left", pady=(int(8 * s), 0))

        self.drop = tk.Label(
            self.root,
            text="把音频文件/文件夹拖到这里，或点击选择\n支持 mp3 / flac / wav / m4a，可一次处理一整个目录",
            font=("Microsoft YaHei UI", int(11 * s)),
            bg=PANEL, fg="#8fa6c8", relief="flat", bd=0,
            height=int(3 * s / 1.4), cursor="hand2",
        )
        self.drop.pack(fill="x", padx=pad, pady=(int(10 * s), int(6 * s)))
        self.drop.bind("<Button-1>", lambda _e: self.choose_file())
        if _HAS_DND:
            self.drop.drop_target_register(DND_FILES)
            self.drop.dnd_bind("<<Drop>>", self._on_drop)

        pick = ttk.Frame(self.root)
        pick.pack(fill="x", padx=pad, pady=(0, int(6 * s)))
        ttk.Button(pick, text="选择文件…", command=self.choose_file).pack(side="left")
        ttk.Button(pick, text="选择文件夹…", command=self.choose_folder).pack(
            side="left", padx=(int(8 * s), 0))
        ttk.Button(pick, text="清空列表", command=self.clear_list).pack(
            side="left", padx=(int(8 * s), 0))
        self.count_label = ttk.Label(pick, text="未选择文件", style="Muted.TLabel")
        self.count_label.pack(side="left", padx=(int(12 * s), 0))

        listbox = ttk.Frame(self.root)
        listbox.pack(fill="x", padx=pad, pady=(0, int(6 * s)))
        self.tree = ttk.Treeview(listbox, columns=("file", "status"), show="headings",
                                 height=4, selectmode="browse")
        self.tree.heading("file", text="文件")
        self.tree.heading("status", text="状态")
        self.tree.column("file", width=int(560 * s), anchor="w")
        self.tree.column("status", width=int(150 * s), anchor="w")
        self.tree.pack(side="left", fill="x", expand=True)
        tsb = ttk.Scrollbar(listbox, command=self.tree.yview)
        tsb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=tsb.set)
        self.tree.tag_configure("done", foreground="#4ad08a")
        self.tree.tag_configure("run", foreground="#e6c65c")
        self.tree.tag_configure("fail", foreground="#ff6b6b")
        self.tree.bind("<Button-3>", self._on_right_click)
        self.tree.bind("<Delete>", lambda _e: self._remove_selected())

        self.menu = tk.Menu(self.root, tearoff=0, bg=PANEL2, fg=FG,
                            activebackground=ACCENT, activeforeground="#ffffff",
                            bd=0, relief="flat",
                            font=("Microsoft YaHei UI", int(10 * s)))
        self.menu.add_command(label="清除此项目", command=self._remove_selected)
        self.menu.add_separator()
        self.menu.add_command(label="打开所在文件夹", command=self._open_selected_folder)

        # ---- settings
        box = ttk.Frame(self.root)
        box.pack(fill="x", padx=pad)

        row1 = ttk.Frame(box)
        row1.pack(fill="x", pady=(0, int(8 * s)))
        ttk.Label(row1, text="输出目录", width=9).pack(side="left")
        self.out_var = tk.StringVar(value="")
        self.out_entry = ttk.Entry(row1, textvariable=self.out_var)
        self.out_entry.pack(side="left", fill="x", expand=True, padx=(0, int(8 * s)))
        ttk.Button(row1, text="浏览…", command=self.choose_out).pack(side="left")
        ttk.Label(row1, text="留空=音频旁边", style="Muted.TLabel").pack(side="left", padx=(int(8 * s), 0))

        self.quality = tk.StringVar(value="standard")
        self.vote_mode = tk.StringVar(value="multi")
        self.meter = tk.StringVar(value="auto")

        self.meter_exp = Expander(
            box, "拍号", self.meter,
            [("auto", "自动（默认）", "以 4/4 为主；只有三拍周期明显更强时才切 3/4"),
             ("4/4", "4/4", "最常见的流行 / 摇滚拍号，每小节四拍"),
             ("3/4", "3/4", "圆舞曲、三拍子歌曲"),
             ("6/8", "6/8", "每小节六个八分，按 3+3 分组连桁"),
             ("2/4", "2/4", "进行曲、快速二拍子")], s)
        self.meter_exp.pack(fill="x", pady=int(4 * s))

        self.quality_exp = Expander(
            box, "分轨精度", self.quality,
            [("standard", "标准（htdemucs）", "一首 4 分钟的歌约 1.5 分钟"),
             ("hq", "高精度（htdemucs_ft）", "4 个模型取平均，人声/吉他残留更少，但慢约 3 倍（≈5 分钟）")], s)
        self.quality_exp.pack(fill="x", pady=int(4 * s))

        self.vote_exp = Expander(
            box, "识别方式", self.vote_mode,
            [("none", "单次识别", "只跑一遍，最快；偶尔有零星毛刺（误触/漏音）"),
             ("multi", "多参数取共识（7 组）",
              "同一份分轨换 7 组阈值/平滑/对齐参数各识别一次，只保留超过半数一致的音符；约 +3 秒"),
             ("deep", "多次分轨取共识（3 次）",
              "重新分轨 3 次（Demucs shifts 0/1/2），每次 3 组参数，共 9 份谱取共识；最干净，约 7 分钟")], s,
            show_hint=True)
        self.vote_exp.pack(fill="x", pady=int(4 * s))
        # accordion: only one section open at a time keeps the window compact
        for e in (self.meter_exp, self.quality_exp, self.vote_exp):
            e.on_open = lambda target=e: [x.collapse() for x in
                                          (self.meter_exp, self.quality_exp, self.vote_exp)
                                          if x is not target]

        row4 = ttk.Frame(box)
        row4.pack(fill="x", pady=(int(8 * s), int(10 * s)))
        ttk.Label(row4, text="", width=9).pack(side="left")
        self.keep_stems = tk.BooleanVar(value=False)
        ttk.Checkbutton(row4, text="保留中间文件", variable=self.keep_stems).pack(side="left")
        self.open_pdf_when_done = tk.BooleanVar(value=True)
        ttk.Checkbutton(row4, text="完成后打开 PDF", variable=self.open_pdf_when_done).pack(
            side="left", padx=(int(12 * s), 0))

        runbar = ttk.Frame(self.root)
        runbar.pack(fill="x", padx=pad, pady=(int(4 * s), int(8 * s)))
        self.btn = ttk.Button(runbar, text="开始生成鼓谱", style="Accent.TButton",
                              command=self.start)
        self.btn.pack(side="left", fill="x", expand=True)
        self.stop_btn = ttk.Button(runbar, text="停止", command=self.request_stop,
                                   state="disabled", width=8)
        self.stop_btn.pack(side="left", padx=(int(8 * s), 0))

        prog = ttk.Frame(self.root)
        prog.pack(fill="x", padx=pad)
        self.bar = ttk.Progressbar(prog, mode="determinate", maximum=100)
        self.bar.pack(fill="x")
        line = ttk.Frame(prog)
        line.pack(fill="x", pady=(int(4 * s), int(8 * s)))
        self.status = ttk.Label(line, text="就绪", style="Muted.TLabel")
        self.status.pack(side="left")
        self.pct = ttk.Label(line, text="0%", style="Muted.TLabel")
        self.pct.pack(side="right")

        logbox = tk.Frame(self.root, bg=PANEL)
        logbox.pack(fill="both", expand=True, padx=pad, pady=(0, int(8 * s)))
        self.log = tk.Text(logbox, height=4, font=("Consolas", int(9 * s)), bg=PANEL, fg="#c9cdd8",
                           insertbackground=FG, relief="flat", wrap="word", bd=0)
        self.log.pack(fill="both", expand=True, side="left", padx=int(6 * s), pady=int(6 * s))
        sb = ttk.Scrollbar(logbox, command=self.log.yview)
        sb.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=sb.set)

        self.actions = ttk.Frame(self.root)
        self.actions.pack(fill="x", padx=pad, pady=(0, int(12 * s)))

        self.root.bind("<Return>", lambda _e: self.start())
        self.root.bind("<Control-Return>", lambda _e: self.start())
        self.root.bind("<Escape>", lambda _e: self.root.destroy())

    # ------------------------------------------------------------------ input
    def _on_drop(self, event) -> None:
        items = self.root.tk.splitlist(event.data)
        added = 0
        for it in items:
            p = Path(it)
            if p.is_dir():
                added += self.add_folder(p)
            elif p.exists():
                self.files.append(p)
                added += 1
        if added:
            self._after_add()
            self.audio_path = self.files[0]
            self.drop.configure(text=f"已加入 {len(self.files)} 个文件\n点击可继续添加", fg=OK)

    def choose_file(self) -> None:
        p = filedialog.askopenfilename(title="选择音频文件", filetypes=AUDIO_TYPES)
        if p:
            self.files.append(Path(p))
            self.audio_path = self.files[0]
            self._after_add()

    def choose_folder(self) -> None:
        d = filedialog.askdirectory(title="选择文件夹（里面的音频会全部加入列表）")
        if d:
            self.add_folder(Path(d))
            if self.files:
                self.audio_path = self.files[0]
            self._after_add()

    def _after_add(self) -> None:
        if self.running:
            self._append_rows()
        else:
            self._refresh_tree()

    # ---- list selection helpers -------------------------------------------
    def _selected_index(self) -> int | None:
        sel = self.tree.selection()
        if not sel:
            return None
        try:
            return int(sel[0])
        except (TypeError, ValueError):
            return None

    def _on_right_click(self, event) -> None:
        row = self.tree.identify_row(event.y)
        if row:
            self.tree.selection_set(row)
        idx = self._selected_index()
        self.menu.entryconfigure("清除此项目", state="normal" if idx is not None else "disabled")
        try:
            self.menu.tk_popup(event.x_root, event.y_root)
        finally:
            self.menu.grab_release()

    def _remove_selected(self) -> None:
        idx = self._selected_index()
        if idx is None or idx >= len(self.files):
            return
        target = self.files[idx]
        if self.running and self.current_src is not None and target == self.current_src:
            messagebox.showinfo("正在处理", "这首歌正在生成，等它结束或点「停止」后再移除。")
            return
        self.files.pop(idx)
        self.done.discard(str(target))
        if self.running:
            # keep the running item's row state, then rebuild the mapping
            self._refresh_tree()
            if self.current_src in self.files:
                cur = self.files.index(self.current_src)
                self._set_status(cur, "处理中…", "run")
        else:
            self._refresh_tree()
        self._log(f"[列表] 已移除：{target.name}\n")

    def _open_selected_folder(self) -> None:
        idx = self._selected_index()
        if idx is None or idx >= len(self.files):
            return
        folder = self.files[idx].parent
        if folder.exists():
            os.startfile(str(folder))  # noqa: S606

    def add_folder(self, folder: Path) -> int:
        exts = {".mp3", ".flac", ".wav", ".m4a", ".aac", ".ogg", ".wma", ".aiff", ".ape"}
        n = 0
        for p in sorted(folder.iterdir()):
            if p.is_file() and p.suffix.lower() in exts:
                if p not in self.files:
                    self.files.append(p)
                    n += 1
        return n

    def clear_list(self) -> None:
        if self.running:
            messagebox.showinfo("正在处理", "批量处理进行中，等全部结束再清空列表。")
            return
        self.files.clear()
        self.done.clear()
        self.audio_path = None
        self._refresh_tree()

    def choose_out(self) -> None:
        p = filedialog.askdirectory(title="选择输出目录")
        if p:
            self.out_var.set(p)

    def set_file(self, path: Path) -> None:
        self.files = [path]
        self.audio_path = path
        self._refresh_tree()
        self.drop.configure(text=f"已选择\n{path.name}", fg=OK)

    def _log(self, text: str) -> None:
        self.log.insert("end", text)
        self.log.see("end")

    # ------------------------------------------------------------------- run
    def _refresh_tree(self) -> None:
        """Rebuild the whole list (only safe while idle)."""
        self.tree.delete(*self.tree.get_children())
        for i, p in enumerate(self.files):
            finished = str(p) in self.done
            self.tree.insert("", "end", iid=str(i),
                             values=(p.name, "完成" if finished else "等待"),
                             tags=("done",) if finished else ())
        self._update_count()

    def _append_rows(self) -> None:
        """Add rows for files appended while a batch is running."""
        existing = set(self.tree.get_children())
        for i, p in enumerate(self.files):
            if str(i) not in existing:
                finished = str(p) in self.done
                self.tree.insert("", "end", iid=str(i),
                                 values=(p.name, "完成" if finished else "等待"),
                                 tags=("done",) if finished else ())
        self.tree.yview_moveto(1.0)
        self._update_count()

    def _update_count(self) -> None:
        n = len(self.files)
        if not n:
            self.count_label.configure(text="未选择文件")
        elif self.running:
            self.count_label.configure(text=f"共 {n} 个文件（运行中，可继续添加）")
        else:
            self.count_label.configure(text=f"共 {n} 个文件")

    def _set_status(self, index: int, text: str, tag: str = "") -> None:
        iid = str(index)
        if self.tree.exists(iid):
            self.tree.item(iid, values=(self.files[index].name, text), tags=(tag,) if tag else ())

    def start(self) -> None:
        if self.worker and self.worker.is_alive():
            return
        if not self.files:
            messagebox.showwarning("还没选文件", "请先拖入文件/文件夹，或点「选择文件」。")
            return
        pending = [p for p in self.files if str(p) not in self.done]
        if not pending:
            messagebox.showinfo("没有待处理的文件",
                                "列表里的歌曲都已经生成过鼓谱了。\n如需重新处理，请先「清空列表」再加入。")
            return
        self.result = None
        self.log.delete("1.0", "end")
        self._tick_value = 0.0
        self._target = 0.0
        self.bar["value"] = 0
        self.cancel = False
        self.status.configure(text=f"准备中…（跳过 {len(self.files) - len(pending)} 首已完成）")
        self.btn.configure(state="disabled", text="正在处理…")
        self.stop_btn.configure(state="normal")
        self.running = True
        self._update_count()
        for i, p in enumerate(self.files):
            if str(p) not in self.done:
                self._set_status(i, "等待")
        for w in self.actions.winfo_children():
            w.destroy()
        self.worker = threading.Thread(target=self._run, daemon=True)
        self.worker.start()

    def request_stop(self) -> None:
        if not self.running:
            return
        self.cancel = True
        self.stop_btn.configure(state="disabled", text="正在停止…")
        self.status.configure(text="正在停止：当前这一步结束后停下…")

    def _run(self) -> None:
        from dsai.pipeline import run

        old = sys.stderr
        sys.stderr = QueueWriter(self.queue)
        outputs: list[Path] = []
        failures: list[tuple[str, str]] = []
        try:
            model = "htdemucs_ft" if self.quality.get() == "hq" else "htdemucs"
            mode = self.vote_mode.get()
            base_out = Path(self.out_var.get().strip()) if self.out_var.get().strip() else None
            meter = self.meter.get()
            if meter == "auto":
                time_sig: tuple[int, int] | str = "auto"
            else:
                num, den = (int(x) for x in meter.split("/"))
                time_sig = (num, den)

            # the list can grow / shrink while we run: locate the next pending
            # item by identity rather than trusting a stale index
            i = 0
            while i < len(self.files):
                if self.cancel:
                    break
                src = self.files[i]
                if str(src) in self.done:      # already charted in an earlier run
                    self.queue.put(("item", (i, "完成", "done")))
                    i += 1
                    continue
                self.current_src = src
                n = len(self.files)
                self.queue.put(("item", (i, "处理中…", "run")))
                self.queue.put(("progress", ((i + 0.01) / n, f"[{i + 1}/{n}] {src.name}")))

                def progress(frac: float, msg: str, _i=i) -> None:
                    if self.cancel:
                        raise _Cancelled()
                    total = max(1, len(self.files))
                    self.queue.put(("progress", ((_i + frac) / total, f"[{_i + 1}/{total}] {msg}")))

                out_dir = (base_out / f"{src.stem}_鼓谱") if base_out else (src.parent / f"{src.stem}_鼓谱")
                try:
                    res = run(
                        src,
                        out_dir=out_dir,
                        model_name=model,
                        device="cpu",
                        title=src.stem,
                        ensemble=7 if mode in ("multi", "deep") else 1,
                        audio_runs=3 if mode == "deep" else 1,
                        cleanup=not self.keep_stems.get(),
                        progress=progress,
                        time_sig=time_sig,
                    )
                    pdf = res.get("pdf")
                    outputs.append(pdf or res.get("mscx"))
                    self.done.add(str(src))
                    self.queue.put(("item", (i, "完成", "done")))
                except _Cancelled:
                    self.queue.put(("item", (i, "已停止", "fail")))
                    self.cancel = True
                    break
                except Exception as exc:
                    failures.append((src.name, str(exc)))
                    self.queue.put(("item", (i, "失败", "fail")))
                    self.queue.put(("log", f"\n[失败] {src.name}: {exc}\n"))
                # re-locate the finished item: the user may have deleted rows
                try:
                    i = self.files.index(src) + 1
                except ValueError:
                    i = min(i + 1, len(self.files))
                n = len(self.files)
                self.queue.put(("progress", (i / max(1, n), f"[{i}/{n}] 完成")))
            self.current_src = None
            self.queue.put(("done", {"outputs": outputs, "failures": failures,
                                     "count": len(self.files),
                                     "cancelled": self.cancel}))
        except Exception:
            self.queue.put(("error", traceback.format_exc()))
        finally:
            sys.stderr = old

    def _poll_queue(self) -> None:
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "log":
                    self._log(payload)
                elif kind == "item":
                    idx, text, tag = payload
                    self._set_status(idx, text, tag)
                elif kind == "progress":
                    frac, msg = payload
                    self._target = frac * 100
                    self.status.configure(text=msg)
                elif kind == "done":
                    self._finish(payload)
                elif kind == "error":
                    self._fail(payload)
        except queue.Empty:
            pass
        self.root.after(80, self._poll_queue)

    def _tick(self) -> None:
        """Smoothly approach the last reported progress (no fake jumps)."""
        if self._tick_value < self._target:
            self._tick_value = min(self._target, self._tick_value + max(0.25, (self._target - self._tick_value) * 0.08))
            self.bar["value"] = self._tick_value
        self.pct.configure(text=f"{int(self._tick_value)}%")
        self.root.after(120, self._tick)

    def _finish(self, res: dict) -> None:
        self.result = res
        self.running = False
        self.cancel = False
        self._update_count()
        self._target = 100.0
        self.bar["value"] = 100
        outputs = res.get("outputs") or []
        failures = res.get("failures") or []
        cancelled = res.get("cancelled", False)
        count = res.get("count", len(outputs))
        finished = sum(1 for p in self.files if str(p) in self.done)
        left = max(0, len(self.files) - finished)
        if cancelled:
            self.status.configure(text=f"已停止：已完成 {finished} 首，"
                                       f"还有 {left} 首未处理")
        else:
            self.status.configure(text=f"完成：成功 {len(outputs)} / {count}" +
                                  (f"，失败 {len(failures)}" if failures else ""))
        self.btn.configure(state="normal", text="开始生成鼓谱")
        self.stop_btn.configure(state="disabled", text="停止")
        self._log(f"\n{'已停止' if cancelled else '全部完成'}：本次成功 {len(outputs)}"
                  f"，失败 {len(failures)}；列表共 {len(self.files)} 首，"
                  f"已完成 {finished} 首，未处理 {left} 首\n")
        for name, err in failures:
            self._log(f"  [失败] {name}: {err}\n")
        if outputs:
            ttk.Button(self.actions, text="打开第一个 PDF",
                       command=lambda: self._open(outputs[0])).pack(side="left")
            ttk.Button(self.actions, text="打开输出文件夹",
                       command=lambda: self._open_folder(outputs[0])).pack(side="left", padx=8)
            if self.open_pdf_when_done.get() and not cancelled:
                self._open(outputs[0])

    def _fail(self, tb: str) -> None:
        self.running = False
        self.cancel = False
        self._update_count()
        self.status.configure(text="出错了")
        self.btn.configure(state="normal", text="开始生成鼓谱")
        self.stop_btn.configure(state="disabled", text="停止")
        self._log("\n出错了：\n" + tb)
        messagebox.showerror("生成失败", tb.splitlines()[-1] if tb else "未知错误")

    @staticmethod
    def _open(path) -> None:
        if path and Path(path).exists():
            os.startfile(str(path))  # noqa: S606

    @staticmethod
    def _open_folder(path) -> None:
        if path:
            subprocess.Popen(["explorer", "/select,", str(path)])


def main() -> None:
    enable_dark_app_mode()
    scale = enable_dpi_awareness()
    root = TkinterDnD.Tk() if _HAS_DND else tk.Tk()
    try:
        root.tk.call("tk", "scaling", scale * 1.3333)
    except Exception:
        pass
    # Windows only applies the dark frame if the attribute is set before the
    # window is first shown, otherwise the 2px border stays light.
    app = App(root, scale)
    apply_dark_titlebar(root)
    # the frame is sometimes re-created once the window is mapped: re-apply
    root.after(350, lambda: apply_dark_titlebar(root))
    if len(sys.argv) > 1:
        p = Path(sys.argv[1])
        if p.is_dir():
            app.add_folder(p)
            if app.files:
                app.audio_path = app.files[0]
            app._refresh_tree()
        elif p.exists():
            app.set_file(p)
    root.mainloop()


if __name__ == "__main__":
    main()
