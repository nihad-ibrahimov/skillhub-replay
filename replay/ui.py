"""Shared native components for the desktop, health overview and dependency map."""

import tkinter as tk
from functools import lru_cache
from tkinter import font, ttk

from PIL import Image, ImageDraw, ImageTk

from .palette import colors as palette


def face(px=14, strong=False, mono=False):
    return ("Consolas" if mono else "Segoe UI Semibold" if strong else "Segoe UI", -px)


def label(parent, text, size=14, color=None, bold=False, **kw):
    color = color or palette.INK
    return tk.Label(
        parent,
        text=text,
        font=face(size, bold),
        bg=parent["bg"],
        fg=color,
        anchor="w",
        padx=0,
        pady=0,
        bd=0,
        **kw,
    )


def line(parent, vertical=False):
    return tk.Frame(
        parent, bg=palette.LINE, width=1 if vertical else 0, height=0 if vertical else 1
    )


def theme(root):
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "Vertical.TScrollbar",
        background="#d5d9e7",
        troughcolor=palette.WHITE,
        arrowcolor=palette.MUTED,
        bordercolor=palette.WHITE,
        lightcolor=palette.WHITE,
        darkcolor=palette.WHITE,
        arrowsize=10,
        width=11,
        gripcount=0,
    )
    style.map("Vertical.TScrollbar", background=[("active", palette.FAINT)])
    style.configure(
        "TCombobox",
        font=face(14),
        foreground=palette.INK,
        fieldbackground=palette.WHITE,
        background=palette.WHITE,
        arrowcolor=palette.MUTED,
        bordercolor=palette.LINE,
        padding=7,
        lightcolor=palette.WHITE,
        darkcolor=palette.WHITE,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", palette.WHITE)],
        selectbackground=[("readonly", palette.WHITE)],
        selectforeground=[("readonly", palette.INK)],
    )
    style.configure(
        "Treeview",
        background=palette.WHITE,
        fieldbackground=palette.WHITE,
        foreground=palette.INK,
        rowheight=42,
        font=face(13),
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        font=face(12, True),
        foreground=palette.MUTED,
        background=palette.SOFT,
        relief="flat",
        padding=(6, 8),
        borderwidth=0,
    )
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.map(
        "Treeview",
        background=[("selected", palette.TINT)],
        foreground=[("selected", palette.DEEP)],
    )
    root.option_add("*Menu.font", face(14))
    root.option_add("*TCombobox*Listbox.font", face(14))
    root.iconphoto(True, icon(root, "brand", 36))


def cached(parent, key, draw):
    root = parent._root()
    if not hasattr(root, "_replay_art"):
        root._replay_art = {}
    if key not in root._replay_art:
        root._replay_art[key] = ImageTk.PhotoImage(draw(), master=root)
    return root._replay_art[key]


def round_image(w, h, r, color, border=None):
    # Only supersample the corners of large surfaces.
    s = 4
    tor = 2 * r + 4
    core = Image.new("RGBA", (tor * s, tor * s))
    dr = ImageDraw.Draw(core)
    dr.rounded_rectangle(
        (0, 0, tor * s - 1, tor * s - 1), radius=r * s, fill=color, outline=border, width=s
    )
    core = core.resize((tor, tor), Image.Resampling.LANCZOS)
    if w < tor or h < tor:
        small = Image.new("RGBA", (w * s, h * s))
        ImageDraw.Draw(small).rounded_rectangle(
            (0, 0, w * s - 1, h * s - 1),
            radius=min(w / 2, h / 2, r) * s,
            fill=color,
            outline=border,
            width=s,
        )
        return small.resize((w, h), Image.Resampling.LANCZOS)
    im = Image.new("RGBA", (w, h), color)
    if border:
        ImageDraw.Draw(im).rectangle((0, 0, w - 1, h - 1), outline=border)
    k = tor // 2
    for x in (0, k):
        for y in (0, k):
            im.paste(core.crop((x, y, x + k, y + k)), (w - k if x else 0, h - k if y else 0))
    return im


def plate(cv, x, y, w, h, r, color, border=None):
    key = ("plate", w, h, r, color, border)
    img = cached(cv, key, lambda: round_image(w, h, r, color, border))
    cv.create_image(x, y, image=img, anchor="nw")


