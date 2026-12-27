"""One command palette, one read-only workspace for advanced analysis."""

import tkinter as tk
from collections import Counter
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from tkinter import messagebox, ttk

from . import APP_NAME, preferences
from .discovery import discover
from .intelligence import inspect_plan
from .palette import colors as c
from .ui import Button, face, label, rounded

PAGES = [
    "Task simulator",
    "Skill Doctor",
    "Permissions",
    "Context & duplicates",
    "Updates",
    "Agent compatibility",
]
ALIASES = [
    "before after simulation ai",
    "smart merge conflicts fixes recommendations",
    "privacy security injection safety",
    "tokens optimizer overlap similar copies duplicate detection",
    "changes behavior monitor",
    "multi agent integrations",
]


def window(app, title, w, h):
    root = app.win
    win = tk.Toplevel(root, bg=c.BG)
    win.title(APP_NAME + "   /   " + title)
    win.geometry(
        f"{w}x{h}+{max(0, root.winfo_rootx() + (root.winfo_width() - w) // 2)}+{max(0, root.winfo_rooty() + (root.winfo_height() - h) // 2)}"
    )
    win.transient(root)
    win.bind("<Escape>", lambda _: win.destroy())
    return win


def entry(parent):
    return tk.Entry(
        parent,
        bg=c.WHITE,
        fg=c.INK,
        bd=0,
        highlightthickness=1,
        highlightbackground=c.LINE,
        highlightcolor=c.ACCENT,
        insertbackground=c.INK,
        font=face(15),
    )


def listing(parent, multiple=False):
    return tk.Listbox(
        parent,
        highlightthickness=0,
        bd=0,
        selectmode="multiple" if multiple else "browse",
        exportselection=False,
        activestyle="none",
        font=face(17),
        bg=c.WHITE,
        fg=c.INK,
        selectbackground=c.TINT,
        selectforeground=c.DEEP,
        selectborderwidth=0,
    )


def commands(app):
    win = window(app, "Commands", 534, 462)
    win.grab_set()
    main = tk.Frame(win, bg=c.BG)
    main.pack(fill="both", expand=True, padx=18, pady=18)
    label(main, "Tools & commands", 19, c.INK, True).pack(fill="x", pady=(0, 10))
    search = entry(main)
    search.pack(fill="x", ipady=9)
    label(
        main, "Type to filter     ↑ ↓  Navigate     Enter  Open     Esc  Close", 12, c.MUTED
    ).pack(side="bottom", pady=(10, 0))
    outer, inside = rounded(main, px=9, py=9)
    outer.pack(fill="both", expand=True, pady=(10, 0))
    box = listing(inside)
    bar = ttk.Scrollbar(inside, command=box.yview)
    box.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y")
    box.pack(fill="both", expand=True)
    actions = []
    if app.job:
        actions.extend(
            (name, lambda i=i: Studio(app, i), ALIASES[i]) for i, name in enumerate(PAGES)
        )
        actions.append(
            (
                "Replay lab",
                app.lab,
                "benchmark test investigate smart update activity black box github actions",
            )
        )
        actions.append(("Simulation profiles", lambda: profiles(app), "coding design research"))
    actions.append(
        (
            "Light mode" if app.settings["dark"] else "Dark mode",
            app.change_theme,
            "theme appearance",
        )
    )
    if app.monitor.active or app.monitor.eligible():
        actions.append(
            (
                "Stop live monitoring"
                if app.monitor.active
                else "Watch this collection every 15 seconds",
                app.monitor.toggle,
                "live monitor",
            )
        )
    actions.extend(
        [
            ("Scan all folders", app.system_scan, "health agents"),
            ("Choose installed skills", lambda: app.pick("root"), "watch folder"),
            ("Open sample", app.open_demo, "demo"),
            (
                "Quick tour",
                app.quick_tour,
                "welcome guide onboarding tutorial getting started help F1",
            ),
        ]
    )
    if app.job:
        actions.extend(
            [
                ("Dependency map", app.graph, "links"),
                ("Rescan", app.scan, "refresh"),
                ("Export JSON", app.export, "report"),
            ]
        )
        actions.extend((name, lambda k=name: app.select(k), "") for name in app.tabs)
    for path in discover():
        actions.append(
            (
                "Open  " + path.replace(str(Path.home()), "~"),
                lambda p=path: app.open_root(p),
                "agent collection",
            )
        )
    visible = []

    def fill(event=None):
        if event and event.keysym in ("Up", "Down", "Return"):
            return
        visible.clear()
        box.delete(0, "end")
        for title, fn, aliases in actions:
            if all(s in (title + " " + aliases).lower() for s in search.get().lower().split()):
                visible.append(fn)
                box.insert("end", "  " + title)
        box.selection_set(0)

    def move(n):
        pos = box.curselection()
        i = max(0, min(len(visible) - 1, (pos[0] if pos else 0) + n))
        box.selection_clear(0, "end")
        box.selection_set(i)
        box.see(i)
        return "break"

    def pick(_):
        if box.curselection():
            fn = visible[box.curselection()[0]]
            win.destroy()
            if not app.busy:
                fn()

    fill()
    search.bind("<KeyRelease>", fill)
    search.bind("<Up>", lambda _: move(-1))
    search.bind("<Down>", lambda _: move(1))
    win.bind("<Return>", pick)

    def click(event):
        i = box.nearest(event.y)
        if i >= 0 and (rect := box.bbox(i)) and rect[1] <= event.y < rect[1] + rect[3]:
            pick(event)

    box.bind("<ButtonRelease-1>", click)
    search.focus_set()
    return win


