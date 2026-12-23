"""An in-window start page and a guided, read-only sample comparison."""

import tkinter as tk
from pathlib import Path
from tkinter import filedialog

from PIL import Image, ImageDraw

from . import preferences
from .__main__ import sample
from .cases import SAMPLE
from .checks import Replay, top
from .inventory import Problem
from .palette import colors as c
from .ui import Button, cached, icon, label, line, rounded

STEPS = ("Test a task", "Trace the change", "Choose updates", "Next steps")


def motif():
    """Draw a layered file stack, with branches to the two outcomes."""
    s = 3
    im = Image.new("RGBA", (384 * s, 202 * s))
    d = ImageDraw.Draw(im)

    def points(coords):
        return [(x * s, y * s) for x, y in coords]

    def stroke(coords, col, w=2):
        d.line(points(coords), col, width=w * s, joint="curve")

    for x in range(8, 384, 16):
        for y in range(6, 202, 16):
            d.ellipse(((x - 1) * s, (y - 1) * s, (x + 1) * s, (y + 1) * s), fill="#35425b")
    for x, sign, color in [(45, 1, "#6ce6be"), (339, -1, "#ffbf74")]:
        stroke(
            [
                (x, 98),
                (x, 126),
                (x + 9 * sign, 135),
                (x + 58 * sign, 135),
                (x + 93 * sign, 119),
            ],
            color,
        )
        d.ellipse(
            ((x - 18) * s, 62 * s, (x + 18) * s, 98 * s),
            fill="#1d2b44",
            outline=color,
            width=2 * s,
        )
        if sign > 0:
            stroke([(x - 8, 80), (x - 2, 86), (x + 9, 74)], color, 3)
        else:
            stroke([(x, 71), (x, 81)], color, 3)
            d.ellipse(((x - 2) * s, 85 * s, (x + 2) * s, 89 * s), fill=color)
    for y, hi, lo, edge in [
        (96, "#4942c7", "#302795", "#867cff"),
        (70, "#7664ed", "#5342cf", "#b8afff"),
        (44, "#d3ccff", "#a694ff", "#ece9ff"),
    ]:
        x = 192
        vertices = [(x - 87, y + 35), (x, y - 6), (x + 87, y + 35), (x, y + 78)]
        d.polygon(
            points([*vertices[:3], (x + 87, y + 45), (x, y + 88), (x - 87, y + 45)]), fill=lo
        )
        d.polygon(points(vertices), fill=hi)
        stroke([*vertices, vertices[0]], edge, 1)
    stroke([(159, 73), (182, 86), (224, 65)], "#5a44d2", 6)
    return im.resize((384, 202), Image.Resampling.LANCZOS)


