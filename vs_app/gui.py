import json, os, queue, re, subprocess, sys, threading, time, traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
from . import APP_NAME, APP_VERSION, STYLE_NAME, pipeline, gemini_client as G, engine as E, secrets_store, lecturer
from .settings import Settings, config_dir
from .jobs import Job, JobStore

MODES = {"Write the narration from my source (in new words)": "write",
         "Narrate my text exactly as written": "verbatim",
         "Use my own audio + its transcript": "audio"}
LANGS = {"English": "en", "Burmese (မြန်မာ)": "my"}
LECTURER_STYLES = {"🎬 Cinematic Studio — realistic studio scene (recommended)": "cinematic",
                   "Panel — framed pose photo (old style)": "panel"}
VOICES = {"Offline English voice (free, on this PC)": "kokoro", "Gemini voice (needs API key, supports Burmese)": "gemini"}
TEXT_MODELS = ("gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite",
               "gemini-4-hydrogen", "gemini-4-neon", "gemini-4-carbon")
TTS_MODELS = ("gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts")
PRESETS = {
    "Day trading chapter (5 min)": dict(minutes=5.0, lang="English", voice=list(VOICES)[0], captions=True,
                                        disclaimer="For educational purposes only. Not financial advice."),
    "Quick explainer (3 min)": dict(minutes=3.0, lang="English", voice=list(VOICES)[0], captions=True, disclaimer=""),
    "Deep dive (10 min)": dict(minutes=10.0, lang="English", voice=list(VOICES)[0], captions=True,
                               disclaimer="For educational purposes only."),
    "Burmese explainer (Gemini voice)": dict(minutes=5.0, lang="Burmese (မြန်မာ)", voice=list(VOICES)[1],
                                             captions=True, disclaimer=""),
    "🎓 Lecturer chapter — Kian character (recommended)": dict(minutes=5.0, lang="English", voice=list(VOICES)[0],
                                             captions=True, lecturer=True, lecturer_style="cinematic", lip_sync=True, channel_intro=True,
                                             disclaimer="For educational purposes only. Not financial advice."),
}
BG, PANEL, CARD, INK, MUTED, ACCENT, AMBER, LINE = "#0b0e14", "#11161f", "#161e2a", "#e8edf5", "#93a1b5", "#2dd4bf", "#f5b544", "#263144"
FONT = ("Segoe UI", 10); FONT_B = ("Segoe UI", 10, "bold"); FONT_H = ("Segoe UI", 13, "bold")

def _inv(d, v, default):
    return next((k for k, x in d.items() if x == v), default)

