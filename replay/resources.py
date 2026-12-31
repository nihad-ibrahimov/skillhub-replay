"""Check bundled files by name. Never open a path taken from an instruction."""

import re

from .flow import Flow
from .inventory import Problem, path_key
from .path_expr import SHELL, SLOT, candidates, resolve
from .shared_files import inside, shared_match
from .shell_paths import fallback

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
TOKEN = re.compile(r"\]\(\s*(?:<([^>\n]+)>|([^\s()]+))(?=[\s)])|`([^`\n]+)`")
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
PEER = re.compile(r"^\s+in (?:the )?`([\w-]+)`(?: skill|\b|[.,])", re.I)
EXAMPLE_SECTION = re.compile(r"^#{1,6}\s+(?:output structure|example effective skills)\b", re.I)
EXAMPLE_ITEM = re.compile(
    r"^\s*[-*+]\s+(?:\**examples?\**:|(?:adds?|creates?|generates?) example files\b)", re.I
)
DESCRIBED_OUTPUT = re.compile(
    r"^\s*[-*]\s+\[[ x]\]\s+For [\w -]{1,50} skills,\s|"
    r"\b(?:generated script|generated file|create new skill|(?:re)?generated .{0,48}skill has|\w*plugin_root)\b",
    re.I,
)
GENERATED = re.compile(
    r"\b(?:creates|generates|writes|saves)\b.{0,120}\b(?:under|in|to|into)\s+`((?:references|assets|templates|scripts)/[\w./-]*/)`",
    re.I,
)


def destinations(text, start, skill="", uncertain=None, include_parents=False):
    uncertain = set() if uncertain is None else uncertain
    paths = {}
    for n, target, maybe in _destinations(text, start, skill):
        if target.startswith("../") and not include_parents:
            continue
        if target not in paths or (target in uncertain and not maybe):
            paths[target] = n
            if maybe:
                uncertain.add(target)
            else:
                uncertain.discard(target)
    for target, n in paths.items():
        yield n, target


def _destinations(text, start, skill):
    shell = False
    flow = Flow()
    fence = ""
    comment = False
    example_block = False
    example_next = False
    generated = set()
    section = 0
    example_table = False
    example_indent = None
    layout = False
    pending = ""
    lines = text.splitlines()
    for n, line in enumerate(lines[start:], start + 1):
        if example_indent is not None and (
            not line.strip()
            or len(line) - len(line.lstrip()) < example_indent
            or re.match(r"^\s*[-*+]\s", line)
        ):
            example_indent = None
        marker = FENCE.match(line)
        if fence:
            if marker and marker[1].startswith(fence) and not line[marker.end() :].strip():
                fence = ""
                example_next = example_block
            elif shell:
                if not pending:
                    first = n
                line = pending + line.strip()
                if line.endswith("\\") and len(line) < 4096:
                    pending = line[:-1] + " "
                    continue
                pending = ""
                for target, maybe in flow.feed(line, skill):
                    if target and (
                        not SLOT.search(target)
                        or target.rpartition("/")[0] + "/" not in generated
                    ):
                        yield first, target, maybe
            continue
        if comment:
            if "-->" not in line:
                continue
            line = line.partition("-->")[2]
            comment = False
        if marker:
            fence = marker[1]
            flow = Flow()
            pending = ""
            shell = (
                not section
                and not example_block
                and line[marker.end() :].strip().lower() in SHELL
            )
            continue
        if heading := re.match(r"^(#{1,6})\s", line):
            depth = len(heading[1])
            if depth <= section:
                section = 0
            if not section and EXAMPLE_SECTION.search(line):
                section = depth
        if not line.lstrip().startswith("|"):
            example_table = False
        elif re.match(r"^\s*\|\s*Example (?:task|input|output)\s*\|", line, re.I):
            example_table = True
        if not re.match(r"^\s+[-*]\s", line):
            layout = bool(
                re.search(
                    r"\bstructure `(?:references|scripts|assets|templates)/` as:", line, re.I
                )
            )
        if section or example_table or layout:
            continue
        if not line.strip():
            continue
        after_example = example_next
        example_next = False
        example_block = bool(ILLUSTRATION.search(line))
        if EXAMPLE_ITEM.match(line):
            example_indent = len(line) - len(line.lstrip()) + 2
        if "<!--" in line:
            line, _, tail = line.partition("<!--")
            comment = "-->" not in tail
        generated.update(GENERATED.findall(line))
        alternatives = " or " in line and line.count("`") >= 4
        described = DESCRIBED_OUTPUT.search(line)
        for match in TOKEN.finditer(line):
            raw = match[1] or match[2] or match[3]
            if match[3]:
                tail = line[match.end() : match.end() + 115]
                peer = PEER.match(tail)
                if described or (peer and peer[1] != skill) or tail.startswith("]("):
                    continue
                prefix = line[max(0, match.start() - 140) : match.start()]
                owner = re.match(
                    r"^\s+(?:of (?:the )?|\()([\w-]+) skill\b", tail, re.I
                ) or re.search(r"\b([\w-]+) skill['’]s\s+$", prefix, re.I)
                if owner and owner[1].lower() not in {
                    skill.lower() if isinstance(skill, str) else "",
                    "this",
                    "the",
                    "current",
                }:
                    continue
                if (
                    example_indent is not None
                    or example_block
                    or after_example
                    or OUTPUT.search(prefix)
                ):
                    continue
                prior = lines[n - 2][-140:] if n > start + 1 else ""
                if OTHER_OWNER.search(prior + " " + prefix):
                    continue
            results = (
                Flow().feed(raw, skill, False)
                if match[3]
                else [(resolve(raw, False, {}, skill), False)]
            )
            for target, maybe in results:
                if not target:
                    continue
                if SLOT.search(target) and (
                    alternatives or target.rpartition("/")[0] + "/" in generated
                ):
                    continue
                yield n, target, maybe