def profiles(app):
    win = window(app, "Profiles", 510, 532)
    win.grab_set()
    pane = tk.Frame(win, bg=c.BG)
    pane.pack(fill="both", expand=True, padx=22, pady=22)
    label(pane, "Simulation profiles", 22, c.INK, True).pack(fill="x")
    label(
        pane, "Choose folders for task estimates. Agent settings stay unchanged.", 13, c.MUTED
    ).pack(fill="x", pady=(6, 16))
    items = app.job.current.items | app.job.after
    groups = preferences.profiles(items, app.settings["profiles"])
    keys = sorted(items)
    name = ttk.Combobox(pane, values=list(groups), font=face(14))
    name.pack(fill="x")
    footer = tk.Frame(pane, bg=c.BG)
    footer.pack(side="bottom", fill="x")
    box = listing(pane, True)
    bar = ttk.Scrollbar(pane, command=box.yview)
    box.configure(yscrollcommand=bar.set)
    bar.pack(side="right", fill="y", pady=12)
    box.pack(fill="both", expand=True, pady=12)
    for key in keys:
        box.insert("end", key)

    def load(_=None):
        box.selection_clear(0, "end")
        for i, k in enumerate(keys):
            if k in groups.get(name.get(), []):
                box.selection_set(i)

    def save(remove=False):
        title = name.get().strip()
        if not title or len(title) > 48 or title.lower() == "all skills":
            messagebox.showerror(
                "Profiles",
                "Use a profile name of 1–48 characters other than All skills.",
                parent=win,
            )
            return
        custom = dict(app.settings["profiles"])
        if remove:
            custom.pop(title, None)
        else:
            custom[title] = [keys[i] for i in box.curselection()]
        data = dict(app.settings, profiles=custom)
        try:
            preferences.save(data)
        except (ValueError, OSError) as e:
            messagebox.showerror("Profiles", str(e), parent=win)
            return
        app.settings = data
        win.destroy()

    name.bind("<<ComboboxSelected>>", load)
    name.current(0)
    load()
    Button(footer, "Save profile", save, "check", "primary").pack(side="right")
    Button(footer, "Remove override", lambda: save(True), "undo", "quiet").pack(side="left")
    return win


