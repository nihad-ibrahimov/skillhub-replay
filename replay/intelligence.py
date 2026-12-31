"""Read-only task projections, context costs and evidence-backed review drafts."""

import re
from collections import defaultdict
from itertools import chain
from math import ceil

from .conflicts import analyze
from .engine import refs
from .inspector import count_signals, permissions, updates
from .inventory import Problem
from .routing import clarify
from .semantic import Index, terms
from .similarity import body_review


def tokens(text):
    # Approximate English Markdown overhead. Never present this as provider billing.
    return ceil(len(text.encode("utf8")) / 4)


def budget(items):
    groups = defaultdict(list)
    sizes = {}
    for key, p in items.items():
        text = p.docs.get("SKILL.md", "")
        sizes[key] = tokens(text)
        if text:
            for part in set(re.split(r"\n\s*\n", text)):
                normalized = " ".join(part.split())
                if len(normalized) >= 180:
                    groups[normalized].append(key)
    repeats = [
        dict(folders=keys, preview=k[:105], estimated_saving=tokens(k) * (len(keys) - 1))
        for k, keys in groups.items()
        if len(keys) > 1
    ]
    return dict(
        total=sum(sizes.values()),
        sizes=dict(sorted(sizes.items(), key=lambda x: -x[1])),
        repeats=sorted(repeats, key=lambda x: -x["estimated_saving"])[:40],
    )


def opposite(a, b):
    # Related tools can serve opposite ends of the same workflow.
    pairs = [
        ({"backup", "backups"}, {"restore", "recover"}),
        ({"encrypt"}, {"decrypt"}),
        ({"import"}, {"export"}),
        ({"install"}, {"uninstall"}),
        ({"upload"}, {"download"}),
    ]
    return any(
        (a - b) & left and (b - a) & right or (a - b) & right and (b - a) & left
        for left, right in pairs
    )


def overlap(items, index):
    rows = []
    representatives = {}
    for key, p in items.items():
        doc = p.files.get("SKILL.md")
        if not doc:
            continue
        if doc in representatives:
            a = representatives[doc]
            rows.append(
                dict(
                    a=a,
                    b=key,
                    kind="Identical package"
                    if items[a].hash == p.hash
                    else "Identical instructions",
                    similarity=1.0,
                )
            )
        else:
            representatives[doc] = key
    keys = list(representatives.values())
    # Shared boilerplate can dominate cosine similarity across an entire catalog.
    # Compare the distinctive terms in each summary after removing frequent terms.
    common_template = {w for w, n in index.freq.items() if n >= max(4, len(index.texts) * 0.26)}
    distinctive = [words - common_template for words in index.words]

    # A template for two different services describes separate integrations.
    def service(key):
        name = re.sub(r"[-_\s]+", " ", items[key].name.lower()).strip()
        match = re.fullmatch(r"(.+?) (automation|connector|integration|adapter)", name)
        return match[1].replace(" ", "") if match else None

    services = {k: service(k) for k in keys}
    for i, b in enumerate(keys):
        y = index.id(items[b])
        for a in keys[:i]:
            if services[a] and services[b] and services[a] != services[b]:
                continue
            x = index.id(items[a])
            if x != y and common_template:
                a_terms, b_terms = distinctive[x], distinctive[y]
                shared = a_terms & b_terms
                combined = a_terms | b_terms
                if not shared or len(shared) / max(1, len(combined)) < 0.16:
                    continue
                if (
                    len(shared) == 1
                    and a_terms != b_terms
                    and len(index.words[x] & index.words[y] & common_template) >= 4
                ):
                    continue
            if opposite(index.words[x], index.words[y]):
                continue
            common = index.words[x] & index.words[y]
            union = index.words[x] | index.words[y]
            lex = len(common) / max(len(union), 1)
            score = (
                float(index.vectors[x] @ index.vectors[y]) if index.vectors is not None else lex
            )
            if score >= 0.79 or (score >= 0.70 and lex >= 0.32):
                rows.append(dict(a=a, b=b, kind="Similar purpose", similarity=round(score, 3)))
    return sorted(rows, key=lambda row: -row["similarity"])


COMPLEMENTS = [
    (
        "frontend website ui react vue web",
        "accessibility wcag a11y",
        "Check keyboard navigation, contrast and alternative text.",
    ),
    (
        "python code typescript development programming",
        "tests testing pytest vitest",
        "Add independent regression tests before shipping changes.",
    ),
    (
        "deploy deployment release publish",
        "rollback recovery restore",
        "Plan a rollback before deploying.",
    ),
    (
        "data spreadsheet analytics database",
        "privacy redaction masking",
        "Review sensitive fields before exporting data.",
    ),
    (
        "design frontend website",
        "performance lighthouse speed",
        "Measure page performance before release.",
    ),
    (
        "research writing documents report",
        "citations bibliography sources",
        "Check sources and citations before sharing.",
    ),
]


def recommend(items):
    catalog = {
        k: terms(p.name + " " + str(p.meta.get("description", ""))[:500])
        for k, p in items.items()
    }
    all_terms = set().union(*catalog.values())
    tips = []
    for trigger, coverage, tip in COMPLEMENTS:
        related = [k for k, v in catalog.items() if v & terms(trigger)]
        if related and not all_terms & terms(coverage):
            tips.append(dict(based_on=related[:3], suggestion=tip))
    return tips