def artwork(name, size=20, color=None):
    color = color or palette.ACCENT
    s = 5
    im = Image.new("RGBA", (size * s, size * s))
    d = ImageDraw.Draw(im)
    scale = size * s / 24

    def pts(p):
        return [round(z * scale) for z in p]

    def stroke(*p, weight=1.8, c=color):
        t = pts(p)
        width = max(2, round(weight * scale))
        d.line(t, fill=c, width=width, joint="curve")
        r = width / 2
        for x, y in ((t[0], t[1]), (t[-2], t[-1])):
            d.ellipse((x - r, y - r, x + r, y + r), fill=c)

    def box(a, b, x, y, r=2, fill=None, c=color):
        d.rounded_rectangle(
            pts((a, b, x, y)), radius=scale * r, outline=c, fill=fill, width=round(1.75 * scale)
        )

    def circle(x, y, r, fill=None, c=color):
        d.ellipse(
            pts((x - r, y - r, x + r, y + r)), outline=c, fill=fill, width=round(1.75 * scale)
        )

    if name == "brand":
        for y, shade in [(11, palette.DEEP), (6.5, "#826af2"), (2, "#b6a7ff")]:
            d.polygon(pts((1, y + 5, 12, y, 23, y + 5, 12, y + 10)), fill=shade)
        d.polygon(pts((1, 7, 12, 2, 23, 7, 12, 12)), fill="#7456f2")
        d.polygon(pts((1, 7, 12, 12, 12, 13.4, 1, 8.4)), fill="#5036c6")
        d.polygon(pts((12, 12, 23, 7, 23, 8.4, 12, 13.4)), fill="#927bfb")
    elif name == "overview":
        for x in (3, 13.5):
            for y in (3, 13.5):
                box(x, y, x + 7.5, y + 7.5, 1.65)
    elif name in ("cube", "skills"):
        stroke(12, 2, 21, 7, 21, 17, 12, 22, 3, 17, 3, 7, 12, 2)
        stroke(3, 7, 12, 12, 21, 7)
        stroke(12, 12, 12, 22)
    elif name == "folder":
        stroke(3, 19, 3, 5, 9, 5, 11.5, 8, 21, 8, 21, 19, 3, 19)
        stroke(3, 10, 21, 10, weight=1.4)
    elif name == "review":
        stroke(10.6, 4, 2, 19, 3.5, 21, 20.5, 21, 22, 19, 13.4, 4, 12, 3, 10.6, 4)
        stroke(12, 9, 12, 13.2)
        circle(12, 17, 1, color)
    elif name == "history":
        d.arc(pts((3, 3, 21, 21)), start=155, end=380, fill=color, width=round(1.95 * scale))
        d.arc(pts((3, 3, 21, 21)), start=12, end=155, fill=color, width=round(1.95 * scale))
        stroke(2, 3.5, 2, 9, 7, 9)
        stroke(12, 7, 12, 12, 15.5, 14)
    elif name == "tour":
        circle(12, 12, 9.4)
        d.polygon(pts((10, 7.5, 17, 12, 10, 16.5)), fill=color)
    elif name == "map":
        box(9, 2, 15, 8, 1.5)
        box(2, 16, 8, 22, 1.5)
        box(16, 16, 22, 22, 1.5)
        stroke(12, 8, 12, 12)
        stroke(5, 16, 5, 12, 19, 12, 19, 16)
    elif name == "spark":
        stroke(
            10,
            3,
            12.2,
            9.6,
            19,
            12,
            12.2,
            14.4,
            10,
            21,
            7.8,
            14.4,
            1,
            12,
            7.8,
            9.6,
            10,
            3,
            weight=1.7,
        )
        stroke(19, 2, 19, 7)
        stroke(16.5, 4.5, 21.5, 4.5)
    elif name == "scan":
        for x, i in ((3, 1), (21, -1)):
            for y, j in ((3, 1), (21, -1)):
                stroke(x + 5 * i, y, x, y, x, y + 5 * j)
        stroke(5, 12, 19, 12)
    elif name == "refresh":
        d.arc(pts((3, 3, 21, 21)), start=32, end=178, fill=color, width=round(2 * scale))
        d.arc(pts((3, 3, 21, 21)), start=212, end=358, fill=color, width=round(2 * scale))
        stroke(21, 4, 21, 10, 15.5, 10)
        stroke(3, 20, 3, 14, 8.5, 14)
    elif name == "download":
        stroke(12, 3, 12, 15)
        stroke(7, 10, 12, 15, 17, 10)
        stroke(3, 15, 3, 20, 21, 20, 21, 15)
    elif name == "search":
        circle(10.3, 10.3, 7)
        stroke(15.7, 15.7, 21, 21, weight=2)
    elif name == "plus":
        stroke(5, 12, 19, 12)
        stroke(12, 5, 12, 19)
    elif name == "arrow":
        stroke(4, 12, 20, 12)
        stroke(14, 6, 20, 12, 14, 18)
    elif name == "next":
        stroke(9, 6, 15, 12, 9, 18, weight=2)
    elif name == "down":
        stroke(6, 9, 12, 15, 18, 9, weight=2)
    elif name == "close":
        stroke(6, 6, 18, 18)
        stroke(18, 6, 6, 18)
    elif name == "check":
        stroke(4, 13, 9, 18, 20, 6, weight=2.2)
    elif name == "undo":
        stroke(9, 4, 3, 10, 9, 16)
        stroke(4, 10, 14, 10, 19, 12, 21, 16, 21, 20)
    elif name == "changes":
        stroke(4, 8, 20, 8, 16, 4)
        stroke(20, 16, 4, 16, 8, 20)
    elif name == "impact":
        circle(6, 5, 2.65)
        circle(18, 6, 2.65)
        circle(6, 19, 2.65)
        stroke(6, 8, 6, 16)
        stroke(6, 15, 10, 12, 16, 12, 18, 10, 18, 9)
    elif name == "file":
        stroke(5, 2, 14, 2, 19, 7, 19, 22, 5, 22, 5, 2)
        stroke(14, 2, 14, 7, 19, 7)
        stroke(9, 12, 15, 12)
        stroke(9, 16, 13, 16)
    elif name == "link":
        stroke(9, 8, 7, 8, 3, 12, 2, 15, 3, 19, 6, 21, 10, 21, 15, 16)
        stroke(15, 16, 17, 16, 21, 12, 22, 9, 21, 5, 18, 3, 14, 3, 9, 8)
        stroke(8, 16, 16, 8)
    elif name == "copy":
        box(8, 8, 21, 21)
        stroke(15, 5, 15, 3, 3, 3, 3, 15, 5, 15)
    elif name == "shield":
        stroke(12, 2, 20, 5, 20, 12, 18, 17, 12, 22, 6, 17, 4, 12, 4, 5, 12, 2)
        stroke(8.5, 11.5, 11, 14, 15.5, 9)
    elif name == "details":
        stroke(8, 3, 3, 3, 3, 8)
        stroke(16, 3, 21, 3, 21, 8)
        stroke(3, 16, 3, 21, 8, 21)
        stroke(21, 16, 21, 21, 16, 21)
    elif name == "dot":
        circle(12, 12, 4, color)
    return im.resize((size, size), Image.Resampling.LANCZOS)