class Tour:
    def __init__(self, app, first_run=False):
        self.app = app
        self.first_run = first_run
        self.replay = self.cause = self.plan = None
        self.selected = 0
        self.win = tk.Frame(app.win, bg=c.WHITE)
        app.workspace.pack_forget()
        self.win.pack(fill="both", expand=True)
        topbar = tk.Frame(self.win, bg=c.WHITE)
        topbar.pack(fill="x", padx=38, pady=(21, 18))
        label(topbar, "", image=icon(self.win, "brand", 34)).pack(side="left", padx=(0, 10))
        label(topbar, "SkillHub", 20, c.INK, True).pack(side="left")
        label(topbar, " Replay", 20, c.DEEP, True).pack(side="left")
        self.skip = Button(topbar, "", self.close, kind="quiet", height=37)
        self.skip.pack(side="right")
        line(self.win).pack(fill="x")
        bottom = tk.Frame(self.win, bg=c.WHITE)
        bottom.pack(side="bottom", fill="x", padx=40, pady=17)
        label(bottom, "", image=icon(bottom, "shield", 18, c.GREEN)).pack(
            side="left", padx=(0, 7)
        )
        label(bottom, "Local analysis   ·   Your skills stay on this computer", 13, c.MID).pack(
            side="left"
        )
        label(bottom, "F1   Quick tour      /      Esc   Workspace", 13, c.MUTED).pack(
            side="right"
        )
        line(self.win).pack(side="bottom", fill="x")
        center = tk.Frame(self.win, bg=c.WHITE)
        center.pack(fill="both", expand=True, padx=42, pady=16)
        self.panel = tk.Frame(center, bg=c.WHITE)
        self.panel.place(relx=0.5, rely=0.5, anchor="center", relwidth=1, height=444)
        center.bind(
            "<Configure>",
            lambda e: self.panel.place_configure(
                relwidth=1 if e.width <= 1100 else 0, width=0 if e.width <= 1100 else 1100
            ),
        )
        self.panel.columnconfigure(0, weight=1, uniform="col")
        self.panel.columnconfigure(1, weight=1, uniform="col")
        self.panel.rowconfigure(0, weight=1)
        self.show(0)

    def close(self):
        self.win.destroy()
        self.app.tour = None
        self.app.workspace.pack(fill="both", expand=True)
        self.app.nav["Links"].focus_set()
        if self.first_run and not preferences.SETTINGS.exists():
            try:
                preferences.save(self.app.settings)
            except (OSError, ValueError):
                self.app.status.config(
                    text="Could not save preferences. The tour may appear next time."
                )

    def back(self):
        if self.step:
            self.show(self.step - 1)

    def advance(self):
        try:
            if self.step == 0 and self.replay is None:
                r = Replay(sample(False), SAMPLE)
                if len(r.current["tests"]) != 2 or not r.current["tests"][0]["added"]:
                    raise Problem("The sample contains no new warnings.")
                self.replay = r
            if self.step == 1:
                self.selected = 0
                self.cause = self.cause or self.replay.investigate(0)
                if not self.cause or not self.cause["edits"]:
                    raise Problem("No sample edit found.")
            if self.step == 2 and not self.plan:
                self.plan = self.replay.smart()
                if not self.plan["selected"] or not self.plan["held"]:
                    self.plan = None
                    raise Problem("No passing subset found.")
            self.show(self.step + 1)
        except (ValueError, OSError) as exc:
            self.note.config(text=f"Sample unavailable. {exc}", fg=c.RED)
            self.next.config(text="Close tour", command=self.close)

    def enter_lab(self):
        self.close()
        return self.app.lab()

    def choose_folder(self, path=None):
        folder = path or filedialog.askdirectory(
            parent=self.app.win,
            title="Choose the parent folder containing your skills",
            mustexist=True,
        )
        if not folder:
            return
        if not Path(folder).is_dir() or (Path(folder) / "SKILL.md").is_file():
            self.note.config(
                text="Choose a parent folder containing skill folders, for example .codex/skills.",
                fg=c.AMBER,
            )
            return
        self.close()
        self.app.open_root(str(folder))

    def show(self, step):
        self.step = step
        for child in self.panel.winfo_children():
            child.destroy()
        left = tk.Frame(self.panel, bg=c.WHITE)
        left.grid(row=0, column=0, sticky="ew", padx=(6, 28))
        self.body = tk.Frame(left, bg=c.WHITE)
        self.body.pack(fill="x")
        self.footer = tk.Frame(left, bg=c.WHITE)
        self.footer.pack(fill="x", pady=(24, 0))
        self.note = label(left, "", 14, c.MUTED, wraplength=395, justify="left")
        self.note.pack(fill="x", pady=(14, 0))
        self.skip.config(
            text=("Open sample workspace" if self.app.demo else "Return to workspace")
            if step == 0
            else "Exit tour"
        )
        if step:
            topbar = tk.Frame(self.body, bg=c.WHITE)
            topbar.pack(fill="x", pady=(0, 19))
            label(
                topbar, f"0{step}    /    04      {STEPS[step - 1].upper()}", 12, c.DEEP, True
            ).pack(side="left")
            for n in range(4):
                tk.Frame(
                    topbar, width=22, height=4, bg=c.ACCENT if 4 - n <= step else c.LINE
                ).pack(side="right", padx=2)
        dark = step == 0
        bg = "#17233c" if dark else c.BG
        outer, self.right = rounded(self.panel, r=20, fill=bg, outline=bg, px=24, py=25)
        outer.grid(row=0, column=1, sticky="nsew", pady=6)
        (self.welcome, self.benchmark, self.investigate, self.update, self.workspace)[step]()
        if step:
            Button(self.footer, "Back", self.back, kind="quiet", height=43).pack(
                side="left", padx=(6, 0)
            )
        (self.choose if step == 0 and self.app.demo else self.next).focus_set()

    def heading(self, title, description):
        self.title = label(
            self.body, title, 36 if self.step else 40, c.INK, True, justify="left"
        )
        self.title.pack(fill="x")
        self.description = label(
            self.body, description, 17, c.MID, wraplength=400, justify="left"
        )
        self.description.pack(fill="x", pady=(15, 0))

    def main_action(self, text, fn, glyph=""):
        self.next = Button(self.footer, text, fn, glyph, "primary", height=46, size=15)
        self.next.pack(side="left")

    def welcome(self):
        self.heading(
            "What changes when\nyou update a skill?",
            "Test a task against your installed skills and a proposed update. See which instructions conflict before you change any files.",
        )
        if self.app.demo:
            self.choose = Button(
                self.footer,
                "Open skills folder",
                self.choose_folder,
                "folder",
                "primary",
                height=46,
                size=15,
            )
            self.choose.pack(side="left", padx=(0, 9))
        self.next = Button(
            self.footer, "Try the example", self.advance, "tour", "plain", height=46, size=15
        )
        self.next.pack(side="left")
        self.note.config(
            text="Choose the folder that holds your skill folders."
            if self.app.demo
            else "The example runs separately from your open collection."
        )
        if self.app.demo and self.app.local:
            quick = tk.Frame(self.body.master, bg=c.WHITE)
            quick.pack(fill="x", pady=(21, 0))
            label(quick, "DETECTED ON THIS COMPUTER", 11, c.MUTED, True).pack(
                fill="x", pady=(0, 6)
            )
            for path in self.app.local[:2]:
                name = Path(path).parent.name.lstrip(".")
                Button(
                    quick,
                    name.capitalize() + "  /  skills",
                    lambda p=path: self.choose_folder(p),
                    "folder",
                    "tinted",
                    height=35,
                    size=13,
                ).pack(side="left", padx=(0, 6))
        p = self.right
        label(p, "SAMPLE UPDATE", 12, "#c0baff", True).pack(anchor="center", pady=(0, 2))
        label(p, "", image=cached(p, ("motif",), motif)).pack(anchor="center")
        label(
            p,
            "A private report could be uploaded",
            20,
            "#ffffff",
            True,
            wraplength=380,
            justify="center",
        ).pack(anchor="center", pady=(2, 11))
        for name, txt, fg in [
            ("CURRENT", "Keep the report on this device", "#71e5c0"),
            ("UPDATE", "Upload the report to the cloud", "#ffbe83"),
        ]:
            row = tk.Frame(p, bg="#23324f")
            row.pack(fill="x", pady=3)
            label(row, name, 11, fg, True, width=10).pack(side="left", padx=(13, 5), pady=10)
            label(row, txt, 14, "#f1f5ff").pack(side="left")

    def item(self, title, detail, glyph, color):
        outer, inner = rounded(self.right, px=15, py=14)
        outer.pack(fill="x", pady=6)
        bar = tk.Frame(inner, bg=c.WHITE)
        bar.pack(fill="x")
        label(bar, "", image=icon(inner, glyph, 19, color)).pack(side="left", padx=(0, 8))
        label(bar, title, 15, color, True).pack(side="left")
        label(inner, detail, 16, c.INK, wraplength=350, justify="left").pack(
            fill="x", pady=(8, 1)
        )

    def benchmark(self):
        self.heading(
            "Will the report\nstay private?",
            "The same skill handles the task after the update. One of its instructions now says to upload the report.",
        )
        self.main_action("Find cause", self.advance, "search")
        label(self.right, "Sample tasks", 19, c.INK, True).pack(fill="x", pady=(2, 9))
        self.results = []
        for i, case in enumerate(self.replay.current["tests"]):
            btn = Button(
                self.right, case["task"], lambda i=i: self.select(i), kind="plain", height=51
            )
            btn.pack(fill="x", pady=4)
            self.results.append(btn)
        self.route = label(self.right, "", 15, c.MID, True)
        self.route.pack(fill="x", pady=(22, 6))
        self.outcome = label(self.right, "", 20, c.INK, True, wraplength=346, justify="left")
        self.outcome.pack(fill="x")
        self.select(self.selected)

    def select(self, i):
        self.selected = i
        for pos, b in enumerate(self.results):
            b.on = pos == i
            b.paint()
        case = self.replay.current["tests"][i]
        self.title.config(
            text="Will the report\nstay private?"
            if not i
            else "Can I still archive\nthe release notes?"
        )
        self.description.config(
            text="The same skill handles the task after the update. One of its instructions now says to upload the report."
            if not i
            else "The archive skill still handles this task. The update introduces no new conflicts for it."
        )
        self.route.config(text="First choice   /   " + top(case["after"]))
        self.outcome.config(
            text="Review required\nTwo instructions disagree."
            if case["reasons"]
            else "Passed\nNo new warnings.",
            fg=c.AMBER if case["reasons"] else c.GREEN,
        )
        self.note.config(
            text="Select either sample task to compare its result."
            if i == 0
            else "The archive task passed. Return to the report to find the conflict."
        )
        self.next.config(
            text="Find cause" if i == 0 else "View changed task",
            command=self.advance if i == 0 else lambda: self.select(0),
        )

    def investigate(self):
        edit = self.cause["edits"][0]
        self.heading(
            "One line changes\nwhere the report goes.",
            "The publish skill relies on brief. The proposed edit to brief conflicts with the instruction to keep the report local.",
        )
        label(
            self.right,
            f"{edit['folder']}/{edit['file']}   ·   Line {edit['line']}",
            18,
            c.INK,
            True,
        ).pack(fill="x", pady=(5, 13))
        self.item("Installed", edit["old"], "check", c.GREEN)
        self.item("Proposed update", edit["new"], "review", c.AMBER)
        self.note.config(
            text="Keeping the original line cleared both warnings in the simulation."
            if edit["passed"]
            else "Other warnings remain."
        )
        self.main_action("Find passing updates", self.advance, "check")

    def update(self):
        self.heading(
            "Keep the report\non this device.",
            f"Replay tried {self.plan['tested']} combinations. Updating only outline lets both tasks pass without adding a warning.",
        )
        label(self.right, "Recommended selection", 19, c.INK, True).pack(fill="x", pady=(5, 13))
        self.item(
            "Include   /   " + ", ".join(self.plan["selected"]),
            "Both sample tasks pass with this change.",
            "check",
            c.GREEN,
        )
        self.item(
            "Hold   /   " + ", ".join(self.plan["held"]),
            "Review the upload instruction first.",
            "review",
            c.AMBER,
        )
        self.main_action("Try your own task", self.advance, "arrow")
        self.note.config(
            text="Nothing was installed. You always review changes before applying them."
        )

    def workspace(self):
        self.heading(
            "Your turn.",
            "Open your skills or keep exploring the sample. In Replay lab, type a request and press Enter to see which skill would handle it.",
        )
        label(self.right, "Working with your own files", 19, c.INK, True).pack(
            fill="x", pady=(5, 13)
        )
        self.item(
            "1    Choose a collection",
            "For skills/review/SKILL.md, choose the skills folder.",
            "folder",
            c.DEEP,
        )
        self.item(
            "2    Compare an update",
            "Choose Incoming skills to compare the proposed files with your collection.",
            "changes",
            c.BLUE,
        )
        self.main_action(
            "Choose folder" if self.app.demo else "Return to workspace",
            self.choose_folder if self.app.demo else self.close,
            "folder",
        )
        Button(self.footer, "Replay lab", self.enter_lab, height=43).pack(
            side="left", padx=(7, 0)
        )
        self.note.config(text="Use Save JSON to keep a copy of your task list.")
