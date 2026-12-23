"""Compare local rankings with and without examples using the existing research snapshots."""

import argparse
import csv
from pathlib import Path

from replay.personal import PersonalIndex, Session
from replay.semantic import Index, normalized
from tools.ranking import BLIND, HOLDOUT, load


def data(file, group):
    with Path(__file__).with_name(file + ".psv").open(encoding="utf8") as f:
        return [
            row
            for row in csv.DictReader(f, delimiter="|")
            if row["group"] == group and row["target"] != "-"
        ]


def measure(group, cache):
    items, labels = load(group, cache)
    targets = {}
    for k, y in labels.items():
        targets.setdefault(y, k)
    source = "ranking" if group == "local" else "holdout" if group in HOLDOUT else "english"
    rows = [r for r in data(source, group) if r["target"] in targets]
    examples = (
        []
        if group == "local"
        else [dict(task=r["english"], expected=targets[r["target"]]) for r in rows[:60]]
    )
    taught = {normalized(r["task"]) for r in examples}
    sets = {
        "variants": (
            rows[:60],
            ("english",) if group == "local" else ("brief", "conversation", "outcome"),
        )
    }
    if group in BLIND:
        questions = data("questions", group.replace("engineering_new", "engineering") + "17")
        sets["questions"] = (questions, ("english", "conversation", "outcome"))
    index = PersonalIndex(items.values(), True, Session(examples))
    if index.vectors is None:
        raise RuntimeError(index.warning)
    for name, (tasks, columns) in sets.items():
        counts = [0] * 4
        n = 0
        for row in tasks:
            target = row["target"]
            if target not in targets:
                continue
            for col in columns:
                task = row[col].strip()
                if not task or normalized(task) in taught:
                    continue
                ranked = Index.rank(index, items, task)
                base = [labels[m["folder"]] for m in ranked]
                adapted = [labels[m["folder"]] for m in index.personalize(items, task, ranked)]
                if index.warning:
                    raise RuntimeError(index.warning)
                n += 1
                for i, values in enumerate((base, adapted)):
                    counts[2 * i] += target in values[:1]
                    counts[2 * i + 1] += target in values[:3]
        if n:
            print(name, group, len(items), len(examples), n, *counts, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("cache", type=Path)
    parser.add_argument("groups", nargs="*")
    args = parser.parse_args()
    print("set group skills examples tasks base1 base3 adapted1 adapted3", flush=True)
    for group in args.groups or [
        "local",
        "production",
        "work",
        "media",
        "web16",
        "makers16",
        "accounts",
        "engineering_new",
        "business16",
    ]:
        measure(group, args.cache)
