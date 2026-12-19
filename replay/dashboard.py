"""Read-only overview of discovered collections."""

import tkinter as tk
from tkinter import ttk

from .palette import colors as palette


def dashboard(parent, data, choose):
    from .ui import Button, face, label, rounded

    win = tk.Toplevel(parent)
    win.title("SkillHub Replay   /   System health")
    win.geometry("935x670")
    win.minsize(730, 510)
    win.configure(bg=palette.BG)
    win.bind("<Escape>", lambda _: win.destroy())
    frame = tk.Frame(win, bg=palette.BG)
    frame.pack(fill="both", expand=True, padx=24, pady=21)
    heading = tk.Frame(frame, bg=palette.BG)
    heading.pack(fill="x")
    label(heading, "System health", 25, palette.INK, True).pack(side="left")
    score = data["score"]
    label(
        heading, f"{score if score is not None else '—'} / 100", 23, palette.ACCENT, True
    ).pack(side="right")
    a = data["analysis"]
    label(
        frame,
        f"{data['installed']} skills    ·    {a['compared']} comparisons    ·    {len(a['findings'])} AI advisories    ·    {len(data['errors'])} scan errors",
        14,
        palette.MUTED,
    ).pack(fill="x", pady=(6, 18))
    footer = tk.Frame(frame, bg=palette.BG)
    footer.pack(fill="x", side="bottom", pady=(14, 0))
    summary, panel = rounded(frame, px=8, py=9)
    summary.pack(fill="x", pady=(0, 14))
    cols = ("id", "path", "skills", "repairs", "score")
    table = ttk.Treeview(
        panel,
        columns=cols,
        show="headings",
        height=max(1, min(len(data["collections"]), 4)),
        selectmode="browse",
    )
    for col, title, width in zip(
        cols,
        ["ID", "Collection", "Skills", "Suggestions", "Health"],
        [54, 298, 84, 110, 83],
        strict=True,
    ):
        table.column(col, width=width, stretch=col == "path", anchor="w", minwidth=42)
        table.heading(col, text=title, anchor="w")
    if len(data["collections"]) > 4:
        bar = ttk.Scrollbar(panel, command=table.yview)
        bar.pack(side="right", fill="y")
        table.config(yscrollcommand=bar.set)
    table.pack(fill="x", expand=True)
    for i, c in enumerate(data["collections"]):
        table.insert(
            "",
            "end",
            iid=str(i),
            values=(
                c["id"],
                c["root"],
                c["skills"],
                len(c["repairs"]),
                c["health"]["score"] if c["skills"] else "—",
            ),
        )
    bottom, area = rounded(frame, px=18, py=14)
    bottom.pack(fill="both", expand=True)
    view = tk.Text(
        area,
        wrap="word",
        font=face(14),
        bg=palette.WHITE,
        fg=palette.MID,
        bd=0,
        highlightthickness=0,
        spacing3=5,
        height=4,
    )
    view.tag_configure(
        "title", font=face(15, True), foreground=palette.INK, spacing1=3, spacing3=7
    )
    view.tag_configure("warn", foreground=palette.AMBER, font=face(14, True))
    view.tag_configure("path", foreground=palette.ACCENT, font=face(14, True))
    scroll = ttk.Scrollbar(area, command=view.yview)
    view.config(yscrollcommand=scroll.set)
    scroll.pack(side="right", fill="y")
    view.pack(fill="both", expand=True)

    def selected():
        if table.selection():
            return data["collections"][int(table.selection()[0])]

    def show(event=None):
        c = selected()
        lines = []
        if c:
            lines.append(c["root"] + ("  •  managed / read only" if c["managed"] else ""))
            lines.append(f"{c['links']} links, {c['skipped']} excluded entries")
            for d in c["health"]["deductions"]:
                lines.append(f"-{d['points']}   {d['reason']}   {d['target']}")
            if not c["health"]["deductions"]:
                lines.append("No deductions in this collection.")
            for r in c["repairs"]:
                lines.append(f"{r['target']}  →  {r['source'] or 'Choose a local copy'}")
            if c["issues"]:
                lines.append("Collection checks")
                lines.extend(i["folder"] + " / " + i["message"] for i in c["issues"])
        lines += [
            "",
            "System-wide instruction review",
            f"{a['engine']}   •   {a['directives']} directives   •   {data['duplicates_skipped_for_ai']} identical copies skipped",
        ]
        lines.append(
            f"{a['model_pairs']} pairs scored by AI. {a['grouped_repeats']} repeated pairs grouped. {a['unchecked']} need the local model."
        )
        if a["warning"]:
            lines.append(a["warning"])
        if a["truncated"]:
            lines.append("Analysis limits reached. Scan individual folders for more coverage.")
        if not a["findings"]:
            lines.append("No conflicting instructions flagged.")
        for item in a["findings"]:
            lines.append(item["reason"])
            if item["occurrences"] > 1:
                lines.append(f"Showing one of {item['occurrences']} matching pairs.")
            for k in ["a", "b"]:
                x = item[k]
                lines.append(f"{x['folder']}:{x['line']}   {x['text']}")
        lines.extend(e["root"] + "  /  " + e["error"] for e in data["errors"])
        view.config(state="normal")
        view.delete("1.0", "end")
        for index, content in enumerate(lines):
            value = content.strip()
            style = (
                "path"
                if index == 0 and c
                else "title"
                if value in {"Collection checks", "System-wide instruction review"}
                else "warn"
                if value.startswith("-")
                else "body"
            )
            view.insert("end", value + "\n", style)
        view.yview_moveto(0)
        view.config(state="disabled")

    def open_selected(event=None):
        c = selected()
        if c:
            win.destroy()
            choose(c["root"])

    table.bind("<<TreeviewSelect>>", show)
    table.bind("<Double-1>", open_selected)
    if data["collections"]:
        table.selection_set("0")
    show()
    table.bind("<Return>", open_selected)
    Button(
        footer,
        "Open collection",
        open_selected,
        "folder",
        "primary",
        state="normal" if data["collections"] else "disabled",
    ).pack(side="right")
    label(
        footer,
        "Cached skills may be inactive. Scores cover readable folders.",
        13,
        palette.MUTED,
    ).pack(side="left")
    return win
