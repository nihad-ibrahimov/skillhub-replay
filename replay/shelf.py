"""The first screen. Local files are read only, and no task runs an agent."""

import tkinter as tk
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from tkinter import filedialog, ttk

from .library import Library, readable, roots, shorten, source
from .palette import colors as c
from .studio import entry
from .ui import Button, face, fit, icon, label, line, rounded


def row(parent, **options):
    frame = tk.Frame(parent, bg=parent["bg"])
    frame.pack(fill="x", **options)
    return frame


def clear(parent):
    for w in parent.winfo_children():
        w.destroy()


def badge(parent, glyph, background, foreground):
    outer, inner = rounded(parent, 14, fill=background, outline=background, px=13, py=13)
    label(inner, "", image=icon(parent, glyph, 26, foreground)).pack()
    outer.pack(side="left", padx=(0, 16))


def emblem(name):
    if any(
        w in name for w in ("accessibility", "review", "security", "check", "audit", "test")
    ):
        return "shield", c.MINT, c.GREEN
    if any(w in name for w in ("performance", "vitals", "analytics", "metrics", "seo")):
        return "impact", c.PEACH, c.AMBER
    if any(w in name for w in ("code", "repo", "dev", "cli", "local", "api")):
        return "map", c.SKY, c.BLUE
    return "skills", c.TINT, c.DEEP