def portability(items):
    out = []
    for key, p in items.items():
        body = p.docs.get("SKILL.md", "")
        flags = []
        if p.issue:
            flags.append(p.issue)
        if "/" in key:
            flags.append("Nested package. Check discovery depth.")
        if key.split("/")[-1] != p.name:
            flags.append("Folder and skill name differ.")
        if p.meta.get("allowed-tools"):
            flags.append("Verify allowed-tools support in the destination agent.")
        if p.meta.get("compatibility"):
            flags.append("Declared requirements · " + str(p.meta["compatibility"])[:200])
        for name, needle in [
            ("Codex", r"\.codex[/\\]|\$CODEX_HOME"),
            ("Claude", r"\.claude[/\\]|CLAUDE_PLUGIN_ROOT"),
            ("Cursor", r"\.cursor[/\\]|\.mdc\b"),
            ("MCP", r"\bmcp__"),
        ]:
            if re.search(needle, body, re.I):
                flags.append(name + " integration referenced. Verify it is installed.")
        if flags:
            out.append(dict(folder=key, checks=flags))
    return out


def draft(finding):
    a, b = finding["a"], finding["b"]
    text = a["text"] + " " + b["text"]
    if re.search(r"\b(upload|post|send|publish|transfer|share)\w*\b", text, re.I):
        advice = "Keep the output local. Do not transfer it while the sharing rules conflict. Ask the policy owner to define the permitted destination and scope first."
    elif finding["evidence"] == "language":
        advice = "Use one explicitly requested output language per deliverable. If both language rules apply, pause and clarify the audience before drafting."
    else:
        advice = "Apply each rule only in its documented scope. If both apply, pause before acting and ask which requirement governs this task."
    labels = [
        r["folder"]
        + (
            f" / {r['section']}"
            if r.get("section") and r["section"].casefold() != r["folder"].casefold()
            else ""
        )
        for r in (a, b)
    ]
    advice = f"When {labels[0]} and {labels[1]} both apply, use this shared rule. " + advice
    return dict(
        reason=finding["reason"],
        evidence=[a, b],
        draft=advice,
        decision=finding["decision"],
        scores=finding["directional_scores"],
    )


def doctor(job):
    report = job.report
    tips = []
    for row in report["blocked"]:
        tips.append(
            dict(
                issue=row, fix="Resolve this blocker before applying changes. Rescan to verify."
            )
        )
    for row in report["repairs"]:
        tips.append(dict(issue="Missing " + row["target"], fix=row["suggestion"]))
    for row in report["issues"]:
        tips.append(
            dict(
                issue=row["folder"] + " · " + row["message"],
                fix=row.get(
                    "fix",
                    "Review the indicated file against the trusted baseline before accepting the change.",
                ),
            )
        )
    for k, p in job.after.items():
        if p.issue:
            tips.append(
                dict(
                    issue=k + " · " + p.issue,
                    fix="Use a closed YAML header with a nonempty name and description.",
                )
            )
    return tips


def close_choices(matches, active):
    """Offer explicit names only for two close, unambiguous skill references."""
    if len(matches) < 2 or matches[0]["score"] == 1.0:
        return []
    if round(matches[0]["score"] - matches[1]["score"], 3) > 0.06:
        return []
    names = [active[m["folder"]].name for m in matches[:2]]
    if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", n) for n in names):
        return []
    for name in names:
        if sum(p.name.casefold() == name.casefold() for p in active.values()) != 1:
            return []
    return names


def simulate(items, task, index, ai, profile=None):
    active = {k: p for k, p in items.items() if profile is None or k in profile}
    matches = index.rank(active, task)
    selected = {r["folder"]: active[r["folder"]] for r in matches}
    todo = list(selected)
    missing = set()
    while todo:
        for _, _, _, target, kind in refs(selected[todo.pop()]):
            if kind != "required":
                continue
            if target not in active:
                missing.add(target)
            elif target not in selected:
                selected[target] = active[target]
                todo.append(target)
    rows = permissions(selected)
    analysis = analyze(selected, ai)
    return dict(
        matches=matches,
        clarification=clarify(active, task) if not matches else "",
        close_choices=close_choices(matches, active),
        dependencies=list(selected)[len(matches) :],
        missing=sorted(missing),
        skills=len(selected),
        tokens=budget(selected)["total"],
        conflicts=len(analysis["findings"]),
        signals=count_signals(rows),
        analysis=analysis,
        permissions=rows,
    )


def inspect_plan(job, task="", ai=False, profile=None):
    before, after = job.current.items, job.after
    if len(before.keys() | after.keys()) > 600:
        raise Problem("Open a collection of at most 600 skills for deep analysis.")
    if len(task) > 1200:
        raise Problem("Use a task of at most 1,200 characters.")
    idx = Index(chain(before.values(), after.values()), ai)
    new = permissions(after)
    result = dict(
        engine="MiniLM embeddings" if idx.vectors is not None else "Keywords",
        warning=idx.warning,
        analysis=job.report["analysis"],
        doctor=doctor(job),
        merges=[draft(r) for r in job.report["analysis"]["findings"]],
        duplicates=overlap(after, idx),
        body_review=body_review(after),
        budget=budget(after),
        permissions=new,
        updates=updates(before, after),
        portability=portability(after),
        recommendations=recommend(after),
    )
    if task.strip():
        prev = simulate(before, task, idx, ai, profile)
        projected = (
            simulate(after, task, idx, ai, profile) if job.current.items != after else prev
        )
        result["warning"] = idx.warning
        result["reranked"] = idx.reranked
        result["simulation"] = dict(
            before=prev,
            after=projected,
            profile=sorted(profile) if profile is not None else None,
        )
    return result