class App(tk.Tk):
    def __init__(self):
        super().__init__(); self.title(f"{APP_NAME}  -  {STYLE_NAME}  -  {APP_VERSION}"); self.geometry("1320x880"); self.minsize(1120, 720)
        self.configure(bg=BG)
        self.S = Settings.load(); self.q = queue.Queue(); self.cancel = threading.Event()
        self.busy = False; self.script_path = None; self.last_out = None
        self.store = JobStore(os.path.join(config_dir(), "jobs.json"))
        recovered = self.store.recover_interrupted()
        self._prog_t0 = None; self._current_job_id = None; self._save_after = None; self._script = None
        self.v = dict(mode=tk.StringVar(value=_inv(MODES, self.S.mode, list(MODES)[0])), src=tk.StringVar(), audio=tk.StringVar(),
                      lang=tk.StringVar(value=_inv(LANGS, self.S.language, "English")),
                      voice=tk.StringVar(value=_inv(VOICES, self.S.tts_provider, list(VOICES)[0])),
                      minutes=tk.DoubleVar(value=self.S.minutes), title=tk.StringVar(value=self.S.title),
                      kicker=tk.StringVar(value=self.S.kicker), focus=tk.StringVar(value=self.S.focus),
                      disclaimer=tk.StringVar(value=self.S.disclaimer), captions=tk.BooleanVar(value=self.S.captions),
                      lecturer=tk.BooleanVar(value=getattr(self.S, 'lecturer_mode', False)),
                      lecturer_style=tk.StringVar(value=_inv(LECTURER_STYLES, getattr(self.S, 'lecturer_style', 'cinematic'), list(LECTURER_STYLES)[0])),
                      lip_sync=tk.BooleanVar(value=getattr(self.S, 'lip_sync', True)),
                      channel_intro=tk.BooleanVar(value=getattr(self.S, 'channel_intro', True)),
                      key=tk.StringVar(value=self.S.gemini_api_key), remember=tk.BooleanVar(value=self.S.remember_key),
                      out=tk.StringVar(value=self.S.output_dir), preset=tk.StringVar(value=("🎓 Lecturer chapter — Kian character (recommended)" if self.S.preset == "Lecturer chapter (realistic character)" else self.S.preset)))
        self._theme(); self._ui(); self._refresh_queue(); self._draw_preview()
        found, total, missing = lecturer.asset_status()
        self._append(f"{APP_NAME} {APP_VERSION} — lecturer character assets: {found}/{total} found"
                     + (f"  ⚠ MISSING: {', '.join(missing)} — run 'git pull' again in the app folder." if missing else " ✓"))
        self._append(f"🎓 Lecturer Mode is ON ({LECTURER_STYLES[self.v['lecturer_style'].get()]} style) — Kian is in the preview panel. Untick it in step 2 for classic mode."
                     if self.v["lecturer"].get() else
                     "Lecturer Mode is OFF — press the 🎓 button under Preview (or tick it in step 2) to see Kian.")
        if recovered:
            self._append(f"Recovered {len(recovered)} interrupted job(s). Press 'Retry failed / resume' to continue; finished voice chunks are reused.")
        for var in self.v.values():
            var.trace_add("write", lambda *a: self._autosave_soon())
        self.after(120, self._pump)

    # ---------- theme ----------
    def _theme(self):
        st = ttk.Style(self)
        try: st.theme_use("clam")
        except Exception: pass
        st.configure(".", background=BG, foreground=INK, font=FONT, bordercolor=LINE)
        st.configure("TFrame", background=BG)
        st.configure("Panel.TFrame", background=PANEL)
        st.configure("Card.TLabelframe", background=CARD, bordercolor=LINE, relief="solid", borderwidth=1)
        st.configure("Card.TLabelframe.Label", background=CARD, foreground=ACCENT, font=FONT_B)
        st.configure("TLabel", background=BG, foreground=INK)
        st.configure("Card.TLabel", background=CARD, foreground=INK)
        st.configure("Muted.TLabel", background=CARD, foreground=MUTED)
        st.configure("Panel.TLabel", background=PANEL, foreground=INK)
        st.configure("PanelMuted.TLabel", background=PANEL, foreground=MUTED)
        st.configure("Header.TLabel", background=PANEL, foreground=INK, font=FONT_H)
        st.configure("TButton", background="#1e293b", foreground=INK, bordercolor=LINE, padding=(10, 5))
        st.map("TButton", background=[("active", "#27354d"), ("disabled", "#131a26")],
               foreground=[("disabled", "#5b6b82")])
        st.configure("Primary.TButton", background=ACCENT, foreground="#04241f", font=FONT_B, padding=(14, 7))
        st.map("Primary.TButton", background=[("active", "#5eead4"), ("disabled", "#134e4a")],
               foreground=[("disabled", "#7dd3c8")])
        st.configure("TEntry", fieldbackground="#0d1320", foreground=INK, insertcolor=INK, bordercolor=LINE)
        st.configure("TCombobox", fieldbackground="#0d1320", foreground=INK, arrowcolor=INK, bordercolor=LINE)
        st.map("TCombobox", fieldbackground=[("readonly", "#0d1320")], foreground=[("readonly", INK)])
        st.configure("TCheckbutton", background=CARD, foreground=INK)
        st.map("TCheckbutton", background=[("active", CARD)])
        st.configure("TSpinbox", fieldbackground="#0d1320", foreground=INK, arrowcolor=INK, bordercolor=LINE)
        st.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor="#0d1320", bordercolor=LINE)
        self.option_add("*TCombobox*Listbox.background", "#0d1320")
        self.option_add("*TCombobox*Listbox.foreground", INK)

    # ---------- layout ----------
    def _row(self, parent, r, label, widget, span=2):
        ttk.Label(parent, text=label, style="Card.TLabel").grid(row=r, column=0, sticky="w", padx=8, pady=4)
        widget.grid(row=r, column=1, columnspan=span, sticky="ew", padx=8, pady=4)
    def _card(self, parent, title):
        f = ttk.LabelFrame(parent, text=title, style="Card.TLabelframe")
        f.pack(fill="x", padx=10, pady=6); f.columnconfigure(1, weight=1)
        return f
    def _ui(self):
        head = ttk.Frame(self, style="Panel.TFrame"); head.pack(fill="x")
        ttk.Label(head, text=f"🎬 {APP_NAME}", style="Header.TLabel").pack(side="left", padx=14, pady=10)
        ttk.Label(head, text=f"{STYLE_NAME}  ·  {APP_VERSION}", style="PanelMuted.TLabel").pack(side="left", pady=10)
        self.head_status = ttk.Label(head, text="Ready", style="Panel.TLabel", foreground=ACCENT)
        self.head_status.pack(side="right", padx=14, pady=10)
        body = ttk.Frame(self); body.pack(fill="both", expand=True)
        self._sidebar(body); self._preview_panel(body); self._main(body)

    def _sidebar(self, body):
        side = ttk.Frame(body, style="Panel.TFrame", width=300); side.pack(side="left", fill="y"); side.pack_propagate(False)
        ttk.Label(side, text="Queue & history", style="Panel.TLabel", font=FONT_B).pack(anchor="w", padx=12, pady=(12, 2))
        ttk.Label(side, text="Jobs survive closing the app.\nDouble-click a job to load it.", style="PanelMuted.TLabel").pack(anchor="w", padx=12)
        self.queue_list = tk.Listbox(side, bg="#0d1320", fg=INK, selectbackground="#134e4a", selectforeground=INK,
                                     highlightthickness=1, highlightbackground=LINE, font=FONT, activestyle="none")
        self.queue_list.pack(fill="both", expand=True, padx=12, pady=8)
        self.queue_list.bind("<Double-Button-1>", lambda e: self._load_selected_job())
        self.queue_summary = ttk.Label(side, text="", style="PanelMuted.TLabel"); self.queue_summary.pack(anchor="w", padx=12)
        for text, cmd, style in (("＋ Add current to queue", self._add_to_queue, "TButton"),
                                 ("＋ Add chapters (batch)…", self._add_chapters, "TButton"),
                                 ("▶ Run queue", self._run_queue, "Primary.TButton"),
                                 ("↻ Retry failed / resume", self._retry_failed, "TButton"),
                                 ("Remove selected", self._remove_selected, "TButton"),
                                 ("Clear finished", self._clear_done, "TButton")):
            ttk.Button(side, text=text, command=cmd, style=style).pack(fill="x", padx=12, pady=3)
        ttk.Label(side, text="", style="Panel.TLabel").pack(pady=4)

    def _preview_panel(self, body):
        prev = ttk.Frame(body, style="Panel.TFrame", width=330); prev.pack(side="right", fill="y"); prev.pack_propagate(False)
        ttk.Label(prev, text="Preview", style="Panel.TLabel", font=FONT_B).pack(anchor="w", padx=12, pady=(12, 6))
        self.preview = tk.Canvas(prev, width=306, height=172, bg="#05070b", highlightthickness=1, highlightbackground=LINE)
        self.preview.pack(padx=12)
        self.lec_btn = ttk.Button(prev, text="", command=self._toggle_lecturer)
        self.lec_btn.pack(fill="x", padx=12, pady=(8, 2))
        self._sync_lec_btn()
        self.stats = ttk.Label(prev, text="No script yet.\nCreate or load a script to see\nscenes, chunks and length.", style="PanelMuted.TLabel")
        self.stats.pack(anchor="w", padx=12, pady=10)
        ttk.Label(prev, text="Output checklist", style="Panel.TLabel", font=FONT_B).pack(anchor="w", padx=12)
        self.checks = {}
        for name in ("MP4 video", "SRT captions", "Narration WAV", "Script JSON"):
            lab = ttk.Label(prev, text=f"○ {name}", style="PanelMuted.TLabel"); lab.pack(anchor="w", padx=16, pady=1)
            self.checks[name] = lab
        ttk.Button(prev, text="🔊 Preview voice (one sentence)", command=self._preview_voice).pack(fill="x", padx=12, pady=(14, 4))
        ttk.Label(prev, text="Plays the first script sentence,\nor a sample sentence.", style="PanelMuted.TLabel").pack(anchor="w", padx=12)

    def _main(self, body):
        wrap = ttk.Frame(body); wrap.pack(side="left", fill="both", expand=True)
        canvas = tk.Canvas(wrap, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(wrap, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y"); canvas.pack(side="left", fill="both", expand=True)
        root = ttk.Frame(canvas)
        win = canvas.create_window((0, 0), window=root, anchor="nw")
        root.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win, width=e.width))
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))

        f1 = self._card(root, "1 · Your material")
        self._row(f1, 0, "Preset:", ttk.Combobox(f1, textvariable=self.v["preset"], values=[""] + list(PRESETS), state="readonly"))
        self.v["preset"].trace_add("write", lambda *a: self._apply_preset())
        self._row(f1, 1, "What should I do?", ttk.Combobox(f1, textvariable=self.v["mode"], values=list(MODES), state="readonly"))
        r = ttk.Frame(f1, style="TFrame"); r.configure(style="TFrame")
        e = ttk.Entry(r, textvariable=self.v["src"]); e.pack(side="left", fill="x", expand=True)
        ttk.Button(r, text="Browse…", command=self._pick_src).pack(side="left", padx=4)
        self._row(f1, 2, "Chapter file (PDF / TXT):", r)
        r2 = ttk.Frame(f1); ttk.Entry(r2, textvariable=self.v["audio"]).pack(side="left", fill="x", expand=True)
        ttk.Button(r2, text="Browse…", command=self._pick_audio).pack(side="left", padx=4)
        self._row(f1, 3, "My audio (only for 'own audio'):", r2)
        ttk.Label(f1, text="…or paste text here (used instead of the file when filled in):", style="Card.TLabel").grid(row=4, column=0, columnspan=3, sticky="w", padx=8)
        self.paste = scrolledtext.ScrolledText(f1, height=5, wrap="word", bg="#0d1320", fg=INK, insertbackground=INK,
                                               highlightthickness=1, highlightbackground=LINE)
        self.paste.grid(row=5, column=0, columnspan=3, sticky="ew", padx=8, pady=6)

        f2 = self._card(root, "2 · The video")
        self._row(f2, 0, "Language:", ttk.Combobox(f2, textvariable=self.v["lang"], values=list(LANGS), state="readonly"))
        self._row(f2, 1, "Voice:", ttk.Combobox(f2, textvariable=self.v["voice"], values=list(VOICES), state="readonly"))
        self._row(f2, 2, "Target length (minutes):", ttk.Spinbox(f2, from_=1, to=20, increment=0.5, textvariable=self.v["minutes"], width=8), 1)
        self._row(f2, 3, "Title (optional):", ttk.Entry(f2, textvariable=self.v["title"]))
        self._row(f2, 4, "Small label, e.g. CHAPTER 5:", ttk.Entry(f2, textvariable=self.v["kicker"]))
        self._row(f2, 5, "Focus, e.g. 'Chapter 5 only':", ttk.Entry(f2, textvariable=self.v["focus"]))
        self._row(f2, 6, "Closing disclaimer (optional):", ttk.Entry(f2, textvariable=self.v["disclaimer"]))
        r3 = ttk.Frame(f2); ttk.Checkbutton(r3, text="Burn captions into the video", variable=self.v["captions"]).pack(side="left")
        ttk.Label(r3, text="   Style: DCE-1 (locked)", style="Muted.TLabel").pack(side="left"); self._row(f2, 7, "", r3)
        r3b = ttk.Frame(f2)
        ttk.Checkbutton(r3b, text="🎓 Lecturer Mode — realistic character teaches beside the board/chart",
                        variable=self.v["lecturer"]).pack(side="left")
        self._row(f2, 8, "", r3b)
        self._row(f2, 9, "Lecturer style:", ttk.Combobox(f2, textvariable=self.v["lecturer_style"],
                                                         values=list(LECTURER_STYLES), state="readonly"))
        r3c = ttk.Frame(f2)
        ttk.Checkbutton(r3c, text="Lip sync (mouth movement) — his mouth follows the narration",
                        variable=self.v["lip_sync"]).pack(side="left")
        self._row(f2, 10, "", r3c)
        r3d = ttk.Frame(f2)
        ttk.Checkbutton(r3d, text="Channel intro — Kian welcomes viewers to Tenet Trading Academy",
                        variable=self.v["channel_intro"]).pack(side="left")
        self._row(f2, 11, "", r3d)

        f3 = self._card(root, "3 · Gemini")
        self._row(f3, 0, "API key:", ttk.Entry(f3, textvariable=self.v["key"], show="•"))
        key_note = ("Remember key (encrypted for your Windows account)"
                    if secrets_store.available() else
                    "Remember key (stored unencrypted in your user folder)")
        r4 = ttk.Frame(f3); ttk.Checkbutton(r4, text=key_note, variable=self.v["remember"]).pack(side="left")
        ttk.Button(r4, text="Advanced…", command=self._advanced).pack(side="right"); self._row(f3, 1, "", r4)

        f4 = self._card(root, "4 · Make")
        r5 = ttk.Frame(f4); ttk.Entry(r5, textvariable=self.v["out"]).pack(side="left", fill="x", expand=True)
        ttk.Button(r5, text="Browse…", command=self._pick_out).pack(side="left", padx=4)
        self._row(f4, 0, "Save videos in:", r5)
        bar = ttk.Frame(f4); bar.grid(row=1, column=0, columnspan=3, sticky="ew", padx=8, pady=6)
        self.b_script = ttk.Button(bar, text="1. Create script", command=self._create_script); self.b_script.pack(side="left")
        self.b_load = ttk.Button(bar, text="Load script", command=self._load_script); self.b_load.pack(side="left", padx=6)
        self.b_open_script = ttk.Button(bar, text="Edit script file", command=self._open_script, state="disabled"); self.b_open_script.pack(side="left", padx=6)
        self.b_make = ttk.Button(bar, text="2. Make video", command=self._make_video, state="disabled", style="Primary.TButton"); self.b_make.pack(side="left", padx=6)
        self.b_cancel = ttk.Button(bar, text="Cancel", command=lambda: self.cancel.set(), state="disabled"); self.b_cancel.pack(side="left", padx=6)
        self.b_folder = ttk.Button(bar, text="Open output folder", command=self._open_folder, state="disabled"); self.b_folder.pack(side="right")
        self.prog = ttk.Progressbar(f4, maximum=100); self.prog.grid(row=2, column=0, columnspan=3, sticky="ew", padx=8, pady=(4, 2))
        self.status = ttk.Label(f4, text="Ready.", style="Card.TLabel"); self.status.grid(row=3, column=0, columnspan=3, sticky="w", padx=8)
        self.log = scrolledtext.ScrolledText(root, height=11, wrap="word", state="disabled", bg="#0d1320", fg="#c7d2e0",
                                             insertbackground=INK, highlightthickness=1, highlightbackground=LINE)
        self.log.pack(fill="both", expand=True, padx=10, pady=6)

    # ---------- small helpers ----------
    def _pick_src(self):
        p = filedialog.askopenfilename(filetypes=[("Chapter / text", "*.pdf *.txt *.md"), ("All files", "*.*")])
        if p:
            self.v["src"].set(p)
            if not self.v["title"].get().strip():
                self.v["title"].set(self._pretty_name(p))
    def _pick_audio(self):
        p = filedialog.askopenfilename(filetypes=[("Audio", "*.mp3 *.wav *.m4a *.aac *.flac *.ogg"), ("All files", "*.*")])
        if p: self.v["audio"].set(p)
    def _pick_out(self):
        p = filedialog.askdirectory()
        if p: self.v["out"].set(p)
    @staticmethod
    def _pretty_name(path):
        name = os.path.splitext(os.path.basename(path))[0]
        return re.sub(r"[_-]+", " ", name).strip().title() or "Untitled video"
    def _say(self, m): self.q.put(("log", m))
    def _advanced(self):
        w = tk.Toplevel(self); w.title("Advanced"); w.geometry("620x300"); w.configure(bg=BG); w.columnconfigure(1, weight=1)
        vars_ = {k: tk.StringVar(value=getattr(self.S, k)) for k in ("text_model", "tts_model", "tts_voice", "tts_style", "kokoro_dir")}
        labels = {"text_model": "Gemini text model", "tts_model": "Gemini voice model", "tts_voice": "Voice name (e.g. Kore)", "tts_style": "Speaking style", "kokoro_dir": "Offline voice folder"}
        for i, k in enumerate(vars_):
            ttk.Label(w, text=labels[k]).grid(row=i, column=0, sticky="w", padx=8, pady=5)
            if k in ("text_model", "tts_model"):
                widget = ttk.Combobox(w, textvariable=vars_[k], values=TEXT_MODELS if k == "text_model" else TTS_MODELS)
            else: widget = ttk.Entry(w, textvariable=vars_[k])
            widget.grid(row=i, column=1, sticky="ew", padx=8)
        ttk.Label(w, text="Select a model or type a custom model ID. Availability depends on your project.").grid(row=6, column=0, columnspan=2, padx=8, pady=6)
        def ok():
            for k, v in vars_.items(): setattr(self.S, k, v.get().strip())
            self.S.save(); w.destroy()
        ttk.Button(w, text="Save", command=ok).grid(row=7, column=1, sticky="e", padx=8, pady=8)
    def _sync_settings(self):
        S = self.S; S.gemini_api_key = self.v["key"].get().strip(); S.remember_key = self.v["remember"].get(); S.output_dir = self.v["out"].get().strip()
        S.language = LANGS[self.v["lang"].get()]; S.tts_provider = VOICES[self.v["voice"].get()]; S.mode = MODES[self.v["mode"].get()]
        S.title = self.v["title"].get().strip(); S.kicker = self.v["kicker"].get().strip()
        S.focus = self.v["focus"].get().strip(); S.disclaimer = self.v["disclaimer"].get().strip()
        S.lecturer_default_applied = True; S.cinematic_default_applied = True
        S.lecturer_style = LECTURER_STYLES[self.v["lecturer_style"].get()]
        S.captions = bool(self.v["captions"].get()); S.lecturer_mode = bool(self.v["lecturer"].get()); S.lip_sync = bool(self.v["lip_sync"].get()); S.channel_intro = bool(self.v["channel_intro"].get()); S.preset = self.v["preset"].get()
        try: S.minutes = float(self.v["minutes"].get())
        except Exception: S.minutes = 5.0
        S.save()
    def _autosave_soon(self):
        self._draw_preview()
        if self._save_after: self.after_cancel(self._save_after)
        self._save_after = self.after(900, self._autosave)
    def _autosave(self):
        self._save_after = None
        try: self._sync_settings()
        except Exception: pass
    def _apply_preset(self):
        p = PRESETS.get(self.v["preset"].get())
        if not p: return
        self.v["minutes"].set(p["minutes"]); self.v["lang"].set(p["lang"]); self.v["voice"].set(p["voice"])
        self.v["captions"].set(p["captions"]); self.v["lecturer"].set(bool(p.get("lecturer", False))); self.v["lecturer_style"].set(_inv(LECTURER_STYLES, p.get("lecturer_style", "cinematic"), list(LECTURER_STYLES)[0])); self.v["lip_sync"].set(bool(p.get("lip_sync", True))); self.v["channel_intro"].set(bool(p.get("channel_intro", True)))
        if p["disclaimer"]: self.v["disclaimer"].set(p["disclaimer"])
        self._append(f"Preset applied: {self.v['preset'].get()}")
    def _busy(self, on, cancelable=False):
        self.busy = on
        for b in (self.b_script, self.b_load, self.b_make, self.b_open_script): b.config(state="disabled" if on else "normal")
        self.b_cancel.config(state="normal" if (on and cancelable) else "disabled")
        self.head_status.config(text="Working…" if on else "Ready", foreground=AMBER if on else ACCENT)
        if on: self._prog_t0 = time.time()
        if not on:
            self.b_make.config(state="normal" if self.script_path else "disabled")
            self.b_open_script.config(state="normal" if self.script_path else "disabled")
    def _folder(self, title=None, src=None):
        base = self.v["out"].get().strip() or self.S.output_dir
        name = pipeline.slug(title if title is not None else
                             (self.v["title"].get() or os.path.splitext(os.path.basename(self.v["src"].get() or "video"))[0]))
        return os.path.join(base, name)
    def _eta(self, frac):
        if not self._prog_t0 or frac <= 0.02 or frac >= 1: return ""
        elapsed = time.time() - self._prog_t0
        left = elapsed * (1 - frac) / frac
        return f"  ·  {int(elapsed // 60)}:{int(elapsed % 60):02d} elapsed, about {int(left // 60)}:{int(left % 60):02d} left"

    # ---------- preview / stats ----------
    def _sync_lec_btn(self):
        btn = getattr(self, "lec_btn", None)
        if btn is not None:
            btn.config(text=("🎓 Lecturer Mode: ON (Kian) — click to turn off"
                             if self.v["lecturer"].get() else
                             "🎓 Turn Lecturer Mode ON — see Kian"))
    def _toggle_lecturer(self):
        self.v["lecturer"].set(not self.v["lecturer"].get())
        self._append("🎓 Lecturer Mode " + ("ON — Kian teaches every scene." if self.v["lecturer"].get() else "OFF — classic DCE-1 look."))
        self._draw_preview()
    def _draw_preview(self):
        self._sync_lec_btn()
        c = getattr(self, "preview", None)
        if c is None: return
        c.delete("all"); w, h = 306, 172
        if self.v["lecturer"].get():
            try:
                import io as _io
                sc = dict(self._script or {})
                sc.setdefault("title", self.v["title"].get().strip() or "Your lecture")
                sc.setdefault("kicker", self.v["kicker"].get().strip() or "LECTURE")
                key = (LECTURER_STYLES[self.v["lecturer_style"].get()], sc.get("title"), sc.get("kicker"), len(sc.get("scenes") or []),
                       str((sc.get("scenes") or [{}])[0].get("chunks", [""]))[:60])
                if getattr(self, "_lec_preview_key", None) != key:
                    img = lecturer.preview_frame(sc, (w, h), style=LECTURER_STYLES[self.v["lecturer_style"].get()])
                    buf = _io.BytesIO(); img.save(buf, format="PPM")
                    self._lec_photo = tk.PhotoImage(data=buf.getvalue())
                    self._lec_preview_key = key
                c.create_image(0, 0, anchor="nw", image=self._lec_photo)
                c.create_text(w / 2, h - 11, text=(f"🎬 Kian · Cinematic Studio + intro" if LECTURER_STYLES[self.v["lecturer_style"].get()] == "cinematic" and self.v["channel_intro"].get()
                              else "🎬 Kian · Cinematic Studio preview" if LECTURER_STYLES[self.v["lecturer_style"].get()] == "cinematic"
                              else "🎓 Lecturer Mode preview (panel style)"),
                              fill="#ffffff", font=("Segoe UI", 8, "bold"))
                return
            except Exception:
                pass  # fall through to the plain title preview
        for i in range(24):  # soft vertical gradient
            shade = 5 + i
            c.create_rectangle(0, h * i / 24, w, h * (i + 1) / 24 + 1, fill=f"#{shade:02x}{shade + 3:02x}{shade + 9:02x}", outline="")
        c.create_rectangle(0, h - 3, w, h, fill=ACCENT, outline="")
        kicker = self.v["kicker"].get().strip() or "DARK CINEMATIC EXPLAINER"
        title = self.v["title"].get().strip() or (self._script or {}).get("title") or "Your video title"
        c.create_text(w / 2, 34, text=kicker.upper()[:42], fill=AMBER, font=("Segoe UI", 9, "bold"))
        words, lines, line = title.split(), [], ""
        for word in words:
            if len(line + " " + word) > 26 and line: lines.append(line); line = word
            else: line = (line + " " + word).strip()
        if line: lines.append(line)
        for i, ln in enumerate(lines[:3]):
            c.create_text(w / 2, 62 + i * 24, text=ln, fill=INK, font=("Segoe UI", 15, "bold"))
        sample = ""
        if self._script:
            try: sample = self._script["scenes"][0]["chunks"][0]
            except Exception: sample = ""
        if self.v["captions"].get():
            c.create_rectangle(18, h - 42, w - 18, h - 12, fill="#000000", outline="")
            c.create_text(w / 2, h - 27, text=(sample[:52] or "Captions appear here"), fill="#ffffff", font=("Segoe UI", 9))
        if not self.v["lecturer"].get():
            c.create_rectangle(8, 6, w - 8, 26, fill="#3a2a05", outline=AMBER)
            c.create_text(w / 2, 16, text="Lecturer Mode OFF — no character. Press 🎓 below Preview.",
                          fill=AMBER, font=("Segoe UI", 8, "bold"))
    def _show_script(self, sc, path=None):
        self._script = sc
        scenes = sc.get("scenes", [])
        chunks = [c for s in scenes for c in s.get("chunks", [])]
        words = sum(len(c.split()) for c in chunks)
        extra = ""
        if self.v["lecturer"].get() and scenes:
            try:
                plans = lecturer.plan_script(dict(sc), [dict(s) for s in scenes])
                extra = "\n🎓 " + ("intro → " if self.v["channel_intro"].get() else "") + " → ".join(p["template"] for p in plans)
            except Exception:
                extra = "\n🎓 Lecturer Mode on"
        self.stats.config(text=f"{sc.get('title', 'Script')}\n{len(scenes)} scenes · {len(chunks)} chunks · {words} words\n"
                               f"about {words / 150:.1f} min of speech" + extra
                               + (f"\n{os.path.basename(path)}" if path else ""))
        self._draw_preview()
    def _show_outputs(self, folder):
        found = {}
        try: names = os.listdir(folder)
        except Exception: names = []
        found["MP4 video"] = any(n.endswith(".mp4") for n in names)
        found["SRT captions"] = any(n.endswith(".srt") for n in names)
        found["Narration WAV"] = any(n.endswith("_narration.wav") for n in names)
        found["Script JSON"] = any(n.endswith(".json") for n in names)
        for name, lab in self.checks.items():
            lab.config(text=f"{'✓' if found[name] else '○'} {name}",
                       foreground=ACCENT if found[name] else MUTED)

    # ---------- queue ----------
    def _refresh_queue(self):
        self.queue_list.delete(0, "end")
        for j in self.store.jobs:
            self.queue_list.insert("end", j.label)
        counts = self.store.summary()
        self.queue_summary.config(text=" · ".join(f"{k}: {v}" for k, v in sorted(counts.items())) or "Queue is empty.")
    def _current_job(self):
        self._sync_settings()
        title = self.v["title"].get().strip() or self._pretty_name(self.v["src"].get() or "video")
        return Job(title=title, source_path=self.v["src"].get().strip(),
                   paste_text=self.paste.get("1.0", "end").strip(), audio_path=self.v["audio"].get().strip(),
                   mode=MODES[self.v["mode"].get()], language=self.S.language, voice=self.S.tts_provider,
                   minutes=self.S.minutes, kicker=self.v["kicker"].get().strip(), focus=self.v["focus"].get().strip(),
                   disclaimer=self.v["disclaimer"].get().strip(), captions=bool(self.v["captions"].get()),
                   lecturer_mode=bool(self.v["lecturer"].get()), lecturer_style=LECTURER_STYLES[self.v["lecturer_style"].get()], lip_sync=bool(self.v["lip_sync"].get()), channel_intro=bool(self.v["channel_intro"].get()),
                   output_dir=self._folder(title), script_path=self.script_path or "")
    def _add_to_queue(self):
        job = self._current_job()
        if not job.paste_text and not job.source_path and not job.script_path:
            messagebox.showwarning(APP_NAME, "Choose a chapter file, paste text, or load a script first."); return
        if job.mode == "audio" and not job.audio_path:
            messagebox.showwarning(APP_NAME, "Choose your audio file for own-audio mode."); return
        self.store.add(job); self._refresh_queue()
        self._append(f"Queued: {job.title}")
    def _add_chapters(self):
        paths = filedialog.askopenfilenames(title="Add chapter files to the queue",
                                            filetypes=[("Chapter / text", "*.pdf *.txt *.md"), ("All files", "*.*")])
        if not paths: return
        self._sync_settings()
        mode = MODES[self.v["mode"].get()]
        if mode == "audio": mode = "write"
        for p in paths:
            title = self._pretty_name(p)
            self.store.add(Job(title=title, source_path=p, mode=mode, language=self.S.language,
                               voice=self.S.tts_provider, minutes=self.S.minutes,
                               kicker=self.v["kicker"].get().strip(), focus=self.v["focus"].get().strip(),
                               disclaimer=self.v["disclaimer"].get().strip(),
                               captions=bool(self.v["captions"].get()), lecturer_mode=bool(self.v["lecturer"].get()), lecturer_style=LECTURER_STYLES[self.v["lecturer_style"].get()], lip_sync=bool(self.v["lip_sync"].get()), channel_intro=bool(self.v["channel_intro"].get()),
                               output_dir=os.path.join(self.v["out"].get().strip() or self.S.output_dir,
                                                       pipeline.slug(title))))
        self._refresh_queue(); self._append(f"Queued {len(paths)} chapter(s). Press 'Run queue'.")
    def _selected_job(self):
        sel = self.queue_list.curselection()
        return self.store.jobs[sel[0]] if sel and sel[0] < len(self.store.jobs) else None
    def _load_selected_job(self):
        j = self._selected_job()
        if not j: return
        self.v["title"].set(j.title); self.v["src"].set(j.source_path); self.v["audio"].set(j.audio_path)
        self.v["mode"].set(_inv(MODES, j.mode, list(MODES)[0])); self.v["lang"].set(_inv(LANGS, j.language, "English"))
        self.v["voice"].set(_inv(VOICES, j.voice, list(VOICES)[0])); self.v["minutes"].set(j.minutes)
        self.v["kicker"].set(j.kicker); self.v["focus"].set(j.focus); self.v["disclaimer"].set(j.disclaimer)
        self.v["captions"].set(j.captions); self.v["lecturer"].set(bool(getattr(j, 'lecturer_mode', False))); self.v["lecturer_style"].set(_inv(LECTURER_STYLES, getattr(j, 'lecturer_style', 'cinematic'), list(LECTURER_STYLES)[0])); self.v["lip_sync"].set(bool(getattr(j, 'lip_sync', True))); self.v["channel_intro"].set(bool(getattr(j, 'channel_intro', True)))
        self.paste.delete("1.0", "end")
        if j.paste_text: self.paste.insert("1.0", j.paste_text)
        if j.script_path and os.path.exists(j.script_path):
            self.script_path = j.script_path
            try:
                with open(j.script_path, encoding="utf-8") as f: self._show_script(json.load(f), j.script_path)
            except Exception: pass
        self._busy(self.busy); self._append(f"Loaded job: {j.title} ({j.status})")
    def _remove_selected(self):
        j = self._selected_job()
        if j and not self.busy:
            self.store.remove(j.id); self._refresh_queue()
    def _clear_done(self):
        if not self.busy:
            self.store.clear_done(); self._refresh_queue()
    def _retry_failed(self):
        if self.busy: return
        n = self.store.requeue_retryable(); self._refresh_queue()
        if n: self._append(f"Re-queued {n} job(s). Finished voice chunks will be reused.")
        self._run_queue()
    def _run_queue(self):
        if self.busy: return
        if not self.store.next_queued():
            self._append("Queue has nothing waiting. Add a job first."); return
        if not self.v["key"].get().strip():
            messagebox.showwarning(APP_NAME, "Please enter your Gemini API key. It designs the scenes."); return
        self._sync_settings(); self.cancel.clear(); self._busy(True, True)
        self.prog.config(mode="determinate", value=0)
        threading.Thread(target=self._queue_worker, daemon=True).start()
    def _queue_worker(self):
        try:
            while not self.cancel.is_set():
                job = self.store.next_queued()
                if not job: break
                self._run_job(job)
            self.q.put(("queue_done",))
        except Exception as e:
            self.q.put(("error", f"{type(e).__name__}: {e}", traceback.format_exc()))
    def _job_settings(self, job):
        import copy
        S = copy.copy(self.S)
        S.language, S.tts_provider, S.minutes = job.language, job.voice, job.minutes
        S.lecturer_mode = bool(getattr(job, 'lecturer_mode', False))
        S.lecturer_style = getattr(job, 'lecturer_style', 'cinematic')
        S.lip_sync = bool(getattr(job, 'lip_sync', True))
        S.channel_intro = bool(getattr(job, 'channel_intro', True))
        return S
    def _run_job(self, job):
        S = self._job_settings(job)
        try:
            if not (job.script_path and os.path.exists(job.script_path)):
                self.store.update(job, status="script", stage="Writing script", progress=0.0, error="")
                self.q.put(("job", job.id)); self._say(f"[{job.title}] Asking Gemini to write the script...")
                txt = job.paste_text or pipeline.extract_text(job.source_path)
                client = G.make_client(S.gemini_api_key)
                sc = G.create_script(client, S.text_model, txt, job.mode, job.minutes, job.language,
                                     job.title, job.kicker, job.focus, self._say)
                os.makedirs(job.output_dir, exist_ok=True)
                path = os.path.join(job.output_dir, "script.json")
                with open(path, "w", encoding="utf-8") as f: json.dump(sc, f, ensure_ascii=False, indent=2)
                self.store.update(job, script_path=path, status="ready")
            with open(job.script_path, encoding="utf-8") as f: sc = json.load(f)
            self.q.put(("script", job.script_path, sc))
            self.store.update(job, status="rendering", stage="Starting", progress=0.0, error="")
            self.q.put(("job", job.id))
            last = [0.0]
            def prog(frac, msg=""):
                self.q.put(("progress", frac, f"[{job.title}] {msg}"))
                if abs(frac - last[0]) >= 0.05 or frac >= 1:
                    last[0] = frac
                    self.store.update(job, stage=msg, progress=frac)
                    self.q.put(("job", job.id))
            res = pipeline.build_video(S, sc, job.output_dir, captions=job.captions, disclaimer=job.disclaimer,
                                       lecturer_mode=bool(getattr(job, 'lecturer_mode', False)), lecturer_style=getattr(job, 'lecturer_style', 'cinematic'),
                                       lip_sync=bool(getattr(job, 'lip_sync', True)),
                                       channel_intro=bool(getattr(job, 'channel_intro', True)),
                                       user_audio=job.audio_path if job.mode == "audio" else None,
                                       log=lambda m: self._say(f"[{job.title}] {m}"),
                                       progress=prog, cancel=self.cancel)
            self.store.update(job, status="done", stage="Finished", progress=1.0,
                              outputs={k: res[k] for k in ("mp4", "srt", "wav", "script")})
            self.q.put(("done", res)); self.q.put(("job", job.id))
        except InterruptedError:
            self.store.update(job, status="cancelled", error="Cancelled by user")
            self.q.put(("job", job.id)); self.q.put(("cancel",))
        except Exception as e:
            self.store.update(job, status="failed", error=f"{type(e).__name__}: {e}"[:300])
            self.q.put(("job", job.id))
            self.q.put(("error", f"[{job.title}] {type(e).__name__}: {e}", traceback.format_exc()))

    # ---------- single-video actions ----------
    def _create_script(self):
        mode = MODES[self.v["mode"].get()]; txt = self.paste.get("1.0", "end").strip()
        try:
            if not txt:
                if not self.v["src"].get(): messagebox.showwarning(APP_NAME, "Choose a chapter file or paste some text."); return
                txt = pipeline.extract_text(self.v["src"].get())
        except Exception as e: messagebox.showerror(APP_NAME, str(e)); return
        if mode == "audio" and not self.v["audio"].get(): messagebox.showwarning(APP_NAME, "Choose your audio file, and paste its exact transcript."); return
        if not self.v["key"].get().strip(): messagebox.showwarning(APP_NAME, "Please enter your Gemini API key. It designs the scenes."); return
        self._sync_settings(); self._busy(True); self.status.config(text="Asking Gemini to write the script...")
        self.prog.config(mode="indeterminate"); self.prog.start(12)
        title, kicker, focus, minutes, lang = self.v["title"].get().strip(), self.v["kicker"].get().strip(), self.v["focus"].get().strip(), self.S.minutes, self.S.language
        folder = self._folder()          # read window values here, never inside the worker thread
        def work():
            try:
                client = G.make_client(self.S.gemini_api_key)
                sc = G.create_script(client, self.S.text_model, txt, mode, minutes, lang, title, kicker, focus, self._say)
                os.makedirs(folder, exist_ok=True); path = os.path.join(folder, "script.json")
                with open(path, "w", encoding="utf-8") as f: json.dump(sc, f, ensure_ascii=False, indent=2)
                self.q.put(("script", path, sc))
            except Exception as e: self.q.put(("error", f"{type(e).__name__}: {e}", traceback.format_exc()))
        threading.Thread(target=work, daemon=True).start()
    def _open_script(self):
        if self.script_path:
            try: os.startfile(self.script_path)
            except AttributeError: subprocess.Popen(["xdg-open", self.script_path])
    def _load_script(self):
        path = filedialog.askopenfilename(title="Load an existing script", filetypes=[("JSON scripts", "*.json"), ("All files", "*.*")])
        if not path: return
        try:
            with open(path, "r", encoding="utf-8") as f: sc = json.load(f)
            if not isinstance(sc, dict) or not isinstance(sc.get("scenes"), list) or not sc["scenes"]:
                raise ValueError("This file does not contain any scenes.")
        except (OSError, ValueError) as e:
            messagebox.showerror(APP_NAME, f"Could not load the script:\n{e}"); return
        self.script_path = path; self._busy(False); self._show_script(sc, path)
        self._show_outputs(os.path.dirname(path))
        self._append(f"Script loaded: {path}")
        self.status.config(text="Script ready. Press 'Make video'.")
    def _make_video(self):
        if not self.script_path: return
        try:
            with open(self.script_path, "r", encoding="utf-8") as f: sc = json.load(f)       # re-read so your edits count
        except Exception as e: messagebox.showerror(APP_NAME, f"The script file could not be read (check the JSON):\n{e}"); return
        mode = MODES[self.v["mode"].get()]; self._sync_settings()
        if self.S.language == "my" and self.v["captions"].get() and not E.myanmar_font_available():
            if not messagebox.askyesno(APP_NAME, "No Myanmar font was found, so Burmese captions would show as boxes.\nContinue without captions?"): return
            self.v["captions"].set(False)
        if self.S.tts_provider == "gemini" and mode != "audio" and not self.S.gemini_api_key: messagebox.showwarning(APP_NAME, "Enter your Gemini API key."); return
        audio = self.v["audio"].get() if mode == "audio" else None; self._busy(True, True); self.cancel.clear()
        self.prog.config(mode="determinate", value=0)
        out = os.path.dirname(self.script_path); caps = self.v["captions"].get(); dis = self.v["disclaimer"].get().strip(); lec = bool(self.v["lecturer"].get()); lstyle = LECTURER_STYLES[self.v["lecturer_style"].get()]; lip = bool(self.v["lip_sync"].get()); intro = bool(self.v["channel_intro"].get())
        job = self._current_job(); job.script_path = self.script_path; job.output_dir = out
        job.status = "rendering"; job.stage = "Starting"
        self.store.add(job); self._current_job_id = job.id; self._refresh_queue()
        def prog(frac, msg=""):
            self.q.put(("progress", frac, msg))
            if abs(frac - job.progress) >= 0.05 or frac >= 1:
                self.store.update(job, stage=msg, progress=frac); self.q.put(("job", job.id))
        def work():
            try:
                res = pipeline.build_video(self.S, sc, out, captions=caps, disclaimer=dis, user_audio=audio, log=self._say,
                                           lecturer_mode=lec, lecturer_style=lstyle, lip_sync=lip, channel_intro=intro, progress=prog, cancel=self.cancel)
                self.store.update(job, status="done", stage="Finished", progress=1.0,
                                  outputs={k: res[k] for k in ("mp4", "srt", "wav", "script")})
                self.q.put(("job", job.id)); self.q.put(("done", res))
            except InterruptedError:
                self.store.update(job, status="cancelled", error="Cancelled by user")
                self.q.put(("job", job.id)); self.q.put(("cancel",))
            except Exception as e:
                self.store.update(job, status="failed", error=f"{type(e).__name__}: {e}"[:300])
                self.q.put(("job", job.id))
                self.q.put(("error", f"{type(e).__name__}: {e}", traceback.format_exc()))
        threading.Thread(target=work, daemon=True).start()
    def _open_folder(self):
        p = self.last_out or self.v["out"].get()
        try: os.startfile(p)
        except AttributeError: subprocess.Popen(["xdg-open", p])
    def _preview_voice(self):
        if self.busy: return
        self._sync_settings()
        text = "This is a preview of your narration voice."
        if self._script:
            try: text = self._script["scenes"][0]["chunks"][0]
            except Exception: pass
        if self.S.tts_provider == "gemini" and not self.S.gemini_api_key:
            messagebox.showwarning(APP_NAME, "Enter your Gemini API key, or choose the offline voice."); return
        self._busy(True); self.status.config(text="Preparing voice preview...")
        def work():
            try:
                import soundfile as sf
                from . import audio as A
                if self.S.tts_provider == "kokoro":
                    if self.S.language != "en": raise RuntimeError("The offline voice is English only.")
                    from .kokoro_tts import KokoroVoice
                    a = KokoroVoice(self.S.kokoro_dir, self._say).synth(text)
                else:
                    a = G.tts_gemini(G.make_client(self.S.gemini_api_key), self.S.tts_model,
                                     self.S.tts_voice, self.S.tts_style, text, self._say)
                path = os.path.join(config_dir(), "voice_preview.wav"); sf.write(path, a, A.SR)
                self.q.put(("preview", path))
            except Exception as e: self.q.put(("error", f"{type(e).__name__}: {e}", traceback.format_exc()))
        threading.Thread(target=work, daemon=True).start()

    # ---------- thread -> window messages ----------
    def _append(self, m):
        self.log.config(state="normal"); self.log.insert("end", m + "\n"); self.log.see("end"); self.log.config(state="disabled")
    def _queue_active(self):
        return any(j.status in ("queued", "script", "rendering") for j in self.store.jobs)
    def _pump(self):
        try:
            while True:
                m = self.q.get_nowait(); k = m[0]
                if k == "log": self._append(m[1])
                elif k == "job": self._refresh_queue()
                elif k == "progress":
                    self.prog.config(mode="determinate", value=m[1] * 100)
                    self.status.config(text=m[2] + self._eta(m[1]))
                elif k == "script":
                    self.prog.stop(); self.prog.config(mode="determinate", value=0); self.script_path = m[1]; sc = m[2]
                    if not self._queue_active(): self._busy(False)
                    self._show_script(sc, m[1]); self._show_outputs(os.path.dirname(m[1]))
                    words = sum(len(c.split()) for s in sc["scenes"] for c in s["chunks"])
                    self._append(f"Script saved: {m[1]}\n  {len(sc['scenes'])} scenes, {words} words (about {words / 150:.1f} min of speech). Edit the file if you like, then press 'Make video'.")
                    self.status.config(text="Script ready. Review it, then press 'Make video'.")
                elif k == "done":
                    r = m[1]; self.last_out = os.path.dirname(r["mp4"]); self.b_folder.config(state="normal")
                    self._show_outputs(self.last_out)
                    if not self._queue_active(): self._busy(False)
                    self.status.config(text=f"Finished: {os.path.basename(r['mp4'])}" + ("" if r["ok"] else "  (check failed - see log)"))
                    self._append("Files: " + ", ".join(os.path.basename(r[x]) for x in ("mp4", "srt", "wav", "script")))
                elif k == "queue_done":
                    self._busy(False); self._refresh_queue(); self.status.config(text="Queue finished.")
                elif k == "preview":
                    self._busy(False); self.status.config(text="Playing voice preview...")
                    try: os.startfile(m[1])
                    except AttributeError: subprocess.Popen(["xdg-open", m[1]])
                elif k == "cancel":
                    if not self._queue_active(): self._busy(False)
                    self.status.config(text="Cancelled. Press 'Retry failed / resume' to continue later."); self.prog.config(value=0)
                elif k == "error":
                    self.prog.stop(); self.prog.config(mode="determinate", value=0)
                    if not self._queue_active(): self._busy(False)
                    self.status.config(text="Something went wrong. See the log; the job can be retried from the queue.")
                    self._append("ERROR: " + m[1])
                    try:
                        with open(os.path.join(config_dir(), "last_error.log"), "w", encoding="utf-8") as f: f.write(m[2])
                    except Exception: pass
                    messagebox.showerror(APP_NAME, m[1] + "\n\n(Details: " + os.path.join(config_dir(), "last_error.log") + ")")
        except queue.Empty: pass
        self.after(120, self._pump)

def main():
    App().mainloop()
