"""Summary indicators, navigation and the keyboard-accessible result list."""

import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageDraw

from .palette import colors as palette
from .ui import (
    cached,
    draw,
    face,
    fit,
    plate,
    round_image,
    rounded,
    ui_font,
)


def text(c, x, y, s, px=14, strong=False, color=None, anchor="w"):
    color = color or palette.INK
    return c.create_text(x, y, text=s, fill=color, font=face(px, strong), anchor=anchor)


def status_colors(name):
    name = str(name).lower()
    if name in {"changed", "review", "modify", "update", "advisory", "resources changed"}:
        return palette.PEACH, palette.AMBER
    if name in {"resolved", "accepted", "installed", "add", "repaired", "install", "match"}:
        return palette.MINT, palette.GREEN
    if name in {"new", "direct", "restore", "info"}:
        return palette.SKY, palette.BLUE
    if name in {"missing", "broken", "outside", "remove", "delete", "stop", "high"}:
        return palette.ROSE, palette.RED
    return palette.TINT, palette.DEEP


def badge(cv, x, y, name):
    bg, fg = status_colors(name)
    txt = fit(cv, name, face(12, True), 98)

    def pill():
        f = ui_font(12)
        width = int(f.getlength(txt)) + 34
        img = round_image(width, 24, 11, bg)
        d = ImageDraw.Draw(img)
        d.ellipse((10, 9, 15, 14), fill=fg)
        d.text((21, 11), txt, anchor="lm", font=f, fill=fg)
        return img

    cv.create_image(x, y, anchor="w", image=cached(cv, ("badge", txt, fg), pill))


class Metric(tk.Canvas):
    def __init__(self, parent, title, glyph, color, pale, action, column):
        outer, inner = rounded(parent)
        outer.grid(row=0, column=column, sticky="nsew", padx=(0, 12 if column < 3 else 0))
        super().__init__(
            inner,
            height=90,
            width=30,
            highlightthickness=0,
            bg=palette.WHITE,
            bd=0,
            cursor="hand2",
            takefocus=True,
        )
        self.pack(fill="both", expand=True, padx=4, pady=4)
        self.title, self.glyph, self.color, self.pale = title, glyph, color, pale
        self.value = "–"
        self.bind("<Configure>", self.render)
        for key in ("<Button-1>", "<Return>", "<space>"):
            self.bind(key, lambda e: action())
        for key in ("<Enter>", "<FocusIn>"):
            self.bind(key, lambda e: outer.config(highlightbackground="#bdb2fb"))
        for key in ("<Leave>", "<FocusOut>"):
            self.bind(key, lambda e: outer.config(highlightbackground=palette.LINE))

    def config(self, **kwargs):
        if "text" in kwargs:
            self.value = kwargs.pop("text")
            self.render()
        if kwargs:
            super().config(**kwargs)

    def __getitem__(self, k):
        if k == "text":
            return self.value
        return super().__getitem__(k)

    def render(self, e=None):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 20:
            return
        pad = 13 if w > 190 else 9
        center = h // 2
        # The health ring is the only quantitative graphic on the overview.
        if self.glyph == "health":
            val = int(self.value) if str(self.value).isdigit() else 0
            color = palette.GREEN if val >= 85 else palette.AMBER if val >= 60 else palette.RED
            if not str(self.value).isdigit():
                color = palette.FAINT

            def ring():
                im = Image.new("RGBA", (192, 192))
                d = ImageDraw.Draw(im)
                d.ellipse((9, 9, 183, 183), outline="#e9eeeF", width=17)
                if val:
                    d.arc((9, 9, 183, 183), -90, round(-90 + 3.6 * val), fill=color, width=17)
                return im.resize((46, 46), Image.Resampling.LANCZOS)

            self.create_image(
                w - pad - 23, center, image=cached(self, ("ring", val, color), ring)
            )
            draw(self, w - pad - 23, center, "shield", 20, color)
        else:
            plate(self, w - pad - 40, center - 20, 40, 40, 12, self.pale)
            draw(self, w - pad - 20, center, self.glyph, 21, self.color)
        title = self.title
        if w < 188:
            title = {
                "Projected skills": "Skills",
                "Folder changes": "Changes",
                "Affected skills": "Affected",
                "Health score": "Health",
            }.get(title, title)
        text(self, pad, center - 15, title, 13, True, palette.MUTED)
        n = text(self, pad, center + 12, self.value, 26, True)
        if self.glyph == "health" and w >= 154:
            text(self, self.bbox(n)[2] + 2, center + 15, "/ 100", 12, False, palette.MUTED)