class Studio:
    def __init__(self, app, page=0):
        self.job = app.job
        self.ai = app.ai.get()
        self.watch = list(app.monitor.last)
        self.data = None
        self.page = page
        self.win = w = window(app, "Analysis", 968, 644)
        w.minsize(800, 510)
        w.grab_set()
        wrap = tk.Frame(w, bg=c.BG)
        wrap.pack(fill="both", expand=True, padx=23, pady=20)
        head = tk.Frame(wrap, bg=c.BG)
        head.pack(fill="x", pady=(0, 15))
        self.title = label(head, PAGES[page], 24, c.INK, True)
        self.title.pack(side="left")
        self.engine = label(head, "", 13, c.MUTED)
        self.engine.pack(side="right")
        side = tk.Frame(wrap, bg=c.BG)
        side.pack(side="left", fill="y", padx=(0, 17))
        self.buttons = []
        for i, (title, glyph) in enumerate(
            zip(
                PAGES,
                ["overview", "spark", "shield", "skills", "changes", "link"],
                strict=True,
            )
        ):
            b = Button(side, title, lambda i=i: self.select(i), glyph, "nav", 198, 40, size=13)
            b.pack(pady=2)
            self.buttons.append(b)
        label(side, "Local analysis\nRead-only snapshot", 13, c.MUTED, justify="left").pack(
            side="bottom", anchor="w", padx=12, pady=8
        )
        right = tk.Frame(wrap, bg=c.BG)
        right.pack(side="left", fill="both", expand=True)
        self.form = tk.Frame(right, bg=c.BG)
        self.groups = preferences.profiles(
            self.job.current.items | self.job.after, app.settings["profiles"]
        )
        self.profile = ttk.Combobox(
            self.form,
            values=["All skills", *self.groups],
            state="readonly",
            font=face(13),
            width=12,
        )
        self.profile.current(0)
        self.profile.pack(side="left", fill="y", padx=(0, 8))
        self.go = Button(self.form, "Simulate", self.run, "impact", "primary")
        self.go.pack(side="right", padx=(8, 0))
        self.task = entry(self.form)
        self.task.pack(fill="x", expand=True, ipady=8)
        self.task.insert(0, "Prepare a release summary for internal review" if app.demo else "")
        self.task.bind("<Return>", lambda _: self.run())
        self.profile.bind("<<ComboboxSelected>>", lambda _: self.render())
        self.task.bind(
            "<KeyRelease>", lambda _: self.render() if self.data and self.page == 0 else None
        )
        self.card, area = rounded(right, px=17, py=14)
        self.card.pack(fill="both", expand=True)
        self.text = tk.Text(
            area,
            bg=c.WHITE,
            fg=c.MID,
            font=face(14),
            wrap="word",
            bd=0,
            highlightthickness=0,
            spacing3=5,
            width=10,
            height=5,
            selectbackground=c.TINT,
            selectforeground=c.INK,
        )
        scroll = ttk.Scrollbar(area, command=self.text.yview)
        self.text.config(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)
        for tag, color, size, strong in [
            ("h", c.INK, 16, True),
            ("muted", c.MUTED, 13, False),
            ("accent", c.DEEP, 14, True),
            ("warn", c.AMBER, 14, True),
            ("ok", c.GREEN, 14, True),
            ("alert", c.RED, 14, True),
        ]:
            self.text.tag_configure(
                tag, foreground=color, font=face(size, strong), spacing1=9 if tag == "h" else 1
            )
        self.text.tag_configure(
            "compare", font=face(15, True), tabs=("230", "365"), foreground=c.INK, spacing3=9
        )
        for key, color in [("columns", c.DEEP), ("increase", c.AMBER), ("change", c.BLUE)]:
            self.text.tag_configure(
                key,
                font=face(15, True),
                tabs=("230", "365"),
                spacing3=9,
                foreground=color,
                background=c.SOFT if key == "columns" else c.WHITE,
            )
        self.select(page)
        self.run()

    def select(self, page):
        self.page = page
        self.title.config(text=PAGES[page])
        for i, btn in enumerate(self.buttons):
            btn.on = i == page
            btn.paint()
        if page == 0:
            self.form.pack(fill="x", pady=(0, 13), before=self.card)
        else:
            self.form.pack_forget()
        self.render()

    def run(self):
        if str(self.go["state"]) == "disabled":
            return
        self.go.config(state="disabled")
        self.engine.config(text="Analyzing locally…")
        self.data = None
        self.render()
        task = self.task.get().strip()
        profile = self.profile.get()
        group = self.groups.get(profile)
        result = Queue()

        def work():
            try:
                result.put(inspect_plan(self.job, task, self.ai, group))
            except Exception as e:
                result.put(e)

        def done():
            try:
                data = result.get_nowait()
            except Empty:
                self.win.after(70, done)
                return
            self.go.config(state="normal")
            self.request = task, profile
            self.data = data
            self.engine.config(
                text="Analysis stopped"
                if isinstance(data, Exception)
                else ("MiniLM + reranker" if data.get("reranked") else data["engine"])
                + "   ·   "
                + data["analysis"]["engine"]
            )
            self.render()

        Thread(target=work, daemon=True).start()
        done()

    def render(self):
        view = self.text
        view.config(state="normal")
        view.delete("1.0", "end")

        def line(value, tag="body"):
            view.insert("end", str(value) + "\n", tag)

        d = self.data
        if d is None:
            line("Reading the selected collection…", "muted")
        elif isinstance(d, Exception):
            line(d, "alert")
        else:
            for note in [d["warning"], d["analysis"]["warning"]]:
                if note:
                    line(note, "warn")
            show_page(self, d, line)
        view.yview_moveto(0)
        view.config(state="disabled")


