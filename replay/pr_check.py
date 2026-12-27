"""Compare repository snapshots. Never import the proposed project or print instructions."""

import posixpath
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote

from .conflicts import analyze
from .engine import LINK, REQUIRED
from .inventory import Problem, fingerprint, inventory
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
        return self.kind not in {"Missing reference", "Possible conflict"}


@dataclass
class Scan:
    count: int
    links: int
    findings: list[Finding]
    unchecked: int
    skipped_links: int
    bodies: dict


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
            elif required and (folder != target or path == dest):
                # A supporting document can link back to its own parent skill.
                graph[folder].add(target)
                locations.setdefault((folder, target), (path, n, dest))
    for edge in cyclic_edges(graph):
        findings.append(Finding("Required cycle", *locations[edge]))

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
    return Scan(
        len(items), links, findings, rules["unchecked"], len(catalog.skips), body_review(items)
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


def annotation(f):
    path = display(f.path).replace("%", "%25").replace(":", "%3A").replace(",", "%2C")
    level = "error" if f.blocking else "warning"
    return f"::{level} file={path},line={f.line},title={f.kind}::{FIX[f.kind]}"


def location(path, line):
    if not path:
        return "—"
    # Keep paths inert even in Markdown tables and stop at the filename budget.
    safe = re.sub(r"[^\w./ -]", lambda m: f"&#{ord(m[0])};", display(path)[:400])
    return f"<code>{safe}{f' L{line}' if line else ''}</code>"


def similarity_summary(old, new):
    """Keep advisory pairs separate from blocking findings and annotation limits."""

    def path(folder):
        return location(posixpath.normpath(posixpath.join(folder, "SKILL.md")), 0)

    lines = [
        "",
        "### Instruction text · review only",
        "",
        f"{new['unique']} distinct texts across {new['compared']} valid non-empty skills. "
        f"Extra copies {old['extra']} → {new['extra']}. "
        f"Similar pairs found {new['similar_count']}.",
    ]
    if new["limited"]:
        lines.append("Partial similarity scan. Exact groups are complete.")
    rows = []
    previous = {k: i for i, g in enumerate(old["groups"]) for k in g}
    for group in new["groups"]:
        # Pick an existing member first, even when a new path sorts before it.
        anchor = next((k for k in group if k in previous), group[0])
        for key in group:
            if key != anchor and (key not in previous or previous[key] != previous.get(anchor)):
                rows.append(f"| Same normalized text | {path(anchor)} | {path(key)} |")
    known = {(r["a"], r["b"], r["reason"]) for r in old["similar"]}
    for r in new["similar"]:
        if (r["a"], r["b"], r["reason"]) not in known:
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


def report(old, new, strict=False, *, ai=False):
    added = list(difference(old.findings, new.findings))
    fixed = list(difference(new.findings, old.findings))
    active = new.findings if strict else added
    rows = sorted(active, key=lambda f: (not f.blocking, f.path, f.line, f.kind))
    blocked = sum(f.blocking for f in rows)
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
        Counter(f.kind for f in seq) for seq in (new.findings, added, fixed)
    ]
    for kind in FIX:
        lines.append(
            f"| {kind} | {changes[kind]} | {counts[kind] - changes[kind]} | {removed[kind]} |"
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
    if new.bodies["compared"] or old.bodies["compared"]:
        lines.extend(similarity_summary(old.bodies, new.bodies))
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


def commands(sub):
    cmd = sub.add_parser("pr-check", help="Check a repository against its base snapshot")
    cmd.add_argument("--base", type=Path, required=True)
    cmd.add_argument("--head", type=Path, required=True)
    cmd.add_argument("--summary", type=Path)
    cmd.add_argument("--ai", action="store_true", help="Require the verified local NLI model")
    cmd.add_argument("--annotations", action="store_true", help="Emit GitHub file annotations")
    cmd.add_argument(
        "--strict", action="store_true", help="Also fail on existing blocking issues"
    )


def run(args):
    try:
        old = scan(args.base, ai=args.ai)
        new = scan(args.head, ai=args.ai)
        status, body, rows = report(old, new, args.strict, ai=args.ai)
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
        for f in rows[:LIMIT]:
            print(annotation(f))
            if f.other_line and f.related != f.path:
                # GitHub may only display annotations on lines touched by the PR.
                print(annotation(Finding(f.kind, f.related, f.other_line)))
    else:
        print(body, end="")
        for f in rows[LIMIT:]:
            print(f"{f.kind} at {display(f.path)} L{f.line} {display(f.related)}")
    return status
