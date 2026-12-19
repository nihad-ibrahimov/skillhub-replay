"""Evaluate local retrieval against English prompts. No network access."""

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


TECHNICAL = {
    "engineering": [
        "flutter_skills",
        "docker_skills",
        "denoland_skills",
        "mongodb_agent-skills",
        "planetscale_database-skills",
    ],
    "creative": ["openai_skills", "anthropics_skills", "google-labs-code_stitch-skills"],
    "operations": [
        "google-gemini_gemini-skills",
        "langchain-ai_langchain-skills",
        "browserbase_skills",
        "coreyhaines31_marketingskills",
    ],
}


RESERVED = {"platform": ["microsoft_skills", "mattpocock_skills"]}


FRESH = {
    "workspace": ["googleworkspace_cli"],
    "aws": ["aws_agent-toolkit-for-aws"],
    "development": ["android_skills", "obra_superpowers", "inngest_inngest-skills"],
    "services": ["elastic_agent-skills", "redis_agent-skills", "posthog_skills"],
    "sdk": ["microsoft_skills"],
    "rephrased": ["microsoft_skills", "mattpocock_skills"],
}


FIELD = {
    "cloudops": ["google_skills"],
    "contacts": ["twilio_skills", "stripe_ai"],
    "ide": ["jetbrains_skills", "google-gemini_gemini-cli"],
    "telemetry": ["datadog-labs_agent-skills", "clickhouse_agent-skills"],
    "azure": ["microsoft_skills"],
    "office": ["openai_plugins"],
}


BLIND = {
    "work": ["anthropics_knowledge-work-plugins"],
    "accounts": ["anthropics_financial-services-plugins"],
    "production": ["grafana_grafana-skills", "netlify_context-and-tools"],
    "media": [
        "n8n-io_skills",
        "elevenlabs_skills",
        "obsidianmd_obsidian-skills",
        "tavily-ai_skills",
        "atlassian_atlassian-mcp-server",
    ],
    "engineering_new": ["wshobson_agents", "addyosmani_agent-skills"],
}


HOLDOUT = {
    "web16": [
        "laravel_boost",
        "supabase_agent-skills",
        "vercel-labs_agent-skills",
        "cloudflare_skills",
        "czlonkowski_n8n-skills",
    ],
    "business16": ["alirezarezvani_claude-skills"],
    "makers16": [
        "anthropics_claude-plugins-official",
        "apify_agent-skills",
        "langfuse_skills",
        "vercel-labs_skills",
        "github_copilot-plugins",
    ],
}


QUESTIONS = {name + "17": BLIND[name] for name in ("work", "accounts", "production", "media")}
QUESTIONS["engineering17"] = BLIND["engineering_new"]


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
    unique = (
        group in QUESTIONS
        or group in HOLDOUT
        or group in BLIND
        or group in FIELD
        or (group in FRESH and group != "rephrased")
    )
    for repo in (TECHNICAL | RESERVED | FRESH | FIELD | BLIND | HOLDOUT | QUESTIONS | GROUPS)[
        group
    ]:
        _, _, docs = json.loads((cache / (repo + ".json")).read_text("utf-8"))
        # Plugin and standalone copies can share a folder label. Prefer the
        # standalone file so the new catalogs have one candidate per label.
        seen = set()
        for name, body in sorted(
            docs.items(),
            key=lambda pair: (
                unique and not pair[0].startswith("skills/"),
                pair[0],
            ),
        ):
            label = name.split("/")[-2]
            if unique and label in seen:
                continue
            seen.add(label)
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
    languages = ["english"]
    if group in TECHNICAL:
        filename = "technical.psv"
    if group in RESERVED:
        filename = "platform.psv"
    if group in FRESH:
        filename = "rephrased.psv" if group == "rephrased" else "everyday.psv"
    if group in FIELD:
        filename = "field.psv"
    if group in BLIND or group in HOLDOUT:
        filename = "holdout.psv" if group in HOLDOUT else "english.psv"
        languages.extend(["brief", "conversation", "outcome"])
    if group in QUESTIONS:
        filename = "questions.psv"
        languages = ["english", "conversation", "outcome"]
    with Path(__file__).with_name(filename).open(encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="|"):
            if row["group"] != group:
                continue
            target = row["target"]
            if target != "-" and target not in labels.values():
                if group == "local":
                    print(f"Skipped missing installed skill {target}", flush=True)
                    continue
                raise ValueError(f"Missing target {target}")
            for language in languages:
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
    for language in languages:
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
    p.add_argument(
        "--group",
        action="append",
        choices=GROUPS | TECHNICAL | RESERVED | FRESH | FIELD | BLIND | HOLDOUT | QUESTIONS,
    )
    p.add_argument(
        "--technical", action="store_true", help="Use the three new catalogs in CACHE."
    )
    p.add_argument(
        "--everyday",
        action="store_true",
        help="Run everyday requests and extra Azure SDK tasks.",
    )
    p.add_argument(
        "--field",
        action="store_true",
        help="Run the field catalogs, including the separate office holdout.",
    )
    p.add_argument(
        "--english", action="store_true", help="Use all five English evaluation catalogs."
    )
    p.add_argument("--holdout", action="store_true", help="Evaluate the 1.6 holdout catalogs.")
    p.add_argument("--keywords", action="store_true")
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    rows = [
        r
        for group in args.group
        or (
            HOLDOUT
            if args.holdout
            else BLIND
            if args.english
            else FIELD
            if args.field
            else FRESH
            if args.everyday
            else TECHNICAL
            if args.technical
            else GROUPS
        )
        for r in evaluate(group, args.cache, not args.keywords)
    ]
    if args.output:
        with args.output.open("x", encoding="utf-8") as f:
            json.dump(rows, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