def icon(parent, name, size=18, color=None):
    color = color or palette.ACCENT
    return cached(parent, ("ic", name, size, color), lambda: artwork(name, size, color))


def draw(cv, x, y, name, size, color):
    cv.create_image(x, y, image=icon(cv, name, size, color))


def rounded(parent, r=13, *, fill=None, outline=None, px=1, py=1):
    fill = fill or palette.WHITE
    outline = outline or palette.LINE
    """Frame with a one-pixel outline and antialiased corners; pack the returned outer frame."""
    outer = tk.Frame(
        parent,
        bg=fill,
        highlightthickness=1 if outline else 0,
        highlightbackground=outline or fill,
        bd=0,
    )
    inside = tk.Frame(outer, bg=fill)
    inside.pack(fill="both", expand=True, padx=px, pady=py)
    # Use the same corner bitmap across panels of any size.
    for x, y in [(0, 0), (1, 0), (0, 1), (1, 1)]:
        size = r + 2

        def corner(x=x, y=y, size=size):
            base = Image.new("RGBA", (size * 2, size * 2), parent["bg"])
            base.alpha_composite(round_image(size * 2, size * 2, r, fill, outline))
            return base.crop((x * size, y * size, (x + 1) * size, (y + 1) * size))

        im = cached(parent, ("corner", x, y, r, fill, outline, parent["bg"]), corner)
        edge = tk.Label(outer, image=im, bd=0, padx=0, pady=0)
        edge.place(
            relx=x,
            rely=y,
            anchor=("s" if y else "n") + ("e" if x else "w"),
            bordermode="outside",
        )
    return outer, inside


def fit(widget, text, style, available):
    text = " ".join(str(text).split())
    root = widget._root()
    if not hasattr(root, "_replay_fonts"):
        root._replay_fonts = {}
    if style not in root._replay_fonts:
        root._replay_fonts[style] = font.Font(root=root, font=style)
    obj = root._replay_fonts[style]
    if obj.measure(text) <= available:
        return text
    left, right = 0, len(text)
    while left < right:
        n = (left + right + 1) // 2
        if obj.measure(text[:n] + "…") <= available:
            left = n
        else:
            right = n - 1
    return text[:left] + "…"