def check_resources(items, limit=25000, patterns=None, shared=None, conditional=None):
    """Return one result per distinct local target in each entry point."""
    count = 0
    budget = 2000000
    for folder, pkg in sorted(items.items()):
        names = pkg.files.keys() | pkg.unread_files
        folded = {}
        for name in sorted(names):
            folded.setdefault(path_key(name), []).append(name)
        uncertain = set()
        for line, target in destinations(
            pkg.docs.get("SKILL.md", ""),
            pkg.start,
            pkg.meta.get("name") or folder.split("/")[-1],
            uncertain,
            include_parents=True,
        ):
            if conditional is not None and target in uncertain:
                conditional.add((folder, target))
            count += 1
            if count > limit:
                raise Problem(
                    "Too many supporting files referenced. Select a smaller collection."
                )
            if SLOT.search(target):
                budget -= len(names)
                if budget < 0:
                    raise Problem("Too many dynamic paths. Select a smaller collection.")
                if patterns is not None:
                    default = fallback(target)
                    if default and SLOT.search(default):
                        default = None
                    patterns.append(
                        dict(
                            folder=folder,
                            line=line,
                            target=target,
                            matched=candidates(target, names),
                            default=default,
                            missing_default=bool(default and default not in names),
                        )
                    )
                continue
            matches = folded.get(path_key(target), [])
            actual = target if target in names else matches[0] if len(matches) == 1 else None
            if (
                not actual
                and not matches
                and (path := shared_match(pkg.folder, target, pkg.shared))
            ):
                if shared is not None:
                    shared.append(dict(folder=folder, line=line, target=target, path=path))
                continue
            if not target.startswith("../") or inside(pkg.folder, target):
                yield folder, line, target, actual


def resource_report(items):
    checked = 0
    findings = []
    patterns = []
    shared = []
    conditional = set()
    for folder, line, target, actual in check_resources(
        items, patterns=patterns, shared=shared, conditional=conditional
    ):
        checked += 1
        if actual == target:
            continue
        fix = (
            f"Match the spelling on disk: {actual}."
            if actual
            else "Restore it from the original package or correct the path in SKILL.md."
        )
        reason = "Path case differs" if actual else "Missing resource"
        if (folder, target) in conditional:
            reason = "Conditional path"
            fix = "Check whether this branch runs in your environment."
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
    for p in patterns:
        if p["matched"] and not p["missing_default"]:
            continue
        fix = "Check the runtime value or include a matching file."
        message = f"No matching files: {p['target']} (SKILL.md:{p['line']}). {fix}"
        if p["missing_default"]:
            fix = "Include the default file or change the fallback."
            message = f"Missing default: {p['default']} (SKILL.md:{p['line']}). {fix}"
        findings.append(
            dict(**p, actual=None, level="review", message=message, fix=fix, kind="Resource")
        )
    return dict(checked=checked, patterns=patterns, findings=findings, shared=shared)
