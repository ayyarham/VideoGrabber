"""
VideoGrabber — paste a link, download the video.
Supports YouTube, Twitter/X, Instagram, TikTok, Facebook, Vimeo, Reddit
and ~1800 other sites via yt-dlp.
"""

import os
import re
import sys
import queue
import shutil
import threading
import traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.join(os.path.expanduser("~"), "Downloads", "VideoGrabber")

# ---------------------------------------------------------------- ffmpeg ----

def find_ffmpeg():
    """Locate ffmpeg: bundled folder first, then PATH."""
    for root, _dirs, files in os.walk(os.path.join(APP_DIR, "ffmpeg")):
        if "ffmpeg.exe" in files:
            return root
    exe = shutil.which("ffmpeg")
    if exe:
        return os.path.dirname(exe)
    return None

# ---------------------------------------------------------------- colors ----

BG      = "#16181d"
PANEL   = "#1e2128"
FIELD   = "#262a33"
FG      = "#e8eaf0"
MUTED   = "#8b91a0"
ACCENT  = "#e5484d"
ACCENT2 = "#ff6b6f"
GREEN   = "#46c47c"

QUALITIES = [
    ("Best quality", "bv*+ba/b"),
    ("1080p", "bv*[height<=1080]+ba/b[height<=1080]/bv*+ba/b"),
    ("720p", "bv*[height<=720]+ba/b[height<=720]/bv*+ba/b"),
    ("480p", "bv*[height<=480]+ba/b[height<=480]/bv*+ba/b"),
    ("Audio only (MP3)", "ba/b"),
]


