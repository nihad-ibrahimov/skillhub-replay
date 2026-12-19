"""Deterministic, explainable deductions. Inference never changes this score."""

from collections import defaultdict

from .catalog import INDEX, REPO, REV


def summarize(report, packages):
    unresolved = defaultdict(list)
    repairs = []
    deductions = []
    verified = set()
    for e in report["edges"]:
        if e["status"] in ("broken", "missing", "outside"):
            unresolved[e["target"]].append(e)
        elif e["verification"] == "different" and not e["accepted"]:
            verified.add(e["target"])
    for target, rows in sorted(unresolved.items()):
        required = any(row["kind"] == "required" for row in rows)
        severity = "required" if required else "reference"
        deductions.append(
            {
                "reason": "Unresolved " + severity,
                "target": target,
                "points": 20 if required else 5,
            }
        )
        callers = sorted({row["caller"] for row in rows})
        # Metadata alone cannot prove provenance. Require the caller document to match the pin.
        pinned = target in INDEX and all(
            INDEX.get(c, {}).get("SKILL.md")
            and packages[c].files.get("SKILL.md") == INDEX[c]["SKILL.md"]
            for c in callers
        )
        if "/" in target or not target or target.startswith(".") or target in packages:
            continue
        if any(e["status"] != "missing" for e in rows):
            continue
        repairs.append(
            dict(
                target=target,
                callers=callers,
                kind=severity,
                links=len(rows),
                source=REPO if pinned else None,
                revision=REV if pinned else None,
                suggestion=(
                    "Review the pinned collection or choose a local copy."
                    if pinned
                    else "Choose a trusted local folder containing " + target + "/SKILL.md."
                ),
            )
        )
    for target in sorted(verified):
        deductions.append(
            dict(reason="Unaccepted baseline difference", target=target, points=10)
        )
    for k, pkg in packages.items():
        if pkg.issue:
            deductions.append(dict(reason="Invalid header", target=k, points=10))
    for item in report["blocked"]:
        deductions.append(dict(reason="Write blocked", target=item, points=15))
    report["health"] = dict(
        score=max(0, 100 - sum(d["points"] for d in deductions)) if packages else None,
        deductions=deductions,
        advisory_count=len(report["analysis"]["findings"]),
        scope="Static links, headers, expected files and write blockers. Unverified sources and AI advice are not scored.",
    )
    report["repairs"] = repairs
