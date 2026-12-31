"""Compute transitions in memory. Never import or execute a skill."""

import difflib
import posixpath
import re
from collections import defaultdict, deque
from dataclasses import dataclass

from .conflicts import analyze
from .health import summarize
from .inventory import (
    Catalog,
    Problem,
    fingerprint,
    inventory,
    path_key,
    portable,
    segment,
)
from .resources import resource_report

LINK = re.compile(r"(?<![\w./-])((?:\.\.?/)+(?:[\w.-]+/)*SKILL\.md)\b")
REQUIRED = re.compile(
    r"\b(prerequisites?|requires?|required|must (?:first )?(?:use|read|load)|depends on)\b",
    re.I,
)


@dataclass
class Plan:
    current: Catalog
    after: dict
    source: Catalog | None
    baseline: Catalog | None
    options: dict
    report: dict


def refs(pkg):
    for file, text in pkg.docs.items():
        for n, line in enumerate(text.splitlines(), 1):
            for hit in LINK.finditer(line):
                destination = posixpath.normpath(
                    posixpath.join(pkg.folder, posixpath.dirname(file), hit[1])
                )
                target = posixpath.dirname(destination)
                if target != pkg.folder:
                    yield (
                        file,
                        n,
                        hit[1],
                        target,
                        "required" if REQUIRED.search(line) else "reference",
                    )


def evidence(pkg):
    if pkg:
        return dict(folder=pkg.folder, sha256=pkg.files.get("SKILL.md"), package=pkg.hash)


def renamed_copy(original, new):
    if not original or not new or original.folder == new.folder:
        return False

    def canonical(pkg):
        return re.sub(r"(?m)^name:[^\n]*", "name: _", pkg.docs.get("SKILL.md", ""), count=1)

    return bool(
        original.start
        and new.start
        and canonical(original) == canonical(new)
        and original.docs.get("SKILL.md")
        and original.name != new.name
    )


def links(before, after, base, accepted, incoming):
    by_line = defaultdict(list)
    by_path = {}
    for caller, pkg in base.items():
        for file, n, raw, target, _ in refs(pkg):
            by_path[caller, file, raw] = target
            by_line[caller, file, n].append(target)
    result = []
    for caller, pkg in sorted(after.items()):
        old_lines = defaultdict(list)
        prior = {}
        if caller in before:
            for file, n, raw, target, _ in refs(before[caller]):
                prior[file, raw] = target
                old_lines[file, n].append(target)
        for file, n, raw, target, kind in refs(pkg):
            old = old_lines[file, n]
            prev = prior.get((file, raw), old[0] if len(old) == 1 else None)
            matched = by_line[caller, file, n]
            ref = by_path.get((caller, file, raw), matched[0] if len(matched) == 1 else None)
            a, b, expected = before.get(prev), after.get(target), base.get(ref)
            origin = "baseline" if expected else "unknown"
            if not expected and incoming and pkg is incoming.items.get(caller):
                # A selective install can leave a same-named sibling from an older collection.
                sibling = incoming.items.get(target)
                if (
                    sibling
                    and posixpath.normpath((pkg.path / file).parent.as_posix() + "/" + raw)
                    == (sibling.path / "SKILL.md").as_posix()
                ):
                    expected = sibling
                    origin = "source sibling"
            status = "resolved"
            if target == ".." or target.startswith("../") or not target:
                status = "outside"
            elif not b or "SKILL.md" not in b.files:
                status = "broken" if a else "missing"
            elif a and (prev != target or a.files.get("SKILL.md") != b.files["SKILL.md"]):
                status = "changed"
            elif prev is None:
                status = "new"
            elif not a:
                status = "repaired"
            elif a.hash != b.hash:
                status = "resources changed"
            verification = "unknown"
            if expected and b and "SKILL.md" in b.files:
                if expected.files.get("SKILL.md") == b.files["SKILL.md"]:
                    verification = "match"
                elif renamed_copy(expected, b):
                    verification = "renamed copy"
                else:
                    verification = "different"
            token = fingerprint([caller, file, raw, pkg.hash, evidence(b), evidence(expected)])
            if len(result) >= 25000:
                raise Problem("Too many link occurrences. Choose a smaller collection.")
            result.append(
                dict(
                    caller=caller,
                    file=file,
                    line=n,
                    link=raw,
                    kind=kind,
                    target=target,
                    status=status,
                    verification=verification,
                    expected_from=origin,
                    before=evidence(a),
                    after=evidence(b),
                    expected=evidence(expected),
                    id=token,
                    accepted=bool(b and token in accepted),
                )
            )
    return result


def impacts(before, after, changes):
    reverse = defaultdict(set)
    for group in (before, after):
        for key, pkg in group.items():
            for _, _, _, target, _ in refs(pkg):
                reverse[target].add(key)
    seen = {c["folder"] for c in changes}
    queue = deque([[x] for x in sorted(seen)])
    result = []
    while queue:
        chain = queue.popleft()
        for user in sorted(reverse[chain[-1]] - seen):
            seen.add(user)
            queue.append(chain + [user])
            result.append(dict(folder=user, chain=[user] + chain[::-1], direct=len(chain) == 1))
    return result


