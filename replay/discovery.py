"""Find standard agent collections and audit each without merging their namespaces."""

from pathlib import Path

from .conflicts import analyze
from .engine import plan
from .inventory import Problem, defaults, linked


def discover():
    home = Path.home()
    roots = [Path(p) for p in defaults()]
    roots += [
        home / p
        for p in [
            ".codex/skills/.system",
            ".codex/plugins/cache",
            ".claude/plugins/cache",
            ".gemini/skills",
            ".copilot/skills",
            ".config/opencode/skills",
            ".windsurf/skills",
            ".codeium/windsurf/skills",
            ".github/skills",
            ".openclaw/skills",
            ".config/agents/skills",
        ]
    ]
    return [str(p) for p in roots if p.is_dir() and not linked(p)]


def protected(path):
    root = Path(path).resolve()
    return any(
        root.is_relative_to((Path.home() / name).resolve())
        for name in (".codex/skills/.system", ".codex/plugins/cache", ".claude/plugins/cache")
    )


def scan_all(ai=False, roots=None):
    folders = list(
        dict.fromkeys(
            str(Path(x).absolute()) for x in (roots if roots is not None else discover())
        )
    )
    collections = []
    all_items = {}
    issues = []
    seen = set()
    duplicates = 0
    for path in folders:
        try:
            job = plan(path)
        except (OSError, Problem) as exc:
            issues.append(dict(root=path, error=str(exc)))
            continue
        r = job.report
        label = f"R{len(collections) + 1}"
        collections.append(
            dict(
                id=label,
                root=path,
                managed=protected(path),
                skills=r["installed"],
                links=len(r["edges"]),
                skipped=len(r["skipped"]),
                health=r["health"],
                repairs=r["repairs"],
                issues=r["issues"],
            )
        )
        for k, p in job.after.items():
            key = p.files.get("SKILL.md", p.hash)
            if key in seen:
                duplicates += 1
                continue
            seen.add(key)
            all_items[label + "/" + k] = p
    analysis = analyze(all_items, ai)
    # A missing reference in a small collection should remain visible in the combined score.
    score = (
        max(0, 100 - sum(d["points"] for c in collections for d in c["health"]["deductions"]))
        if all_items
        else None
    )
    return dict(
        collections=collections,
        errors=issues,
        installed=sum(c["skills"] for c in collections),
        score=score,
        analysis=analysis,
        duplicates_skipped_for_ai=duplicates,
        scope="Discovered folders include cached packages that may be inactive.",
    )