class Button(tk.Button):
    """A focusable native button with a custom face and a consistent hit area."""

    def __init__(
        self, parent, text, command, glyph="", kind="plain", width=0, height=38, **kwargs
    ):
        self.glyph = glyph
        self.kind = kind
        self.hover = False
        self.on = False
        self.badge = None
        self.image = None
        self.fixed = width
        self.high = height
        self.px = kwargs.pop("size", 14)
        super().__init__(
            parent,
            text=text,
            command=command,
            bd=0,
            highlightthickness=0,
            bg=parent["bg"],
            activebackground=parent["bg"],
            relief="flat",
            takefocus=True,
            padx=0,
            pady=0,
            cursor="hand2",
            **kwargs,
        )
        self.bind("<Enter>", lambda _: self.over(True))
        self.bind("<Leave>", lambda _: self.over(False))
        self.bind("<FocusIn>", lambda _: self.paint())
        self.bind("<FocusOut>", lambda _: self.paint())
        self.bind("<Configure>", lambda _: self.paint())
        self.bind("<Return>", lambda _: self.invoke())
        self.paint()

    def over(self, active):
        self.hover = active
        self.paint()

    def config(self, cnf=None, **kw):
        if not kw:
            return super().config(cnf)
        super().config(cnf, **kw)
        if "state" in kw or "text" in kw:
            self.paint()

    def paint(self):
        # Draw the background and icon with Pillow, then rasterize the text with native fonts.
        text = self.cget("text")
        nav = self.kind == "nav"
        strong = self.kind != "quiet"
        style = face(self.px, strong)
        width = self.fixed or (
            font.Font(root=self, font=style).measure(text)
            + (25 if self.glyph else 0)
            + (28 if text else 11)
        )
        if nav:
            width = max(self.winfo_width() - 2, self.fixed or 10)
        height = self.high
        disabled = self.cget("state") == "disabled"
        bg, fg, border = palette.WHITE, palette.MID, palette.LINE
        if self.kind == "primary":
            bg, fg, border = (
                (palette.DEEP if self.hover else palette.ACCENT),
                palette.WHITE,
                None,
            )
        elif self.kind == "tinted" or self.on:
            bg, fg, border = palette.TINT, palette.DEEP, None
        elif nav or self.kind == "quiet":
            bg, fg, border = (
                (palette.SOFT if self.hover else self.master["bg"]),
                palette.MID,
                None,
            )
        elif self.hover:
            bg, fg, border = palette.TINT, palette.DEEP, palette.LINE
        if disabled:
            bg, fg, border = palette.SOFT, palette.FAINT, None
        if self.focus_get() == self:
            border = palette.ACCENT

        def make():
            im = round_image(width, height, 9, bg, border)
            painter = ImageDraw.Draw(im)
            f = ui_font(self.px, strong)
            pos = 14 if text else (width - 18) // 2
            if self.glyph:
                im.alpha_composite(artwork(self.glyph, 18, fg), (pos, (height - 18) // 2))
                pos += 28 if nav else 25
            if text:
                painter.text((pos, height // 2 - 1), text, fill=fg, font=f, anchor="lm")
            if self.badge:
                badge = str(self.badge)
                bw = max(22, round(f.getlength(badge)) + 10)
                painter.rounded_rectangle(
                    (width - bw - 12, height // 2 - 10, width - 12, height // 2 + 10),
                    radius=8,
                    fill=palette.PEACH,
                )
                painter.text(
                    (width - 12 - bw // 2, height // 2 - 1),
                    badge,
                    fill=palette.AMBER,
                    font=ui_font(12, True),
                    anchor="mm",
                )
            return im

        key = (
            text,
            self.glyph,
            width,
            height,
            bg,
            fg,
            border,
            self.px,
            self.badge,
            nav,
            strong,
        )
        self.image = cached(self, key, make)
        super().config(
            image=self.image, width=width, height=height, disabledforeground=palette.FAINT
        )


@lru_cache(maxsize=32)
def ui_font(px, strong=True):
    import os
    from pathlib import Path

    from PIL import ImageFont

    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for path in [fonts / ("seguisb.ttf" if strong else "segoeui.ttf"), "DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(str(path), size=px)
        except OSError:
            pass
    return ImageFont.load_default(size=px)
