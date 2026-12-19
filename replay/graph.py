"""Explore callers and targets one hop at a time."""

import tkinter as tk
from collections import defaultdict
from tkinter import ttk

from .palette import colors as palette
from .ui import (
    draw,
    face,
    fit,
    label,
    plate,
    rounded,
)
from .views import text


def explore(parent, job, focus=None):
    win = tk.Toplevel(parent)
    win.title("SkillHub Replay   /   Dependency map")
    win.geometry("940x520")
    win.minsize(740, 375)
    win.configure(bg=palette.BG)
    win.bind("<Escape>", lambda _: win.destroy())
    head = tk.Frame(win, bg=palette.BG)
    head.pack(fill="x", padx=24, pady=(21, 5))
    label(head, "Dependency map", 23, palette.INK, True).pack(side="left")
    names = sorted(set(job.after) | set(job.current.items))
    select = ttk.Combobox(head, values=names, width=28, state="readonly", font=face(14))
    select.pack(side="right")
    label(head, "Selected skill", 13, palette.MUTED).pack(side="right", padx=11)
    label(
        win, "Follow a skill to see what reads it and which files it reads.", 14, palette.MUTED
    ).pack(fill="x", padx=24, pady=(0, 18))
    foot = tk.Frame(win, bg=palette.BG)
    foot.pack(side="bottom", fill="x", padx=25, pady=15)
    label(foot, "●   Selected", 13, palette.DEEP, True).pack(side="left", padx=(0, 17))
    label(foot, "●   Review link", 13, palette.AMBER, True).pack(side="left", padx=(0, 17))
    info = label(foot, "", 13, palette.MUTED)
    info.pack(side="right")
    outer, area = rounded(win, px=9, py=10)
    outer.pack(fill="both", expand=True, padx=23)
    headings = tk.Canvas(area, bg=palette.WHITE, height=38, bd=0, highlightthickness=0)
    headings.pack(fill="x")
    view = tk.Canvas(area, bg=palette.WHITE, bd=0, highlightthickness=0)
    scroll = ttk.Scrollbar(area, command=view.yview)

    def scrolling(first, last):
        if float(first) > 0 or float(last) < 1:
            scroll.pack(side="right", fill="y", before=view)
        else:
            scroll.pack_forget()
        scroll.set(first, last)

    view.config(yscrollcommand=scrolling)
    view.pack(fill="both", expand=True)
    view.bind("<MouseWheel>", lambda e: view.yview_scroll(-int(e.delta / 120), "units"))
    incoming = defaultdict(lambda: defaultdict(list))
    outgoing = defaultdict(lambda: defaultdict(list))
    for e in job.report["edges"]:
        outgoing[e["caller"]][e["target"]].append(e)
        incoming[e["target"]][e["caller"]].append(e)

    def paint(event=None):
        view.delete("all")
        headings.delete("all")
        key = select.get()
        if not key:
            text(view, 24, 44, "No skills in this collection", 14, False, palette.MUTED)
            return
        groups = [incoming[key], outgoing[key]]
        w = max(640, view.winfo_width())
        h = max(view.winfo_height(), 22 + max(map(len, groups)) * 96)
        view.config(scrollregion=(0, 0, w, h))
        mid = h // 2
        xs = [round(w * 0.16), w // 2, round(w * 0.84)]
        half = min(int(w * 0.134), 161)
        for x, title in zip(xs, ["READ BY", "SELECTED SKILL", "READS"], strict=True):
            text(headings, x, 19, title, 11, True, palette.MUTED, "center")
        nodes = []
        for i, group in enumerate(groups):
            x = xs[i * 2]
            if not group:
                text(
                    view,
                    x,
                    mid,
                    "No callers" if not i else "No outgoing links",
                    13,
                    False,
                    palette.MUTED,
                    "center",
                )
            for j, (name, edges) in enumerate(sorted(group.items())):
                y = mid + (2 * j - len(group) + 1) * 48
                risk = any(
                    (
                        not e["after"]
                        or e["status"] in ("changed", "resources changed")
                        or e["verification"] == "different"
                    )
                    and not e["accepted"]
                    for e in edges
                )
                kind = (
                    "Required" if any(e["kind"] == "required" for e in edges) else "Reference"
                )
                if not edges[0]["after"]:
                    kind = "Unavailable"
                if not i:
                    x0, y0, x1, y1 = x + half, y, xs[1] - half, mid
                else:
                    x0, y0, x1, y1 = xs[1] + half, mid, x - half, y
                gap = (x1 - x0) // 2
                view.create_line(
                    x0,
                    y0,
                    x0 + gap,
                    y0,
                    x1 - gap,
                    y1,
                    x1 - 1,
                    y1,
                    smooth="raw",
                    splinesteps=36,
                    arrow="last",
                    arrowshape=(8, 9, 4),
                    fill="#d39b57" if risk else "#a89edf",
                    width=2,
                )
                nodes.append(
                    (
                        x,
                        y,
                        name,
                        kind
                        + f"   ·   {len(edges)} "
                        + ("links" if len(edges) != 1 else "link"),
                        risk,
                    )
                )
        nodes.append((xs[1], mid, key, "In preview" if key in job.after else "Removed", False))

        def hint(name=None):
            callers, targets = map(len, groups)
            val = (
                name
                or f"{callers} caller{'s' if callers != 1 else ''}    /    {targets} target{'s' if targets != 1 else ''}"
            )
            info.config(text=fit(info, val, face(13), w - 245))

        hint()
        for i, (x, y, name, caption, risk) in enumerate(nodes):
            tag = f"node{i}"
            selected = name == key
            bg = palette.ACCENT if selected else palette.PEACH if risk else palette.TINT
            fg = palette.WHITE if selected else palette.AMBER if risk else palette.DEEP
            plate(
                view,
                x - half,
                y - 36,
                2 * half,
                72,
                12,
                bg,
                palette.DEEP if selected else "#f0d9b7" if risk else "#e2dbff",
            )
            draw(view, x - half + 23, y, "cube", 21, fg)
            text(
                view,
                x - half + 44,
                y - 11,
                fit(view, name, face(15, True), 2 * half - 55),
                15,
                True,
                palette.WHITE if selected else palette.INK,
            )
            text(
                view,
                x - half + 44,
                y + 12,
                fit(view, caption, face(12), 2 * half - 50),
                12,
                False,
                fg,
            )
            view.create_rectangle(
                x - half, y - 36, x + half, y + 36, fill="", outline="", tags=tag
            )
            for item in view.find_enclosed(x - half - 2, y - 38, x + half + 2, y + 38):
                view.addtag_withtag(tag, item)

            def enter(_, n=name):
                hint(n)
                view.config(cursor="hand2" if n in names else "")

            def leave(_):
                hint()
                view.config(cursor="")

            view.tag_bind(tag, "<Enter>", enter)
            view.tag_bind(tag, "<Leave>", leave)
            if name in names:
                view.tag_bind(tag, "<Button-1>", lambda e, n=name: choose(n))
        view.yview_moveto(max(0, (mid - view.winfo_height() / 2) / h))

    def choose(name):
        select.set(name)
        paint()

    select.bind("<<ComboboxSelected>>", paint)
    view.bind("<Configure>", paint)
    choose(focus if focus in names else (names[0] if names else ""))
    return win
