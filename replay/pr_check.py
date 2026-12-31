"""Compare repository snapshots. Never import the proposed project or print instructions."""

import argparse
import posixpath
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from urllib.parse import unquote

from .conflicts import analyze
from .engine import LINK, REQUIRED
from .inventory import Problem, fingerprint, inventory
from .resources import check_resources
from .similarity import body_review

# Also recognise Markdown destinations without a leading ./ and URL-encoded spaces.
DEST = re.compile(r"\]\(\s*<?([^<>\s?#()]+/SKILL\.md)(?=[>#?\s)])")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING = re.compile(r"^\s*#{1,6}\s+(.+)$")
OPTIONAL = re.compile(
    r"\b(?:optional(?:ly)?|not required|does not require|do not require)\b", re.I
)
LIMIT = 25
FIX = {
    "Conditional path": "Check whether this branch runs in your environment.",
    "Removed resource": "Restore the file or update the reference in SKILL.md.",
    "Missing resource": "Check the bundled file path, including its case.",
    "Unmatched pattern": "Check the runtime value or include a matching file.",
    "Missing default": "Include the default file or change the fallback.",
    "Missing prerequisite": "Restore or update the required link.",
    "Missing reference": "Check the optional link.",
    "Outside collection": "Keep links inside the scanned tree.",
    "Required cycle": "Break the loop of mandatory steps.",
    "Instruction conflict": "Check both rules and clarify their scope.",
    "Possible conflict": "Review both contexts before changing a rule.",
    "Invalid skill": "Check the YAML header, name and description.",
}


@dataclass(frozen=True)
class Finding:
    kind: str
    path: str
    line: int
    related: str = ""
    other_line: int = 0
    identity: str = ""

    @property
    def key(self):
        # Inserting a line above an existing issue must not turn it into a regression.
        return self.kind, self.path, self.related, self.identity

    @property
    def blocking(self):
        return self.kind not in {
            "Missing reference",
            "Possible conflict",
            "Missing resource",
            "Unmatched pattern",
            "Missing default",
            "Conditional path",
        }


@dataclass
class Scan:
    count: int
    links: int
    findings: list[Finding]
    unchecked: int
    skipped_links: int
    bodies: dict
    identities: dict[str, str]
    required_by: dict[str, set[str]]
    resources: set[tuple[str, str]]
    shared: list


def references(pkg):
    for file, text in pkg.docs.items():
        fence = ""
        required_section = False
        for n, line in enumerate(text.splitlines(), 1):
            marker = FENCE.match(line)
            if marker:
                token = marker[1]
                if not fence:
                    fence = token
                elif token.startswith(fence) and not line[marker.end() :].strip():
                    fence = ""
                continue
            if fence:
                continue
            if heading := HEADING.match(line):
                required_section = bool(
                    REQUIRED.search(heading[1]) and not OPTIONAL.search(heading[1])
                )
            if "SKILL.md" not in line:
                continue
            destinations = {m.start(1): m[1] for m in LINK.finditer(line)}
            destinations.update({m.start(1): m[1] for m in DEST.finditer(line)})
            for start, raw in sorted(destinations.items()):
                if raw.startswith(("/", "\\")) or re.match(r"^[a-zA-Z][\w+.-]*:", raw):
                    continue
                path = posixpath.normpath(posixpath.join(pkg.folder, file))
                dest = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(raw)))
                # Do not interpret words in the URL or an anchor as instructions.
                prefix = re.split(r"[.;]\s+", line[:start])[-1]
                required = (
                    required_section or REQUIRED.search(prefix)
                ) and not OPTIONAL.search(prefix)
                yield path, n, dest, bool(required)


