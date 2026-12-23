"""Read-only CI check. Public summaries contain counts and test numbers, never source text."""

import json
from pathlib import Path

from .cases import activity, import_log, read_suite
from .checks import Replay
from .engine import plan
from .inventory import Problem, inventory


def commands(sub):
    cmd = sub.add_parser(
        "check", help="Compare a benchmark and detect new warnings without writing to skills"
    )
    cmd.add_argument("--root", type=Path, required=True)
    cmd.add_argument("--source", type=Path, help="Incoming folders to overlay")
    cmd.add_argument(
        "--snapshot",
        action="store_true",
        help="Treat source as a complete flat collection, including removals",
    )
    cmd.add_argument("--suite", type=Path, help="Version 1 benchmark JSON")
    cmd.add_argument("--ai", action="store_true", help="Use installed local models")
    cmd.add_argument("--smart", action="store_true", help="Search for a passing selection")
    cmd.add_argument(
        "--investigate",
        action="store_true",
        help="Isolate the first changed task or collection warning",
    )
    cmd.add_argument(
        "--json",
        action="store_true",
        help="Detailed private output including prompts and excerpts",
    )
    cmd.add_argument(
        "--summary", type=Path, help="Append a redacted Markdown table to a job summary"
    )
    cmd = sub.add_parser("activity", help="Summarize a local, user-selected event file")
    cmd.add_argument("--root", type=Path, required=True)
    cmd.add_argument("--log", type=Path, required=True)


def snapshot(root, source, ai):
    if not source:
        raise Problem("Supply --source with --snapshot.")
    old = inventory(root)
    new = inventory(source)
    if any("/" in k for k in old.items.keys() | new.items.keys()):
        raise Problem("Snapshot mode expects one folder per skill at the collection root.")
    if new.skips:
        raise Problem("Incomplete incoming snapshot. Check skipped files.")
    return plan(
        root,
        source if new.items else None,
        remove=sorted(old.items.keys() - new.items.keys()),
        ai=ai,
    )


def markdown(replay):
    r = replay.current
    checks = r["tests"]
    passed = sum(not t["reasons"] for t in checks)
    lines = [
        "## SkillHub Replay · " + ("Pass" if r["passed"] else "Review required"),
        "",
        f"{passed}/{len(checks)} task checks passed · {len(r['added'])} new warnings · {len(r['guards'])} plan alerts",
        "",
        "Local AI requested" if replay.ai else "Rules and keywords only",
    ]
    if replay.notes:
        lines.append("Some checks have limited model coverage.")
    if checks:
        lines.extend(["", "| Test | Before | After | Result |", "| --- | --- | --- | --- |"])
        for i, t in enumerate(checks, 1):
            lines.append(
                f"| {i} | {'Match' if t['was'] else 'Miss'} | {'Match' if t['ok'] else 'Miss'} | {t['state']} |"
            )
    lines.extend(
        ["", "Simulation only. No skill was executed. Run locally for file and line evidence."]
    )
    return "\n".join(lines) + "\n"


def run(args):
    if args.cmd == "activity":
        print(json.dumps(activity(import_log(args.log), inventory(args.root).items), indent=2))
        return 0
    suite = read_suite(args.suite) if args.suite else []
    if args.suite and not suite:
        raise Problem("The supplied benchmark contains no tests.")
    job = (
        snapshot(args.root, args.source, args.ai)
        if args.snapshot
        else plan(args.root, args.source, ai=args.ai)
    )
    replay = Replay(job, suite)
    result = dict(replay.current)
    if args.smart:
        result["update"] = replay.smart()
    if args.investigate:
        idx = next((n for n, t in enumerate(result["tests"]) if t["state"] == "Changed"), None)
        result["cause"] = replay.investigate(idx)
    result["notes"] = sorted(replay.notes)
    report = markdown(replay)
    if args.summary:
        out = args.summary.resolve()
        roots = [args.root, args.source]
        if any(root and out.is_relative_to(root.resolve()) for root in roots) or (
            args.suite and out == args.suite.resolve()
        ):
            raise Problem("Choose a summary outside the checked inputs.")
        with args.summary.open("a", encoding="utf8") as f:
            f.write(report)
    if args.smart:
        selection = result["update"]
        report += f"{selection['mode']} · {len(selection['selected'])} selected · {len(selection['held'])} held.\n"
    if args.investigate:
        cause = result["cause"]
        report += (
            f"Isolated {len(cause['folders'])} folder(s), {len(cause['edits'])} candidate edit(s). Use --json for local details."
            if cause
            else "No new cause isolated."
        )
    print(json.dumps(result, indent=2) if args.json else report)
    return int(not result["passed"])
