"""Command-line interface. All operations preview unless explicitly confirmed."""

import argparse
import json
import sys
from pathlib import Path

from .engine import diff_text, plan
from .inventory import Problem
from .storage import apply, history, restore_plan


def sample(ai=True):
    demo = Path(__file__).resolve().parents[1] / "demo"
    return plan(demo / "current", demo / "incoming", demo / "current", ai=ai)


def main():
    parser = argparse.ArgumentParser(
        prog="replay", description="Preview skill changes locally."
    )
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("gui", help="Launch the desktop app")
    sub.add_parser("model", help="Download and verify optional local MiniLM weights")
    for name in ("demo", "scan", "plan", "apply", "history", "restore", "mcp"):
        p = sub.add_parser(name)
        if name != "demo":
            p.add_argument(
                "--root",
                required=True,
                type=Path,
                help="Installed collection directory",
            )
        if name != "history":
            p.add_argument("--ai", action="store_true", help="Use optional offline English NLI")
        if name in ("scan", "plan", "apply", "mcp"):
            p.add_argument("--baseline", type=Path, help="Trusted reference collection")
        if name in ("plan", "apply", "mcp"):
            p.add_argument("--source", type=Path, help="Incoming local package or directory")
        if name in ("plan", "apply"):
            p.add_argument("--remove", action="append", default=[], metavar="FOLDER")
            p.add_argument("--only", action="append", default=[], metavar="INCOMING_FOLDER")
        if name in ("scan", "plan", "apply"):
            p.add_argument("--accept", action="append", default=[], metavar="EDGE_ID")
        if name == "restore":
            p.add_argument("snapshot")
        if name in ("apply", "restore"):
            p.add_argument("--confirm", required=name == "apply", metavar="PREVIEW_ID")
            p.add_argument(
                "--ack",
                action="store_true",
                help="Acknowledge the preview and allow writes",
            )
        if name in ("demo", "plan", "scan", "restore"):
            p.add_argument(
                "--diff", action="store_true", help="Include Markdown patches in JSON"
            )
    a = parser.parse_args()
    if a.cmd in (None, "gui"):
        from .desktop import launch

        launch()
        return
    if a.cmd == "mcp":
        from .server import serve

        serve(
            a.root.absolute(),
            a.source.absolute() if a.source else None,
            a.baseline.absolute() if a.baseline else None,
            a.ai,
        )
        return
    if a.cmd == "model":
        from .conflicts import model_files

        model_files(download=True)
        print("Verified local tokenizer and weights.")
        return
    if a.cmd == "history":
        out = history(a.root)
    else:
        if a.cmd == "demo":
            job = sample(a.ai)
        elif a.cmd == "restore":
            job = restore_plan(a.root, a.snapshot, a.ai)
        else:
            job = plan(
                a.root,
                getattr(a, "source", None),
                a.baseline,
                getattr(a, "only", ()),
                getattr(a, "remove", ()),
                a.ai,
                a.accept,
            )
        out = job.report
        if getattr(a, "confirm", None):
            if not a.ack:
                parser.error("Review the preview and pass --ack to authorize writes.")
            out = dict(snapshot=apply(job, a.confirm, restore_id=getattr(a, "snapshot", None)))
        elif getattr(a, "diff", False):
            for c in out["changes"]:
                for f in c["files"]:
                    if f["file"].lower().endswith(".md"):
                        f["diff"] = diff_text(job, c["folder"], f["file"])
    print(json.dumps(out, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (Problem, OSError, ValueError) as error:
        print(f"Replay: {error}", file=sys.stderr)
        sys.exit(2)