def show_body_review(review, line):
    line("Duplicate & similarity review", "h")
    n = review["compared"]
    share = review["extra"] / n if n else 0
    line(
        f"{review['unique']} distinct texts    ·    {review['extra']} extra copies ({share:.1%})    ·    {n} compared",
        "accent",
    )
    line(
        "Ignores YAML and normalizes whitespace. Check scripts and relative links before combining skills.",
        "muted",
    )
    if review["skipped"]:
        line(f"{review['skipped']} invalid or empty skills excluded.", "muted")
    if review["groups"]:
        line("Matching instruction text", "h")
        for group in review["groups"]:
            line(f"{len(group)} files    ·    " + "   /   ".join(group))
    line("Similar text    ·    review only", "h")
    line(
        "Shared word pairs can reflect a common template. Compare what each skill actually does.",
        "muted",
    )
    if review["limited"]:
        line(
            "Partial similarity scan. Try a smaller folder. Exact groups are complete.", "warn"
        )
    if not review["similar"]:
        line("No close matches found among the texts compared.")
    if review["similar_count"] > len(review["similar"]):
        line(
            f"Showing the top {len(review['similar'])} of {review['similar_count']} pairs.",
            "muted",
        )
    for row in review["similar"]:
        line(f"{row['percent']}%    ·    {row['reason']}    ·    {row['a']}   ↔   {row['b']}")


