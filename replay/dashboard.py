"""Read-only overview of discovered collections."""

import tkinter as tk
from tkinter import ttk


def dashboard(parent, data, choose):
    win = tk.Toplevel(parent)
    win.title("SkillHub Replay   /   System health")
    win.geometry("900x620")
    win.minsize(680, 460)
    win.configure(bg="#f2f5f8")
    frame = tk.Frame(win, bg="#f2f5f8")
    frame.pack(fill="both", expand=True, padx=24, pady=20)

    def title(text, size, fg):
        tk.Label(
            frame, text=text, font=("Segoe UI", size, "bold"), anchor="w", fg=fg, bg="#f2f5f8"
        ).pack(fill="x", pady=3)

    score = data["score"]
    title(f"System health    {score if score is not None else '—'} / 100", 19, "#006e60")
    a = data["analysis"]
    title(
        f"{data['installed']} discovered    •    {a['compared']} comparisons    •    {len(a['findings'])} AI advisories    •    {len(data['errors'])} scan errors",
        10,
        "#364b64",
    )
    title("Cache entries can be inactive. Scores cover readable folders only.", 9, "#52667e")
    table = ttk.Treeview(
        frame,
        columns=("id", "name", "count", "missing", "score"),
        show="headings",
        height=4,
        selectmode="browse",
    )
    for k, text, w in zip(
        table["columns"],
        ["ID", "Collection", "Skills", "Suggestions", "Health"],
        [45, 450, 75, 100, 72],
        strict=True,
    ):
        table.column(k, width=w, minwidth=37)
        table.heading(k, text=text, anchor="w")
    table.pack(fill="x", pady=10)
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
    foot = tk.Frame(frame, bg="#f2f5f8")
    foot.pack(fill="x", side="bottom", pady=(12, 0))
    view = tk.Text(
        frame, wrap="word", font=("Consolas", 10), padx=12, pady=12, bd=0, fg="#20334b"
    )
    scroll = ttk.Scrollbar(frame, command=view.yview)
    scroll.pack(side="right", fill="y")
    view.config(yscrollcommand=scroll.set)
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
                lines.append("\nCollection checks")
                lines.extend(i["folder"] + " / " + i["message"] for i in c["issues"])
        lines += [
            "",
            "\nSystem-wide instruction review",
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
            lines.append("\n" + item["reason"])
            if item["occurrences"] > 1:
                lines.append(f"Showing one of {item['occurrences']} matching pairs.")
            for k in ["a", "b"]:
                x = item[k]
                lines.append(f"{x['folder']}:{x['line']}   {x['text']}")
        lines.extend(e["root"] + "  /  " + e["error"] for e in data["errors"])
        view.config(state="normal")
        view.delete("1.0", "end")
        view.insert("end", "\n".join(lines))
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
    tk.Button(
        foot,
        text="Open collection",
        command=open_selected,
        bg="#006e60",
        fg="white",
        font=("Segoe UI", 10, "bold"),
        bd=0,
        padx=12,
        pady=8,
    ).pack(side="right")
    tk.Label(
        foot,
        text="Select a collection to inspect its deductions.",
        bg="#f2f5f8",
        fg="#52667e",
        font=("Segoe UI", 10),
    ).pack(side="left")
    return win