class VideoGrabber(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("VideoGrabber")
        self.geometry("680x520")
        self.minsize(600, 480)
        self.configure(bg=BG)

        self.msg_queue = queue.Queue()
        self.downloading = False
        self.out_dir = tk.StringVar(value=DEFAULT_OUT)
        self.quality = tk.StringVar(value=QUALITIES[0][0])
        self.ffmpeg_dir = find_ffmpeg()

        self._build_styles()
        self._build_ui()
        self.after(100, self._poll_queue)

        if not self.ffmpeg_dir:
            self._log("Note: ffmpeg not found — videos above 720p may not merge. "
                      "Run setup.bat to fix this.", MUTED)

    # ------------------------------------------------------------- styles --
    def _build_styles(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TCombobox", fieldbackground=FIELD, background=FIELD,
                    foreground=FG, arrowcolor=FG, bordercolor=PANEL,
                    lightcolor=FIELD, darkcolor=FIELD)
        self.option_add("*TCombobox*Listbox.background", FIELD)
        self.option_add("*TCombobox*Listbox.foreground", FG)
        self.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        s.configure("Bar.Horizontal.TProgressbar", troughcolor=FIELD,
                    background=ACCENT, bordercolor=PANEL,
                    lightcolor=ACCENT, darkcolor=ACCENT)

    # ----------------------------------------------------------------- ui --
    def _build_ui(self):
        pad = {"padx": 24}

        tk.Label(self, text="VideoGrabber", font=("Segoe UI", 22, "bold"),
                 bg=BG, fg=FG).pack(anchor="w", pady=(20, 0), **pad)
        tk.Label(self, text="Paste a video link and hit Download.",
                 font=("Segoe UI", 10), bg=BG, fg=MUTED).pack(anchor="w", **pad)

        # URL row
        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", pady=(16, 0), **pad)
        self.url_entry = tk.Entry(row, font=("Segoe UI", 11), bg=FIELD, fg=FG,
                                  insertbackground=FG, relief="flat")
        self.url_entry.pack(side="left", fill="x", expand=True, ipady=9, padx=(0, 8))
        self.url_entry.bind("<Return>", lambda e: self.start_download())
        tk.Button(row, text="Paste", command=self._paste, font=("Segoe UI", 10),
                  bg=PANEL, fg=FG, activebackground=FIELD, activeforeground=FG,
                  relief="flat", padx=16, pady=7, cursor="hand2").pack(side="left")

        # options row
        row2 = tk.Frame(self, bg=BG)
        row2.pack(fill="x", pady=(12, 0), **pad)
        tk.Label(row2, text="Quality:", font=("Segoe UI", 10), bg=BG,
                 fg=MUTED).pack(side="left")
        cb = ttk.Combobox(row2, textvariable=self.quality, state="readonly",
                          values=[q[0] for q in QUALITIES], width=18,
                          font=("Segoe UI", 10))
        cb.pack(side="left", padx=(8, 24))
        tk.Label(row2, text="Save to:", font=("Segoe UI", 10), bg=BG,
                 fg=MUTED).pack(side="left")
        self.dir_label = tk.Label(row2, textvariable=self.out_dir,
                                  font=("Segoe UI", 9), bg=BG, fg=FG,
                                  anchor="w")
        self.dir_label.pack(side="left", fill="x", expand=True, padx=(8, 8))
        tk.Button(row2, text="Change…", command=self._pick_dir,
                  font=("Segoe UI", 9), bg=PANEL, fg=FG, relief="flat",
                  activebackground=FIELD, activeforeground=FG,
                  padx=10, pady=4, cursor="hand2").pack(side="left")

        # download button
        self.dl_btn = tk.Button(self, text="⬇  Download",
                                command=self.start_download,
                                font=("Segoe UI", 12, "bold"), bg=ACCENT,
                                fg="white", activebackground=ACCENT2,
                                activeforeground="white", relief="flat",
                                pady=10, cursor="hand2")
        self.dl_btn.pack(fill="x", pady=(18, 0), **pad)

        # progress
        self.title_lbl = tk.Label(self, text="", font=("Segoe UI", 10, "bold"),
                                  bg=BG, fg=FG, anchor="w")
        self.title_lbl.pack(fill="x", pady=(16, 4), **pad)
        self.bar = ttk.Progressbar(self, style="Bar.Horizontal.TProgressbar",
                                   maximum=100)
        self.bar.pack(fill="x", **pad)
        self.stat_lbl = tk.Label(self, text="", font=("Segoe UI", 9), bg=BG,
                                 fg=MUTED, anchor="w")
        self.stat_lbl.pack(fill="x", pady=(4, 0), **pad)

        # log
        self.log = tk.Text(self, bg=PANEL, fg=MUTED, font=("Consolas", 9),
                           relief="flat", height=8, state="disabled",
                           padx=10, pady=8, wrap="word")
        self.log.pack(fill="both", expand=True, pady=(14, 12), **pad)

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(fill="x", pady=(0, 14), **pad)
        tk.Button(bottom, text="Open download folder", command=self._open_dir,
                  font=("Segoe UI", 9), bg=PANEL, fg=FG, relief="flat",
                  activebackground=FIELD, activeforeground=FG,
                  padx=12, pady=5, cursor="hand2").pack(side="left")

    # -------------------------------------------------------------- utils --
    def _paste(self):
        try:
            self.url_entry.delete(0, "end")
            self.url_entry.insert(0, self.clipboard_get().strip())
        except tk.TclError:
            pass

    def _pick_dir(self):
        d = filedialog.askdirectory(initialdir=self.out_dir.get())
        if d:
            self.out_dir.set(os.path.normpath(d))

    def _open_dir(self):
        os.makedirs(self.out_dir.get(), exist_ok=True)
        os.startfile(self.out_dir.get())

    def _log(self, text, color=MUTED):
        self.log.configure(state="normal")
        tag = f"c{color}"
        self.log.tag_configure(tag, foreground=color)
        self.log.insert("end", text + "\n", tag)
        self.log.see("end")
        self.log.configure(state="disabled")

    # ----------------------------------------------------------- download --
    def start_download(self):
        if self.downloading:
            return
        url = self.url_entry.get().strip()
        if not re.match(r"https?://", url):
            messagebox.showwarning("VideoGrabber",
                                   "Please paste a valid link (it should start "
                                   "with http:// or https://).")
            return
        self.downloading = True
        self.dl_btn.configure(state="disabled", text="Downloading…")
        self.bar["value"] = 0
        self.title_lbl.configure(text="")
        self.stat_lbl.configure(text="Starting…")
        threading.Thread(target=self._worker, args=(url,), daemon=True).start()

    def _worker(self, url):
        q = self.msg_queue
        try:
            import yt_dlp

            fmt = dict(QUALITIES)[self.quality.get()]
            audio_only = self.quality.get().startswith("Audio")
            outdir = self.out_dir.get()
            os.makedirs(outdir, exist_ok=True)

            def hook(d):
                if d["status"] == "downloading":
                    total = d.get("total_bytes") or d.get("total_bytes_estimate")
                    done = d.get("downloaded_bytes", 0)
                    pct = done / total * 100 if total else 0
                    speed = d.get("speed")
                    eta = d.get("eta")
                    parts = []
                    if total:
                        parts.append(f"{done/1048576:.1f} / {total/1048576:.1f} MB")
                    if speed:
                        parts.append(f"{speed/1048576:.2f} MB/s")
                    if eta:
                        parts.append(f"ETA {eta}s")
                    q.put(("progress", pct, "  ·  ".join(parts)))
                elif d["status"] == "finished":
                    q.put(("progress", 100, "Processing / merging…"))

            opts = {
                "format": fmt,
                "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
                "progress_hooks": [hook],
                "noplaylist": True,
                "quiet": True,
                "no_warnings": True,
                "restrictfilenames": False,
                "windowsfilenames": True,
            }
            if self.ffmpeg_dir:
                opts["ffmpeg_location"] = self.ffmpeg_dir
            if audio_only:
                opts["postprocessors"] = [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }]

            with yt_dlp.YoutubeDL(opts) as ydl:
                q.put(("status", "Fetching video info…"))
                info = ydl.extract_info(url, download=False)
                title = info.get("title", "video")
                q.put(("title", title))
                q.put(("log", f"▶ {title}", FG))
                ydl.download([url])

            q.put(("done", title))
        except Exception as e:
            err = str(e)
            # yt-dlp errors are long; keep the useful last part
            err = err.split("ERROR:")[-1].strip()
            q.put(("error", err or traceback.format_exc()))

    # ---------------------------------------------------------- queue pump --
    def _poll_queue(self):
        try:
            while True:
                msg = self.msg_queue.get_nowait()
                kind = msg[0]
                if kind == "progress":
                    self.bar["value"] = msg[1]
                    self.stat_lbl.configure(text=msg[2])
                elif kind == "status":
                    self.stat_lbl.configure(text=msg[1])
                elif kind == "title":
                    self.title_lbl.configure(text=msg[1])
                elif kind == "log":
                    self._log(msg[1], msg[2])
                elif kind == "done":
                    self.bar["value"] = 100
                    self.stat_lbl.configure(text="Done ✔")
                    self._log(f"✔ Saved to {self.out_dir.get()}", GREEN)
                    self._reset_btn()
                elif kind == "error":
                    self.stat_lbl.configure(text="Failed")
                    self._log(f"✘ {msg[1]}", ACCENT2)
                    self._reset_btn()
        except queue.Empty:
            pass
        self.after(100, self._poll_queue)

    def _reset_btn(self):
        self.downloading = False
        self.dl_btn.configure(state="normal", text="⬇  Download")


if __name__ == "__main__":
    try:
        import yt_dlp  # noqa: F401
    except ImportError:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "VideoGrabber",
            "The yt-dlp engine is not installed.\n\n"
            "Please run setup.bat (in the VideoGrabber folder) once, "
            "then start the app again.")
        sys.exit(1)
    VideoGrabber().mainloop()
