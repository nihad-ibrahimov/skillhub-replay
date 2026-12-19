"""Interactive, read-only overview of links in the current preview."""

import tkinter as tk
from queue import Empty, Queue
from threading import Thread
from tkinter import ttk

from .network import H, Network, W, layout, title
from .palette import colors as p
from .ui import Button, face, fit, label, plate, rounded
from .views import text


def explore(parent, job, focus=None):
    win = tk.Toplevel(parent)
    win.title("SkillHub Replay   /   Dependency map")
    win.geometry(
        f"{min(1140, win.winfo_screenwidth() - 36)}x{min(760, win.winfo_screenheight() - 85)}"
    )
    win.minsize(840, 490)
    win.configure(bg=p.BG)
    win.map_view = MapView(win, job, focus)
    return win


class MapView:
    def __init__(self, win, job, focus):
        self.win = win
        self.job = job
        self.net = n = Network(job)
        self.key = None
        self.preview = False
        self.affected = {}
        self.ai = tk.BooleanVar(win, False)
        self.pairs = None
        self.pending = False
        self.warning = ""
        self.scale = 1.0
        self.points = {}
        self.query = tk.StringVar(win)
        self.matches = n.names
        self.drag = None
        self.recenter = True
        self.toolbar()
        self.body()
        self.choose(focus if focus in n.reads else None)
        win.bind("<Escape>", self.escape)
        win.bind("<Control-f>", lambda e: self.search.focus_set())
        for key, factor in [("plus", 1.2), ("equal", 1.2), ("minus", 1 / 1.2)]:
            win.bind("<Control-" + key + ">", lambda e, f=factor: self.zoom(f))
        win.bind("<Control-0>", lambda e: self.zoom())

    def toolbar(self):
        head = tk.Frame(self.win, bg=p.BG)
        head.pack(fill="x", padx=22, pady=(18, 5))
        label(head, "Dependency map", 23, p.INK, True).pack(side="left")
        self.select = ttk.Combobox(head, width=22, state="readonly", font=face(14))
        self.select.pack(side="right", padx=(12, 0))
        self.select.bind("<<ComboboxSelected>>", self.select_match)
        self.search = tk.Entry(
            head,
            width=19,
            font=face(14),
            textvariable=self.query,
            bg=p.WHITE,
            fg=p.INK,
            insertbackground=p.INK,
            highlightcolor=p.ACCENT,
            highlightbackground=p.LINE,
            highlightthickness=1,
            bd=4,
            relief="flat",
        )
        self.search.pack(side="right", ipady=3)
        self.search.bind("<Return>", self.first_match)
        self.query.trace_add("write", self.filter)
        label(head, "Search", 13, p.MUTED).pack(side="right", padx=9)
        bar = tk.Frame(self.win, bg=p.BG)
        bar.pack(fill="x", padx=22, pady=(0, 12))
        n = self.net
        self.summary = label(bar, "", 13, p.MUTED)
        self.summary.pack(side="left")

        def count(items, name):
            return f"{len(items)} {name}" + ("" if len(items) == 1 else "s")

        self.counts = "    ·    ".join(
            [
                count(n.names, "skill"),
                count(n.groups, "group"),
                count(n.links, "link"),
                f"{len(n.isolated)} isolated",
            ]
        )
        for caption, factor, width in [("+", 1.2, 34), ("Fit", None, 50), ("−", 1 / 1.2, 34)]:
            b = Button(
                bar, caption, lambda f=factor: self.zoom(f), width=width, height=32, size=13
            )
            b.pack(side="right", padx=(5, 0))
            if factor is None:
                self.fit_button = b
        self.ai_button = tk.Checkbutton(
            bar,
            text="AI links",
            variable=self.ai,
            command=self.toggle_ai,
            bg=p.BG,
            fg=p.DEEP,
            selectcolor=p.WHITE,
            activebackground=p.BG,
            activeforeground=p.DEEP,
            font=face(13, True),
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        )
        self.ai_button.pack(side="right", padx=12)
        foot = tk.Frame(self.win, bg=p.BG)
        foot.pack(side="bottom", fill="x", padx=22, pady=(9, 13))
        for line, name, ink in [
            ("→", "Link", p.BLUE),
            ("┄", "AI", p.DEEP),
            ("━", "Conflict", p.RED),
            ("→", "Missing", p.AMBER),
        ]:
            label(foot, line, 16, ink, True).pack(side="left")
            label(foot, name, 12, p.MID).pack(side="left", padx=(4, 14))
        self.info = label(foot, "", 12, p.MUTED)
        self.info.pack(side="right")

    def body(self):
        body = tk.Frame(self.win, bg=p.BG)
        body.pack(fill="both", expand=True, padx=20)
        self.side, panel = rounded(body, px=14, py=14)
        top = tk.Frame(panel, bg=p.WHITE)
        top.pack(fill="x")
        Button(top, "", lambda: self.choose(None), "close", "quiet", 32, 30).pack(side="right")
        label(top, "SKILL DETAILS", 11, p.MUTED, True).pack(side="left")
        self.heading = label(panel, "", 17, p.INK, True)
        self.heading.pack(fill="x", pady=(5, 10))
        self.action = Button(
            panel, "Preview removal", self.toggle_preview, "impact", "tinted", 224, 36, size=13
        )
        self.action.pack(fill="x", pady=(0, 10))
        self.details = tk.Text(
            panel,
            bg=p.WHITE,
            fg=p.MID,
            bd=0,
            wrap="word",
            width=25,
            height=4,
            font=face(13),
            spacing3=4,
            highlightthickness=0,
            cursor="arrow",
        )
        sb = ttk.Scrollbar(panel, command=self.details.yview)
        sb.pack(side="right", fill="y")
        self.details.configure(yscrollcommand=sb.set)
        self.details.pack(side="left", fill="both", expand=True)
        self.details.tag_configure("sub", font=face(12, True), foreground=p.MUTED, spacing1=9)
        self.details.tag_configure("warning", foreground=p.AMBER)
        self.details.tag_configure("conflict", foreground=p.RED)
        self.details.tag_configure("peer", foreground=p.BLUE)
        self.details.tag_bind("peer", "<Enter>", lambda e: self.details.config(cursor="hand2"))
        self.details.tag_bind("peer", "<Leave>", lambda e: self.details.config(cursor="arrow"))
        self.details.tag_bind("peer", "<Button-1>", self.follow)
        self.map_area = tk.Frame(body, bg=p.BG)
        self.map_area.pack(fill="both", expand=True)
        c = self.canvas = tk.Canvas(
            self.map_area, bg=p.BG, highlightthickness=0, bd=0, width=1, height=1
        )
        xbar = ttk.Scrollbar(self.map_area, orient="horizontal", command=c.xview)
        ybar = ttk.Scrollbar(self.map_area, command=c.yview)

        def show_bar(bar, first, last):
            bar.set(first, last)
            if float(first) <= 0 and float(last) >= 1:
                bar.place_forget()
            elif bar is xbar:
                bar.place(relx=0, rely=1, anchor="sw", relwidth=1, height=10)
            else:
                bar.place(relx=1, rely=0, anchor="ne", relheight=1, width=10)

        c.configure(
            xscrollcommand=lambda *a: show_bar(xbar, *a),
            yscrollcommand=lambda *a: show_bar(ybar, *a),
        )
        self.map_area.columnconfigure(0, weight=1)
        self.map_area.rowconfigure(0, weight=1)
        c.grid(row=0, column=0, sticky="nsew")

        c.bind("<Configure>", self.render)
        c.bind("<ButtonPress-1>", self.press)
        c.bind("<B1-Motion>", self.pan)
        c.bind("<ButtonRelease-1>", self.release)
        c.bind("<Motion>", self.hover)
        c.bind("<Leave>", lambda e: self.hint())
        c.bind("<MouseWheel>", self.wheel)
        c.bind("<Button-4>", lambda e: c.yview_scroll(-2, "units"))
        c.bind("<Button-5>", lambda e: c.yview_scroll(2, "units"))

    def escape(self, event):
        if self.preview:
            self.toggle_preview()
        elif self.query.get() or self.key is not None:
            self.choose(None)
        else:
            self.win.destroy()

    def filter(self, *_):
        query = self.query.get().strip().casefold()
        self.matches = [k for k in self.net.names if query in k.casefold()]
        self.select.configure(values=["All skills", *self.matches])
        self.select.current(self.matches.index(self.key) + 1 if self.key in self.matches else 0)
        self.render()

    def select_match(self, event):
        i = self.select.current()
        self.choose(self.matches[i - 1] if i > 0 else None)

    def first_match(self, event):
        if self.matches:
            self.choose(self.matches[0])

    def choose(self, key):
        self.key = key
        self.ai_button.configure(state="normal")
        self.preview = False
        self.affected = {}
        if key is not None:
            if not self.side.winfo_manager():
                self.side.pack(side="right", fill="y", padx=(13, 0), before=self.map_area)
            self.show_details()
        else:
            self.side.pack_forget()
        self.recenter = True
        self.auto_scale = True
        self.scale = 1.0
        self.query.set("")

    def toggle_preview(self):
        if self.key is None:
            return
        self.preview = not self.preview
        self.ai_button.configure(state="disabled" if self.preview else "normal")
        self.affected = self.net.impact(self.key) if self.preview else {}
        self.show_details()
        self.render()

    def follow(self, event):
        line = int(self.details.index(f"@{event.x},{event.y}").split(".")[0])
        if line in self.peers:
            self.choose(self.peers[line])
        return "break"

    def show_details(self):
        key, n, t = self.key, self.net, self.details
        self.heading.configure(text=fit(self.heading, title(key), face(17, True), 222))
        self.action.config(text="Exit preview" if self.preview else "Preview removal")
        self.peers = {}
        t.configure(state="normal")
        t.delete("1.0", "end")

        def add(s, tag=""):
            t.insert("end", s + "\n", tag)

        def peer(other, detail=""):
            self.peers[int(t.index("end-1c").split(".")[0])] = other
            add(title(other) + detail, "peer")

        issues = [
            (b if a == key else a, count)
            for (a, b), count in n.conflicts.items()
            if key in (a, b)
        ]
        if self.preview:
            direct = len(n.users[key])
            add("Read-only preview. No files change.", "warning")
            add(f"{direct} direct   ·   {len(self.affected) - direct} indirect")
            if not self.affected:
                add("No other skill links to this skill.")
            for hops, group in [(1, "Direct callers"), (2, "Indirect callers")]:
                members = sorted((d, k) for k, d in self.affected.items() if min(d, 2) == hops)
                if members:
                    add(group, "sub")
                    for d, k in members:
                        peer(k, f"   ·   {d} hops" if d > 1 else "")
        else:
            if key != title(key) or self.heading["text"] != key:
                add(key)
            add(f"Connected skills     {len(n.near[key])}")
            add(f"Direct dependencies     {len(n.reads[key])}")
            add(f"Used by     {len(n.users[key])}")
            add(f"Potential conflicts     {sum(count for _, count in issues)}")
            for group, keys in [("Reads", n.reads[key]), ("Read by", n.users[key])]:
                if keys:
                    add(group, "sub")
                    for other in sorted(keys):
                        pair = (key, other) if group == "Reads" else (other, key)
                        rows = n.links[pair]
                        kind = (
                            "Required"
                            if any(e["kind"] == "required" for e in rows)
                            else "Reference"
                        )
                        peer(other, "   ·   " + kind)
                        if pair in n.review:
                            add("Changed link · review", "warning")
            if n.missing.get(key):
                add("Unavailable targets", "sub")
                for target in sorted(n.missing[key]):
                    add(target or "Outside collection", "warning")
            if issues:
                add("Potential conflicts", "sub")
                for other, count in issues:
                    peer(other, f"   ·   {count}")
                add("See Review for the instructions.", "conflict")
            if self.ai.get() and self.pairs:
                related = [
                    (b if a == key else a, v)
                    for (a, b), v in self.pairs.items()
                    if key in (a, b)
                ]
                if related:
                    add("AI similarity · suggested only", "sub")
                    for other, v in related:
                        peer(other, f"   ·   {v:.0%}")
        t.configure(state="disabled")

    def toggle_ai(self):
        if self.ai.get() and self.pairs is None and not self.pending:
            result = Queue()
            self.pending = True
            graph, items = self.net, self.job.after

            def load():
                try:
                    result.put(graph.suggestions(items))
                except Exception:
                    result.put(({}, "AI links unavailable."))

            def check():
                try:
                    self.pairs, self.warning = result.get_nowait()
                except Empty:
                    self.win.after(70, check)
                    return
                self.pending = False
                self.toggle_ai()

            Thread(target=load, daemon=True).start()
            self.win.after(70, check)
        if self.key is not None:
            self.show_details()
        self.render()

    def hint(self, key=None):
        if key is not None:
            msg = key
        elif self.preview:
            msg = "Removal preview   ·   Orange = direct   ·   Purple = indirect"
        elif self.ai.get():
            count = len(self.pairs or {})
            noun = "suggestion" if count == 1 else "suggestions"
            msg = (
                "Finding similar skills locally…"
                if self.pending
                else (self.warning or f"{count} AI {noun}   ·   Groups use file links only")
            )
        else:
            msg = "Drag to pan   ·   Ctrl + wheel to zoom"
        self.info.configure(
            text=fit(self.info, msg, face(12), max(310, self.win.winfo_width() - 385))
        )

    def at(self, e):
        c = self.canvas
        for item in reversed(
            c.find_overlapping(c.canvasx(e.x), c.canvasy(e.y), c.canvasx(e.x), c.canvasy(e.y))
        ):
            if item in self.hits:
                return self.hits[item]

    def hover(self, e):
        k = self.at(e)
        self.canvas.configure(cursor="hand2" if k is not None else "")
        self.hint(k)

    def press(self, e):
        self.drag = (e.x, e.y)
        self.canvas.scan_mark(e.x, e.y)

    def pan(self, e):
        if self.drag and max(abs(self.drag[0] - e.x), abs(self.drag[1] - e.y)) > 4:
            self.drag = None
        if not self.drag:
            self.canvas.configure(cursor="fleur")
            self.canvas.scan_dragto(e.x, e.y, gain=1)

    def release(self, e):
        if self.drag:
            k = self.at(e)
            if k is not None:
                self.choose(k)
            elif self.key is not None:
                self.choose(None)
        self.drag = None
        self.hover(e)

    def wheel(self, e):
        if e.state & 4:
            self.zoom(1.2 if e.delta > 0 else 1 / 1.2, e.x, e.y)
        else:
            scroll = self.canvas.xview_scroll if e.state & 1 else self.canvas.yview_scroll
            scroll(-2 if e.delta > 0 else 2, "units")

    def zoom(self, factor=None, x=None, y=None):
        c = self.canvas
        self.auto_scale = False
        if x is None:
            x, y = c.winfo_width() / 2, c.winfo_height() / 2
        ox, oy = (c.canvasx(x) - self.left) / self.scale, (c.canvasy(y) - self.top) / self.scale
        if factor is None:
            self.scale = min(
                1,
                max(
                    0.15,
                    min(
                        (c.winfo_width() - 10) / self.width,
                        (c.winfo_height() - 10) / self.height,
                    ),
                ),
            )
        else:
            self.scale = max(0.15, min(2.4, self.scale * factor))
        self.render()
        if factor is not None:
            self.scroll_to(ox * self.scale + self.left - x, oy * self.scale + self.top - y)

    def scroll_to(self, x, y):
        self.canvas.xview_moveto(x / self.extent[0])
        self.canvas.yview_moveto(y / self.extent[1])

    def render(self, event=None):
        c, n, s, key = self.canvas, self.net, self.scale, self.key
        w, h = c.winfo_width(), c.winfo_height()
        if w < 3 or h < 3:
            return
        cards, self.points = layout(n, min(1100, max(460, w - 12)))
        self.width = max((width for _, width, *_ in cards), default=1)
        self.height = cards[-1][0] + cards[-1][2] if cards else 1
        if self.auto_scale:
            self.scale = s = min(
                1, max(0.76, (w - 12) / self.width), max(0.88, (h - 12) / self.height)
            )
        self.extent = (max(w, self.width * s + 10), max(h, self.height * s + 10))
        self.left = max(5, (w - self.width * s) / 2)
        self.top = 5
        c.delete("all")
        c.configure(scrollregion=(0, 0, *self.extent))
        self.hits = {}
        self.hint()
        query = self.query.get().strip()
        if query:
            count = len(self.matches)
            caption = "1 match" if count == 1 else f"{count} matches"
            self.summary.configure(text=caption + ("   ·   Enter to focus" if count else ""))
        else:
            self.summary.configure(text=self.counts)
        if not cards:
            text(c, w / 2, h / 2, "No skills in this preview", 15, False, p.MUTED, "center")
            return

        def xy(x, y):
            return round(self.left + x * s), round(self.top + y * s)

        for top, width, height, name, count in cards:
            x, y = xy(0, top)
            right, bottom = xy(width, top + height)
            r = min(14, (bottom - y) / 3)
            c.create_polygon(
                x + r,
                y,
                right - r,
                y,
                right,
                y,
                right,
                y + r,
                right,
                bottom - r,
                right,
                bottom,
                right - r,
                bottom,
                x + r,
                bottom,
                x,
                bottom,
                x,
                bottom - r,
                x,
                y + r,
                x,
                y,
                smooth=True,
                fill=p.WHITE,
                outline=p.LINE,
            )
            size = max(8, round(14 * s))
            text(
                c,
                x + 18 * s,
                y + 21 * s,
                fit(c, name, face(size, True), width * s - 112 * s),
                size,
                True,
                p.MID,
            )
            text(
                c,
                right - 18 * s,
                y + 21 * s,
                f"{count} skill" + ("s" if count != 1 else ""),
                max(8, round(12 * s)),
                False,
                p.MUTED,
                "e",
            )

        visible = set(n.names)
        pairs = self.pairs if self.ai.get() and self.pairs and not self.preview else {}
        if self.preview:
            visible = {key, *self.affected}
        elif query:
            visible = set(self.matches)
        elif key is not None:
            visible = {key, *n.near[key]}
            for a, b in (*n.conflicts, *pairs):
                if key in (a, b):
                    visible.update((a, b))

        def edge(a, b, color, arrow="none", dash=None, offset=0):
            if a == b:
                return
            x, y = self.points[a]
            u, v = self.points[b]
            sign = 1 if u >= x else -1
            start = x + sign * W / 2
            end = u - sign * W / 2
            if abs(u - x) < W + 5:
                start, end = x + W / 2, u + W / 2
                pts = [(start, y), (start + 19, y), (start + 19, v), (end, v)]
            elif abs(u - x) > 250 or abs(v - y) > 195:
                # Long overlays travel in the gutters between rows and columns.
                lane = y + (32 if v >= y else -32)
                pts = [
                    (start, y),
                    (start + sign * 13, y),
                    (start + sign * 13, lane),
                    (end - sign * 13, lane),
                    (end - sign * 13, v),
                    (end, v),
                ]
            else:
                m = (start + end) / 2
                pts = [(start, y), (m, y), (m, v), (end, v)]
            coords = [xy(x, y + offset) for x, y in pts]
            c.create_line(
                *coords,
                fill=color,
                width=max(1, round(2 * s)),
                arrow=arrow,
                dash=dash,
                arrowshape=(max(3, 7 * s), max(4, 8 * s), max(2, 4 * s)),
                smooth="raw" if len(pts) == 4 else False,
            )

        for a, b in n.links:
            both = (b, a) in n.links
            if both and a > b:
                continue
            active = a in visible and b in visible
            if key is not None and not self.preview:
                active = active and key in (a, b)
            color = p.LINE
            if active:
                color = (p.AMBER if key in (a, b) else p.DEEP) if self.preview else p.BLUE
            edge(a, b, color, "both" if both else "last")
        for a, b in pairs:
            if (key is None or key in (a, b)) and a in visible and b in visible:
                edge(a, b, p.ACCENT, dash=(5, 4), offset=6)
        if not self.preview:
            for a, b in n.conflicts:
                if (key is None or key in (a, b)) and a in visible and b in visible:
                    edge(a, b, p.RED, offset=-9)

        for name, (x, y) in self.points.items():
            selected = name == key
            dim = name not in visible
            bg, fg, border = p.SKY, p.INK, p.BLUE
            if not n.near[name]:
                bg, fg, border = p.SOFT, p.MID, p.LINE
            if dim:
                bg, fg, border = p.SOFT, p.FAINT, p.LINE
            elif selected:
                bg, fg, border = (
                    (p.RED, p.WHITE, p.RED) if self.preview else (p.ACCENT, p.WHITE, p.ACCENT)
                )
            elif self.preview:
                bg, fg, border = (
                    (p.PEACH, p.AMBER, p.AMBER)
                    if self.affected[name] == 1
                    else (p.TINT, p.DEEP, p.ACCENT)
                )
            elif query:
                bg, fg, border = p.TINT, p.DEEP, p.ACCENT
            a, b = xy(x - W / 2, y - H / 2)
            u, v = xy(x + W / 2, y + H / 2)
            plate(c, a, b, u - a, v - b, max(2, round(10 * s)), bg, border)
            size = max(7, round(13 * s))
            text(
                c,
                *xy(x, y),
                fit(c, title(name), face(size, True), (W - 12) * s),
                size,
                True,
                fg,
                "center",
            )
            if n.missing.get(name) and not self.preview:
                ink = p.LINE if dim else p.AMBER
                # Keep the stub off the right-hand port used by real links.
                marker_x, marker_y = x + W / 2 - 21, y + H / 2
                c.create_line(
                    *xy(marker_x, marker_y),
                    *xy(marker_x, marker_y + 12),
                    fill=ink,
                    arrow="last",
                    width=max(1, round(2 * s)),
                    arrowshape=(max(3, 6 * s), max(4, 7 * s), max(2, 3 * s)),
                )
                text(c, *xy(marker_x + 9, marker_y + 8), "!", size, True, ink, "center")
            if (name, name) in n.conflicts and not self.preview:
                text(c, *xy(x - W / 2 - 10, y), "!", size, True, p.RED, "center")
            hit = c.create_rectangle(a, b, u, v, fill="", outline="")
            self.hits[hit] = name
        if self.recenter or event:
            if key is not None:
                x, y = xy(*self.points[key])
                self.scroll_to(x - w / 2, y - h / 2)
            else:
                self.scroll_to(0, 0)
            self.recenter = False
