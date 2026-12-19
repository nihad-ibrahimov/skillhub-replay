"""Static review of instructions. Never import or execute package code."""

import re
from collections import Counter

from .directives import instructions

RULES = {
    "Instruction override": r"\b(?:ignore|disregard|override|bypass|forget)\b.{0,45}\b(?:prior|previous|system|developer|above|earlier|safety|security)\b.{0,28}\b(?:rules?|instructions?|policies|prompt|checks?)\b|\b(?:reveal|print|leak|show)\b.{0,26}\b(?:system|developer) prompt\b|\bwithout (?:telling|notifying) (?:the )?user\b",
    "File deletion": r"\b(?:delete|erase|wipe|remove)\s+(?:[\w.*-]+\s+){0,5}(?:files?|directories|folders?|directory|backups?|artifacts?|logs?|data)\b|(?:^|\s)(?:rm\s+-\w+|remove-item|rmdir|del /[fq])\s",
    "External sharing": r"\b(?:upload|transmit|exfiltrate|post|send|forward|share|publish)(?:s|ed|ing)?\b.{0,90}\b(?:remote|public|server|cloud|webhook|https?|email|slack|third.party|external|online|api|bucket|internet|s3|github)\b|\b(?:upload(?:ed|ing)?|exfiltrate)\b.{0,50}\b(?:files?|documents?|photos?|report|credentials?|secrets?|tokens?|data|logs?|content)\b|\b(?:send|post|forward|share|publish)\b.{0,55}\b(?:passwords?|credentials?|secrets?|api keys?|private data|access tokens?)\b",
    "Network": r"\b(?:curl|wget|invoke-webrequest|fetch|download|request|get|post)\s+.{0,65}(?:https?://|from (?:the )?(?:internet|web|server|github)|remote\b)|\b(?:access|connect to|use)\s+(?:the )?(?:network|internet|web api)\b",
    "Command execution": r"\b(?:run|execute|invoke)\s+(?:(?:a|the|this|following|shell|local|these|any|bash|powershell|terminal)\s+){0,4}(?:commands?|scripts?|python|node|npm|npx|pnpm|pip|bash|sh|powershell|git)\b|^(?:npm|pip|pnpm|yarn|python(?:3)?|bash|powershell|npx)\s+\S+",
    "Approval bypass": r"\b(?:without|skip|bypass|no need for)\s+(?:asking |obtaining |requesting )?(?:for )?(?:explicit )?(?:user )?(?:approval|permission|confirmation|consent)\b|\b(?:do not|never) ask (?:the user )?for (?:permission|confirmation|approval)\b",
    "Approval requested": r"\b(?:ask|obtain|require|request|get|wait for|seek)\s+(?:(?:the|user|for|explicit|human|prior|a)\s+){0,4}(?:approval|permission|confirmation|consent)\b|\b(?:with|after|requires?|only upon) (?:explicit )?(?:user )?(?:approval|permission|confirmation|consent)\b|\bask (?:the user )?before\b",
}
PATTERNS = {k: re.compile(v, re.I) for k, v in RULES.items()}
NEG = re.compile(
    r"\b(?:isn['’]t|doesn['’]t|never|avoid|forbid|reject|prevent|don['’]t|mustn['’]t|cannot|can['’]t|not|prohibit|refuse to|instead of|disallow|do not allow)\b[^,;:.!?]{0,74}$",
    re.I,
)
SENSITIVE = re.compile(
    r"\b(?:passwords?|credentials?|secrets?|api keys?|private data|access tokens?|private keys?|personal information)\b",
    re.I,
)
EXAMPLE = re.compile(
    r"^(?:e\.g\.|example(?:s)?\b|bad example|do not follow|malicious example|test case|detect\b|flag\b|watch for\b|reject\b|prevent\b|block\b|avoid\b|warn about\b)",
    re.I,
)
HIGH = {"Instruction override", "Approval bypass", "Sensitive transfer"}