class FilePicker(tk.Canvas):
    def __init__(self, parent, title, command, clear=None):
        super().__init__(
            parent,
            bg=palette.WHITE,
            width=80,
            height=54,
            highlightthickness=0,
            takefocus=True,
            cursor="hand2",
        )
        self.title = title
        self.value = ""
        self.clear = clear
        self.hover = False
        self.sample = False
        self.bind("<Configure>", self.render)
        self.bind(
            "<Button-1>",
            lambda e: (
                clear()
                if clear and self.value and not self.sample and e.x > self.winfo_width() - 29
                else command()
            ),
        )
        self.bind("<Return>", lambda _: command())
        self.bind("<Delete>", lambda _: clear() if clear and self.value else None)
        for key in ("<Enter>", "<FocusIn>"):
            self.bind(key, lambda _: self.over(True))
        for key in ("<Leave>", "<FocusOut>"):
            self.bind(key, lambda _: self.over(False))

    def over(self, state):
        self.hover = state
        self.render()

    def config(self, **kw):
        self.value = kw.get("text", "")
        self.sample = kw.get("sample", False)
        self.render()

    def render(self, e=None):
        self.delete("all")
        w = self.winfo_width()
        if w < 50:
            return
        if self.hover:
            plate(self, 0, 1, w, 52, 8, palette.SOFT)
        draw(self, 20, 26, "folder", 18, palette.ACCENT if self.hover else palette.MUTED)
        text(self, 38, 16, self.title, 13, True, palette.MID)
        text(
            self,
            38,
            35,
            fit(self, self.value or "Choose folder", face(12), w - 68),
            12,
            False,
            palette.MUTED,
        )
        name = "next" if not self.clear or self.sample else "close" if self.value else "plus"
        draw(self, w - 15, 26, name, 15, palette.FAINT)


class Switch(tk.Canvas):
    def __init__(self, parent, value, command):
        super().__init__(
            parent,
            bg=palette.WHITE,
            width=80,
            height=32,
            highlightthickness=0,
            takefocus=True,
            cursor="hand2",
        )
        self.value = value

        def toggle(_):
            self.value.set(not self.value.get())
            self.render()
            command()

        for key in ("<Button-1>", "<space>", "<Return>"):
            self.bind(key, toggle)
        for key in ("<Configure>", "<FocusIn>", "<FocusOut>"):
            self.bind(key, self.render)

    def render(self, e=None):
        self.delete("all")
        w = self.winfo_width()
        if w < 60:
            return
        on = self.value.get()
        draw(self, 17, 16, "spark", 19, palette.ACCENT)
        text(
            self,
            35,
            16,
            "Local AI",
            14,
            True,
            palette.DEEP if self.focus_get() == self else palette.INK,
        )
        plate(self, w - 45, 6, 36, 20, 10, palette.ACCENT if on else palette.FAINT)
        plate(self, w - (28 if on else 42), 9, 14, 14, 7, palette.WHITE)


