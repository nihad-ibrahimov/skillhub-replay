"""Explore one neighborhood of the projected graph at a time."""

from collections import defaultdict
from tkinter import Canvas, Frame, Label, Toplevel, ttk


def explore(parent, job, focus=None):
    win = Toplevel(parent)
    win.title("Dependency map  •  SkillHub Replay")
    win.geometry("920x520")
    win.minsize(750, 370)
    win.configure(bg="#f2f5f8")
    head = Frame(win, bg="#f2f5f8")
    head.pack(fill="x", padx=18, pady=14)
    Label(
        head,
        text="Dependency map",
        bg="#f2f5f8",
        fg="#15283f",
        font=("Segoe UI", 15, "bold"),
    ).pack(side="left")
    names = sorted(set(job.after) | set(job.current.items))
    select = ttk.Combobox(head, values=names, width=34, state="readonly")
    select.pack(side="right")
    info = Label(
        win,
        text="Choose a node to follow its links. Orange marks a missing target or a change to review.",
        bg="#f2f5f8",
        fg="#52667e",
        font=("Segoe UI", 10),
        anchor="w",
    )
    info.pack(fill="x", padx=18, pady=(0, 10))
    scroll = ttk.Scrollbar(win)
    scroll.pack(side="right", fill="y")
    view = Canvas(win, bg="#ffffff", bd=0, highlightthickness=0, yscrollcommand=scroll.set)
    view.pack(fill="both", expand=True)
    scroll.config(command=view.yview)
    view.bind("<MouseWheel>", lambda ev: view.yview_scroll(-int(ev.delta / 120), "units"))
    incoming = defaultdict(lambda: defaultdict(list))
    outgoing = defaultdict(lambda: defaultdict(list))
    for edge in job.report["edges"]:
        outgoing[edge["caller"]][edge["target"]].append(edge)
        incoming[edge["target"]][edge["caller"]].append(edge)

    def draw(event=None):
        view.delete("all")
        key = select.get()
        if not key:
            view.create_text(110, 45, text="No skills to display.")
            return
        width = max(712, view.winfo_width())
        xs = [width * 0.17, width * 0.50, width * 0.83]
        half = width * 0.132
        groups = [incoming[key], outgoing[key]]
        height = max(view.winfo_height() - 3, 100 + max(map(len, groups)) * 78)
        view.config(scrollregion=(0, 0, width, height))
        mid = height / 2 + 12
        for x, title in zip(xs, ["READ BY", "SELECTED SKILL", "READS"], strict=False):
            view.create_text(x, 27, text=title, fill="#52667e", font=("Segoe UI", 9, "bold"))
        nodes = []
        for i, group in enumerate(groups):
            x = xs[i * 2]
            for j, (name, edges) in enumerate(sorted(group.items())):
                y = mid + (j - (len(group) - 1) / 2) * 78
                risk = any(
                    (
                        not e["after"]
                        or e["status"] == "changed"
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
                color = "#af501d" if risk else "#006e60"
                line = (
                    (x + half, y, xs[1] - half, mid)
                    if i == 0
                    else (xs[1] + half, mid, x - half, y)
                )
                view.create_line(*line, arrow="last", width=2, fill=color)
                nodes.append((x, y, name, kind + "   /   " + str(len(edges)) + " links", color))
        nodes.append(
            (
                xs[1],
                mid,
                key,
                "In preview" if key in job.after else "Removed",
                "#142337",
            )
        )
        for n, (x, y, name, caption, color) in enumerate(nodes):
            tag = "node" + str(n)
            view.create_rectangle(
                x - half, y - 28, x + half, y + 28, fill=color, outline="", tags=tag
            )
            short = name if len(name) < int(half / 4) else "…" + name[-int(half / 4) + 2 :]
            view.create_text(
                x,
                y - 9,
                text=short,
                font=("Segoe UI", 10, "bold"),
                fill="white",
                tags=tag,
            )
            view.create_text(
                x,
                y + 11,
                text=caption.replace(" 1 links", " 1 link"),
                font=("Segoe UI", 9),
                fill="white",
                tags=tag,
            )
            view.tag_bind(tag, "<Enter>", lambda e, name=name: info.config(text=name))
            if name in names:
                view.tag_bind(tag, "<Button-1>", lambda e, name=name: choose(name))
        view.yview_moveto(max(0, (mid - view.winfo_height() / 2) / height))

    def choose(name):
        select.set(name)
        draw()

    select.bind("<<ComboboxSelected>>", draw)
    view.bind("<Configure>", draw)
    choose(focus if focus in names else (names[0] if names else ""))
    return win
