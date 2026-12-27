"""Replay Lab. All experiments run against the current in-memory preview."""

import tkinter as tk
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from tkinter import filedialog, messagebox, ttk

from .cases import SAMPLE, activity, import_log, read_suite, validate, write_suite
from .checks import Replay, top
from .discovery import protected
from .palette import colors as c
from .studio import entry, window
from .ui import Button, face, fit, label, rounded

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / "replay/skill-check.yml"
BENCHMARK_WORKFLOW = ROOT / ".github/workflows/skill-check.yml"
PAGES = ("My benchmark", "Smart update", "Activity", "GitHub Actions")
HINTS = (
    "Check which skill would handle each task before and after a change.",
    "Find a group of changes that passes your tests and adds no new warnings.",
    "Inspect a log you choose. Nothing is recorded in the background.",
    "Check proposed changes on pull requests using a trusted set of tasks.",
)


def count(n, unit):
    return f"{n} {unit}" if n == 1 else f"{n} {unit}s"


def area(parent):
    frame = tk.Frame(parent, bg=parent["bg"])
    frame.pack(fill="x")
    return frame


class Lab:
    def __init__(self, app):
        self.app = app
        self.job = app.job
        self.key = str(self.job.current.root)
        self.rows = app.benchmarks.setdefault(self.key, validate(SAMPLE) if app.demo else [])
        self.win = window(
            app,
            "Replay lab",
            min(1090, app.win.winfo_screenwidth() - 60),
            min(742, app.win.winfo_screenheight() - 90),
        )
        self.win.minsize(850, 550)
        self.win.grab_set()
        self.busy = False
        self.page = 0
        self.result = self.choice = self.log = None
        self.causes = {}
        self.expanded = set()
        self.simple = tk.StringVar()
        self.file_label = tk.StringVar()
        self.sample = False
        if app.demo:
            self.log = import_log(ROOT / "demo/activity.jsonl")
            self.sample = True
        main = tk.Frame(self.win, bg=c.BG)
        main.pack(fill="both", expand=True, padx=24, pady=18)
        bar = area(main)
        label(bar, "Replay lab", 24, c.INK, True).pack(side="left")
        label(bar, "", 13, c.AMBER, True, textvariable=self.file_label).pack(
            side="left", padx=14
        )
        label(
            bar,
            (
                "Sample collection"
                if app.demo
                else fit(bar, self.job.current.root.name, face(13), 220)
            )
            + "    /    Simulation only",
            13,
            c.MUTED,
        ).pack(side="right")
        nav = area(main)
        self.tabs = []
        for i, text in enumerate(PAGES):
            b = Button(nav, text, lambda i=i: self.show(i), kind="quiet", height=36)
            b.pack(side="left", pady=(14, 9), padx=(0, 5))
            self.tabs.append(b)
            self.win.bind(f"<Control-Key-{i + 1}>", lambda _, i=i: self.show(i))
        self.hint = label(main, "", 15, c.MID)
        self.prompt = tk.Frame(main, bg=c.BG)
        self.try_btn = Button(
            self.prompt, "Test task", self.try_task, "arrow", "primary", height=43
        )
        self.try_btn.pack(side="right", padx=(10, 0))
        self.field = entry(self.prompt)
        self.field.config(textvariable=self.simple)
        self.field.pack(side="left", fill="x", expand=True, ipady=10)
        self.placeholder = label(
            self.field,
            "Type a task in English to compare skill matches…",
            15,
            c.MUTED,
            cursor="xterm",
        )
        self.placeholder.bind("<Button-1>", lambda _: self.field.focus_set())
        self.simple.trace_add("write", lambda *_: self.prompt_hint())
        self.field.bind("<Return>", lambda _: self.try_task())
        self.field.bind("<FocusIn>", lambda _: self.prompt_hint())
        self.field.bind("<FocusOut>", lambda _: self.prompt_hint())
        self.prompt_hint()
        self.status = label(main, "", 13, c.MUTED)
        self.status.pack(side="bottom", fill="x", pady=(12, 0))
        body = self.body = tk.Frame(main, bg=c.BG)
        body.pack(fill="both", expand=True)
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        outer, left = rounded(body, px=14, py=14)
        outer.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        self.heading = label(left, "", 16, c.INK, True)
        self.heading.pack(fill="x")
        self.caption = label(left, "", 13, c.MUTED)
        self.caption.pack(fill="x", pady=(4, 10))
        self.tools = tk.Frame(left, bg=c.WHITE)
        self.tools.pack(side="bottom", fill="x", pady=(10, 0))
        style = ttk.Style(self.win)
        style.configure(
            "Lab.Treeview",
            background=c.WHITE,
            fieldbackground=c.WHITE,
            foreground=c.MID,
            borderwidth=0,
            relief="flat",
            rowheight=40,
            font=face(14),
        )
        style.map(
            "Lab.Treeview", background=[("selected", c.TINT)], foreground=[("selected", c.DEEP)]
        )
        self.box = ttk.Treeview(
            left, style="Lab.Treeview", show="tree", height=4, selectmode="browse"
        )
        self.box.column("#0", width=270, minwidth=100)
        self.box.tag_configure("warning", foreground=c.AMBER)
        self.box.tag_configure("good", foreground=c.GREEN)
        scroll = ttk.Scrollbar(left, command=self.box.yview)
        self.box.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.box.pack(side="left", fill="both", expand=True)
        self.box.bind("<<TreeviewSelect>>", lambda _: self.detail())
        self.box.bind(
            "<Double-Button-1>",
            lambda e: (
                self.edit(self.index())
                if self.page == 0 and self.box.identify_row(e.y)
                else None
            ),
        )
        outer, right = rounded(body, px=18, py=16)
        outer.grid(row=0, column=1, sticky="nsew")
        self.actions = tk.Frame(right, bg=c.WHITE)
        self.actions.pack(side="bottom", fill="x", pady=(12, 0))
        self.text = tk.Text(
            right,
            width=1,
            height=1,
            wrap="word",
            bd=0,
            highlightthickness=1,
            highlightbackground=c.WHITE,
            highlightcolor=c.ACCENT,
            bg=c.WHITE,
            fg=c.MID,
            font=face(15),
            spacing3=6,
            padx=4,
            insertwidth=0,
        )
        scroll = ttk.Scrollbar(right, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(fill="both", expand=True)
        for name, size, color in [
            ("title", 21, c.INK),
            ("sub", 15, c.INK),
            ("accent", 14, c.DEEP),
            ("good", 14, c.GREEN),
            ("warn", 14, c.AMBER),
            ("code", 14, c.MID),
        ]:
            self.text.tag_configure(
                name,
                font=face(size, name != "code", name == "code"),
                foreground=color,
                spacing1=8 if name == "sub" else 0,
            )
        self.show(0)
        if self.rows:
            self.check()
        self.field.focus_set()

    def prompt_hint(self):
        if self.simple.get():
            self.placeholder.place_forget()
        else:
            self.placeholder.place(x=10, rely=0.5, anchor="w")

    def try_task(self):
        if self.busy:
            return
        text = self.simple.get().strip()
        if not text:
            self.field.focus_set()
            self.status.config(
                text="Type a task first, or use Add task to enter an expected skill."
            )
            return
        for i, row in enumerate(self.rows):
            if " ".join(row["task"].casefold().split()) == " ".join(text.casefold().split()):
                self.show(0, i)
                self.status.config(text="This task is already in your list.")
                return
        try:
            self.rows[:] = validate([*self.rows, {"task": text}])
        except ValueError as exc:
            self.status.config(text=str(exc))
            return
        self.simple.set("")
        self.invalidate(len(self.rows) - 1)
        self.check()

    def toggle_details(self, n):
        self.expanded.symmetric_difference_update({n})
        self.detail()

    def button(self, where, name, fn, primary=False):
        b = Button(where, name, fn, kind="primary" if primary else "plain", height=35, size=13)
        b.pack(side="left", padx=(0, 5))
        if self.busy:
            b.config(state="disabled")
        return b

    def work(self, fn, done):
        if self.busy:
            return
        self.busy = True
        q = Queue()
        self.show(self.page, self.index())
        self.status.config(text="Checking locally…")

        def run():
            try:
                q.put(("done", fn(lambda s: q.put(("progress", s)))))
            except Exception as exc:
                q.put(("error", str(exc)))

        def poll():
            try:
                while True:
                    kind, value = q.get_nowait()
                    if kind == "progress":
                        self.status.config(text=value)
                        continue
                    self.busy = False
                    if kind == "done":
                        done(value)
                    else:
                        self.show(self.page, self.index())
                        messagebox.showerror("Check stopped", value, parent=self.win)
                    return
            except Empty:
                self.win.after(60, poll)

        Thread(target=run, daemon=True).start()
        self.win.after(60, poll)

    def index(self):
        return int(next(iter(self.box.selection()), "0"))

    def show(self, i, pos=0):
        self.page = i
        for j, b in enumerate(self.tabs):
            b.on = j == i
            b.paint()
        self.hint.config(text=HINTS[i])
        self.hint.pack_forget()
        self.prompt.pack_forget()
        strip = self.prompt if i == 0 else self.hint
        strip.pack(before=self.body, fill="x", pady=(1, 15))
        self.try_btn.config(state="disabled" if self.busy else "normal")
        self.file_label.set("Unsaved tasks" if self.key in self.app.dirty else "")
        for w in self.tools.winfo_children():
            w.destroy()
        rows = []
        if i == 0:
            self.heading.config(text="Tasks")
            n = sum(not r["example"] for r in self.rows)
            tests = iter(self.result.current["tests"]) if self.result else None
            for r in self.rows:
                state = "Teach" if r["example"] else next(tests)["state"] if tests else "Test"
                rows.append(state + "   ·   " + r["task"])
            caption = f"{count(n, 'test')}   ·   {count(len(rows) - n, 'example')}"
            if self.result:
                review = sum(bool(t["reasons"]) for t in self.result.current["tests"])
                caption = f"{n - review}/{n} passed   ·   {review} to review"
                if len(rows) > n:
                    caption += f"   ·   {count(len(rows) - n, 'example')}"
            self.caption.config(text=caption)
            self.button(self.tools, "Add task", self.edit)
            self.button(self.tools, "Open", self.open)
            if rows:
                self.button(self.tools, "Save JSON", self.save, self.key in self.app.dirty)
        elif i == 1:
            self.heading.config(text="Update plan")
            self.caption.config(text=count(len(self.job.report["changes"]), "pending change"))
            rows = ["Summary"]
            for change in self.job.report["changes"]:
                k = change["folder"]
                state = (
                    ("Include" if k in self.choice["selected"] else "Hold")
                    if self.choice
                    else change["action"].capitalize()
                )
                rows.append(state + "   ·   " + k)
        elif i == 2:
            self.heading.config(text="Skill Black Box")
            self.caption.config(
                text="Simulated events"
                if self.sample
                else "Selected file only"
                if self.log
                else "No file selected"
            )
            rows = ["Summary"]
            if self.log:
                rows.extend(
                    e["status"].capitalize() + "   ·   " + e["skill"]
                    for e in self.log["events"]
                )
            self.button(self.tools, "Open JSONL", self.open_log, True)
            if self.log:
                self.button(self.tools, "Clear", lambda: self.set_log(None))
        else:
            self.heading.config(text="Pull request checks")
            self.caption.config(text="Setup guide")
            rows = ["1    Try locally", "2    Configure workflow", "3    Read the report"]
        self.box.delete(*self.box.get_children())
        for n, row in enumerate(rows):
            tags = ()
            if i == 0:
                if row.startswith(("Changed ", "Review ")):
                    tags = ("warning",)
                elif row.startswith(("Pass ", "Improved ")):
                    tags = ("good",)
            self.box.insert(
                "", "end", iid=str(n), text=fit(self.box, row, face(14), 235), tags=tags
            )
        if rows:
            current = str(min(pos, len(rows) - 1))
            self.box.selection_set(current)
            self.box.focus(current)
            self.box.see(current)
        if not self.busy:
            mode = "Local AI" if self.job.options["ai"] else "Rules & keywords"
            if self.result and (self.result.notes or self.result.current["guards"]):
                mode += "  ·  Limited coverage"
            self.status.config(
                text=mode
                + "      /      No skills executed      ·      Ctrl + 1–4 to switch tabs      ·      Esc to close"
            )
        self.detail()

    def say(self, text, tag=""):
        self.text.insert("end", str(text) + "\n", tag)

    def detail(self):
        for w in self.actions.winfo_children():
            w.destroy()
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        (self.task, self.smart, self.activity, self.ci)[self.page](self.index())
        if self.result and self.page in (0, 1):
            if self.page == 0:
                for guard in self.result.current["guards"][:4]:
                    self.say("Collection alert   /   " + guard, "warn")
            for note in sorted(self.result.notes):
                self.say(note, "warn")
        self.text.config(state="disabled")
        self.text.yview_moveto(0)

    def action(self, *args):
        self.button(self.actions, *args)

    def check(self, smart=False):
        def calculate(progress):
            r = self.result or Replay(self.job, self.rows, progress)
            r.progress = progress
            return r, r.smart() if smart else self.choice

        def finish(value):
            self.result, self.choice = value
            pos = self.index()
            if self.page == 0 and pos == 0:
                tests = iter(self.result.current["tests"])
                pos = next(
                    (
                        i
                        for i, row in enumerate(self.rows)
                        if not row["example"] and next(tests)["reasons"]
                    ),
                    pos,
                )
            self.show(self.page, pos)

        self.work(calculate, finish)

    def invalidate(self, pos=0, *, edited=True):
        if edited and self.rows:
            self.app.dirty.add(self.key)
        else:
            self.app.dirty.discard(self.key)
        self.expanded.clear()
        self.result = self.choice = None
        self.causes.clear()
        self.show(0, pos)

    def edit(self, pos=None, event=None):
        if self.busy:
            return
        if pos is not None and pos >= len(self.rows):
            return
        row = self.rows[pos] if pos is not None else event or {}
        w = window(self, "Edit task" if pos is not None else "Add task", 540, 346)
        w.grab_set()
        main = tk.Frame(w, bg=c.BG)
        main.pack(fill="both", expand=True, padx=22, pady=16)
        label(main, "Task to test", 16, c.INK, True).pack(fill="x", pady=(0, 8))
        task = tk.Text(
            main,
            height=3,
            width=1,
            font=face(15),
            wrap="word",
            bg=c.WHITE,
            fg=c.INK,
            insertbackground=c.INK,
            bd=0,
            padx=8,
            pady=6,
        )
        task.insert("1.0", row.get("task", ""))
        task.pack(fill="x")
        task.bind("<Tab>", lambda _: (task.tk_focusNext().focus_set(), "break")[1])
        label(main, "Expected first skill", 14, c.INK, True).pack(fill="x", pady=(14, 5))
        target = entry(main)
        target.insert(0, row.get("expected", ""))
        target.pack(fill="x", ipady=5)
        label(
            main,
            "Enter a skill name or folder, leave blank to track changes, or use '-' for no match.",
            12,
            c.MID,
            wraplength=480,
            justify="left",
        ).pack(fill="x", pady=(4, 6))
        teach = tk.BooleanVar(value=row.get("example", False))
        tk.Checkbutton(
            main,
            text="Teach the local ranker with this example. Exclude it from tests.",
            variable=teach,
            font=face(13),
            bg=c.BG,
            fg=c.MID,
            activebackground=c.BG,
            activeforeground=c.INK,
            selectcolor=c.WHITE,
        ).pack(anchor="w")

        def close():
            w.destroy()
            self.win.grab_set()

        w.bind("<Escape>", lambda _: close())
        w.protocol("WM_DELETE_WINDOW", close)

        def submit():
            updated = self.rows.copy()
            j = len(updated) if pos is None else pos
            updated[j : j + 1] = [
                dict(
                    task=task.get("1.0", "end-1c"),
                    expected=target.get().strip(),
                    example=teach.get(),
                )
            ]
            try:
                self.rows[:] = validate(updated)
            except ValueError as exc:
                messagebox.showerror("Check task", str(exc), parent=w)
                return
            close()
            self.invalidate(j)

        buttons = area(main)
        self.button(buttons, "Add to list" if pos is None else "Update task", submit, True)
        self.button(buttons, "Cancel", close)
        label(
            main,
            "Use Save JSON in My benchmark to keep tasks after closing the app.",
            12,
            c.MID,
        ).pack(fill="x", pady=(7, 0))
        task.focus_set()
        return w

    def remove(self, n):
        if messagebox.askyesno(
            "Remove task", "Remove this task from this session?", parent=self.win
        ):
            self.rows.pop(n)
            self.invalidate(n)

    def open(self):
        path = filedialog.askopenfilename(parent=self.win, filetypes=[("Benchmark", "*.json")])
        if not path:
            return
        try:
            data = read_suite(path)
            if self.rows and not messagebox.askyesno(
                "Open benchmark",
                "Replace this session’s tasks with the selected benchmark?",
                parent=self.win,
            ):
                return
            self.rows[:] = data
            self.invalidate(edited=False)
            if any(not r["example"] for r in data):
                self.check()
        except (ValueError, OSError) as exc:
            messagebox.showerror("Cannot open", str(exc), parent=self.win)

    def save(self, workflow=False, *, benchmark=False):
        path = filedialog.asksaveasfilename(
            parent=self.win,
            initialfile="benchmark-check.yml"
            if benchmark
            else ("skill-check.yml" if workflow else "benchmark.json"),
            defaultextension=".yml" if workflow else ".json",
        )
        if not path:
            return
        try:
            p = Path(path)
            if any(
                d and p.resolve().is_relative_to(d.root)
                for d in (self.job.current, self.job.source, self.job.baseline)
            ):
                raise ValueError("Choose a file outside the skill folders.")
            if workflow:
                template = BENCHMARK_WORKFLOW if benchmark else WORKFLOW
                content = template.read_text("utf8")
                with p.open("x", encoding="utf8") as f:
                    f.write(content)
            else:
                write_suite(p, self.rows)
                self.app.dirty.discard(self.key)
                self.show(self.page, self.index())
            self.status.config(text="Saved locally   /   " + p.name)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Cannot save", str(exc), parent=self.win)

    def warnings(self, result):
        for reason in result.get("guards", []):
            self.say(reason, "warn")
        shown = set()
        for warning in result["added"][:20]:
            if all(
                (loc["folder"], loc["file"], loc["line"], loc["text"]) in shown
                for loc in warning["locations"]
            ):
                continue
            if "guards" in result:
                self.say(warning["kind"], "warn")
            for loc in warning["locations"]:
                key = (loc["folder"], loc["file"], loc["line"], loc["text"])
                if key not in shown:
                    self.say(f"{loc['folder']}/{loc['file']}  ·  line {loc['line']}", "code")
                    self.say(loc["text"][:320])
                    shown.add(key)
        if len(result["added"]) > 20:
            self.say("Showing the first 20 warnings.")

    def task(self, n):
        say = self.say
        if not self.rows:
            say("Which skill will handle your task?", "title")
            say(
                "Enter a request above and press Enter. Replay will suggest a skill without running it."
            )
            say("Already know the right skill?", "sub")
            say(
                "Choose Add task to set an expected result. You can also open a saved JSON list."
            )
            if not self.job.current.items and not self.job.after:
                say(
                    "This folder contains no skills. Choose a collection in the workspace first.",
                    "warn",
                )
            self.action("Open saved tasks", self.open)
            return
        row = self.rows[n]
        idx = sum(not r["example"] for r in self.rows[:n])
        case = self.result.current["tests"][idx] if self.result and not row["example"] else None
        cause = self.causes.get(idx) if case else None
        if cause and cause["edits"]:
            if n in self.expanded:
                say(row["task"], "sub")
            self.cause(idx)
            self.action("Smart update", lambda: self.show(1), True)
            if n in self.expanded:
                self.warnings(case)
            self.action(
                "Hide details" if n in self.expanded else "Details",
                lambda: self.toggle_details(n),
            )
            self.action("Edit", lambda: self.edit(n))
            self.action("Remove", lambda: self.remove(n))
            return
        say(row["task"], "title")
        target = row["expected"]
        if target:
            say("Expected   /   " + ("No skill" if target == "-" else target))
        if row["example"]:
            say("Teaching example", "accent")
            say(
                "With local AI on, this example can influence similar requests. It is excluded from test results."
            )
        elif case:
            a, b = case["before"], case["after"]
            changed = top(a) != top(b)
            label = (
                "Review needed"
                if case["reasons"]
                else "Passed"
                if target
                else "Suggested skill"
            )
            say(
                label + "    /    " + (top(b) or "No match"),
                "warn" if case["reasons"] else "good",
            )
            if changed:
                say("Previously    " + (top(a) or "No match"))
            if case["reasons"]:
                if case["added"]:
                    say(" · ".join(dict.fromkeys(w["kind"] for w in case["added"])), "sub")
                    if not changed and top(b):
                        say("The skill selection stayed the same. The instructions changed.")
                if not case["ok"] or not case["added"]:
                    say(" · ".join(case["reasons"]))
                self.cause(idx)
                self.warnings(case)
            elif b["matches"]:
                first = b["matches"][0]
                pkg = self.job.after[first["folder"]]
                description = pkg.info()["description"]
                if description:
                    say(description[:310] + ("…" if len(description) > 310 else ""))
            if b["dependencies"]:
                say("Also uses   /   " + ", ".join(b["dependencies"]))
            if n in self.expanded:
                say("Ranking details", "sub")
                for m in b["matches"][:3]:
                    cues = ", ".join(m["concepts"] + m["terms"][:4])
                    say(
                        f"{m['folder']}   ·   {m['score']:.2f}"
                        + ("   ·   " + cues if cues else ""),
                        "code",
                    )
                    if "example_similarity" in m:
                        say(
                            f"Teaching example similarity {m['example_similarity']:.2f}   ·   original score {m['original_score']:.2f}"
                        )
                say("Higher scores mean a closer match.")
            if b["matches"]:
                self.action(
                    "Hide details" if n in self.expanded else "Details",
                    lambda: self.toggle_details(n),
                )
        else:
            say("Ready to check", "sub")
            say(
                "Run all tests to compare installed and proposed skills. Choose Save JSON to keep this list after closing the app."
            )
        if not self.result:
            self.action("Run tests", self.check, True)
        self.action("Edit", lambda: self.edit(n))
        self.action("Remove", lambda: self.remove(n))

    def cause(self, idx):
        if idx not in self.causes:
            if self.result.names:
                self.action("Find cause", lambda: self.diagnose(idx), True)
            else:
                self.say("This result is already present in the installed collection.")
            return
        r = self.causes[idx]
        if not r:
            self.say(
                "No new cause isolated. Check the installed result and expected skill.", "warn"
            )
            return
        if r["edits"]:
            self.say("What caused the warning?", "title")
        for edit in r["edits"]:
            self.say(f"{edit['folder']}/{edit['file']}   ·   line {edit['line']}", "accent")
            self.say("Proposed    " + (edit["new"] or "(deleted)"), "code")
            self.say("Restore       " + (edit["old"] or "(remove this addition)"), "code")
            self.say(
                "All checks passed in memory."
                if edit["passed"]
                else "Clears this symptom. Other checks need review."
            )
        self.say("Reproduced with   /   " + ", ".join(r["folders"]), "sub")
        self.say(
            "All checks pass without these changes."
            if r["without"]["passed"]
            else "Some checks still need review without these changes."
        )
        if r["bounded"]:
            self.say("Search limit reached. Other causes may exist.", "warn")
        if not r["edits"]:
            self.say("Hold these changes and review the source before retrying.")

    def diagnose(self, idx):
        def run(progress):
            self.result.progress = progress
            return self.result.investigate(idx)

        def finish(r):
            self.causes[idx] = r
            self.show(self.page, self.index())

        self.work(run, finish)

    def smart(self, n):
        say = self.say
        if not self.job.report["changes"]:
            say("No pending changes", "title")
            say(
                "Choose an incoming folder in the main window or preview a removal, then return here."
            )
            return
        if n:
            ch = self.job.report["changes"][n - 1]
            k = ch["folder"]
            say(k, "title")
            say(
                ch["action"].capitalize() + "   /   " + count(len(ch["files"]), "changed file"),
                "accent",
            )
            if self.choice:
                say(
                    "Included in the passing selection."
                    if k in self.choice["selected"]
                    else "On hold. See Summary for the full plan’s warnings."
                )
            for file in ch["files"]:
                say(file["file"], "code")
            return
        if not any(not r["example"] for r in self.rows):
            say(
                "No tasks to check. Add tests for recommendations specific to your workflow.",
                "warn",
            )
        if not self.choice:
            say("Which changes can go together?", "title")
            say(
                "Replay tries combinations in memory. It checks your tasks, dependencies, conflicts, sensitive instructions and local edits against a baseline when provided."
            )
            say(
                "Up to 5 changes, Replay looks for the largest passing group. Larger updates use up to 32 trials."
            )
            self.action("Find passing updates", lambda: self.check(True), True)
        else:
            r = self.choice
            say(f"{len(r['selected'])} included    ·    {len(r['held'])} on hold", "title")
            say(r["mode"] + f"   /   {count(r['tested'], 'combination')} checked", "accent")
            if r["selected"]:
                say("Include   /   " + ", ".join(r["selected"]), "good")
                say(
                    f"{count(len(r['preview']['tests']), 'task check')} passed. No new warnings in the selected plan."
                )
                if self.can_preview():
                    self.action("Review selection", self.preview, True)
                    say(
                        "Review opens the main preview. Applying changes still requires confirmation."
                    )
                else:
                    say("Simulation only for this workspace.")
            if r["held"]:
                say("Hold   /   " + ", ".join(r["held"]), "warn")
                full = self.result.current
                reasons = (
                    full["guards"]
                    + [w["kind"] for w in full["added"]]
                    + [s for t in full["tests"] for s in t["reasons"]]
                )
                say(" · ".join(dict.fromkeys(reasons)) or "Review held changes individually.")
                self.action("See full plan", self.full_plan)
        if self.result:
            r = self.result.current
            if not r["passed"] and not self.choice:
                say("What needs review in the full plan?", "sub")
                for case in r["tests"]:
                    if case["reasons"]:
                        say(case["task"] + "   /   " + ", ".join(case["reasons"]))
                if r["added"] or r["guards"]:
                    self.cause(None)
                self.warnings(r)

    def full_plan(self):
        self.choice = None
        self.show(1)

    def can_preview(self):
        app = self.app
        return not (
            app.demo
            or protected(self.job.current.root)
            or app.repair_mode
            or app.restore_id
            or app.monitor.active
        )

    def preview(self):
        def use(job):
            app = self.app
            if app.busy or app.job is not self.job or not self.can_preview():
                self.show(1)
                messagebox.showwarning(
                    "Preview changed",
                    "Reopen Replay lab to check the latest scan.",
                    parent=self.win,
                )
                return
            app.replay_selection = job.options["only"]
            app.removed = set(job.options["remove"])
            if not job.source:
                app.paths.pop("source", None)
            self.win.destroy()
            app.loaded((job, app.snapshots))
            app.select("Changes")

        self.work(lambda _: self.result.preview(self.choice["selected"]), use)

    def open_log(self):
        path = filedialog.askopenfilename(parent=self.win, filetypes=[("Event log", "*.jsonl")])
        if path:
            self.work(lambda _: import_log(path), self.set_log)

    def set_log(self, data):
        self.log = data
        self.sample = False
        self.show(2)

    def activity(self, n):
        say = self.say
        if not self.log:
            say("Which skills were used?", "title")
            say(
                "Choose a local JSONL export, Claude session or Codex log. Calls and file references are counted separately."
            )
            say("Privacy", "sub")
            say(
                "Replay keeps events in this window. Chat messages and tool outputs are ignored. Only a custom export can supply a task for you to save."
            )
            return
        if self.sample:
            say("SAMPLE DATA   /   Simulated activity", "accent")
        if n:
            event = self.log["events"][n - 1]
            say(event["skill"], "title")
            say("   ·   ".join(filter(None, [event["source"], event["day"], event["status"]])))
            if event["expected"]:
                say("Expected   /   " + event["expected"])
            if event["task"]:
                say(event["task"])
                self.action("Turn into test", lambda: self.edit(event=event), True)
            elif event["status"] == "reference":
                say("A command referenced this file. Execution is unconfirmed.")
            else:
                say("This event contains no exported task.")
            return
        a = activity(self.log, self.job.current.items)
        say(
            f"{count(sum(a['calls'].values()), 'call')}   ·   {count(a['errors'], 'error')}   ·   {count(a['mismatches'], 'unexpected skill')}",
            "title",
        )
        say(
            "   ·   ".join(f"{k} × {v}" for k, v in a["calls"].items())
            or "No recognized calls."
        )
        say(
            f"{count(sum(a['references'].values()), 'file reference')} counted separately. {count(a['ignored'], 'row')} ignored."
        )
        if a["together"]:
            say("Seen in the same session", "sub")
            for group in a["together"][:10]:
                say(" + ".join(group["skills"]) + f"   × {group['sessions']}")
        if a["days"]:
            say("Recent days", "sub")
            for day, info in sorted(a["days"].items(), reverse=True)[:7]:
                say(
                    f"{day}     {count(info['calls'], 'call')}    ·    {count(info['errors'], 'error')}",
                    "code",
                )
        if a["unseen"]:
            say(f"{count(len(a['unseen']), 'installed skill')} had no calls in this file.")
        say(
            "Select an exported event to turn its task into a test. Clear removes this import from the window."
        )

    def ci(self, n):
        say = self.say
        if n == 0:
            say("Catch regressions before merging", "title")
            say(
                "From a SkillHub Replay source checkout, run this local comparison. The sample intentionally triggers a review."
            )
            say(
                "python -m replay check --root demo/current --source demo/incoming --suite demo/benchmark.json",
                "code",
            )
            say(
                "Use the source checkout with Python 3.12 and PyYAML. The desktop preview never contacts GitHub."
            )
            self.action("Configure workflow", lambda: self.show(3, 1), True)
        elif n == 1:
            say("Check your skills on every pull request", "title")
            say(
                "1. Choose Save workflow. It uses the pinned SkillHub Replay action with read-only access."
            )
            say(
                "2. Review the file and add it to your default branch as .github/workflows/skill-check.yml."
            )
            say(
                "3. Open a pull request. Check the job summary for missing dependencies, conflicts and similar instructions."
            )
            say(
                "For custom task tests, the benchmark template requires Replay source on the base branch. Adapt both demo paths before use."
            )
            self.action("Save workflow", lambda: self.save(True), True)
            self.action("Benchmark template", lambda: self.save(True, benchmark=True))
        else:
            say("Read the job summary", "title")
            say("Pass   /   All tasks passed without new warnings.", "good")
            say("Review   /   A task, file or collection needs attention.", "warn")
            say("Invalid input   /   Check paths, file format and scan limits.")
            say(
                "The default check flags new required link failures and conflicting rules. Text matches are advisory unless you set an exact copy limit. The benchmark template also checks routing against saved tasks."
            )
