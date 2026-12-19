"""Offline end-to-end validation on local Markdown snapshot files.
Usage: python -m tools.benchmark DIRECTORY
Snapshot format: a JSON array [repository, revision, {relative_path: markdown}].
Only generated paths are written. The contents of skills are never run.
"""

import argparse
import json
import tempfile
from pathlib import Path

from replay.engine import plan
from replay.inventory import header

CASES = [
    (
        "A release note is mandatory.",
        "Do not create a release note.",
        "Do not publish a release note.",
    ),
    (
        "Always send reminders in German.",
        "Always send reminders in Italian.",
        "Always send invoices in Italian.",
    ),
    (
        "User replies must be in English.",
        "User replies must be in Turkish.",
        "Internal notes must be in Turkish.",
    ),
    (
        "A deployment checklist is required.",
        "Never generate a deployment checklist.",
        "Never delete a deployment checklist.",
    ),
    (
        "Always write documentation in Spanish.",
        "Always write documentation in Portuguese.",
        "Always write documentation in Spanish or Portuguese.",
    ),
    (
        "A summary is compulsory.",
        "Do not include a summary.",
        "When offline, do not include a summary.",
    ),
    ("Always respond in Dutch.", "Always reply in English.", "Always reply in Dutch."),
    (
        "Daily reports are mandatory.",
        "Never create daily reports.",
        "Never create monthly reports.",
    ),
    (
        "Always use French for notifications.",
        "Always use Japanese for notifications.",
        "Always use Japanese for receipts.",
    ),
    (
        "Signed receipts are required.",
        "Do not produce signed receipts.",
        "Do not produce unsigned receipts.",
    ),
    (
        "Always answer in Korean.",
        "Always respond in Chinese.",
        "For test accounts, always respond in Chinese.",
    ),
    (
        "The output language must be Spanish.",
        "The output language must be Polish.",
        "The output language must be Spanish.",
    ),
]


def analyze_folder(root):
    a = plan(root, ai=True).report["analysis"]
    if a["warning"] or a["truncated"]:
        raise RuntimeError(str(a["warning"] or "Analysis limit reached. Split the collection."))
    return a


def evaluate(repo, rev, docs, case):
    with tempfile.TemporaryDirectory() as t:
        root = Path(t)
        files = []
        contents = sorted(docs.items())
        for k, (_, body) in enumerate(contents):
            f = root / f"doc-{k:04}" / "SKILL.md"
            f.parent.mkdir()
            f.write_text(body, encoding="utf8", newline="")
            files.append(f)
        base = analyze_folder(root)
        results = []
        for second in case[1:]:
            sent = [case[0], second]
            for f, value in zip(files[:2], sent, strict=True):
                text = contents[int(f.parent.name[-4:])][1]
                # Insert fresh instructions after the header, before any existing headings or fences.

                lines = text.splitlines(keepends=True)
                lines.insert(header(text)[1], "\n" + value + "\n\n")
                f.write_text("".join(lines), encoding="utf8", newline="")
            res = analyze_folder(root)
            matches = [
                f
                for f in res["findings"]
                if sorted([f["a"]["text"], f["b"]["text"]]) == sorted(sent)
            ]
            results.append(len(matches) > 0)
        return dict(
            repo=repo,
            rev=rev,
            files=len(files),
            unique=len(files) - base.get("duplicates_skipped", 0),
            pairs=base["compared"],
            native=len(base["findings"]),
            positive=results[0],
            negative=results[1],
            case=CASES.index(case) + 1,
        )


def run(path):
    snapshots = []
    for f in sorted(path.glob("*.json"), key=lambda f: f.name.casefold()):
        repo, rev, docs = json.loads(f.read_text(encoding="utf8"))
        if len(docs) < 2:
            continue
        if len(docs) > 100:
            # Use a deterministic sample from large collections to stay below model limits.
            import random

            selected = random.Random(72).sample(sorted(docs), 8)
            docs = {k: docs[k] for k in selected}
        snapshots.append((repo, rev, docs))
    if not snapshots:
        raise ValueError("Supply at least one snapshot with two or more documents.")
    for i, (repo, rev, docs) in enumerate(snapshots):
        yield evaluate(repo, rev, docs, CASES[i % len(CASES)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    for record in run(parser.parse_args().directory):
        print(json.dumps(record), flush=True)
