"""Check bundled files by name. Never open a path taken from an instruction."""

import re
from urllib.parse import unquote

from .inventory import Problem, path_key

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
TOKEN = re.compile(r"\]\(\s*(?:<([^>\n]+)>|([^\s()<>]+))(?=[\s)])|`([^`\n]+)`")
COMMAND = re.compile(r"^(?:python(?:3(?:\.\d+)?)?|node|bash|sh|pwsh)\s+([^\s]+)")
DIRS = {"scripts", "references", "assets", "templates"}
ILLUSTRATION = re.compile(
    r"\b(?:for example[, :]|examples?\b\**:|e\.g\.,|would be (?:helpful|useful)|"
    r"(?:may|might|could) (?:need|justify|benefit from) an? |generated (?:directory|folder|package)\b)",
    re.I,
)
OUTPUT = re.compile(
    r"\b(?:(?:create|generate|write|save|output|export)\s+(?:(?:it|as|to|into)\s+)*"
    r"|(?:copy|move|save|write|export)\b.{1,100}\s(?:to|into|as)\s+"
    r"|(?:skill|plugin),?\s+its\s+)\**$",
    re.I,
)
OTHER_OWNER = re.compile(r"(?:`[\w.-]+`|\bskill|\bplugin)[,;:]?\s+its\s+$", re.I)


def destinations(text, start):
    fence = ""
    comment = False
    example_block = False
    example_next = False
    seen = set()
    lines = text.splitlines()
    for n, line in enumerate(lines[start:], start + 1):
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not line[marker.end() :].strip():
                fence = ""
                example_next = example_block
            continue
        if comment:
            if "-->" not in line:
                continue
            line = line.partition("-->")[2]
            comment = False
        if marker:
            fence = marker[1]
            continue
        if not line.strip():
            continue
        after_example = example_next
        example_next = False
        example_block = bool(ILLUSTRATION.search(line))
        if "<!--" in line:
            line, _, tail = line.partition("<!--")
            comment = "-->" not in tail
        for match in TOKEN.finditer(line):
            raw = match[1] or match[2] or match[3]
            if match[3]:
                prefix = line[max(0, match.start() - 140) : match.start()]
                if example_block or after_example or OUTPUT.search(prefix):
                    continue
                prior = lines[n - 2][-140:] if n > start + 1 else ""
                if OTHER_OWNER.search(prior + " " + prefix):
                    continue
                if cmd := COMMAND.match(raw):
                    raw = cmd[1]
                elif raw.startswith(("scripts/", "./scripts/")):
                    raw = raw.split(" ", 1)[0]
                elif any(c.isspace() for c in raw):
                    continue
            if len(raw) > 1024:
                continue
            raw = raw.split("#", 1)[0].split("?", 1)[0]
            target = unquote(raw).replace("\\", "/").removeprefix("./")
            for root in ("<this-skill>/", "${CLAUDE_SKILL_DIR}/"):
                if target.startswith(root):
                    target = target[len(root) :]
                    break
            parts = target.split("/")
            if len(parts) == 1:
                if match[3] or not target.lower().endswith(".md"):
                    continue
            elif parts[0].lower() not in DIRS:
                continue
            if (
                parts[-1].lower() == "skill.md"
                or "." not in parts[-1].strip(".")
                or any(not part or part in {".", ".."} for part in parts)
                or re.search(r'[\x00-\x1f:*?"<>|{}$\[\]\ufffd]', target)
                or target in seen
            ):
                continue
            seen.add(target)
            yield n, target


def check_resources(items, limit=25000):
    """Return one result per distinct local target in each entry point."""
    count = 0
    for folder, pkg in sorted(items.items()):
        names = pkg.files.keys() | pkg.unread_files
        folded = {}
        for name in sorted(names):
            folded.setdefault(path_key(name), []).append(name)
        for line, target in destinations(pkg.docs.get("SKILL.md", ""), pkg.start):
            count += 1
            if count > limit:
                raise Problem(
                    "Too many supporting files referenced. Select a smaller collection."
                )
            matches = folded.get(path_key(target), [])
            actual = target if target in names else matches[0] if len(matches) == 1 else None
            yield folder, line, target, actual


def resource_report(items):
    checked = 0
    findings = []
    for folder, line, target, actual in check_resources(items):
        checked += 1
        if actual == target:
            continue
        fix = (
            f"Match the spelling on disk: {actual}."
            if actual
            else "Restore it from the original package or correct the path in SKILL.md."
        )
        reason = "Path case differs" if actual else "Missing resource"
        message = f"{reason}: {target} (SKILL.md:{line}). {fix}"
        findings.append(
            dict(
                folder=folder,
                line=line,
                target=target,
                actual=actual,
                level="review",
                message=message,
                fix=fix,
                kind="Resource",
            )
        )
    return dict(checked=checked, findings=findings)