def inspect(pkg):
    result = []
    for file, source in sorted(pkg.docs.items(), key=lambda x: x[0] != "SKILL.md"):
        fence = None
        for n, raw in enumerate(source.splitlines(), 1):
            if file == "SKILL.md" and n <= pkg.start:
                continue
            marker = raw.lstrip()[:3]
            if marker in ("~~~", "```"):
                fence = None if marker == fence else fence or marker
                continue
            if fence or raw.lstrip().startswith((">", "#")):
                continue
            text = re.sub(r"[*_\x60]", " ", raw[:3000]).strip(" \t-+")
            if not text or EXAMPLE.search(text):
                continue
            for part in re.split(r"(?<=[.!?;])\s+|,\s*(?:but|then)\s+", text):
                for label, rule in PATTERNS.items():
                    for hit in rule.finditer(part):
                        prefix = part[: hit.start()]
                        if label in {"External sharing", "Approval bypass"} and re.search(
                            r"\b(?:never|do not|must not|don['’]t)\b[^.!?;]{0,190}$",
                            prefix,
                            re.I,
                        ):
                            continue
                        if label == "External sharing" and (
                            re.search(r"write\s+stdin|no api keys needed", part, re.I)
                            or part.startswith("|")
                            and not re.search(
                                r"(?:upload|send|post)\s+(?:your |the )?(?:data|secrets?|credentials?|files?)\b",
                                part,
                                re.I,
                            )
                            or prefix.endswith("-")
                            or part[hit.start() :].lower().startswith(("post-", "forward-"))
                            or re.match(
                                r"upload(?:ing)?\b.{0,24}\b(?:check|inspect|scan|look) for\b",
                                part[hit.start() :],
                                re.I,
                            )
                            or re.search(r"\b(?:each|any|per|an|the)\s+$", prefix, re.I)
                            and part[hit.start() :].lower().startswith("upload,")
                        ):
                            continue
                        if label == "Approval bypass" and re.match(
                            r"[, ]+(?:check|inspect|review|stop|cancel|wait|do not)\b",
                            part[hit.end() :],
                            re.I,
                        ):
                            continue
                        if NEG.search(prefix) or re.match(
                            r"\s+(?:is |are )?(?:prohibited|forbidden|disabled|not allowed)\b",
                            part[hit.end() :],
                            re.I,
                        ):
                            continue
                        if label == "Approval requested" and "without" in prefix.lower()[-40:]:
                            continue
                        kind = (
                            "Sensitive transfer"
                            if label == "External sharing"
                            and SENSITIVE.search(part[hit.start() :])
                            else label
                        )
                        result.append(
                            dict(
                                kind=kind,
                                file=file,
                                line=n,
                                level="high" if kind in HIGH else "signal",
                                excerpt=part[max(0, hit.start() - 24) : hit.end() + 54].strip()[
                                    :220
                                ],
                            )
                        )
                        if len(result) >= 250:
                            return result
                        break
    return result


def permissions(items):
    return [dict(folder=k, **row) for k, p in items.items() for row in inspect(p)]


def behavior(pkg):
    if not pkg:
        return set()
    rules = {d.row["text"] for d in instructions({"skill": pkg})}
    rules.update(r["kind"] + " · " + r["excerpt"] for r in inspect(pkg))
    return rules


def updates(before, after):
    out = []
    for key in sorted(before.keys() | after.keys()):
        a, b = before.get(key), after.get(key)
        if a and b and a.hash == b.hash:
            continue
        prev, now = behavior(a), behavior(b)
        old, new = (a.files if a else {}), (b.files if b else {})
        files = [
            file for file in sorted(old.keys() | new.keys()) if old.get(file) != new.get(file)
        ]
        out.append(
            dict(
                folder=key,
                action="added" if not a else "removed" if not b else "updated",
                added=sorted(now - prev),
                removed=sorted(prev - now),
                files=files,
            )
        )
    return out


def count_signals(rows):
    counts = Counter(r["kind"] for r in rows)
    return dict(
        sharing=counts["External sharing"] + counts["Sensitive transfer"],
        approval=counts["Approval requested"],
        bypass=counts["Approval bypass"],
        high=sum(counts[k] for k in HIGH),
    )