def cyclic_edges(graph):
    """An edge u -> v is cyclic exactly when v can reach u. Bound work per origin."""
    reverse = defaultdict(set)
    for src, targets in graph.items():
        for dst in targets:
            reverse[dst].add(src)
    for src, targets in graph.items():
        seen = {src}
        stack = [src]
        while stack:
            for parent in reverse[stack.pop()] - seen:
                seen.add(parent)
                stack.append(parent)
        for dst in sorted(targets & seen):
            yield src, dst


def scan(root, *, ai=False):
    catalog = inventory(root, repository=True)
    items = catalog.items
    if len(items) > 600:
        raise Problem("More than 600 skills. Select a smaller collection.")
    for skip in catalog.skips:
        if skip["reason"] != "Link or junction excluded" or skip["path"].lower().endswith(
            ".md"
        ):
            raise Problem(
                "Incomplete scan. Check Markdown encoding, file names, size and links."
            )
    findings = []
    graph = defaultdict(set)
    required_by = defaultdict(set)
    locations = {}
    links = 0
    for folder, pkg in sorted(items.items()):
        if pkg.issue:
            findings.append(
                Finding(
                    "Invalid skill",
                    posixpath.normpath(posixpath.join(folder, "SKILL.md")),
                    1,
                    identity=pkg.issue,
                )
            )
        for path, n, dest, required in references(pkg):
            links += 1
            if links > 25000:
                raise Problem("More than 25000 links. Select a smaller collection.")
            target = posixpath.dirname(dest) or "."
            if dest.startswith(("../", "/")):
                findings.append(Finding("Outside collection", path, n, dest))
            elif target not in items or items[target].issue:
                kind = "Missing prerequisite" if required else "Missing reference"
                findings.append(Finding(kind, path, n, dest))
                if required:
                    required_by[dest].add(skill_path(folder))
            elif required and (folder != target or path == dest):
                # A supporting document can link back to its own parent skill.
                graph[folder].add(target)
                required_by[dest].add(skill_path(folder))
                locations.setdefault((folder, target), (path, n, dest))
    for edge in cyclic_edges(graph):
        findings.append(Finding("Required cycle", *locations[edge]))

    resources = set()
    patterns = []
    shared = []
    conditional = set()
    for folder, line, target, actual in check_resources(
        items, 25000 - links, patterns, shared, conditional
    ):
        links += 1
        path = skill_path(folder)
        dest = posixpath.normpath(posixpath.join(folder, target))
        if (folder, target) in conditional:
            if actual != target:
                findings.append(Finding("Conditional path", path, line, dest))
        elif actual == target:
            resources.add((path, dest))
        else:
            findings.append(Finding("Missing resource", path, line, dest))

    links += len(shared)
    for entry in shared:
        entry["conditional"] = (entry["folder"], entry["target"]) in conditional
        if entry["target"].startswith("../") and not entry["conditional"]:
            resources.add((skill_path(entry["folder"]), entry["path"]))
    for pattern in patterns:
        links += 1
        if pattern["missing_default"]:
            findings.append(
                Finding(
                    "Missing default",
                    skill_path(pattern["folder"]),
                    pattern["line"],
                    pattern["default"],
                )
            )
        elif not pattern["matched"]:
            findings.append(
                Finding(
                    "Unmatched pattern",
                    skill_path(pattern["folder"]),
                    pattern["line"],
                    pattern["target"],
                )
            )

    rules = analyze(items, ai, by_location=True)
    if rules["warning"]:
        raise Problem("Local model unavailable.")
    if rules["truncated"]:
        raise Problem("Conflict analysis exceeded its limit. Select a smaller collection.")
    for pair in rules["findings"]:
        a, b = sorted((pair["a"], pair["b"]), key=lambda r: (r["folder"], r["text"]))
        paths = [posixpath.normpath(posixpath.join(r["folder"], r["file"])) for r in (a, b)]
        key = fingerprint([a["text"], b["text"]])
        kind = (
            "Instruction conflict"
            if pair["decision"] == "explicit rule"
            else "Possible conflict"
        )
        findings.append(Finding(kind, paths[0], a["line"], paths[1], b["line"], key))
    identities = {}
    bodies = body_review(items, identities=identities)
    return Scan(
        len(items),
        links,
        findings,
        rules["unchecked"],
        len(catalog.skips),
        bodies,
        identities,
        dict(required_by),
        resources,
        shared,
    )


