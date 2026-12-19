"""Native Replay desktop. All disk work runs in a worker, UI changes stay on the main thread."""

import json
import threading
import tkinter as tk
from pathlib import Path
from queue import Empty, Queue
from tkinter import filedialog, messagebox, ttk

from .__main__ import sample
from .conflicts import MODELS
from .dashboard import dashboard
from .discovery import protected, scan_all
from .engine import diff_text, plan
from .inventory import defaults
from .repair import repair_plan
from .storage import apply, history, restore_plan

NAV = "#142337"
PANEL = "#20334b"
FAINT = "#b3c3d5"
BG = "#f2f5f8"
INK = "#15283f"
MUTED = "#52667e"
LINE = "#dfe6ed"
GREEN = "#006e60"
MINT = "#78ebca"
WHITE = "#ffffff"
ORANGE = "#a84a18"
FONT = "Segoe UI"


def label(parent, text, size=10, color=INK, weight="normal", **kw):
    return tk.Label(
        parent,
        text=text,
        font=(FONT, size, weight),
        bg=parent["bg"],
        fg=color,
        anchor="w",
        bd=0,
        **kw,
    )


def button(parent, text, command, bg=WHITE, fg=INK, pad=12):
    b = tk.Button(
        parent,
        text=text,
        command=command,
        bg=bg,
        fg=fg,
        bd=0,
        relief="flat",
        activebackground="#d9f3ed",
        activeforeground=GREEN,
        highlightthickness=0,
        padx=pad,
        pady=7,
        cursor="hand2",
        font=(FONT, 10, "bold"),
    )
    b.bind(
        "<Enter>",
        lambda e: b.config(
            bg="#364b64" if bg == PANEL else "#d9f3ed",
            fg=WHITE if bg == PANEL else GREEN,
        ),
    )
    b.bind("<Leave>", lambda e: b.config(bg=bg, fg=fg))
    return b