def show_page(studio, d, line):
    page = studio.page
    if page == 0:
        if not d.get("simulation") or studio.request != (
            studio.task.get().strip(),
            studio.profile.get(),
        ):
            line("What would you like to do?", "h")
            line(
                "Describe your task in English, then select Simulate. Include the action and the tool or output you need."
            )
            line(
                "Compare installed skills to the current preview. Add incoming skills on the main screen to see proposed changes.",
                "muted",
            )
            return
        before, after = [d["simulation"][k] for k in ("before", "after")]
        line("Estimated impact\tBefore\tAfter", "columns")
        for name, key in [
            ("Relevant skills", "skills"),
            ("Possible conflicts", "conflicts"),
            ("Estimated tokens", "tokens"),
            ("Sharing signals", "sharing"),
            ("Approval requests", "approval"),
            ("Approval bypass", "bypass"),
        ]:

            def value(row, key=key):
                return row.get(key, row["signals"].get(key))

            a, b = value(before), value(after)
            tag = (
                "compare"
                if a == b
                else "increase"
                if b > a and key in {"conflicts", "sharing", "bypass"}
                else "change"
            )
            line(
                f"{name}\t{a:,}\t{b:,}" + ("   Δ " + format(b - a, "+,") if a != b else ""), tag
            )
        line(
            "Estimates only. No skill executed. Tokens use about four UTF-8 bytes each.",
            "muted",
        )
        for title, row in [("After", after), ("Before", before)]:
            line(title + "   /   Task matches", "h")
            if not row["matches"]:
                line(
                    row.get("clarification")
                    or "No clear match. Try adding a tool name or a specific goal.",
                    "muted",
                )
            if title == "After" and row.get("close_choices"):
                first, second = row["close_choices"]
                line(
                    f"Close match. Add ${first} or ${second} to your task to put it first.",
                    "muted",
                )
            for hit in row["matches"]:
                line(f"{hit['folder']}    ·    {hit['score']:.2f} relevance", "accent")
                reasons = []
                if hit.get("copies"):
                    reasons.append(f"{len(hit['copies'])} identical copies grouped")
                if hit.get("action"):
                    reasons.append("Action  ·  " + hit["action"])
                inferred = sorted(set(hit.get("concepts", [])) - set(hit["terms"]))
                if inferred:
                    reasons.append("Related concept  ·  " + ", ".join(inferred))
                if hit["terms"]:
                    reasons.append("Matched terms  ·  " + ", ".join(hit["terms"]))
                line("     ".join(reasons) or "Semantic match", "muted")
            if row["dependencies"]:
                line("Required   ·   " + ", ".join(row["dependencies"]))
            if row["missing"]:
                line("Missing or excluded   ·   " + ", ".join(row["missing"]), "warn")
            if row["analysis"]["unchecked"] or row["analysis"]["truncated"]:
                line("Conflict review incomplete. Check the model and analysis limits.", "warn")
            for m in row["analysis"]["findings"]:
                line(m["reason"], "warn")
                for item in [m["a"], m["b"]]:
                    line(f"{item['folder']}:{item['line']}   {item['text']}")
            for item in row["permissions"][:30]:
                line(
                    f"{item['kind']}   ·   {item['folder']}/{item['file']}:{item['line']}",
                    "muted",
                )
    elif page == 1:
        line("Smart Merge   /   Review drafts", "h")
        line(
            "Drafts never edit your files. Resolve the policy with the owner before applying any wording.",
            "muted",
        )
        if not d["merges"]:
            line("No conflict drafts for this preview.")
        for row in d["merges"]:
            line(row["reason"], "warn")
            for a in row["evidence"]:
                line(f"{a['folder']}:{a['line']}   {a['text']}")
            line(row["draft"], "accent")
        line("Suggested fixes", "h")
        for row in d["doctor"]:
            line(row["issue"], "warn")
            line(row["fix"])
        if not d["doctor"]:
            line("No structural fixes suggested.")
        line("Based on your collection", "h")
        for tip in d["recommendations"]:
            line(tip["suggestion"], "accent")
            line("Related   ·   " + ", ".join(tip["based_on"]), "muted")
        if not d["recommendations"]:
            line("No additional recommendations.")
    elif page == 2:
        line("Permission inspector   /   Privacy radar", "h")
        line(
            "Text signals, not granted permissions. Review surrounding instructions. Scripts and code blocks are outside this scan.",
            "muted",
        )
        rows = d["permissions"]
        if not rows:
            line("No matching instructions found.")
        counts = Counter(r["kind"] for r in rows)
        for kind, n in counts.most_common():
            line(f"{kind}    ·    {n}", "accent")
        if any(v >= 250 for v in Counter(r["folder"] for r in rows).values()):
            line("A skill reached the 250-signal limit.", "warn")
        if len(rows) > 500:
            line(
                "Showing the first 500 signals. Use the CLI to see all collected signals.",
                "warn",
            )
        for row in sorted(rows, key=lambda r: r["level"])[:500]:
            line(
                f"{row['kind']}    ·    {row['folder']}/{row['file']}:{row['line']}",
                "warn" if row["level"] == "high" else "h",
            )
            line(row["excerpt"])
    elif page == 3:
        b = d["budget"]
        line(f"{b['total']:,} estimated tokens   /   All SKILL.md files", "h")
        line("Four UTF-8 bytes per token. Actual loading and billing vary by agent.", "muted")
        show_body_review(d["body_review"], line)
        line("Package and purpose matches", "h")
        line(
            "Compare scripts and dependencies before consolidating similar descriptions.",
            "muted",
        )
        if not d["duplicates"]:
            line("No strong matches.")
        if len(d["duplicates"]) > 300:
            line("Showing the first 300 matches. Use the CLI for all comparisons.", "warn")
        for row in d["duplicates"][:300]:
            line(f"{row['a']}   ↔   {row['b']}", "accent")
            line(f"{row['kind']}   ·   {row['similarity']:.2f} similarity")
        line("Context optimizer", "h")
        if not b["repeats"]:
            line("No shared paragraphs over the length threshold.")
        for row in b["repeats"]:
            line(
                f"~{row['estimated_saving']:,} repeated tokens   ·   "
                + ", ".join(row["folders"]),
                "warn",
            )
            line(row["preview"] + "…")
        line("Largest instructions", "h")
        line(
            "Move optional examples into linked references when the agent supports on-demand reading.",
            "muted",
        )
        for key, n in b["sizes"].items():
            line(f"{n:,}    ·    {key}")
    elif page == 4:
        for title, rows in [
            ("Proposed changes", d["updates"]),
            ("Latest monitored changes", studio.watch),
        ]:
            line(title, "h")
            if not rows:
                line("No updates in this snapshot.")
            for row in rows:
                line(row["folder"] + "    ·    " + row["action"], "accent")
                line(", ".join(row["files"]), "muted")
                for key, sign, style in [("removed", "−", "warn"), ("added", "+", "ok")]:
                    for rule in row[key]:
                        line(sign + "   " + rule, style)
        line(
            "To monitor, open an installed collection without pending edits. Choose Watch from Tools.",
            "muted",
        )
    else:
        line("Portability checks", "h")
        line(
            "Checks common SKILL.md conventions and agent-specific references. Use Tools to switch between detected agent folders. Runtime support may vary.",
            "muted",
        )
        if not d["portability"]:
            line("No portability notes.")
        for row in d["portability"]:
            line(row["folder"], "accent")
            for check in row["checks"]:
                line(check)