def difference(previous, current):
    pending = Counter(f.key for f in previous)
    for finding in current:
        if pending[finding.key]:
            pending[finding.key] -= 1
        else:
            yield finding


def display(path):
    return "".join(c if c.isprintable() else "?" for c in path)


def annotation_path(path):
    return display(path).replace("%", "%25").replace(":", "%3A").replace(",", "%2C")


def annotation(f):
    path = annotation_path(f.path)
    level = "error" if f.blocking else "warning"
    return f"::{level} file={path},line={f.line},title={f.kind}::{FIX[f.kind]}"


def location(path, line):
    if not path:
        return "—"
    # Keep paths inert even in Markdown tables and stop at the filename budget.
    safe = re.sub(r"[^\w./ -]", lambda m: f"&#{ord(m[0])};", display(path)[:400])
    return f"<code>{safe}{f' L{line}' if line else ''}</code>"


def skill_path(folder):
    return posixpath.normpath(posixpath.join(folder, "SKILL.md"))


def affected_skills(current, target):
    direct = current.required_by.get(target, set())
    seen = set(direct)
    todo = list(direct)
    while todo:
        for caller in current.required_by.get(todo.pop(), ()):
            if caller != target and caller not in seen:
                seen.add(caller)
                todo.append(caller)
    return direct, seen - direct


def impact_summary(current, active):
    targets = sorted({f.related for f in active if f.kind == "Missing prerequisite"})
    if not targets:
        return []
    lines = [
        "",
        "### Affected skills",
        "",
        "| Missing or invalid requirement | Direct | Indirect | Affected skill files (up to 4) |",
        "| --- | ---: | ---: | --- |",
    ]
    for target in targets[:10]:
        direct, indirect = affected_skills(current, target)
        examples = sorted(direct)[:2] + sorted(indirect)[:2]
        paths = "<br>".join(location(k, 0) for k in examples)
        lines.append(f"| {location(target, 0)} | {len(direct)} | {len(indirect)} | {paths} |")
    if len(targets) > 10:
        lines.append(f"\nShowing 10 of {len(targets)} missing or invalid requirements.")
    return lines


def added_copies(base, head):
    """Match by normalized content so ordering, moves and renames don't create copies."""
    previous = Counter(base.identities.values())
    for group in head.bodies["groups"]:
        identity = head.identities[group[0]]
        ordered = sorted(group, key=lambda k: base.identities.get(k) != identity)
        for key in ordered[max(1, previous[identity]) :]:
            yield ordered[0], key


def over_limit(old, new, limit, strict):
    if limit is None or new["extra"] * 100 <= limit * new["compared"]:
        return False
    # Removing unrelated skills can shrink the denominator. Only block a
    # regression if both the count and share increase, unless strict.
    return strict or (
        new["extra"] > old["extra"]
        and new["extra"] * max(1, old["compared"]) > old["extra"] * new["compared"]
    )