class Results(tk.Frame):
    """Draw only rows in the viewport. Keep the selected item visible on keyboard moves."""

    def __init__(self, parent, choose):
        super().__init__(parent, bg=palette.WHITE, bd=0)
        self.choose = choose
        self.rows = []
        self.headers = []
        self.index = -1
        self.hover = -1
        self.offset = 0
        self.rh = 50
        self.head = tk.Canvas(self, bg=palette.SOFT, height=35, highlightthickness=0, bd=0)
        self.head.pack(fill="x")
        self.bar = ttk.Scrollbar(self, orient="vertical", command=self.scroll)
        self.body = tk.Canvas(
            self,
            bg=palette.WHITE,
            height=10,
            width=50,
            bd=0,
            highlightthickness=0,
            takefocus=True,
        )
        self.body.pack(side="left", fill="both", expand=True)
        self.body.bind("<Configure>", self.render)
        self.body.bind("<Button-1>", self.click)
        self.body.bind("<Motion>", lambda e: self.highlight(self.offset + e.y // self.rh))
        self.body.bind("<Leave>", lambda e: self.highlight(-1))
        self.body.bind(
            "<MouseWheel>",
            lambda e: self.shift((-1 if e.delta > 0 else 1) * max(1, abs(e.delta) // 120)),
        )
        for key, delta in [("Up", -1), ("Down", 1), ("Home", -99999), ("End", 99999)]:
            self.body.bind(f"<{key}>", lambda e, d=delta: self.select(self.index + d))
        self.body.bind("<Prior>", lambda _: self.select(self.index - self.page()))
        self.body.bind("<Next>", lambda _: self.select(self.index + self.page()))
        self.body.bind("<FocusIn>", self.render)
        self.body.bind("<FocusOut>", self.render)

    def page(self):
        return max(1, self.body.winfo_height() // self.rh)

    def shift(self, n):
        self.offset = max(0, min(len(self.rows) - self.page(), self.offset + n))
        self.render()

    def scroll(self, how, value, units=None):
        if how == "moveto":
            self.shift(round(float(value) * len(self.rows)) - self.offset)
        else:
            self.shift(int(value) * (self.page() if units == "pages" else 1))

    def set_rows(self, tab, headers, rows, empty):
        self.tab, self.headers, self.rows, self.empty = tab, headers, rows, empty
        self.index = 0 if rows else -1
        self.offset = 0
        self.hover = -1
        self.render()

    def highlight(self, index):
        if index >= len(self.rows):
            index = -1
        if self.hover != index:
            self.hover = index
            self.body.config(cursor="hand2" if index >= 0 else "")
            self.render()

    def click(self, e):
        self.body.focus_set()
        index = self.offset + e.y // self.rh
        if index < len(self.rows):
            self.select(index)

    def select(self, index):
        if not self.rows:
            return
        self.index = max(0, min(len(self.rows) - 1, index))
        self.offset = max(0, min(self.index, max(self.offset, self.index - self.page() + 1)))
        self.render()
        self.choose()

    def render(self, e=None):
        cv = self.body
        cv.delete("all")
        self.head.delete("all")
        w, h = cv.winfo_width(), cv.winfo_height()
        if not self.headers or w < 100:
            return
        self.rh = min(44, max(40, h // 3)) if h < 163 else 52
        page = self.page()
        total = len(self.rows)
        self.offset = max(0, min(total - page, self.offset))
        if total > page:
            if not self.bar.winfo_manager():
                self.bar.pack(side="right", fill="y", before=cv)
            self.bar.set(self.offset / total, min(1, (self.offset + page) / total))
        else:
            self.bar.pack_forget()
        cols = (22, int(w * 0.32), int(w * 0.56), int(w * 0.78))
        if self.tab == "Review":
            cols = (22, int(w * 0.25), int(w * 0.44), int(w * 0.8))
        for x, name in zip(cols, self.headers, strict=True):
            text(self.head, x, 17, name, 12, True, palette.MUTED)
        if not total:
            text(cv, w // 2, h // 2, self.empty, 14, False, palette.MUTED, "center")
            return
        for i in range(self.offset, min(total, self.offset + page + 1)):
            vals, warn = self.rows[i]
            y = (i - self.offset) * self.rh
            mid = y + self.rh // 2
            active = i == self.index
            bg = palette.TINT if active else palette.SOFT if i == self.hover else palette.WHITE
            cv.create_rectangle(0, y, w, y + self.rh, fill=bg, outline="")
            if active:
                cv.create_rectangle(0, y, 3, y + self.rh, fill=palette.ACCENT, outline="")
            cv.create_line(0, y + self.rh - 1, w, y + self.rh - 1, fill=palette.LINE)
            sym = {
                "Links": "cube",
                "Skills": "cube",
                "Impact": "impact",
                "Review": "review",
                "Changes": "file",
                "History": "history",
            }[self.tab]
            draw(cv, cols[0] + 9, mid, sym, 18, palette.ACCENT if active else palette.MUTED)
            for k, x in enumerate(cols):
                left = x + (29 if k == 0 else 0)
                if k == 3 and self.tab not in ("History", "Impact"):
                    badge(cv, x, mid, str(vals[k]))
                else:
                    color = (
                        palette.DEEP
                        if active and k == 0
                        else palette.INK
                        if k < 2
                        else palette.MID
                    )
                    end = (cols[k + 1] if k < 3 else w - 20) - (
                        36 if k == 0 and self.tab == "Links" else 14
                    )
                    txt = fit(cv, vals[k], face(14, k == 0), end - left)
                    text(cv, left, mid, txt, 14, k == 0, color)
            if active and cv.focus_get() == cv:
                cv.create_rectangle(1, y, w - 1, y + self.rh - 1, outline="#c6bdf7")
            if self.tab == "Links":
                draw(cv, cols[1] - 32, mid, "arrow", 16, palette.FAINT)
            draw(cv, w - 21, mid, "next", 15, palette.ACCENT if active else palette.FAINT)
