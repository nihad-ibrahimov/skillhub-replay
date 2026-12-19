"""Evaluate local retrieval against fixed bilingual prompts. No network access."""

import argparse
import csv
import json
from pathlib import Path

from replay.discovery import discover
from replay.inventory import Package, digest, header, inventory
from replay.semantic import Index

GROUPS = {
    "local": [],
    "transfer": ["better-auth_skills", "resend_resend-skills", "vercel-labs_agent-browser"],
    "practice": ["getsentry_skills", "remotion-dev_skills"],
    "web": ["unseen/antfu_skills", "unseen/vuejs-ai_skills", "callstackincubator_agent-skills"],
    "cloud": ["hashicorp_agent-skills", "unseen/firebase_agent-skills", "prisma_skills"],
    "data": [
        "huggingface_skills",
        "neondatabase_agent-skills",
        "unseen/sanity-io_agent-toolkit",
    ],
}


def load(group, cache):
    items = {}
    labels = {}
    if group == "local":
        for i, root in enumerate(discover()):
            for k, p in inventory(root).items.items():
                key = f"{i}/{k}"
                items[key] = p
                labels[key] = p.name
        return items, labels
    if group == "transfer":
        for name in ["expo_skills", "cloudflare_skills"]:
            for k, pkg in inventory(
                cache.parent / "newdata" / (name + ".sample")
            ).items.items():
                items[name + "/" + k] = pkg
                labels[name + "/" + k] = k.split("/")[-1]
    for repo in GROUPS[group]:
        _, _, docs = json.loads((cache / (repo + ".json")).read_text("utf-8"))
        for name, body in sorted(docs.items()):
            key = repo + "/" + name
            target = name.split("/")[-2]
            meta, start, issue = header(body)
            sha = digest(body.encode())
            items[key] = Package(
                key,
                Path("."),
                {"SKILL.md": sha},
                {"SKILL.md": body},
                str(meta.get("name", target)),
                meta,
                start,
                issue,
                sha,
            )
            labels[key] = target
    return items, labels


def evaluate(group, cache, ai):
    items, labels = load(group, cache)
    index = Index(items.values(), ai)
    if ai and (index.warning or index.vectors is None):
        raise RuntimeError(index.warning or "Missing model or empty catalog")
    results = []
    filename = "transfer.psv" if group == "transfer" else "ranking.psv"
    with Path(__file__).with_name(filename).open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="|"):
            if row["group"] != group:
                continue
            target = row["target"]
            if target != "-" and target not in labels.values():
                raise ValueError(f"Missing target {target}")
            for language in ["english", "turkish"]:
                task = row[language]
                matches = index.rank(items, task)
                if ai and index.warning:
                    raise RuntimeError(index.warning)
                names = [labels[x["folder"]] for x in matches]
                results.append(
                    dict(
                        group=group,
                        language=language,
                        task=task,
                        target=target,
                        predictions=names,
                        top1=target in names[:1],
                        top3=target in names[:3],
                    )
                )
    for language in ["english", "turkish"]:
        rows = [r for r in results if r["language"] == language and r["target"] != "-"]
        controls = [r for r in results if r["language"] == language and r["target"] == "-"]
        print(
            group,
            len(items),
            language,
            len(rows),
            "top1",
            sum(r["top1"] for r in rows),
            "top3",
            sum(r["top3"] for r in rows),
            "unrelated suggestions",
            sum(bool(r["predictions"]) for r in controls),
            flush=True,
        )
    return results


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    p.add_argument("--group", action="append", choices=GROUPS)
    p.add_argument("--keywords", action="store_true")
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    rows = [
        r
        for group in args.group or GROUPS
        for r in evaluate(group, args.cache, not args.keywords)
    ]
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            json.dump(rows, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
