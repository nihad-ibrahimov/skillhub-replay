"""Extract comparable obligations and keep their source locations for human review."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import islice

from .obligations import SPECIFIC, compare_special, special
from .scope import HEADING, LABEL, disjoint

MODAL = re.compile(
    r"\b(?:must(?: never| not)?|always|should(?: never| not)?|never|shall(?: never| not)?|avoid|do not|don't|cannot|only use|use only|is required to|is forbidden to)\b",
    re.I,
)
GUARD = re.compile(
    r"\b(?:only when|only if|unless|when|if|after|before|except|during|until|without|provided that)\b",
    re.I,
)
CHOICE = re.compile(
    r"^(?:always use|only use|use only|(?:you )?must use|use) (npm|yarn|pnpm|bun|json|yaml|toml|xml)(?: only)?[.!]?$",
    re.I,
)
MANAGERS = {"npm", "yarn", "pnpm", "bun"}
STOP = set(
    "the a an and or all to of by be is on with your you it its every any from in for that this are as only do not can".split()
)
GENERIC = set(
    "user request requested tool task skill required default explicitly instruction instructions source use content action setup reference relevant file files data material".split()
)
NORMAL = {
    "delete": "delete",
    "remove": "delete",
    "erase": "delete",
    "discard": "delete",
    "destroy": "delete",
    "kept": "keep",
    "archived": "archive",
    "retained": "retain",
    "compressed": "compress",
    "committed": "commit",
    "printed": "print",
    "send": "send",
    "transmit": "send",
    "store": "save",
    "persist": "save",
    "write": "save",
    "saved": "save",
    "stored": "save",
    "uploaded": "upload",
    "deleted": "delete",
    "removed": "delete",
    "published": "publish",
    "sent": "send",
    "enabled": "enable",
    "disabled": "disable",
    "used": "use",
    "run": "run",
    "executed": "run",
    "execute": "run",
    "installed": "install",
    "shared": "share",
    "exported": "export",
    "back": "backup",
    "attach": "include",
    "preserve": "keep",
    "downloaded": "download",
    "encrypted": "encrypt",
    "formatted": "format",
    "creating": "create",
    "created": "create",
    "generated": "generate",
    "included": "include",
    "provided": "provide",
    "produced": "produce",
    "supplied": "supply",
    "submitted": "submit",
    "written": "write",
    "use": "use",
    "using": "use",
    "uploading": "upload",
    "sending": "send",
    "deleting": "delete",
}
OPPOSITE = {
    frozenset(pair)
    for pair in [
        ("enable", "disable"),
        ("keep", "delete"),
        ("allow", "block"),
        ("include", "exclude"),
        ("start", "stop"),
        ("retain", "delete"),
        ("install", "uninstall"),
    ]
}
WORDS = re.compile(r"[a-z0-9]+(?:[-_.:/][a-z0-9]+)*", re.I)


@dataclass
class Directive:
    row: dict
    action: str
    objects: frozenset
    negative: bool
    condition: str
    choice: str
    clause: str


def noun(token):
    # Only reduce common inflections. Preserve paths, names of tools and short identifiers.
    if token in ("exported", "exporting"):
        return "export"
    if re.fullmatch("[a-z]{4,}ies", token):
        return token[:-3] + "y"
    if re.fullmatch("[a-z]{4,}s", token) and not token.endswith(
        ("ss", "is", "us", "ics", "ous", "ies")
    ):
        return token[:-1]
    return token


DURATION = re.compile(
    r"(?:keep|retain|store|cache) (.+?) for (?:exactly )?(\d{1,8}) (second|minute|hour|day|week)s?$"
)
STREAM = re.compile(r"(?:write|print|send|redirect) (.+?) to (stdout|stderr)(?: only)?$")
SECONDS = {"second": 1, "minute": 60, "hour": 3600, "day": 86400, "week": 604800}


def constraint(claim):
    """Compare explicit values only for the same property, object and guard."""
    body = re.sub(r"^(?:you )?(?:must |always |only |shall )?", "", claim)
    if m := DURATION.fullmatch(body):
        return "retention", m[1], str(int(m[2]) * SECONDS[m[3]]) + "s"
    if m := STREAM.fullmatch(body):
        return "stream", m[1], m[2]
    if m := re.fullmatch(
        r"(.+?) (?:must|shall|should) be (uppercase|lowercase|camelcase|snake_case|kebab-case)",
        claim,
    ):
        return "case", m[1], m[2]
    return None


def extract(line):
    text = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", line.strip())
    if (
        not text
        or text.startswith(("#", "|", ">", "<!--", "~~~", "```"))
        or text.count("|") >= 2
    ):
        return
    text = text.replace("’", "'").replace("*", "").replace("`", "")
    parts = re.split(
        r"(?<=[.!?;])\s+|\s+(?:but|and)\s+(?=never |always |do not )", text, flags=re.I
    )
    for sent in parts:
        if len(sent) > 360 or sent.endswith(("?", ":")):
            continue
        claim = sent.strip().lower().strip(".;!")
        condition = ""
        if (
            re.match(r"^(?:if|unless|when|after|before|during|for|in|on)\b", claim)
            and "," in claim
        ):
            condition, claim = claim.split(",", 1)
            claim = claim.strip()
        claim = re.sub(r"\b(?:make|create|take) (?:a |an )?back[ -]?up of\b", "back up", claim)
        guard = GUARD.search(claim)
        if guard:
            condition += " " + claim[guard.start() :]
            claim = claim[: guard.start()].strip()
        if rule := special(claim):
            prop, subject, neg, value = rule
            obj = frozenset(noun(w) for w in WORDS.findall(subject)) - STOP
            if obj:
                yield sent, claim, prop, obj, neg, " ".join(condition.split()), value
                continue
        if val := constraint(claim):
            prop, subject, value = val
            obj = frozenset(noun(w) for w in WORDS.findall(subject)) - STOP
            if obj:
                yield sent, claim, prop, obj, False, " ".join(condition.split()), value
            continue
        modal = MODAL.search(claim)
        if modal is None and re.match(
            r"^(?:create|provide|produce|supply|generate|deliver|submit|write|prepare|upload|delete|save|keep|run|install|send|encrypt|publish|export|use|enable|disable|remove|include|exclude|share|download|back up|archive|discard|compress|require|commit|print|retain|transmit|store|persist|block|allow|destroy|uninstall) ",
            claim,
        ):
            claim = "always " + claim
            modal = MODAL.search(claim)
        if modal is None:
            if not (claim.startswith("use ") and claim.endswith(" only")):
                continue
            claim = "only " + claim[:-5]
            modal = MODAL.search(claim)
        choice = CHOICE.fullmatch(claim)
        marker = modal[0]
        negative = marker in {
            "never",
            "avoid",
            "do not",
            "don't",
            "cannot",
            "is forbidden to",
        } or marker.endswith((" not", " never"))
        prefix = claim[: modal.start()]
        tail = claim[modal.end() :].strip()
        if marker in ("use only", "only use"):
            tail = "use " + tail
        tail = re.sub(r"^(?:always |be |also |automatically |explicitly |directly )+", "", tail)
        fmt = re.fullmatch(r"(?:in |formatted (?:as |in ))?(json|yaml|toml|xml)", tail)
        if fmt and prefix.strip() and not negative:
            yield (
                sent,
                claim,
                "format",
                frozenset(WORDS.findall(prefix)) - STOP,
                False,
                " ".join(condition.split()),
                fmt[1],
            )
            continue
        words = WORDS.findall(tail)
        if not words:
            continue
        # A determiner after "must be" is not the action of a directive.
        if words[0] in {"a", "the", "an"}:
            if len(words) < 2:
                continue
            words = words[1:]
        action = NORMAL.get(words[0], words[0])
        obj = (
            frozenset(noun(w) for w in WORDS.findall(prefix) + words[1:])
            - STOP
            - ({"up"} if action == "backup" else set())
        )
        if not obj:
            continue
        yield (
            sent,
            claim,
            action,
            obj,
            negative,
            " ".join(condition.split()),
            choice[1].lower() if choice else "",
        )


def instructions(items):
    for key, pkg in sorted(items.items()):
        fence = None
        headings = {}
        for n, line in enumerate(pkg.docs.get("SKILL.md", "").splitlines(), 1):
            if n <= pkg.start:
                continue
            start = line.lstrip()[:3]
            if start in ("~~~", "```"):
                if fence == start:
                    fence = None
                elif not fence:
                    fence = start
                continue
            if fence or len(line) > 1200:
                continue
            if heading := HEADING.match(line):
                depth = len(heading[1])
                headings = {k: v for k, v in headings.items() if k < depth}
                headings[depth] = heading[2].strip()
                continue
            labels = list(headings.values())
            if label := LABEL.match(line):
                labels.append(label[1])
                line = line[label.end() :]
            section = " / ".join(labels)
            for text, claim, action, obj, negative, scope, pick in extract(line):
                yield Directive(
                    dict(
                        folder=key, file="SKILL.md", line=n, text=text, section=section[-500:]
                    ),
                    action,
                    obj,
                    negative,
                    scope,
                    pick,
                    claim,
                )


def compare(a, b):
    """An action without a shared object or with incompatible guards is weak evidence."""

    if disjoint(a.row.get("section", ""), b.row.get("section", "")):
        return None
    if a.condition != b.condition:
        return None
    if a.action in SPECIFIC or b.action in SPECIFIC:
        return compare_special(a, b)
    if a.action in {"retention", "stream", "case"} or b.action in {
        "retention",
        "stream",
        "case",
    }:
        if a.action == b.action and a.objects == b.objects and a.choice != b.choice:
            return (
                4,
                "choices",
                f"Different {a.action} requirements for {', '.join(sorted(a.objects))}: {a.choice} and {b.choice}.",
            )
        return None
    if (
        a.choice
        and b.choice
        and a.choice != b.choice
        and a.action == b.action
        and (a.action != "format" or a.objects == b.objects and bool(a.objects))
        and (a.choice in MANAGERS) == (b.choice in MANAGERS)
    ):
        return 4, "choices", f"Different tool or format choices: {a.choice} and {b.choice}."
    same = a.action == b.action
    opposite = frozenset((a.action, b.action)) in OPPOSITE
    overlap = a.objects & b.objects
    if not overlap:
        return None
    # Let the cross-encoder resolve wording variants even when predicates differ.
    # Require a common object and comparable scope. Do not treat simple agreement as conflict.
    content = overlap - GENERIC
    full_sim = len(overlap) / len(a.objects | b.objects)
    if {a.action, b.action} == {"mix", "same"}:
        # Prohibiting a mixture agrees with a requirement to keep versions equal.
        if a.negative != b.negative:
            return None
    if not (same or opposite):
        # Shared tooling is not itself evidence of incompatible goals.
        if (
            not a.negative
            and not b.negative
            and {a.action, b.action} <= {"use", "run", "invoke", "call"}
        ):
            left = a.clause.partition(" to ")
            right = b.clause.partition(" to ")
            if left[1] and right[1] and left[2] != right[2]:
                goals = [set(WORDS.findall(d[2])) - STOP - GENERIC for d in [left, right]]
                if goals[0].isdisjoint(goals[1]):
                    return None
        if (
            content
            and full_sim >= 0.42
            and (len(content) >= 2 or (a.negative != b.negative and full_sim >= 0.6))
        ):
            return (
                full_sim * 0.65,
                "semantic",
                f"Different instructions for {', '.join(sorted(content)[:5])} ({a.action} / {b.action}).",
            )
        return None
    if opposite and a.negative != b.negative:
        return None
    if same and a.negative == b.negative:
        # Parallel playbooks often reuse one tool for distinct deliverables.
        # Compare explicit action labels before scoring the shared boilerplate.
        labels = [row.row["text"].partition(":") for row in (a, b)]
        if all(sep and len(label) < 56 for label, sep, _ in labels):
            objects = [
                {noun(t) for t in WORDS.findall(label.lower()) if t not in STOP} - {a.action}
                for label, _, _ in labels
            ]
            if (
                all(objects)
                and objects[0].isdisjoint(objects[1])
                and all(label.lower().startswith(a.action + " ") for label, _, _ in labels)
            ):
                return None
        if a.clause != b.clause and len(content) >= 2 and full_sim >= 0.65:
            return (
                full_sim * 0.45,
                "semantic",
                f"Potentially incompatible requirements for {', '.join(sorted(content)[:5])}.",
            )
        return None
    exact = a.objects == b.objects
    similarity = len(overlap) / len(a.objects | b.objects)
    if not exact and (similarity < 0.45 or not overlap - GENERIC):
        return None
    if not exact and a.objects - overlap and b.objects - overlap:
        return None
    if exact and not overlap - GENERIC and len(overlap) < 2:
        return None
    subject = ", ".join(sorted(overlap)[:6])
    why = (
        f"Opposing actions ({a.action}, {b.action}) on {subject}."
        if opposite
        else f"One asks to {a.action} and the other forbids it. Shared subject: {subject}."
    )
    return (3 if exact else similarity), "exact" if exact else "partial", why


def candidates(items, *, by_location=False):
    limit = 3000
    unique = {}
    for k, p in sorted(items.items()):
        unique.setdefault(k if by_location else p.files.get("SKILL.md", p.hash), (k, p))
    entries = list(islice(instructions(dict(unique.values())), limit + 1))
    truncated = len(entries) > limit
    buckets = defaultdict(list)
    pending = []
    reasons = Counter()
    occurrences = Counter()
    for i, a in enumerate(entries[:limit]):
        keys = list(sorted(a.objects))[:32]
        if a.choice and a.action == "use":
            keys.append("@tool")
        ids = {j for key in keys for j in buckets[key]}
        for key in keys:
            buckets[key].append(i)
        for j in sorted(ids):
            b = entries[j]
            if (not by_location and a.row["folder"] == b.row["folder"]) or a.clause == b.clause:
                continue
            result = compare(a, b)
            if not result:
                continue
            if by_location and result[1] in {"semantic", "partial"}:
                # Broad similarity within a single playbook often connects different
                # steps. Keep direct contradictions, including same-file opposites.
                if a.row["folder"] == b.row["folder"]:
                    continue
            if by_location and result[1] == "semantic":
                # Repeated templates can describe separate named fields.
                fields = [re.match(r"([\w.-]+_[\w.-]+)\s+from\b", d.clause) for d in (a, b)]
                if all(fields) and fields[0][1] != fields[1][1]:
                    continue
            # Identical instruction pairs use the same two model inputs. Filter scopes
            # first, then keep one representative and count all supporting locations.
            identity = tuple(sorted([a.row["text"], b.row["text"]]))
            if by_location:
                # A second skill with identical wording can still introduce a new conflict.
                identity = tuple(sorted((d.row["folder"], d.row["text"]) for d in (a, b)))
            occurrences[identity] += 1
            if occurrences[identity] > 1:
                continue
            rank, kind, why = result
            reasons[kind] += 1
            pending.append((rank, kind, why, a.row, b.row, identity))
            if len(pending) >= 1500:
                truncated = True
                break
        if len(pending) >= 1500:
            break
    selected = sorted(pending, key=lambda v: -v[0])[:192]
    return [row[:5] for row in selected], dict(
        occurrences=[occurrences[row[5]] for row in selected],
        grouped_repeats=occurrences.total() - len(occurrences),
        directives=min(len(entries), limit),
        duplicates_skipped=len(items) - len(unique),
        qualified=len(pending),
        truncated=truncated or len(pending) > 192,
        types=dict(reasons),
    )