def similarity_summary(base, head, limit, failed):
    old, new = base.bodies, head.bodies

    def path(folder):
        return location(skill_path(folder), 0)

    def share(review):
        return f"{review['extra'] / max(review['compared'], 1):.2%}"

    lines = [
        "",
        "### Instruction text",
        "",
        f"{new['unique']} distinct texts across {new['compared']} valid non-empty skills. "
        f"Extra copies {old['extra']} → {new['extra']}. "
        f"Copy share {share(old)} → {share(new)}. "
        f"Similar pairs found {new['similar_count']} (review only).",
    ]
    if limit is not None:
        outcome = "Failed" if failed else "Passed"
        lines.append(f"\n**{outcome}** · Extra copy limit {limit}%.")
        if failed:
            lines.append("Review repeated instructions and keep distinct workflows separate.")
        elif new["extra"] * 100 > limit * new["compared"]:
            lines.append("Above the limit without an increase in both count and share.")
    if new["limited"]:
        lines.append("Partial similarity scan. Exact groups are complete.")
    rows = []
    for anchor, key in added_copies(base, head):
        rows.append(f"| Same normalized text | {path(anchor)} | {path(key)} |")

    def pair_key(snapshot, row):
        return tuple(sorted(snapshot.identities[row[k]] for k in ("a", "b")))

    known = {pair_key(base, r) for r in old["similar"]}
    for r in new["similar"]:
        if pair_key(head, r) not in known:
            rows.append(
                f"| {r['percent']}% · {r['reason']} | {path(r['a'])} | {path(r['b'])} |"
            )
    if rows:
        lines.extend(
            [
                "",
                "| Matches to review | File | Related file |",
                "| --- | --- | --- |",
                *rows[:10],
            ]
        )
    if len(rows) > 10 or new["similar_count"] > len(new["similar"]):
        lines.append(
            "\nShowing up to 10 changes from exact groups and the top 100 similar pairs."
        )
    return lines


def report(old, new, strict=False, *, ai=False, max_duplicate_share=None):
    # Block a proven regression, never a guess about a newly mentioned path.
    findings = [
        replace(f, kind="Removed resource")
        if f.kind == "Missing resource" and (f.path, f.related) in old.resources
        else f
        for f in new.findings
    ]
    for entry in new.shared:
        path = skill_path(entry["folder"])
        dest = posixpath.normpath(posixpath.join(entry["folder"], entry["target"]))
        if (
            not entry["conditional"]
            and not entry["target"].startswith("../")
            and (path, dest) in old.resources
        ):
            findings.append(Finding("Removed resource", path, entry["line"], dest))
    added = list(difference(old.findings, findings))
    fixed = list(difference(findings, old.findings))
    active = findings if strict else added
    rows = sorted(active, key=lambda f: (not f.blocking, f.path, f.line, f.kind))
    failed = over_limit(old.bodies, new.bodies, max_duplicate_share, strict)
    blocked = sum(f.blocking for f in rows) + int(failed)
    result = "Review required" if blocked else "Passed"
    lines = [
        f"## SkillHub Replay · {result}",
        "",
        f"**{new.count} skills** · {new.links} links · {blocked} blocking",
        "",
        "| Finding | New | Existing | Resolved |",
        "| --- | ---: | ---: | ---: |",
    ]
    counts, changes, removed = [
        Counter(f.kind for f in seq) for seq in (findings, added, fixed)
    ]
    for kind in FIX:
        lines.append(
            f"| {kind} | {changes[kind]} | {counts[kind] - changes[kind]} | {removed[kind]} |"
        )
    lines.append("")
    if new.shared:
        lines.append(
            f"**{len(new.shared)} shared file candidates** · Check that packaging includes these files."
        )
        for entry in new.shared[:10]:
            lines.append(
                f"- {location(skill_path(entry['folder']), entry['line'])} → {location(entry['path'], 0)}"
            )
        lines.append("")
    if not new.count:
        lines.append(
            f"No SKILL.md files found in the proposed tree. Base contained {old.count}."
        )
    if rows:
        lines.extend(
            ["| Finding | Location | Related file | Next step |", "| --- | --- | --- | --- |"]
        )
        for f in rows[:LIMIT]:
            lines.append(
                f"| {f.kind} | {location(f.path, f.line)} | {location(f.related, f.other_line)} | {FIX[f.kind]} |"
            )
        if len(rows) > LIMIT:
            lines.extend(
                ["", f"Showing {LIMIT} of {len(rows)} findings. Run locally for more."]
            )
    lines.extend(impact_summary(new, rows))
    if new.bodies["compared"] or old.bodies["compared"] or max_duplicate_share is not None:
        lines.extend(similarity_summary(old, new, max_duplicate_share, failed))
    lines.extend(
        [
            "",
            ("Local MiniLM and English rules. " if ai else "Static English rules. ")
            + "No skill ran."
            + (f" Local AI review pending for {new.unchecked} pairs." if new.unchecked else "")
            + (f" Skipped {new.skipped_links} symbolic links." if new.skipped_links else ""),
            "",
        ]
    )
    return int(bool(blocked)), "\n".join(lines) + "\n", rows