def differences(old, new):
    a = old.files if old else {}
    b = new.files if new else {}
    return [
        dict(
            file=k,
            action="add" if k not in a else "delete" if k not in b else "modify",
            before=a.get(k),
            after=b.get(k),
        )
        for k in sorted(a.keys() | b.keys())
        if a.get(k) != b.get(k)
    ]


def diff_text(plan, key, file):
    def lines(items):
        if key in items:
            return items[key].docs.get(file, "").splitlines()
        return []

    a, b = lines(plan.current.items), lines(plan.after)
    if a == b:
        return "No Markdown text difference available. Review the file digests."
    if len(a) + len(b) > 6000:
        return "Markdown diff too large. Review the file digests."
    return "\n".join(
        difflib.unified_diff(a, b, "before/" + file, "after/" + file, lineterm="")
    )[:50000]


def plan(root, source=None, baseline=None, only=(), remove=(), ai=False, accepted=()):
    current = inventory(root)
    incoming = inventory(source, source=True) if source else None
    reference = inventory(baseline) if baseline else None
    if source and not incoming.items:
        raise Problem("No skill found in the selected source.")
    before = current.items
    base = reference.items if reference else {}
    add = incoming.items.copy() if incoming else {}
    if set(only) - add.keys():
        raise Problem("Unknown source selection.")
    if only:
        add = {k: add[k] for k in only}
    if set(remove) - before.keys():
        raise Problem("Unknown removal selection.")
    if set(remove) & add.keys():
        raise Problem("Choose either replacement or removal for a given folder.")
    after = {k: v for k, v in before.items() if k not in remove} | add
    changes, issues, blocks = [], [], []

    def warn(level, folder, message):
        issues.append(dict(level=level, folder=folder, message=message))

    seen, paths = {}, {}
    for k, p in sorted(after.items()):
        if p.issue:
            warn("review", k, p.issue)
        name = portable(p.name)
        if name in seen:
            warn("review", k, "Similar skill name also present in " + seen[name])
        seen[name] = k
        if path_key(k) in paths:
            blocks.append("Ambiguous destination casing for " + k)
        paths[path_key(k)] = k
    for k in sorted(set(remove) | add.keys()):
        a, b = before.get(k), after.get(k)
        delta = differences(a, b)
        if not delta:
            continue
        drift = bool(k in base and a and a.hash != base[k].hash)
        if drift:
            warn(
                "review",
                k,
                "Installed files differ from the baseline. Local edits may be lost.",
            )
        changes.append(
            dict(
                folder=k,
                action="remove" if not b else "update" if a else "install",
                before=a.hash if a else None,
                after=b.hash if b else None,
                files=delta,
                local_drift=drift,
            )
        )
        if "/" in k or k.startswith(".") or k in {"node_modules", "__pycache__"}:
            blocks.append("Only ordinary top-level skills are writable: " + k)
        else:
            segment(k)
        if any(k in c.blocked for c in [current, incoming] if c):
            blocks.append("Skipped entries inside " + k)
        if a and a.issue:
            blocks.append("Repair invalid installed SKILL.md before changing " + k)
        if b and b.issue:
            blocks.append("Invalid incoming SKILL.md in " + k)
        if not a and (
            (current.root / k).exists()
            or (current.root / k).is_symlink()
            or (current.root / k).is_junction()
        ):
            blocks.append("Destination already exists outside the inventory: " + k)
    if incoming and (
        incoming.root == current.root
        or incoming.root in current.root.parents
        or current.root in incoming.root.parents
    ):
        blocks.append("Choose a source outside the target collection.")
    edges = links(before, after, base, set(accepted), incoming)
    for e in edges:
        if e["accepted"]:
            continue
        msg = []
        if e["status"] in (
            "missing",
            "outside",
            "broken",
            "changed",
            "resources changed",
        ):
            msg.append(e["status"])
        if e["verification"] == "different":
            msg.append("differs from " + e["expected_from"])
        if msg:
            high = e["status"] == "broken" or (e["kind"] == "required" and not e["after"])
            warn(
                "high" if high else "review",
                e["caller"],
                f"{e['file']}:{e['line']} → {e['target']} ({e['kind']}, {', '.join(msg)})",
            )
    analysis = analyze(after, ai)
    skips = [
        dict(area=label, **skip)
        for label, c in [
            ("installed", current),
            ("source", incoming),
            ("baseline", reference),
        ]
        if c
        for skip in c.skips
    ]
    key = fingerprint(
        [
            str(current.root),
            current.hash,
            str(incoming.root) if incoming else None,
            reference.hash if reference else None,
            changes,
            incoming.hash if incoming else None,
            skips,
            blocks,
            sorted(accepted),
        ]
    )
    resources = resource_report(after)
    issues.extend(resources["findings"])
    report = dict(
        id=key,
        installed=len(before),
        projected=len(after),
        skills=[p.info() for _, p in sorted(after.items())],
        edges=edges,
        changes=changes,
        resources=resources,
        issues=issues,
        blocked=blocks,
        skipped=skips,
        impacted=impacts(before, after, changes),
        analysis=analysis,
    )
    summarize(report, after)
    return Plan(
        current,
        after,
        incoming,
        reference,
        dict(
            root=current.root,
            source=incoming.root if incoming else None,
            baseline=reference.root if reference else None,
            only=list(only),
            remove=list(remove),
            ai=ai,
            accepted=list(accepted),
        ),
        report,
    )