class App:
    def __init__(self, root):
        self.win = root
        root.title("SkillHub Replay")
        w, h = (
            min(1240, root.winfo_screenwidth() - 50),
            min(790, root.winfo_screenheight() - 75),
        )
        root.geometry(f"{w}x{h}+{(root.winfo_screenwidth() - w) // 2}+24")
        root.minsize(980, 620)
        root.configure(bg=BG)
        self.job = None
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
        self.side = tk.Frame(root, bg=NAV, width=232)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        side = tk.Frame(self.side, bg=NAV)
        side.pack(fill="both", expand=True, padx=18, pady=21)
        brand = tk.Frame(side, bg=NAV)
        brand.pack(fill="x", pady=(0, 24))
        logo = tk.Canvas(brand, width=35, height=40, bg=NAV, highlightthickness=0)
        logo.pack(side="left", padx=(0, 9))
        for i, c in [(10, "#447a8b"), (5, "#50bfae"), (0, MINT)]:
            logo.create_polygon(2, 13 + i, 17, 5 + i, 32, 13 + i, 17, 21 + i, fill=c)
        label(brand, "SkillHub", 15, WHITE, "bold").pack(anchor="w")
        label(brand, "R E P L A Y", 8, MINT, "bold").pack(anchor="w")
        label(side, "WORKSPACE", 9, FAINT, "bold").pack(fill="x", pady=(0, 8))
        self.local = defaults()
        tools = tk.Frame(side, bg=NAV)
        tools.pack(fill="x", pady=(0, 6))
        button(tools, "Scan all", self.system_scan, MINT, NAV, 8).pack(
            side="left", fill="x", expand=True
        )
        if self.local:
            button(tools, "My skills", self.quick, PANEL, WHITE, 8).pack(
                side="right", fill="x", expand=True, padx=(6, 0)
            )
        self.path_btn = {}
        for k, title in [
            ("root", "Installed collection"),
            ("source", "Incoming skills"),
            ("baseline", "Trusted baseline"),
        ]:
            row = tk.Frame(side, bg=NAV)
            row.pack(fill="x", pady=(8, 3))
            label(row, title, 10, WHITE, "bold").pack(side="left")
            if k != "root":
                x = label(row, "Clear", 9, FAINT, cursor="hand2")
                x.bind("<Button-1>", lambda e, k=k: self.pick(k, clear=True))
                x.pack(side="right")
            b = button(side, "Choose folder", lambda k=k: self.pick(k), PANEL, WHITE, 9)
            b.config(anchor="w", font=(FONT, 10))
            b.pack(fill="x")
            self.path_btn[k] = b
        tk.Checkbutton(
            side,
            text="Local AI analysis",
            variable=self.ai,
            command=self.scan,
            bg=NAV,
            fg=WHITE,
            activebackground=NAV,
            activeforeground=MINT,
            selectcolor=GREEN,
            font=(FONT, 10),
            cursor="hand2",
            bd=0,
        ).pack(anchor="w", pady=(12, 3))
        self.model_label = label(side, "", 9, FAINT, wraplength=190, justify="left")
        self.model_label.pack(fill="x")
        button(side, "Dependency map", self.graph, PANEL, WHITE).pack(fill="x", pady=(12, 0))
        button(side, "Open sample", self.open_demo, PANEL, WHITE).pack(fill="x", side="bottom")
        button(side, "Reset preview", self.reset, PANEL, WHITE).pack(
            fill="x", side="bottom", pady=8
        )
        main = tk.Frame(root, bg=BG)
        main.pack(fill="both", expand=True, padx=24, pady=18)
        head = tk.Frame(main, bg=BG)
        head.pack(fill="x")
        self.title = label(head, "Change preview", 19, INK, "bold")
        self.title.pack(side="left")
        self.apply_btn = button(head, "Apply plan", self.commit, GREEN, WHITE)
        self.apply_btn.config(disabledforeground="#96bdb6", state="disabled")
        self.apply_btn.pack(side="right")
        self.repair_btn = button(head, "Repair", self.repair, "#d8f5ed", GREEN)
        self.undo_btn = button(head, "Undo", self.undo, WHITE, GREEN)
        button(head, "Export JSON", self.export).pack(side="right", padx=6)
        button(head, "Rescan", self.scan).pack(side="right")
        self.subtitle = label(main, "", 10, MUTED)
        self.subtitle.pack(fill="x", pady=(3, 13))
        cards = tk.Frame(main, bg=BG)
        cards.pack(fill="x")
        self.cards = []
        for i, (caption, tab) in enumerate(
            [
                ("Projected skills", "Skills"),
                ("Folder changes", "Changes"),
                ("Affected skills", "Impact"),
                ("Review items", "Review"),
            ]
        ):
            cards.columnconfigure(i, weight=1, uniform="card")
            box = tk.Frame(
                cards,
                bg=WHITE,
                highlightbackground=LINE,
                highlightthickness=1,
                cursor="hand2",
            )
            box.grid(column=i, row=0, sticky="ew", padx=(0, 9 if i < 3 else 0))
            num = label(box, "–", 18, ORANGE if i == 3 else INK, "bold")
            num.pack(anchor="w", padx=14, pady=(6, 0))
            cap = label(box, caption, 9, MUTED, "bold")
            cap.pack(anchor="w", padx=14, pady=(0, 8))
            self.cards.append(num)
            for obj in (box, num, cap):
                obj.bind("<Button-1>", lambda e, t=tab: self.select(t))
        tabs = tk.Frame(main, bg=BG)
        tabs.pack(fill="x", pady=(15, 9))
        self.tabs = {}
        for t in ("Links", "Changes", "Impact", "Review", "Skills", "History"):
            b = button(tabs, t, lambda t=t: self.select(t), BG, MUTED, 9)
            b.unbind("<Enter>")
            b.unbind("<Leave>")
            b.pack(side="left")
            self.tabs[t] = b
        search = tk.Frame(tabs, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        search.pack(side="right", fill="y")
        label(search, "Filter", 9, MUTED).pack(side="left", padx=(8, 4))
        tk.Entry(
            search,
            textvariable=self.query,
            width=14,
            font=(FONT, 10),
            bg=WHITE,
            fg=INK,
            relief="flat",
        ).pack(side="right", padx=(0, 5), pady=5)
        self.query.trace_add("write", lambda *_: self.render())
        self.status = label(main, "Ready", 9, MUTED)
        self.status.pack(side="bottom", fill="x", pady=(9, 0))
        split = tk.PanedWindow(
            main,
            orient="vertical",
            sashwidth=7,
            bg=BG,
            bd=0,
            showhandle=False,
            relief="flat",
        )
        split.pack(fill="both", expand=True)
        top = tk.Frame(split, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        bottom = tk.Frame(split, bg=WHITE, highlightbackground=LINE, highlightthickness=1)
        split.add(top, minsize=95, stretch="always")
        split.add(bottom, minsize=112, height=210, stretch="always")
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(
            "Treeview",
            font=(FONT, 10),
            rowheight=35,
            background=WHITE,
            fieldbackground=WHITE,
            foreground=INK,
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background="#e7edf3",
            foreground=MUTED,
            relief="flat",
            borderwidth=0,
            padding=(6, 7),
            font=(FONT, 9, "bold"),
        )
        style.map(
            "Treeview",
            background=[("selected", "#d8f5ed")],
            foreground=[("selected", "#07574b")],
        )
        self.tree = ttk.Treeview(
            top,
            columns=("a", "b", "c", "d"),
            show="headings",
            selectmode="browse",
            height=6,
        )
        for c, width in zip("abcd", (150, 170, 140, 126), strict=False):
            self.tree.column(c, width=width, minwidth=58)
        scroll = ttk.Scrollbar(top, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("warn", foreground=ORANGE)
        self.tree.bind("<<TreeviewSelect>>", self.detail)
        band = tk.Frame(bottom, bg=WHITE)
        band.pack(fill="x", padx=14, pady=(7, 3))
        self.heading = label(band, "Evidence", 11, INK, "bold")
        self.heading.pack(side="left")
        self.act = button(band, "", self.action, "#def5ef", GREEN)
        self.act.config(pady=3)
        scroll = ttk.Scrollbar(bottom)
        scroll.pack(side="right", fill="y")
        self.text = tk.Text(
            bottom,
            wrap="word",
            font=("Consolas", 10),
            bg=WHITE,
            fg="#334965",
            height=6,
            relief="flat",
            padx=13,
            pady=5,
            yscrollcommand=scroll.set,
        )
        scroll.config(command=self.text.yview)
        self.text.pack(fill="both", expand=True, pady=(0, 5))
        self.open_demo()

    def graph(self):
        if not self.job or self.busy:
            return
        from .graph import explore

        v = self.current()
        key = None
        if v:
            if self.tab == "Links":
                key = v["caller"]
            elif self.tab == "Skills":
                key = v.folder
            elif self.tab == "Impact":
                key = v["chain"][-1]
            elif self.tab == "Changes":
                key = v[0]["folder"]
        return explore(self.win, self.job, key)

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
        self.repair_mode = mode
        self.select("Changes")
        self.scan()

    def undo(self):
        if self.busy or self.demo or not self.job:
            return
        m = next((m for m in self.snapshots if m["action"] != "incomplete"), None)
        if not m:
            return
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
        self.demo = False
        self.paths = {"root": self.local[0]}
        self.reset()

    def reset(self, keep=False):
        if self.busy:
            return
        self.repair_mode = None
        self.restore_id = None
        self.removed.clear()
        self.accepted.clear()
        if not self.demo and not keep:
            self.paths = {"root": self.paths["root"]}
        self.select("Links")
        self.scan()

    def pick(self, k, clear=False):
        if self.busy:
            return
        if self.demo and k != "root":
            messagebox.showinfo("Sample workspace", "Choose your installed collection first.")
            return
        if not clear:
            path = filedialog.askdirectory(title="Choose " + k + " folder", mustexist=True)
            if not path:
                return
        if k == "root":
            self.demo = False
            self.paths = {"root": path}
        elif clear:
            self.paths.pop(k, None)
        else:
            self.paths[k] = path
        self.reset(keep=True)

    def run(self, fn, done):
        self.busy = True
        self.apply_btn.config(state="disabled")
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
            self.win.protocol("WM_DELETE_WINDOW", self.win.destroy)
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
            b.config(text=short if len(short) < 24 else "…" + short[-22:])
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
                    remove=sorted(self.removed),
                    accepted=self.accepted,
                    ai=ai,
                )
            )
            return job, history(root)

        self.run(load, self.loaded)

    def loaded(self, pair):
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
        path = "Sample workspace   /   Read only" if self.demo else str(self.job.current.root)
        if len(path) > 72:
            path = "…" + path[-71:]
        self.subtitle.config(text=f"{path}     •     {r['installed']} installed")
        self.model_label.config(
            text=a["warning"]
            or f"{a['engine']}  ·  {a['compared']} pair{'s' if a['compared'] != 1 else ''}"
            + ("  ·  limited" if a["truncated"] else "")
            + (f"  ·  {a['unchecked']} need AI" if a["unchecked"] else "")
        )
        count = len(r["issues"]) + len(a["findings"]) + len(r["blocked"])
        for card, num in zip(
            self.cards,
            [r["projected"], len(r["changes"]), len(r["impacted"]), count],
            strict=False,
        ):
            card.config(text=str(num))
        readonly = self.demo or protected(self.job.current.root)
        allow = not (readonly or r["blocked"] or not r["changes"])
        self.repair_btn.pack_forget()
        self.undo_btn.pack_forget()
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
        score = r["health"]["score"]
        self.subtitle.config(
            text=f"Health  {score if score is not None else '—'}/100     •     {r['installed']} installed     •     "
            + path
            + ("   •   Managed / read only" if readonly and not self.demo else "")
        )
        if self.repair_mode:
            summary = r["repair_summary"]
            self.title.config(text="Repair preview")
            self.subtitle.config(
                text=f"Health  {summary['before']} → {summary['after']} / 100    •    {len(summary['added'])} additions    •    {len(summary['unavailable'])} unavailable    •    {summary['source'][:55]}"
            )
        self.apply_btn.config(
            state="normal" if allow else "disabled",
            text="Restore"
            if self.restore_id
            else "Apply repair"
            if self.repair_mode
            else "Apply plan",
        )
        self.render()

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
                    ["Validation", i["folder"], i["message"], i["level"].title()],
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
        for key, b in self.tabs.items():
            b.config(
                bg=NAV if self.tab == key else BG,
                fg=WHITE if self.tab == key else MUTED,
            )
        cols = {
            "Links": ["Caller", "Reads", "Link type", "Result"],
            "Changes": ["Skill", "File", "Plan", "File action"],
            "Impact": ["Affected", "Depends on", "Distance", "Hops"],
            "Skills": ["Folder", "Skill name", "Files", "State"],
            "Review": ["Category", "Location", "Details / peer", "Priority"],
            "History": ["UTC time", "Folders", "Operation", "Snapshot"],
        }
        for c, title in zip("abcd", cols[self.tab], strict=False):
            self.tree.heading(c, text=title, anchor="w")
        self.tree.delete(*self.tree.get_children())
        self.visible = []
        q = self.query.get().strip().lower()
        for values, data, warn in self.rows():
            if q and q not in " ".join(map(str, values)).lower():
                continue
            self.tree.insert(
                "",
                "end",
                iid=str(len(self.visible)),
                values=values,
                tags=("warn" if warn else "normal",),
            )
            self.visible.append(data)
        if self.visible:
            self.tree.selection_set("0")
            self.tree.focus("0")
        self.detail()
        if self.job:
            r = self.job.report
            msg = (
                "Blocked   •   Open Review"
                if r["blocked"]
                else "Preview only   •   Files unchanged"
            )
            if self.restore_id:
                msg = "Restoring " + self.restore_id[:10] + "   •   Preview only"
            self.status.config(
                text=f"{len(self.visible)} rows     /     {len(r['skipped'])} excluded     /     {msg}"
            )

    def current(self):
        ids = self.tree.selection()
        return self.visible[int(ids[0])] if ids else None

    def detail(self, event=None):
        v = self.current()
        t = self.tab
        act = ""
        heading = "Evidence"
        if v is None:
            heading = "No matching rows"
            body = {
                "History": "Completed changes and restore points will appear here.",
                "Changes": "Choose an incoming folder or preview a removal from Skills.",
                "Links": "No explicit relative links to another SKILL.md found.",
                "Impact": "No referencing skill was found for this selection.",
            }.get(t, "Clear the filter or choose a different view.")
        elif t == "Links":
            heading = "Link evidence"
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
            heading = "Package details"
            body = f"{v.folder}\n{v.info()['description']}\n\nSHA-256   {v.hash}\n" + "\n".join(
                v.files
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
        self.heading.config(text=heading)
        self.act.pack_forget()
        if act:
            self.act.config(text=act)
            self.act.pack(side="right")
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", body)
        self.text.config(state="disabled")

    def action(self):
        v = self.current()
        if self.busy or self.demo or not v:
            return
        if self.tab == "Links":
            self.accepted.symmetric_difference_update({v["id"]})
        elif self.tab == "Skills":
            self.removed.symmetric_difference_update({v.folder})
            self.select("Impact")
        elif self.tab == "History":
            self.repair_mode = None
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
    App(root)
    root.mainloop()