class Shelf:
    def __init__(self, app, paths=None):
        self.app = app
        self.win = tk.Frame(app.win, bg=c.BG)
        app.workspace.pack_forget()
        self.win.pack(fill="both", expand=True)
        self.query = tk.StringVar()
        self.keys = []
        self.tried = set()
        self.offset = 0
        self.model = None
        self.key = None
        self.busy = False
        self.paths = paths
        self.page = 0
        self.mode = "local" if paths is None else "folder"
        self.selection = 0
        self.result = None
        self.scroll = None
        self.focused = []
        header = tk.Frame(self.win, bg=c.WHITE)
        header.pack(fill="x")
        bar = row(header, padx=26, pady=13)
        label(bar, "", image=icon(bar, "brand", 32)).pack(side="left", padx=(0, 9))
        label(bar, "SkillHub", 19, c.INK, True).pack(side="left")
        label(bar, " Replay", 19, c.DEEP, True).pack(side="left", padx=(0, 36))
        self.library_btn = Button(bar, "Library", self.home, "overview", "quiet", height=36)
        self.library_btn.pack(side="left")
        self.discover_btn = Button(bar, "Discover", self.ideas, "spark", "quiet", height=36)
        self.discover_btn.pack(side="left", padx=6)
        self.workspace_btn = Button(bar, "Workspace", self.workspace, "arrow", height=36)
        self.workspace_btn.pack(side="right")
        Button(bar, "Quick tour", app.quick_tour, "tour", "quiet", height=36).pack(
            side="right", padx=9
        )
        line(self.win).pack(fill="x")
        status = tk.Frame(self.win, bg=c.BG)
        status.pack(fill="x", padx=26, pady=10, side="bottom")
        self.status = label(status, "", 13, c.MUTED)
        self.status.pack(side="left")
        self.mode_text = label(status, "", 13, c.MUTED)
        self.mode_text.pack(side="right")
        main = tk.Frame(self.win, bg=c.BG)
        main.pack(fill="both", expand=True, padx=24, pady=(20, 0))
        left = tk.Frame(main, bg=c.BG, width=290)
        left.pack(side="left", fill="y", padx=(0, 18))
        left.pack_propagate(False)
        outer, side = rounded(left, 16, px=14, py=15)
        outer.pack(fill="both", expand=True)
        title = row(side)
        self.count = label(title, "My skills", 19, c.INK, True)
        self.count.pack(side="left", padx=5)
        self.refresh = Button(title, "", self.rescan, "refresh", "quiet", 34, 32)
        self.refresh.pack(side="right")
        tools = row(side, side="bottom", pady=(10, 0))
        self.browse = Button(tools, "Open folder", self.choose, "folder", height=36, size=13)
        self.browse.pack(side="left")
        self.swap = Button(
            tools, "Cached plugins", self.switch, kind="quiet", height=36, size=13
        )
        self.swap.pack(side="right")
        line(side).pack(fill="x", side="bottom", pady=(10, 0))
        self.search = entry(side)
        self.search.config(textvariable=self.query)
        self.search.pack(fill="x", ipady=9, pady=(12, 10))
        self.hint = label(
            self.search, "Search skills     Ctrl + F", 14, c.MUTED, cursor="xterm"
        )
        self.hint.bind("<Button-1>", lambda _: self.search.focus_set())
        self.query.trace_add("write", lambda *_: self.filter())
        self.search.bind("<Return>", self.pick_first)
        self.search.bind("<Down>", self.pick_first)
        self.hint.place(x=10, rely=0.5, anchor="w")
        style = ttk.Style(self.win)
        style.configure(
            "Shelf.Treeview",
            background=c.WHITE,
            fieldbackground=c.WHITE,
            foreground=c.MID,
            borderwidth=0,
            rowheight=41,
            font=face(14, True),
        )
        style.map(
            "Shelf.Treeview",
            background=[("selected", c.TINT)],
            foreground=[("selected", c.DEEP)],
        )
        self.tree = ttk.Treeview(
            side, show="tree", style="Shelf.Treeview", selectmode="browse", height=3
        )
        self.tree.column("#0", width=214, minwidth=130)
        sb = ttk.Scrollbar(side, command=self.tree.yview)
        self.tree.config(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<<TreeviewSelect>>", self.pick)
        self.tree.bind("<ButtonRelease-1>", self.reopen)
        self.tree.bind("<Return>", lambda e: self.home())
        self.build_panel(main)

    def reopen(self, e):
        if self.tree.identify_row(e.y) == self.key and self.discover_btn.on:
            self.home()

    def build_panel(self, main):
        outer, self.panel = rounded(main, 16, px=26, py=21)
        outer.pack(fill="both", expand=True)
        self.footer = tk.Frame(self.panel, bg=c.WHITE)
        self.footer.pack(side="bottom", fill="x")
        self.canvas = tk.Canvas(
            self.panel, bg=c.WHITE, highlightthickness=0, bd=0, width=1, height=1
        )
        self.scroll = ttk.Scrollbar(self.panel, command=self.canvas.yview)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=c.WHITE)
        self.inner_id = self.canvas.create_window(0, 0, anchor="nw", window=self.inner)
        self.canvas.bind("<Configure>", self.resize)
        self.inner.bind("<Configure>", self.geometry)
        self.wheel_id = self.app.win.bind("<MouseWheel>", self.wheel, add="+")
        self.focus_id = self.app.win.bind("<FocusIn>", self.reveal, add="+")
        self.rescan()

    def escape(self):
        if self.busy:
            return
        if self.query.get():
            self.query.set("")
        else:
            self.home()

    def wheel(self, e):
        if str(e.widget).startswith(str(self.canvas)):
            self.canvas.yview_scroll(-1 if e.delta > 0 else 1, "units")
            return "break"

    def reveal(self, e):
        if not str(e.widget).startswith(str(self.inner)) or e.widget is self.inner:
            return
        y = e.widget.winfo_rooty() - self.canvas.winfo_rooty()
        if y < 0 or y + e.widget.winfo_height() > self.canvas.winfo_height():
            self.canvas.yview_moveto(
                (e.widget.winfo_rooty() - self.inner.winfo_rooty() - 24)
                / max(1, self.inner.winfo_height())
            )

    def geometry(self, e=None):
        self.canvas.config(scrollregion=self.canvas.bbox("all"))
        if self.inner.winfo_reqheight() > self.canvas.winfo_height() + 1:
            if not self.scroll.winfo_manager():
                self.scroll.pack(side="right", fill="y", before=self.canvas)
                self.canvas.config(yscrollcommand=self.scroll.set)
        else:
            self.scroll.pack_forget()

    def resize(self, e):
        self.canvas.itemconfigure(self.inner_id, width=e.width)
        for w, offset in self.focused:
            if w.winfo_exists():
                w.configure(wraplength=max(120, e.width - offset))
        self.geometry()

    def para(self, where, text, size=15, color=None, bold=False, pad=0, offset=12):
        w = label(
            where,
            text,
            size,
            color or c.MID,
            bold,
            justify="left",
            wraplength=max(440, self.canvas.winfo_width() - offset),
        )
        w.pack(fill="x", pady=pad)
        self.focused.append((w, offset))
        return w

    def clear(self, discover=False):
        self.focused = []
        clear(self.inner)
        clear(self.footer)
        self.canvas.yview_moveto(0)
        for btn, on in ((self.library_btn, not discover), (self.discover_btn, discover)):
            btn.on = on
            btn.paint()

    def work(self, fn, then, message):
        if self.busy:
            return
        self.busy = True
        self.search.configure(state="disabled")
        self.status.config(text=message, fg=c.DEEP)
        q = Queue()

        def worker():
            try:
                q.put((True, fn()))
            except Exception as exc:
                q.put((False, str(exc)))

        def poll():
            try:
                ok, value = q.get_nowait()
            except Empty:
                self.win.after(35, poll)
                return
            self.busy = False
            self.search.configure(state="normal")
            if ok:
                then(value)
            else:
                self.status.config(text=shorten(value, 80), fg=c.RED)
                if self.page != 3:
                    self.empty("Could not read this folder", value)
                else:
                    self.page = 0
                    self.show()
                    self.status.config(text=shorten(value, 80), fg=c.RED)

        Thread(target=worker, daemon=True).start()
        self.win.after(35, poll)

    def rescan(self):
        if self.busy:
            return
        self.page = 0
        self.keys = []
        self.key = None
        self.tree.delete(*self.tree.get_children())
        self.empty("Reading your skills…", "Building a local index from SKILL.md files.")
        ai = self.app.ai.get()
        mode, paths = self.mode, self.paths

        def scan():
            if mode == "sample":
                return Library([Path(__file__).resolve().parents[1] / "demo" / "current"], ai)
            return Library(paths if mode == "folder" else roots(mode == "cache"), ai)

        self.work(scan, self.loaded, "Scanning folders on this computer…")

    def loaded(self, model):
        self.model = model
        self.result = None
        self.tried = {
            key for key, p in model.items.items() if (p.path, p.hash) in self.app.tried
        }
        self.offset = 0
        self.key = None
        self.mode_text.config(
            text=("Local AI" if model.ai else "Keywords") + "    ·    No skills executed"
        )
        self.swap.config(text="My skills" if self.mode != "local" else "Cached plugins")
        self.query.set("")
        self.status.config(text=self.caption(), fg=c.MUTED)

    def caption(self):
        if self.mode == "sample":
            return "Sample library    ·    Read only"
        return (
            "Cache entries may be inactive"
            if self.mode == "cache"
            else "Read-only library"
            if self.mode == "local"
            else "Selected folder"
        ) + (
            "    ·    Some paths skipped. See Source."
            if self.model and self.model.notes
            else ""
        )

    def choose(self):
        if self.busy:
            return
        path = filedialog.askdirectory(
            parent=self.win, title="Choose a folder containing skill folders", mustexist=True
        )
        if path:
            path = Path(path)
            if (path / "SKILL.md").exists():
                self.status.config(
                    text="Choose the parent folder that contains this skill.", fg=c.AMBER
                )
                return
            self.mode = "folder"
            self.paths = [path]
            self.rescan()

    def open_sample(self):
        if not self.busy:
            self.mode = "sample"
            self.rescan()

    def switch(self):
        if not self.busy:
            self.mode = "cache" if self.mode == "local" else "local"
            self.rescan()

    def workspace(self):
        if self.busy or self.app.busy:
            return
        if self.app.job:
            self.close()
        elif self.key and self.mode != "sample":
            self.open_selected()
        else:
            self.close()
            self.app.open_demo()

    def close(self):
        self.app.win.unbind("<MouseWheel>", self.wheel_id)
        self.app.win.unbind("<FocusIn>", self.focus_id)
        self.win.destroy()
        self.app.shelf = None
        self.app.workspace.pack(fill="both", expand=True)

    def empty(self, title, detail):
        self.clear()
        self.para(self.inner, title, 24, c.INK, True, pad=(45, 10))
        self.para(self.inner, detail, 16)
        if not title.startswith("Reading"):
            opts = row(self.inner, pady=22)
            Button(opts, "Open folder", self.choose, "folder", "primary").pack(side="left")
            self.sample_btn = Button(opts, "Explore sample skills", self.open_sample, "tour")
            self.sample_btn.pack(side="left", padx=8)

    def filter(self):
        query = self.query.get().strip()
        if query:
            self.hint.place_forget()
        else:
            self.hint.place(x=10, rely=0.5, anchor="w")
        if not self.model or self.busy:
            return
        self.keys = self.model.search(query)
        name = {
            "cache": "Plugin cache",
            "folder": "Folder",
            "local": "My skills",
            "sample": "Sample skills",
        }[self.mode]
        self.count.config(text=f"{name}   {len(self.keys)}")
        self.tree.delete(*self.tree.get_children())
        for k in self.keys:
            p = self.model.items[k]
            glyph, _, color = emblem(p.name)
            self.tree.insert(
                "",
                "end",
                iid=k,
                image=icon(self.win, glyph, 16, color),
                text="  " + fit(self.win, p.name, face(14, True), 189),
            )
        if self.keys:
            self.select(self.key if self.key in self.keys else self.keys[0])
        else:
            self.key = None
            if query:
                self.empty(
                    "No skills match your search",
                    "Try a different word or clear the search to see all skills.",
                )
                Button(
                    self.inner, "Clear search", lambda: self.query.set(""), kind="tinted"
                ).pack(anchor="w")
            else:
                detail = "Open the parent folder containing your skills, or explore three built-in examples."
                self.empty(
                    "No skills found", self.model.notes[0] if self.model.notes else detail
                )

    def pick_first(self, e):
        if self.keys and not self.busy:
            self.select(self.keys[0])
            self.tree.focus_set()
        return "break"

    def pick(self, e):
        sel = self.tree.selection()
        if self.busy and sel and self.key and sel[0] != self.key:
            self.tree.selection_set(self.key)
        elif sel and sel[0] != self.key and not self.busy:
            self.select(sel[0])

    def select(self, key):
        if self.busy or key not in self.model.items:
            return
        if key not in self.keys:
            self.key = key
            self.query.set("")
            return
        self.key = key
        self.page = 0
        self.selection = 0
        self.result = None
        self.tree.selection_set(key)
        self.tree.focus(key)
        self.tree.see(key)
        self.show()

    def home(self):
        if self.busy:
            return
        if self.key:
            self.page = 0
            self.show()
        else:
            self.query.set("")

    def tab(self, i):
        if not self.busy:
            self.page = i
            self.show()

    def show(self):
        self.clear()
        m, k = self.model, self.key
        pkg = m.items[k]
        card = m.card(k)
        self.status.config(text=self.caption(), fg=c.MUTED)
        head = row(self.inner, pady=(2, 0))
        badge(head, *emblem(pkg.name))
        info = tk.Frame(head, bg=c.WHITE)
        info.pack(side="left", fill="x", expand=True)
        title = readable(pkg.name)
        label(
            info,
            fit(info, title, face(27, True), max(430, self.canvas.winfo_width() - 95)),
            27,
            c.INK,
            True,
        ).pack(fill="x")
        origin = source(m.folders[k])
        if m.names[pkg.name.casefold()] > 1:
            origin += "   /   " + pkg.folder
        label(info, shorten(origin, 63), 13, c.MUTED).pack(fill="x", pady=(2, 0))
        self.para(self.inner, card.summary, 17, pad=(14, 16))
        if pkg.issue:
            self.para(self.inner, shorten(pkg.issue, 90), 13, c.AMBER, pad=(0, 8))
        if m.resources.get(k) and self.page != 2:
            count = len(m.resources[k])
            Button(
                self.inner,
                f"Check supporting files ({count})  →",
                lambda: self.tab(2),
                kind="tinted",
                height=34,
            ).pack(anchor="w", pady=(0, 8))
        tabs = row(self.inner)
        self.tabs = []
        for i, name in enumerate(("Examples", "Works with", "Source")):
            b = Button(
                tabs,
                name,
                lambda i=i: self.tab(i),
                kind="tinted" if self.page == i else "quiet",
                height=34,
            )
            b.pack(side="left", padx=(0, 4))
            self.tabs.append(b)
        line(self.inner).pack(fill="x", pady=(12, 12))
        (self.examples, self.pairs, self.source_info, self.replay_result)[self.page]()

    def examples(self):
        prompts = self.model.card(self.key).prompts
        self.choices = []
        if not prompts:
            self.para(
                self.inner,
                "No reliable examples available. Review the source before trying this skill.",
            )
            return
        for i, text in enumerate(prompts):
            active = i == self.selection
            outer, inside = rounded(
                self.inner,
                11,
                fill=c.TINT if active else c.WHITE,
                outline=c.ACCENT if active else c.LINE,
                px=12,
                py=11,
            )
            outer.pack(fill="x", pady=4, padx=(0, 3))
            num = label(inside, f"0{i + 1}", 13, c.DEEP if active else c.MUTED, True)
            num.pack(side="left", padx=(2, 14))
            tick = label(
                inside,
                "",
                image=icon(
                    inside, "check" if active else "next", 17, c.DEEP if active else c.MUTED
                ),
            )
            tick.pack(side="right", padx=5)
            body = self.para(inside, text, 15, c.DEEP if active else c.INK, active, offset=112)
            for w in (num, tick, body, inside, outer):
                w.config(cursor="hand2")
                w.bind("<Button-1>", lambda e, i=i: self.choose_example(i))
            outer.config(takefocus=True)
            outer.bind("<FocusIn>", lambda e: e.widget.config(highlightbackground=c.DEEP))
            outer.bind(
                "<FocusOut>",
                lambda e, on=active: e.widget.config(
                    highlightbackground=c.ACCENT if on else c.LINE
                ),
            )
            for key in ("<space>", "<Return>"):
                outer.bind(key, lambda e, i=i: self.choose_example(i, True))
            self.choices.append(outer)
        actions = row(self.footer, pady=(12, 0))
        self.test_btn = Button(
            actions, "Test with Replay", self.test, "tour", "primary", height=42
        )
        self.test_btn.pack(side="right")
        self.copy_btn = Button(actions, "Copy prompt", self.copy, "copy", height=42)
        self.copy_btn.pack(side="right", padx=9)

    def choose_example(self, i, focus=False):
        self.selection = i
        self.show()
        if focus:
            self.choices[i].focus_set()

    def prompt(self):
        return self.model.card(self.key).prompts[self.selection]

    def copy(self):
        self.win.clipboard_clear()
        self.win.clipboard_append(self.prompt())
        self.copy_btn.config(text="Copied")
        self.status.config(text="Prompt copied to the clipboard.", fg=c.GREEN)

    def test(self):
        task = self.prompt()
        model = self.model
        self.result = None
        self.page = 3
        self.show()

        def done(result):
            self.tried.add(self.key)
            p = model.items[self.key]
            self.app.tried.add((p.path, p.hash))
            self.result = result
            if self.query.get().strip() and self.key not in model.search(
                self.query.get().strip()
            ):
                self.filter()
            else:
                self.show()

        self.work(lambda: model.test(task), done, "Checking the prompt against this library…")

    def replay_result(self):
        self.para(self.inner, self.prompt(), 15, c.MID, pad=(2, 12))
        r = self.result
        if r is None:
            self.para(self.inner, "Comparing skills locally…", 18, c.DEEP, True)
            return
        matches = r["matches"]
        m = self.model
        best = matches[0] if matches else {}
        winner = best.get("folder")
        expected = winner == self.key or self.key in best.get("copies", [])
        verdict = (
            "Matched this skill"
            if expected
            else "Another skill ranked first"
            if winner
            else "No clear match"
        )
        self.para(self.inner, verdict, 21, c.GREEN if expected else c.AMBER, True)
        if r.get("clarification"):
            self.para(self.inner, r["clarification"], 15, c.MID, pad=(7, 0))
        if winner:
            name = m.items[winner].name
            self.para(
                self.inner,
                "First choice    /    " + name + "    ·    " + source(m.folders[winner]),
                16,
                c.INK,
                True,
                pad=(7, 0),
            )
            if r["evidence"]:
                self.para(self.inner, "From the skill file", 13, c.DEEP, True, pad=(10, 3))
                self.para(self.inner, r["evidence"], 15)
            if not expected:
                Button(
                    self.footer, "View first choice", lambda: self.select(winner), kind="tinted"
                ).pack(side="right", pady=(10, 0))
        if len(matches) > 1:
            self.para(
                self.inner,
                "Other matches    /    "
                + ", ".join(m.items[x["folder"]].name for x in matches[1:3]),
                14,
                c.MUTED,
                pad=(5, 0),
            )
        if r["close_choices"]:
            self.para(
                self.inner,
                "The top two scores are close. Specify a skill name to disambiguate.",
                14,
                c.AMBER,
            )
        if r["missing"] or r["conflicts"]:
            self.para(
                self.inner,
                f"Review the candidates in Workspace. Found {r['conflicts']} conflicts and {len(r['missing'])} missing requirements.",
                14,
                c.AMBER,
            )
        self.para(
            self.inner,
            "Simulation against the current library. Your agent may choose differently.",
            13,
            c.MUTED,
            pad=(10, 0),
        )
        if r["signals"]["sharing"] or r["signals"]["high"]:
            self.para(
                self.inner,
                "Review sensitive instructions in Workspace before using the suggested skills.",
                14,
                c.AMBER,
            )
        if m.index.warning:
            self.para(self.inner, m.index.warning, 13, c.AMBER)
        Button(self.footer, "Back to examples", self.home, "undo").pack(
            side="left", pady=(10, 0)
        )

    def pairs(self):
        self.links = []
        for pair in self.model.pairs(self.key):
            name = self.model.items[pair.key].name
            btn = Button(
                self.inner,
                fit(self.inner, name, face(14, True), 350),
                lambda k=pair.key: self.select(k),
                "link" if pair.kind == "File link" else "spark",
                "tinted",
            )
            btn.pack(anchor="w", pady=(3, 6))
            self.links.append(btn)
            self.para(self.inner, pair.kind + "    /    " + pair.title, 14, c.INK, True)
            self.para(self.inner, pair.reason, 15, pad=(3, 12))
        if not self.links:
            self.para(
                self.inner,
                "No file links or strong pairings found in this collection. Try another skill or open a larger folder.",
            )

    def source_info(self):
        p = self.model.items[self.key]
        self.para(self.inner, "SKILL.md", 16, c.INK, True)
        self.para(self.inner, str(p.path / "SKILL.md"), 14, c.MUTED, pad=(4, 9))
        self.para(self.inner, p.info()["description"] or "No description in the header.")
        findings = self.model.resources.get(self.key, [])
        shared = self.model.shared.get(self.key, [])
        if shared:
            self.para(self.inner, "Shared files", 15, c.INK, True, pad=(12, 2))
            self.para(
                self.inner,
                "Found outside this skill. Check the packaged copy before moving it.",
                14,
                c.MUTED,
            )
            for match in shared[:10]:
                self.para(
                    self.inner,
                    f"{match['path']} · line {match['line']}",
                    14,
                    c.MUTED,
                    pad=(4, 0),
                )
        matches = [p for p in self.model.patterns.get(self.key, []) if p["matched"]]
        if matches:
            self.para(self.inner, "Dynamic paths", 15, c.INK, True, pad=(12, 2))
            for p in matches[:10]:
                self.para(
                    self.inner,
                    f"{p['target']}  ·  {p['matched']} possible match{'es' if p['matched'] != 1 else ''} (line {p['line']})",
                    14,
                    c.MUTED,
                    pad=(4, 0),
                )
                if p["default"] and not p["missing_default"]:
                    self.para(self.inner, f"Default found · {p['default']}", 14, c.MUTED)
            if len(matches) > 10:
                self.para(self.inner, f"{len(matches) - 10} more patterns in this skill.", 14)
        if findings:
            self.para(self.inner, "Supporting files", 15, c.INK, True, pad=(12, 2))
            for finding in findings[:10]:
                self.para(self.inner, finding["message"], 14, c.AMBER, pad=(4, 0))
            if len(findings) > 10:
                self.para(self.inner, "Open Workspace → Review to see all findings.", 14)
        self.para(self.inner, self.model.card(self.key).origin, 14, c.DEEP, True, pad=(14, 6))
        self.para(
            self.inner,
            "Examples are suggestions. Review any prompt before using it with an agent.",
            14,
        )
        for note in self.model.notes:
            self.para(self.inner, note, 13, c.AMBER, pad=(7, 0))
        Button(self.footer, "Open in Workspace", self.open_selected, "folder", "primary").pack(
            side="left", pady=(10, 0)
        )

    def open_selected(self):
        if self.mode == "sample":
            self.workspace()
            return
        folder = self.model.folders[self.key]
        self.close()
        self.app.open_root(str(folder))

    def ideas(self):
        if self.busy or not self.model:
            return
        self.clear(True)
        self.status.config(text=self.caption(), fg=c.MUTED)
        self.para(self.inner, "Discover what you can do", 26, c.INK, True)
        self.para(
            self.inner, "Different tasks you haven’t tested in this session.", 15, pad=(4, 16)
        )
        self.suggestions = []
        picks = self.model.discover(self.tried, self.offset)
        for k in picks:
            line(self.inner).pack(fill="x", pady=7)
            card = self.model.card(k)
            p = self.model.items[k]
            self.para(
                self.inner,
                card.prompts[0] if card.prompts else card.summary,
                16,
                c.INK,
                True,
                pad=(5, 7),
            )
            b = Button(
                self.inner,
                fit(self.inner, p.name, face(14, True), 340),
                lambda k=k: self.select(k),
                "arrow",
                "tinted",
                height=34,
            )
            b.pack(anchor="w", pady=(0, 6))
            self.suggestions.append(b)
        if picks:
            self.more = Button(self.footer, "More ideas", self.rotate, "refresh")
            if len(self.model.keys) - len(self.tried) > len(picks):
                self.more.pack(side="left", pady=(10, 0))
        else:
            self.para(
                self.inner,
                "No more untested skills here. Open another folder to explore its capabilities.",
            )
        Button(self.footer, "Back to library", self.home).pack(side="right", pady=(10, 0))

    def rotate(self):
        self.offset += 1
        self.ideas()