def percentage(value):
    if not re.fullmatch(r"[0-9]{1,3}", value) or int(value) > 100:
        raise argparse.ArgumentTypeError("Expected a whole percentage from 0 to 100.")
    return int(value)


def commands(sub):
    cmd = sub.add_parser("pr-check", help="Check a repository against its base snapshot")
    cmd.add_argument("--base", type=Path, required=True)
    cmd.add_argument("--head", type=Path, required=True)
    cmd.add_argument("--summary", type=Path)
    cmd.add_argument(
        "--max-duplicate-share",
        type=percentage,
        metavar="PERCENT",
        help="Limit exact extra copies as a whole percentage from 0 to 100",
    )
    cmd.add_argument("--ai", action="store_true", help="Require the verified local NLI model")
    cmd.add_argument("--annotations", action="store_true", help="Emit GitHub file annotations")
    cmd.add_argument(
        "--strict", action="store_true", help="Also fail on existing blocking issues"
    )


def run(args):
    # Redirected Windows output can use a legacy code page. Paths and the
    # Markdown summary must survive even when the terminal uses a different one.
    if hasattr(sys.stdout, "reconfigure") and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        old = scan(args.base, ai=args.ai)
        new = scan(args.head, ai=args.ai)
        status, body, rows = report(
            old, new, args.strict, ai=args.ai, max_duplicate_share=args.max_duplicate_share
        )
    except (Problem, OSError, ValueError, RecursionError):
        # Exceptions from filesystem and parsing can contain untrusted paths or content.
        status, rows = 2, []
        body = (
            "## SkillHub Replay · Incomplete scan\n\nCheck both roots, exact SKILL.md "
            "spelling, UTF-8 Markdown, symlinks, scan limits and any requested local model.\n"
        )
    if args.summary:
        out = args.summary.resolve()
        if any(out.is_relative_to(root.resolve()) for root in (args.base, args.head)):
            print("Choose a summary outside both snapshots.", file=sys.stderr)
            return 2
        with out.open("a", encoding="utf8") as stream:
            stream.write(body)
    if args.annotations:
        if status == 2:
            print("::error::SkillHub Replay could not complete the scan. See the job summary.")
        elif over_limit(old.bodies, new.bodies, args.max_duplicate_share, args.strict):
            print(
                f"::error title=Extra copy limit::Repeated instruction text exceeds the configured {args.max_duplicate_share}% limit. See the job summary."
            )
        for f in rows[:LIMIT]:
            message = annotation(f)
            if f.kind == "Missing prerequisite":
                direct, indirect = affected_skills(new, f.related)
                message += f" Affected skills include {len(direct)} direct and {len(indirect)} indirect dependents."
            print(message)
            if f.other_line and f.related != f.path:
                # GitHub may only display annotations on lines touched by the PR.
                print(annotation(Finding(f.kind, f.related, f.other_line)))
        if status != 2:
            for _, key in list(added_copies(old, new))[:10]:
                path = annotation_path(skill_path(key))
                print(
                    f"::notice file={path},line=1,title=Matching instructions::Same normalized text as another skill. Check scripts and relative paths before consolidating."
                )
    else:
        print(body, end="")
        for f in rows[LIMIT:]:
            print(f"{f.kind} at {display(f.path)} L{f.line} {display(f.related)}")
    return status
