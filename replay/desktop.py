"""Native Replay desktop. All disk work runs in a worker, UI changes stay on the main thread."""

import json
import threading
import tkinter as tk
from pathlib import Path
from queue import Empty, Queue
from tkinter import filedialog, messagebox, ttk

from . import APP_NAME, preferences
from .__main__ import sample
from .conflicts import MODELS
from .dashboard import dashboard
from .discovery import protected, scan_all
from .engine import diff_text, plan
from .inventory import defaults
from .monitor import Monitor
from .palette import colors as palette
from .palette import set_theme
from .repair import repair_plan
from .storage import apply, history, restore_plan
from .ui import (
    Button,
    face,
    fit,
    icon,
    label,
    line,
    rounded,
    theme,
)
from .views import FilePicker, Metric, Results, Switch


class App:
    def __init__(self, root, *, welcome=False):
        self.win = root
        self.settings = preferences.read()
        self.tour = None
        self.shelf = None
        self.tried = set()
        self.welcome = False
        self.first_run = not preferences.SETTINGS.exists()
        self.dirty = set()
        set_theme(self.settings["dark"])
        self.monitor = Monitor(self)
        theme(root)
        root.title(APP_NAME)
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w, h = min(1280, sw - 44), min(800, sh - 76)
        root.geometry(f"{w}x{h}+{(sw - w) // 2}+{max(0, (sh - h - 44) // 2)}")
        root.minsize(980, 640)
        root.configure(bg=palette.BG)
        self.job = None
        self.benchmarks = {}
        self.replay_selection = None
        self.busy = False
        self.demo = True
        self.paths = {}
        self.removed = set()
        self.accepted = set()
        self.repair_mode = None
        self.restore_id = None
        self.snapshots = []
        self.tab = "Links"
        self.ai = tk.BooleanVar(value=(MODELS / "model_quint8_avx2.onnx").exists())
        self.query = tk.StringVar()
        self.queue = Queue()
        self.local = defaults()
        self.tabs = ("Links", "Changes", "Impact", "Review", "Skills", "History")
        self.raw = ""
        self.visible = []
        self.build_workspace()
        root.bind("<F1>", lambda _: self.quick_tour())
        root.bind("<Control-k>", lambda e: self.tools())
        root.bind(
            "<Control-f>",
            lambda e: (
                self.shelf.search.focus_set()
                if self.shelf
                else self.focus_search(e)
                if not self.tour
                else None
            ),
        )
        root.bind(
            "<Control-r>",
            lambda e: (
                self.shelf.rescan()
                if self.shelf
                else None
                if self.busy or self.tour
                else self.scan()
            ),
        )
        root.bind(
            "<Escape>",
            lambda _: (
                self.shelf.escape()
                if self.shelf
                else self.tour.close()
                if self.tour
                else self.query.set("")
            ),
        )
        root.bind("<Alt-Left>", lambda _: self.tour.back() if self.tour else None)
        self.query.trace_add("write", lambda *_: self.render())
        self.win.protocol("WM_DELETE_WINDOW", self.request_close)
        if welcome:
            self.open_library()
        else:
            self.open_demo()

    def open_library(self):
        from .shelf import Shelf

        if self.busy or self.shelf:
            return
        if self.tour:
            self.tour.close()
        from .library import roots

        paths = (
            [self.job.current.root]
            if self.job and not self.demo and self.job.current.root not in roots()
            else None
        )
        self.shelf = Shelf(self, paths)
        return self.shelf

    def build_workspace(self):
        self.workspace = tk.Frame(self.win, bg=palette.BG)
        self.workspace.pack(fill="both", expand=True)
        self.build_sidebar(self.workspace)
        self.build_main(self.workspace)

    def request_close(self):
        if self.dirty and not messagebox.askyesno(
            "Unsaved tasks",
            "Your edited task lists will be lost. Close without saving?\n\nChoose No to return and use Save JSON in Replay lab.",
            parent=self.win,
            default="no",
        ):
            return
        self.win.destroy()

    def quick_tour(self, first_run=False):
        from .tour import Tour

        if self.shelf:
            self.shelf.close()
            if not self.job:
                self.welcome = True
                self.open_demo()
                return

        if self.tour:
            self.tour.show(0)
        elif not self.busy:
            self.tour = Tour(self, first_run)
        return self.tour

    def tools(self):
        from .studio import commands

        if self.shelf:
            self.shelf.search.focus_set()
            return

        if not self.busy:
            if self.tour:
                self.tour.close()
            return commands(self)

    def change_theme(self):
        if self.busy:
            return
        data = dict(self.settings, dark=not self.settings["dark"])
        try:
            preferences.save(data)
        except (ValueError, OSError) as exc:
            messagebox.showerror("Preferences", str(exc))
            return
        self.settings = data
        set_theme(data["dark"])
        index = self.tree.index
        for child in self.win.winfo_children():
            child.destroy()
        theme(self.win)
        self.win.configure(bg=palette.BG)
        self.build_workspace()
        for k, b in self.path_btn.items():
            val = self.paths.get(k)
            b.config(
                text=(val if self.demo else Path(val).name or val) if val else "",
                sample=self.demo,
            )
        if self.job:
            self.loaded((self.job, self.snapshots))
            self.tree.select(index)
        else:
            self.open_demo()
        self.win.event_generate(
            "<Configure>", width=self.win.winfo_width(), height=self.win.winfo_height()
        )

    def build_sidebar(self, root):
        aside = tk.Frame(root, width=232, bg=palette.WHITE)
        aside.pack(side="left", fill="y")
        aside.pack_propagate(False)
        line(root, True).pack(side="left", fill="y")
        side = self.side = tk.Frame(aside, bg=palette.WHITE)
        side.pack(fill="both", expand=True, padx=15, pady=18)
        logo = tk.Frame(side, bg=palette.WHITE)
        logo.pack(fill="x", padx=5, pady=(4, 9))
        label(logo, "", image=icon(root, "brand", 36)).pack(side="left", padx=(0, 8))
        label(logo, "SkillHub", 20, palette.INK, True).pack(side="left")
        label(logo, " Replay", 20, palette.ACCENT, True).pack(side="left")
        top = tk.Frame(side, bg=palette.WHITE)
        top.pack(fill="x", pady=(0, 4))
        Button(top, "Library", self.open_library, "overview", "quiet", 94, 25, size=12).pack(
            side="left"
        )
        Button(top, "Tools   Ctrl K", self.tools, "", "tinted", 98, 25, size=12).pack(
            side="right"
        )
        self.nav = {}
        for key, name, glyph in [
            ("Links", "Changes & links", "changes"),
            ("Replay", "Replay lab", "spark"),
            ("Skills", "Skills", "skills"),
            ("Review", "Review", "review"),
            ("History", "History", "history"),
            ("Map", "Dependency map", "map"),
        ]:
            b = Button(
                side,
                name,
                self.graph
                if key == "Map"
                else self.lab
                if key == "Replay"
                else lambda k=key: self.select(k),
                glyph,
                "nav",
                198,
                32,
            )
            b.pack(fill="x", pady=1)
            self.nav[key] = b
        line(side).pack(fill="x", padx=8, pady=11)
        label(side, "FOLDERS", 11, palette.MUTED, True).pack(fill="x", padx=12, pady=(0, 5))
        self.path_btn = {}
        for key, name in [
            ("root", "Installed skills"),
            ("source", "Incoming skills"),
            ("baseline", "Trusted baseline"),
        ]:
            b = FilePicker(
                side,
                name,
                lambda k=key: self.pick(k),
                None if key == "root" else lambda k=key: self.pick(k, True),
            )
            b.pack(fill="x")
            self.path_btn[key] = b
        self.utilities = tk.Frame(side, bg=palette.WHITE)
        self.utilities.pack(fill="x", pady=(4, 0))
        self.open_sample = Button(
            self.utilities, "Sample", self.open_demo, "overview", "quiet", 101, 29, size=13
        )
        actions = tk.Frame(side, bg=palette.WHITE)
        actions.pack(side="bottom", fill="x")
        line(actions).pack(fill="x", padx=6, pady=(1, 9))
        self.toggle = Switch(actions, self.ai, self.scan)
        self.toggle.pack(fill="x")
        self.model_label = label(actions, "", 12, palette.MUTED, wraplength=190, justify="left")
        self.model_label.bind("<Button-1>", lambda _: self.model_info())
        self.model_label.config(cursor="hand2")
        self.model_label.pack(fill="x", padx=(10, 0), pady=(2, 9))
        Button(actions, "Scan all folders", self.system_scan, "scan", "plain", 196, 38).pack(
            fill="x"
        )
        self.reset_btn = Button(
            self.utilities, "Reset", self.reset, "undo", "quiet", 91, 29, size=13
        )

    def build_main(self, root):
        main = tk.Frame(root, bg=palette.BG)
        main.pack(fill="both", expand=True, padx=29, pady=(23, 12))
        head = tk.Frame(main, bg=palette.BG)
        head.pack(fill="x")
        self.title = label(head, "Change preview", 25, palette.INK, True)
        self.title.pack(side="left")
        self.actions = tk.Frame(head, bg=palette.BG)
        self.actions.pack(side="right", pady=(2, 0))
        self.apply_btn = Button(
            self.actions,
            "Apply plan",
            self.commit,
            "check",
            "primary",
            height=38,
            state="disabled",
        )
        self.export_btn = Button(self.actions, "Export JSON", self.export, "download")
        self.repair_btn = Button(self.actions, "Repair", self.repair, "plus", "primary")
        self.undo_btn = Button(self.actions, "Undo", self.undo, "undo")
        self.refresh_btn = Button(self.actions, "Rescan", self.scan, "refresh")
        self.task_btn = Button(self.actions, "Test a task", self.lab, "spark", "primary")
        self.quick_btn = Button(self.actions, "My skills", self.quick, "folder", "plain")
        self.subtitle = label(main, "Opening sample…", 14, palette.MUTED)
        self.subtitle.pack(fill="x", pady=(4, 9))
        cards = tk.Frame(main, bg=palette.BG, height=99)
        cards.pack(fill="x")
        self.cards = []
        for i, (caption, glyph, col, pale, tab) in enumerate(
            [
                ("Health score", "health", palette.GREEN, palette.MINT, None),
                ("Projected skills", "cube", palette.ACCENT, palette.TINT, "Skills"),
                ("Folder changes", "changes", palette.BLUE, palette.SKY, "Changes"),
                ("Needs review", "review", palette.AMBER, palette.PEACH, "Review"),
            ]
        ):
            cards.columnconfigure(i, weight=1, uniform="card")
            self.cards.append(
                Metric(
                    cards,
                    caption,
                    glyph,
                    col,
                    pale,
                    self.health if not tab else lambda t=tab: self.select(t),
                    i,
                )
            )
        foot = tk.Frame(main, bg=palette.BG)
        foot.pack(side="bottom", fill="x", pady=(9, 0))
        self.status = label(foot, "Reading local files…", 12, palette.MUTED)
        self.status.pack(side="left")
        self.footnote = label(foot, "", 12, palette.MUTED)
        self.footnote.pack(side="right")
        self.split = tk.PanedWindow(
            main,
            orient="vertical",
            sashwidth=14,
            sashrelief="flat",
            bg=palette.BG,
            bd=0,
            showhandle=False,
        )
        self.split.pack(fill="both", expand=True, pady=(17, 0))
        self.table, main_table = rounded(self.split)
        self.details, details = rounded(self.split)
        self.split.add(self.table, minsize=159, stretch="always")
        self.split.add(self.details, minsize=110, height=193, stretch="never")
        toolbar = tk.Frame(main_table, bg=palette.WHITE, height=61)
        toolbar.pack(fill="x", padx=18)
        toolbar.pack_propagate(False)
        self.tab_labels = {}
        self.tab_line = {}
        self.section = label(toolbar, "", 17, palette.INK, True)
        for t in self.tabs[:3]:
            holder = tk.Frame(toolbar, bg=palette.WHITE, cursor="hand2")
            tag = label(holder, t, 14, palette.MUTED, True, cursor="hand2")
            tag.pack(padx=5, pady=(18, 16))
            rule = tk.Frame(holder, bg=palette.WHITE, height=3)
            rule.pack(side="bottom", fill="x")
            self.tab_labels[t] = tag
            self.tab_line[t] = rule
            for obj in [holder, tag, rule]:
                obj.bind("<Button-1>", lambda e, k=t: self.select(k))
        for n, t in enumerate(self.tabs):
            self.win.bind(
                f"<Control-Key-{n + 1}>",
                lambda e, k=t: self.select(k) if not self.tour and not self.shelf else None,
            )
        box, field = rounded(toolbar, r=8, px=9, py=6)
        box.pack(side="right", pady=11)
        label(field, "", image=icon(root, "search", 17, palette.FAINT)).pack(
            side="left", padx=(1, 6)
        )
        self.search = tk.Entry(
            field,
            textvariable=self.query,
            bg=palette.WHITE,
            fg=palette.INK,
            font=face(13),
            relief="flat",
            bd=0,
            width=18,
            insertbackground=palette.ACCENT,
        )
        self.search.pack(side="left")
        self.hint = label(field, "Filter results", 13, palette.MUTED, cursor="xterm")
        self.hint.bind("<Button-1>", self.focus_search)
        self.search.bind("<FocusIn>", lambda e: self.hint.place_forget())
        self.search.bind("<FocusOut>", lambda _: self.search_hint())
        self.search.bind("<Return>", lambda _: self.tree.body.focus_set())
        self.clear = label(
            field, "", image=icon(root, "close", 15, palette.MUTED), cursor="hand2"
        )
        self.clear.pack(side="left", padx=(5, 0))
        self.clear.bind("<Button-1>", lambda _: self.query.set(""))
        line(main_table).pack(fill="x")
        self.tree = Results(main_table, self.detail)
        self.tree.pack(fill="both", expand=True, pady=(0, 9))
        band = tk.Frame(details, bg=palette.WHITE)
        band.pack(fill="x", padx=19, pady=(11, 7))
        self.heading = label(band, "Details", 16, palette.INK, True)
        self.heading.pack(side="left")
        self.more = Button(
            band, "Full details", self.show_details, "details", "quiet", height=31, size=13
        )
        self.more.pack(side="right")
        self.act = Button(band, "", self.action, kind="tinted", height=31, size=13)
        self.text = tk.Text(
            details,
            wrap="word",
            bg=palette.WHITE,
            fg=palette.MID,
            bd=0,
            highlightthickness=0,
            font=face(14),
            height=3,
            width=12,
            spacing1=2,
            spacing3=3,
            padx=0,
            pady=0,
            selectbackground=palette.TINT,
            selectforeground=palette.INK,
        )
        self.scroll = ttk.Scrollbar(details, command=self.text.yview)
        self.text.configure(yscrollcommand=self.text_scroll)
        self.text.pack(fill="both", expand=True, padx=(20, 16), pady=(0, 13))
        for tag, fg, style in [
            ("muted", palette.MUTED, face(13)),
            ("em", palette.INK, face(14, True)),
            ("code", palette.MID, face(13, mono=True)),
            ("ok", palette.GREEN, face(13, True)),
            ("warn", palette.AMBER, face(13, True)),
            ("danger", palette.RED, face(13, True)),
            ("path", palette.DEEP, face(13, mono=True)),
        ]:
            self.text.tag_configure(tag, foreground=fg, font=style)
        self.text.tag_configure(
            "cut", foreground=palette.RED, background=palette.ROSE, font=face(13, mono=True)
        )
        self.text.tag_configure(
            "added", foreground=palette.GREEN, background=palette.MINT, font=face(13, mono=True)
        )
        self.text.tag_configure("spacing", spacing1=6)
        self.win.bind("<Configure>", self.resize)
        self.dimensions = None

    def resize(self, e):
        if e.widget != self.win or self.dimensions == (e.width, e.height):
            return
        self.dimensions = e.width, e.height
        compact = e.height < 725
        self.side.pack_configure(pady=10 if compact else 18)
        for btn in self.path_btn.values():
            btn.configure(height=47 if compact else 54)
        self.export_btn.config(text="Export" if e.width < 1100 else "Export JSON")
        self.split.paneconfigure(self.details, height=149 if compact else 182)
        for card in self.cards:
            card.configure(height=69 if compact else 86)
        self.search.config(width=13 if e.width < 1100 else 18)
        self.sync_subtitle()

    def sync_subtitle(self):
        if not self.job:
            return
        r = self.job.report
        mode = "Sample workspace   /   Read only" if self.demo else str(self.job.current.root)
        if not self.demo and protected(self.job.current.root):
            mode = "Managed   /   Read only    ·    " + mode
        caption = f"{mode}     ·     {r['installed']} installed"
        if self.replay_selection:
            caption = f"Selected update   /   {len(self.replay_selection)} selected   ·   Reset to clear     ·     {mode}"
        if self.repair_mode:
            s = r["repair_summary"]
            caption = f"Health  {s['before']} → {s['after']}   ·   {len(s['added'])} additions   ·   {len(s['unavailable'])} unavailable   ·   {s['source']}"
        self.subtitle.config(
            text=fit(self.win, caption, face(14), max(635, self.win.winfo_width() - 300))
        )

    def text_scroll(self, first, last):
        if float(first) > 0 or float(last) < 1:
            if not self.scroll.winfo_manager():
                self.scroll.pack(
                    side="right", fill="y", padx=(0, 6), pady=(0, 14), before=self.text
                )
        else:
            self.scroll.pack_forget()
        self.scroll.set(first, last)

    def focus_search(self, event=None):
        self.hint.place_forget()
        self.search.focus_set()
        self.search.selection_range(0, "end")
        return "break"

    def search_hint(self):
        if not self.query.get() and self.win.focus_get() != self.search:
            self.hint.place(in_=self.search, x=0, y=0, relheight=1)
            self.hint.lift()
        else:
            self.hint.place_forget()
        self.clear.config(
            image=icon(
                self.win, "close", 15, palette.MUTED if self.query.get() else palette.WHITE
            )
        )

    def show_details(self):
        if not self.raw:
            return
        self.popup(self.heading["text"], self.raw)

    def model_info(self):
        if self.job:
            a = self.job.report["analysis"]
            self.popup(
                "Local analysis",
                f"{a['engine']}\n\n{a['directives']} instructions\n{a['model_pairs']} pairs scored by AI\n{a['grouped_repeats']} repeated pairs grouped\n{a['unchecked']} pairs need AI\n\n{a['warning']}",
            )

    def health(self):
        if not self.job:
            return
        r = self.job.report
        scores = r["health"]
        desc = [
            f"−{v['points']}     {v['reason']}    /    {v['target']}"
            for v in scores["deductions"]
        ]
        body = ("\n".join(desc) or "No deductions.") + "\n\n" + scores["scope"]
        files = r["resources"]
        if files["checked"] or files["patterns"] or files["shared"]:
            body += (
                f"\n\nSupporting files · {files['checked']} exact paths, {len(files['patterns'])} patterns, "
                f"{len(files['shared'])} shared, {len(files['findings'])} to review. These do not affect the score."
            )
        if r["skipped"]:
            body += f"\n\nExcluded entries ({len(r['skipped'])})\n" + "\n".join(
                f"{s['path']}   /   {s['reason']}" for s in r["skipped"]
            )
        self.popup("Health score", body)

    def popup(self, heading, body):
        win = tk.Toplevel(self.win)
        win.title(APP_NAME)
        win.geometry("780x395")
        win.minsize(520, 270)
        win.config(bg=palette.BG)
        win.transient(self.win)
        win.bind("<Escape>", lambda _: win.destroy())
        head = tk.Frame(win, bg=palette.BG)
        head.pack(fill="x", padx=22, pady=17)
        label(head, heading, 19, palette.INK, True).pack(side="left")

        def copy():
            self.win.clipboard_clear()
            self.win.clipboard_append(body)
            copy_btn.config(text="Copied")

        copy_btn = Button(head, "Copy", copy, "copy", height=34)
        copy_btn.pack(side="right")
        outer, area = rounded(win, px=15, py=14)
        outer.pack(fill="both", expand=True, padx=22, pady=(0, 22))
        view = tk.Text(
            area,
            bg=palette.WHITE,
            fg=palette.MID,
            font=face(14, mono=True),
            wrap="word",
            padx=3,
            spacing3=6,
            bd=0,
            highlightthickness=0,
        )
        sb = ttk.Scrollbar(area, command=view.yview)
        sb.pack(side="right", fill="y")
        view.config(yscrollcommand=sb.set)
        view.pack(fill="both", expand=True)
        view.insert("end", body)
        view.config(state="disabled")
        return win

    def lab(self):
        if self.job and not self.busy:
            from .lab import Lab

            if self.tour:
                self.tour.close()
            return Lab(self)

    def graph(self):
        if not self.job or self.busy:
            return
        from .graph import explore

        return explore(self.win, self.job)

    def open_demo(self):
        if self.busy:
            return
        self.demo = True
        self.paths = {
            "root": "Sample collection",
            "source": "Sharing tools",
            "baseline": "Original collection",
        }
        self.reset(keep=True)

    def system_scan(self):
        if self.busy:
            return
        ai = self.ai.get()
        self.status.config(text="Checking local collections and cached plugins…")

        def done(data):
            if self.job:
                self.loaded((self.job, self.snapshots))
            dashboard(self.win, data, self.open_root)

        self.run(lambda: scan_all(ai), done)

    def open_root(self, path):
        if self.busy:
            return
        if self.tour:
            self.tour.close()
        self.demo = False
        self.paths = {"root": path}
        self.reset()

    def repair(self):
        if not self.job or self.busy or self.demo or protected(self.job.current.root):
            return
        rows = self.job.report["repairs"]
        if not rows:
            return
        names = ", ".join(x["target"] for x in rows)
        pinned = [x for x in rows if x["source"]]
        mode = None
        if pinned:
            ans = messagebox.askyesnocancel(
                "Find missing skills",
                f"Missing: {names}\n\nYes — download the pinned {pinned[0]['source']} archive from GitHub and verify its files locally.\nNo — choose a local folder.\n\nPreview includes available dependencies. No installed folders will be replaced.",
            )
            if ans is None:
                return
            if ans:
                mode = {"fetch": True}
        if mode is None:
            folder = filedialog.askdirectory(
                title="Select a trusted local skill collection", mustexist=True
            )
            if not folder:
                return
            mode = {"source": folder}
        self.replay_selection = None
        self.repair_mode = mode
        self.select("Changes")
        self.scan()

    def undo(self):
        if self.busy or self.demo or not self.job:
            return
        m = next((m for m in self.snapshots if m["action"] != "incomplete"), None)
        if not m:
            return
        self.replay_selection = None
        self.restore_id = m["id"]
        self.repair_mode = None
        self.paths = {"root": self.paths["root"]}
        self.accepted.clear()
        self.removed.clear()
        self.select("Changes")
        self.scan()

    def quick(self):
        if self.busy:
            return
        if not self.local or not Path(self.local[0]).is_dir():
            self.pick("root")
            return
        self.open_root(self.local[0])

    def reset(self, keep=False):
        if self.busy:
            return
        self.replay_selection = None
        self.repair_mode = None
        self.restore_id = None
        self.removed.clear()
        self.accepted.clear()
        if not self.demo and not keep:
            self.paths = {"root": self.paths["root"]}
        self.select(
            "Links" if self.demo else "Changes" if self.paths.get("source") else "Skills"
        )
        self.scan()

    def pick(self, k, clear=False):
        if self.busy:
            return
        if self.demo and clear:
            return
        if k == "root" or self.demo:
            path = filedialog.askdirectory(
                parent=self.win,
                title="Choose the parent folder containing your skills",
                mustexist=True,
            )
            if path:
                if (Path(path) / "SKILL.md").is_file():
                    messagebox.showinfo(
                        "Choose the parent folder",
                        "This is a single skill. Choose the folder one level above it.",
                        parent=self.win,
                    )
                    return
                self.open_root(path)
            return
        if not clear:
            path = filedialog.askdirectory(
                parent=self.win, title="Choose " + k + " folder", mustexist=True
            )
            if not path:
                return
        if clear:
            self.paths.pop(k, None)
        else:
            self.paths[k] = path
        self.reset(keep=True)

    def run(self, fn, done):
        self.busy = True
        self.apply_btn.config(state="disabled")
        self.footnote.config(text="Working…", fg=palette.ACCENT)
        self.win.config(cursor="watch")
        self.win.protocol(
            "WM_DELETE_WINDOW",
            lambda: self.status.config(text="Please wait for the current operation to finish."),
        )

        def worker():
            try:
                self.queue.put((True, fn()))
            except Exception as exc:
                self.queue.put((False, str(exc)))

        threading.Thread(target=worker, daemon=False).start()

        def poll():
            try:
                ok, val = self.queue.get_nowait()
            except Empty:
                self.win.after(50, poll)
                return
            self.win.config(cursor="")
            self.win.protocol("WM_DELETE_WINDOW", self.request_close)
            self.busy = False
            if ok:
                done(val)
            else:
                self.job = None
                self.repair_mode = None
                self.restore_id = None
                self.repair_btn.pack_forget()
                self.undo_btn.pack_forget()
                self.render()
                self.status.config(text="Operation stopped. Check your folders, then rescan.")
                self.subtitle.config(text="No current preview")
                self.footnote.config(text="Scan stopped", fg=palette.RED)
                for card in self.cards:
                    card.config(text="–")
                messagebox.showerror("Replay", val)

        self.win.after(40, poll)

    def scan(self):
        if self.busy:
            self.win.after(250, self.scan)
            return
        for k, b in self.path_btn.items():
            val = self.paths.get(k)
            short = (val if self.demo else Path(val).name or val) if val else "+  Choose folder"
            b.config(text=short if val else "", sample=self.demo)
        self.status.config(text="Reading local files…")
        ai = self.ai.get()

        def load():
            if self.demo:
                return sample(ai), []
            root = self.paths["root"]
            if self.repair_mode:
                return repair_plan(root, ai=ai, **self.repair_mode), history(root)
            job = (
                restore_plan(root, self.restore_id, ai)
                if self.restore_id
                else plan(
                    **self.paths,
                    only=self.replay_selection or (),
                    remove=sorted(self.removed),
                    accepted=self.accepted,
                    ai=ai,
                )
            )
            return job, history(root)

        self.run(load, self.loaded)

    def loaded(self, pair):
        if not self.job or self.job.current.root != pair[0].current.root:
            if self.monitor.active:
                self.monitor.toggle()
            self.monitor.last = []
        self.job, self.snapshots = pair
        r = self.job.report
        a = r["analysis"]
        self.title.config(
            text="Restore preview"
            if self.restore_id
            else "Change preview"
            if r["changes"]
            else "Collection audit"
        )
        self.model_label.config(
            text=("Model unavailable · Rules only" if a["warning"] else "")
            or f"{a['engine']}  ·  {a['compared']} pair{'s' if a['compared'] != 1 else ''}"
            + ("  ·  limited" if a["truncated"] else "")
            + (f"  ·  {a['unchecked']} need AI" if a["unchecked"] else "")
        )
        count = len(r["issues"]) + len(a["findings"]) + len(r["blocked"])
        for card, num in zip(
            self.cards,
            [
                r["health"]["score"] if r["health"]["score"] is not None else "–",
                r["projected"],
                len(r["changes"]),
                count,
            ],
            strict=False,
        ):
            card.config(text=str(num))
        readonly = self.demo or protected(self.job.current.root)
        allow = not (readonly or r["blocked"] or not r["changes"])
        for widget in self.actions.winfo_children():
            widget.pack_forget()
        self.open_sample.pack_forget()
        self.reset_btn.pack_forget()
        if self.demo:
            self.quick_btn.config(text="My skills" if self.local else "Choose folder")
            self.quick_btn.pack(side="right", padx=(8, 0))
        elif allow or (not readonly and r["changes"]):
            self.apply_btn.pack(side="right", padx=(8, 0))
        if not self.demo:
            self.open_sample.pack(side="left")
            if (
                self.restore_id
                or self.repair_mode
                or self.removed
                or self.paths.get("source")
                or self.paths.get("baseline")
            ):
                self.reset_btn.pack(side="right")
        if (
            not readonly
            and not self.restore_id
            and not self.repair_mode
            and not self.removed
            and not self.paths.get("source")
        ):
            if r["repairs"]:
                self.repair_btn.pack(side="right", padx=6)
            if any(m["action"] != "incomplete" for m in self.snapshots):
                self.undo_btn.pack(side="right", padx=2)
        if self.demo or not r["changes"]:
            self.task_btn.pack(side="right", padx=(8, 0))
        else:
            self.export_btn.pack(side="right", padx=(8, 0))
        self.refresh_btn.pack(side="right")
        if self.repair_mode:
            self.title.config(text="Repair preview")
        self.cards[1].title = "Projected skills" if r["changes"] else "Installed skills"
        self.cards[1].render()
        for k, value in [
            ("Links", len(r["edges"])),
            ("Changes", sum(len(x["files"]) for x in r["changes"])),
            ("Impact", len(r["impacted"])),
        ]:
            self.tab_labels[k].config(text=f"{k}   {value}")
        self.apply_btn.config(
            state="normal" if allow else "disabled",
            text="Restore"
            if self.restore_id
            else "Apply repair"
            if self.repair_mode
            else "Apply plan",
        )
        self.sync_subtitle()
        self.render()
        if self.welcome:
            self.welcome = False
            if self.demo:
                self.quick_tour(first_run=self.first_run)

    def select(self, t):
        self.tab = t
        self.query.set("")

    def rows(self):
        if not self.job:
            return
        r = self.job.report
        t = self.tab
        if t == "Links":
            for e in sorted(
                r["edges"],
                key=lambda e: (
                    e["status"] in ("new", "resolved", "repaired")
                    and e["verification"] != "different",
                    e["status"] == "resolved",
                ),
            ):
                warn = (
                    e["status"]
                    in ("missing", "broken", "outside", "changed", "resources changed")
                    or e["verification"] == "different"
                )
                yield (
                    [
                        e["caller"],
                        e["target"],
                        e["kind"].title(),
                        ("Accepted" if e["accepted"] else e["status"].title()),
                    ],
                    e,
                    warn and not e["accepted"],
                )
        if t == "Changes":
            for c in r["changes"]:
                for f in c["files"]:
                    yield (
                        [
                            c["folder"],
                            f["file"],
                            c["action"].title(),
                            f["action"].title(),
                        ],
                        (c, f),
                        c["local_drift"],
                    )
        if t == "Impact":
            for i in r["impacted"]:
                yield (
                    [
                        i["folder"],
                        i["chain"][-1],
                        "Direct" if i["direct"] else "Indirect",
                        len(i["chain"]) - 1,
                    ],
                    i,
                    False,
                )
        if t == "Review":
            for s in r["blocked"]:
                yield ["Blocked", "Workspace", s, "Stop"], s, True
            for i in r["issues"]:
                yield (
                    [
                        i.get("kind", "Validation"),
                        i["folder"],
                        i["message"],
                        i["level"].title(),
                    ],
                    i["message"],
                    True,
                )
            for f in r["analysis"]["findings"]:
                yield (
                    ["Conflict", f["a"]["folder"], f["b"]["folder"], "Advisory"],
                    f,
                    True,
                )
            for s in r["skipped"]:
                yield (
                    ["Excluded", s["area"], s["path"], "Info"],
                    s["path"] + "\n" + s["reason"],
                    False,
                )
        if t == "Skills":
            for k, p in sorted((self.job.current.items | self.job.after).items()):
                state = (
                    "Remove"
                    if k in self.removed
                    else next(
                        (x["action"].title() for x in r["changes"] if x["folder"] == k),
                        "Installed",
                    )
                )
                yield [k, p.name, len(p.files), state], p, False
        if t == "History":
            for m in self.snapshots:
                yield (
                    [
                        m["time"][:19],
                        ", ".join(m["folders"]),
                        m["action"],
                        m["id"][:10],
                    ],
                    m,
                    False,
                )

    def render(self):
        self.search_hint()
        main = self.tab in self.tabs[:3]
        active = "Links" if main else self.tab
        for key, b in self.nav.items():
            b.on = active == key
            b.badge = (
                self.cards[-1]["text"]
                if key == "Review" and self.cards[-1]["text"] not in ("0", "–")
                else ""
            )
            b.paint()
        self.section.pack_forget()
        for key, tag in self.tab_labels.items():
            tag.master.pack_forget()
            if main:
                tag.master.pack(side="left", fill="y", padx=(0, 17))
                selected = key == self.tab
                tag.config(fg=palette.ACCENT if selected else palette.MUTED)
                self.tab_line[key].config(bg=palette.ACCENT if selected else palette.WHITE)
        if not main:
            self.section.config(
                text={
                    "History": "Restore points",
                    "Skills": "Skill inventory",
                    "Review": "Review queue",
                }[self.tab]
            )
            self.section.pack(side="left")
        cols = {
            "Links": ["Caller", "Reads", "Link type", "Status"],
            "Changes": ["Skill", "File", "Plan", "File action"],
            "Impact": ["Affected", "Depends on", "Distance", "Hops"],
            "Skills": ["Folder", "Skill name", "Files", "State"],
            "Review": ["Category", "Location", "Details / peer", "Priority"],
            "History": ["UTC time", "Folders", "Operation", "Snapshot"],
        }
        self.visible = []
        rows = []
        q = self.query.get().strip().casefold()
        for values, data, warn in self.rows():
            if q and q not in " ".join(map(str, values)).casefold():
                continue
            self.visible.append(data)
            rows.append((values, warn))
        empty = (
            "No results for this filter"
            if q
            else {
                "Links": "No cross-skill links found",
                "Changes": "No pending file changes",
                "Impact": "No affected skills",
                "Review": "Nothing to review",
                "Skills": "No skills in this folder",
                "History": "No restore points yet",
            }[self.tab]
        )
        self.tree.set_rows(self.tab, cols[self.tab], rows, empty)
        self.detail()
        if self.job and not self.busy:
            r = self.job.report
            msg = "Blocked   ·   See Review" if r["blocked"] else "No files changed"
            if self.restore_id:
                msg = "Restoring " + self.restore_id[:10] + "   ·   Preview only"
            n = len(rows)
            self.status.config(
                text=f"{n} {'result' if n == 1 else 'results'}    ·    {len(r['skipped'])} excluded"
            )
            if self.monitor.active:
                msg = (
                    ("Watching" if self.monitor.eligible() else "Watch paused")
                    + "   ·   "
                    + (
                        str(len(self.monitor.last)) + " updates"
                        if self.monitor.last and not r["blocked"]
                        else msg
                    )
                )
            self.footnote.config(text=msg, fg=palette.AMBER if r["blocked"] else palette.MUTED)

    def current(self):
        i = self.tree.index
        return self.visible[i] if 0 <= i < len(self.visible) else None

    def display(self, heading, body, v, act):
        self.heading.config(text=heading)
        self.raw = body if v is not None else ""
        self.act.pack_forget()
        self.more.pack_forget()
        if v is not None:
            self.more.pack(side="right")
        if act:
            self.act.config(text=act)
            self.act.pack(side="right", padx=5)
        t = self.text
        t.config(state="normal")
        t.delete("1.0", "end")
        if v is not None and self.tab == "Links":
            t.insert("end", v["caller"] + "/" + v["file"] + ":" + str(v["line"]), "path")
            t.insert("end", "    →    ", "muted")
            t.insert("end", v["link"] + "\n", "code")
            status = v["status"]
            why = {
                "changed": "The link still opens, but its target has changed.",
                "new": "This link will be added to the collection.",
                "repaired": "The target will be available again.",
                "missing": "The target skill is missing from this collection.",
                "broken": "The target will no longer be available.",
                "outside": "This link points outside the selected collection.",
                "resources changed": "Supporting files have changed.",
                "resolved": "The target is available in this collection.",
            }.get(status, status)
            t.insert("end", why + "  ", ("em", "spacing"))
            check = {
                "match": "Matches the expected file.",
                "different": "Differs from the expected file.",
                "renamed copy": "Matches after renaming.",
                "unknown": "No reference copy.",
            }[v["verification"]]
            t.insert(
                "end", check + "\n", "warn" if v["verification"] == "different" else "muted"
            )
            if status == "missing":
                row = next(
                    (r for r in self.job.report["repairs"] if r["target"] == v["target"]), None
                )
                if row:
                    t.insert(
                        "end",
                        row["suggestion"] + " " + (row["source"] or ""),
                        ("muted", "spacing"),
                    )
            else:
                for name in ["before", "after", "expected"]:
                    item = v[name]
                    value = (item or {}).get("sha256")
                    t.insert("end", name.title() + "   ", ("muted", "spacing"))
                    t.insert("end", ((value[:10] + "…") if value else "—") + "       ", "code")
        elif self.tab == "Changes" and v:
            c, f = v
            t.insert("end", c["folder"] + "/" + f["file"] + "\n", "path")
            patch = diff_text(self.job, c["folder"], f["file"])
            for row in patch.splitlines():
                t.insert(
                    "end",
                    row + "\n",
                    "added"
                    if row.startswith("+")
                    else "cut"
                    if row.startswith("-")
                    else "code",
                )
        elif self.tab == "Impact" and v:
            t.insert("end", "   →   ".join(v["chain"]) + "\n", "path")
            t.insert(
                "end",
                "Each skill reads the next one in this chain. Open Links for details.",
                "muted",
            )
        elif self.tab == "Skills" and v:
            t.insert("end", v.folder + "\n", "path")
            t.insert("end", v.info()["description"] + "\n")
            t.insert("end", f"{len(v.files)} files    ·    SHA-256   {v.hash[:16]}…", "muted")
        elif self.tab == "Review" and isinstance(v, dict):
            title, _, rest = body.partition("\n")
            t.insert("end", title + "\n", "em")
            if "NLI scores" in rest:
                score, _, _ = rest.partition("\n")
                for k in ("a", "b"):
                    x = v[k]
                    t.insert("end", f"{k.upper()}   {x['folder']}:{x['line']}     ", "path")
                    t.insert("end", x["text"] + "\n")
                t.insert("end", score, "muted")
            else:
                t.insert("end", rest)
        else:
            t.insert("end", body)
        t.config(state="disabled")
        t.yview_moveto(0)

    def detail(self, event=None):
        v = self.current()
        t = self.tab
        act = ""
        heading = "Evidence"
        if v is None:
            heading = (
                "No matching rows"
                if self.query.get()
                else {
                    "Skills": "No skills found",
                    "History": "No restore points yet",
                    "Review": "No items need review",
                }.get(t, "Nothing to show")
            )
            body = {
                "History": "Completed changes and restore points will appear here.",
                "Skills": "Choose Installed skills and select a folder that contains one subfolder per skill. Each subfolder needs a SKILL.md file.",
                "Review": "No issues found in this scan. Try a task in Replay lab to check your workflow.",
                "Changes": "Choose an incoming folder or preview a removal from Skills.",
                "Links": "No explicit relative links to another SKILL.md found.",
                "Impact": "No referencing skill was found for this selection.",
            }.get(t, "Clear the filter or choose a different view.")
        elif t == "Links":
            heading = "Link details"
            body = f"{v['caller']}/{v['file']}:{v['line']}   →   {v['link']}\nExpected source: {v['expected_from']}   /   {v['verification']}   •   {v['status']}\n"
            for k in ("before", "after", "expected"):
                d = v[k]
                body += (
                    "\n"
                    + k.title().ljust(10)
                    + (f"{d['folder']}   {d['sha256'] or 'unreadable'}" if d else "—")
                )
            if v["status"] == "missing":
                suggestion = next(
                    (row for row in self.job.report["repairs"] if row["target"] == v["target"]),
                    None,
                )
                if suggestion:
                    body += (
                        "\n\n" + suggestion["suggestion"] + " " + (suggestion["source"] or "")
                    )
            if v["after"] and not self.demo and not self.restore_id and not self.repair_mode:
                act = "Undo acceptance" if v["accepted"] else "Accept for this session"
        elif t == "Changes":
            c, f = v
            heading = "File comparison"
            body = f"{c['folder']}/{f['file']}\nBefore  {f['before'] or '—'}\nAfter   {f['after'] or '—'}\n\n"
            body += diff_text(self.job, c["folder"], f["file"])
        elif t == "Impact":
            heading = "Dependency path"
            body = (
                "  →  ".join(v["chain"])
                + "\n\nThe skill on the left refers to the next skill in the chain. Review Links for required and optional references."
            )
        elif t == "Review":
            if isinstance(v, str):
                body = v
            else:
                heading = "Possible conflict   /   " + v["evidence"].title()
                scores = v["directional_scores"]
                body = v["reason"] + "\nDecision: " + v["decision"]
                if scores:
                    body += (
                        f"    •    NLI scores  A → B {scores[0]:.3f}   B → A {scores[1]:.3f}"
                    )
                if v["occurrences"] > 1:
                    body += f"\nShowing one of {v['occurrences']} matching pairs."
                for key in ("a", "b"):
                    x = v[key]
                    body += f"\n\n{key.upper()}   {x['folder']}/{x['file']}:{x['line']}"
                    if x.get("section"):
                        body += "   /   " + x["section"]
                    body += "\n" + x["text"]
        elif t == "Skills":
            heading = "About this skill"
            body = (
                f"{v.folder}\n{v.info()['description']}\n\nFiles\n"
                + "\n".join(v.files)
                + f"\n\nSHA-256   {v.hash}"
            )
            if (
                not self.demo
                and not self.restore_id
                and not self.repair_mode
                and not protected(self.job.current.root)
                and v.folder in self.job.current.items
                and not (self.job.source and v.folder in self.job.source.items)
            ):
                act = "Keep installed" if v.folder in self.removed else "Preview removal"
        else:
            heading = "Restore point"
            body = v["time"] + "\n" + v["id"] + "\n" + ", ".join(v["folders"])
            if v["action"] != "incomplete":
                act = "Preview restore"
        self.display(heading, body, v, act)

    def action(self):
        v = self.current()
        if self.busy or self.demo or not v:
            return
        if self.tab == "Links":
            self.accepted.symmetric_difference_update({v["id"]})
        elif self.tab == "Skills":
            if self.replay_selection and v.folder in self.replay_selection:
                self.status.config(
                    text="Reset the selected update before removing this folder."
                )
                return
            self.removed.symmetric_difference_update({v.folder})
            self.select("Impact")
        elif self.tab == "History":
            self.repair_mode = None
            self.replay_selection = None
            self.restore_id = v["id"]
            self.paths = {"root": self.paths["root"]}
            self.removed.clear()
            self.accepted.clear()
            self.select("Changes")
        self.scan()

    def commit(self):
        if self.busy or self.demo or not self.job:
            return
        r = self.job.report
        summary = "\n".join(f"{c['action'].upper()}   {c['folder']}" for c in r["changes"][:12])
        if len(r["changes"]) > 12:
            summary += "\n… see Changes for the full list."
        msg = f"{self.job.current.root}\n\n{summary}\n\n{len(r['changes'])} folder changes. {self.cards[-1]['text']} review items.\nWhole folders will be replaced or moved. A backup will be stored beside the collection. Only proceed if you trust the source and reviewed all files.\n\nContinue?"
        if self.repair_mode:
            repair = r["repair_summary"]
            scripts = [
                c["folder"] + "/" + f["file"]
                for c in r["changes"]
                for f in c["files"]
                if not f["file"].lower().endswith(".md")
            ]
            msg = (
                str(self.job.current.root)
                + "\nSource: "
                + repair["source"]
                + "\n\n"
                + summary
                + "\nAdditional dependencies: "
                + (", ".join(repair["additional"]) or "none")
                + "\nStill unavailable: "
                + (", ".join(repair["unavailable"]) or "none")
                + "\nNon-Markdown files: "
                + (", ".join(scripts[:10]) or "none")
                + "\n\nOnly add missing folders. No scripts will run. A restore point will be created. Continue?"
            )
        if messagebox.askyesno("Confirm local changes", msg, default="no", icon="warning"):
            self.status.config(text="Saving a restore point…")

            def finish(sid):
                messagebox.showinfo("Saved", "Restore point saved in History.\n" + sid)
                self.reset()

            self.run(lambda: apply(self.job, r["id"], restore_id=self.restore_id), finish)

    def export(self):
        if not self.job or self.busy:
            return
        dest = filedialog.asksaveasfilename(
            title="Export local report (includes instruction excerpts)",
            defaultextension=".json",
            initialfile="replay-report.json",
        )
        if dest:
            try:
                p = Path(dest).resolve()
                if any(
                    c and p.is_relative_to(c.root)
                    for c in (self.job.current, self.job.source, self.job.baseline)
                ):
                    raise ValueError("Save reports outside skill collections.")
                with p.open("x", encoding="utf8") as f:
                    json.dump(self.job.report, f, indent=2, ensure_ascii=False)
                self.status.config(text="Report saved to " + str(p))
            except (OSError, ValueError) as e:
                messagebox.showerror("Export stopped", str(e))


def launch():
    root = tk.Tk()
    App(root, welcome=True)
    root.mainloop()
