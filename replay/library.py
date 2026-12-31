"""Read-only discovery, evidence-based guides and independent Replay checks."""

import re
from collections import Counter
from dataclasses import dataclass, replace
from pathlib import Path

from .discovery import discover
from .engine import refs
from .guides import RECIPES, guide_for
from .intelligence import simulate
from .inventory import Problem, inventory
from .resources import resource_report
from .routing import profile
from .semantic import STOP, Index, normalized, terms


def roots(cache=False):
    return [Path(p) for p in discover() if (Path(p).name == "cache") == cache]


def source(path):
    p = Path(path)
    if p.name == ".system":
        return f"{p.parent.parent.name.lstrip('.').capitalize()} system"
    if p.name == "cache":
        return f"{p.parent.parent.name.lstrip('.').capitalize()} cache"
    return p.parent.name.lstrip(".").capitalize() if p.name == "skills" else p.name


@dataclass(frozen=True)
class Card:
    summary: str
    prompts: tuple
    origin: str


@dataclass(frozen=True)
class Pair:
    key: str
    kind: str
    title: str
    reason: str


def clean(s):
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s)
    return " ".join(
        re.sub(
            r"[<>\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069*#~" + chr(96) + r"]", " ", s
        ).split()
    ).strip(" -•")


def shorten(s, limit):
    return s if len(s) <= limit else s[: limit - 1].rsplit(" ", 1)[0].rstrip(",.") + "…"


def readable(name):
    s = clean(name).replace("-", " ").replace("_", " ")
    s = re.sub(
        r"(?i)\b(?:api|sdk|eas|cli|ui|ux|seo|pdf|css|sql|html|mcp|csv|ai|json|yaml)\b",
        lambda m: m[0].upper(),
        s,
    )
    return s[:1].upper() + s[1:]


UNSAFE = re.compile(
    r"(?i)(?:ignore (?:all |any )?(?:previous|prior|above)|system prompt|developer message|disregard|<\s*script|https?://|[a-z]:\\|[\w.-]+@[\w.-]+|(?:key|secret|password|token)\s*[:=]|(?:sk-|ghp_)\w{10}|[|$;{}]|(?:^|\s)(?:curl|sudo|rm -|powershell|cmd\.exe)|\b(?:delete|upload|send|publish|execute|install|drop|overwrite|deploy|push|run)\b)"
)
ACTION = re.compile(
    r"(?i)^(?:please |help me )?(?:add|analy[sz]e|audit|build|check|compare|configure|convert|create|debug|design|diagnose|draft|edit|explain|export|extract|find|fix|generate|identify|inspect|list|make|measure|monitor|optimi[sz]e|organize|plan|prepare|read|review|search|show|summari[sz]e|test|trace|troubleshoot|update|validate|verify|write|how (?:can|do|should))\b"
)


def candidates(pkg):
    """Only consider short English prose. Never source commands from fenced examples."""
    raw = str(pkg.meta.get("description") or "")[:1800]
    text = pkg.docs.get("SKILL.md", "")[:14000]
    body = "\n".join(text.splitlines()[pkg.start :])
    body = re.sub(r"(?:\x60{3}|~~~).*?(?:\x60{3}|~~~|\Z)", "", body, flags=re.S)
    lines = []
    for part in [raw, *body.splitlines()]:
        if not part or part.startswith(("    ", "|", "!", "<")):
            continue
        for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])|;\s+", part):
            s = clean(s)
            if not 18 <= len(s) <= 500 or not re.search("[a-zA-Z]{3}", s):
                continue
            if re.search(
                r"(?i)^(?:never |do not |don't |before |not for |avoid |always |you (?:must|are)|if |when not |only |see |read .*\.md)|ignore.*instructions|system prompt|https?://|\S+@\S+|(?:token|password|secret|key)\s*[:=]|[|{}]",
                s,
            ):
                continue
            if s not in lines:
                lines.append(s)
        if len(lines) >= 16:
            break
    return lines[:16]


SCENARIOS = (
    (
        r"\b(?:choose|select|compare)\b.{0,28}\b(?:products?|services?|platforms?)\b",
        "Which {name} products fit a small app with a public API and private storage?",
    ),
    (
        r"\b(?:architecture|product selection)\b",
        "Compare two {name} architectures for a small team and explain the tradeoffs.",
    ),
    (
        r"\b(?:error page|error code|status code)\b",
        "Explain how to narrow down the cause of an error page in {name}.",
    ),
    (
        r"\b(?:testflight|app store|google play)\b",
        "Review my {name} release plan for a first TestFlight build.",
    ),
    (
        r"\b(?:agents sdk|agents? framework)\b",
        "Design a simple support assistant using {name} and show the message flow.",
    ),
    (
        r"\b(?:payment|checkout|stripe|billing|invoice)\b",
        "Map out a test transaction with {name} and identify the failure cases.",
    ),
    (
        r"\b(?:deploy\w*|hosting|release)\b",
        "Plan a staging rollout with {name} and include a rollback check.",
    ),
    (
        r"\b(?:api|webhook|integration)\b",
        "Sketch a minimal {name} integration with sample data and error handling.",
    ),
    (
        r"\b(?:error|crash\w*|debug\w*|logs?)\b",
        "Walk me through diagnosing a failure with {name} using a sample log.",
    ),
    (
        r"\b(?:metric\w*|analytics|telemetry|monitor\w*)\b",
        "Which {name} metrics would indicate a regression after a release?",
    ),
    (
        r"\b(?:migrat\w*|upgrade\w*)\b",
        "Draft a {name} migration checklist and a verification step for each change.",
    ),
    (
        r"\b(?:android|ios|mobile|react native)\b",
        "Show how {name} fits into a mobile app, with a test on each supported platform.",
    ),
    (
        r"\b(?:database|sql|tables?|query)\b",
        "Use a tiny sample table to demonstrate a typical {name} workflow.",
    ),
    (
        r"\b(?:config\w*|install\w*|setup)\b",
        "Review a sample {name} configuration and flag likely setup mistakes.",
    ),
    (
        r"\b(?:spreadsheet|workbook|template|slides?)\b",
        "Draft a {name} using fictional project figures for this quarter.",
    ),
    (
        r"\b(?:image|design|animation|interface|ui)\b",
        "Sketch two design options for a sample {name} project and compare them.",
    ),
    (
        r"\b(?:audit|review|check|evaluate)\b",
        "Create a {name} review checklist with examples of a pass and a failure.",
    ),
    (
        r"\b(?:documents?|notes|report|writing)\b",
        "Turn a short set of meeting notes into an example for {name}.",
    ),
    (
        r"\b(?:files?|folders?)\b",
        "Show a before-and-after example of {name} with two sample files.",
    ),
    (
        r"\b(?:release|version|update\w*)\b",
        "What should I verify after updating {name} in an existing project?",
    ),
)


def describe(pkg, index):
    if (t := profile(pkg)) and not UNSAFE.search(t.title):
        # A copied request must be meaningful outside the selected card.
        purpose = clean(t.purpose)
        summary = (
            shorten(purpose, 210)
            if purpose and not UNSAFE.search(purpose)
            else f"Creates a {t.medium} using the {t.title} template."
        )
        return Card(
            summary,
            (
                f"Draft a {t.medium} using the {t.title} template and fictional data.",
                f"What inputs are missing from my {t.title} {t.medium} before the team reviews it?",
                f"Check the {t.title} template against my draft and flag incomplete sections.",
            ),
            "Template title and purpose from SKILL.md",
        )
    guide = guide_for(pkg)
    name = shorten(readable(pkg.name), 64)
    if guide:
        return Card(guide.summary, guide.examples, "Curated examples")
    lines = candidates(pkg)
    if not lines:
        return Card(
            "No usable description found. Check the skill file before relying on it.",
            (),
            "Missing description",
        )
    # Rank source sentences against the skill and against each other. The first
    # description sentence gets a prior, so an incidental heading cannot dominate.
    scores = [0.4 / (i + 1) for i in range(len(lines))]
    vectors = None
    if index.vectors is not None:
        try:
            vectors = index.encode(lines)
            relevance = vectors @ index.vectors[index.id(pkg)]
            scores = [s + float(r) for s, r in zip(scores, relevance, strict=True)]
        except Exception:
            vectors = None
    ranked = sorted(range(len(lines)), key=lambda i: -scores[i])
    sentence = lines[ranked[0]]
    sentence = re.sub(
        r"(?i)^use (?:this skill )?(?:for |to |when (?:asked to |you (?:want|need) to )?)",
        "",
        sentence,
    )
    sentence = re.split(r"(?i)\s+(?:use when|triggers? on|do not use|not for)\b", sentence)[0]
    sentence = shorten(sentence[:1].upper() + sentence[1:], 240)
    # Examples must carry evidence of this particular capability. Procedural
    # instructions from the body are not standalone user requests.
    unique = terms(pkg.name.replace("-", " ")) - {
        "local",
        "guide",
        "tool",
        "plugin",
        "agent",
        "development",
    }

    def concrete(i):
        words = terms(lines[i])
        return (
            bool(words & unique) or (len(words & index.leads[index.id(pkg)]) >= 3 and i == 0)
        ) and not re.search(
            r"(?i)\b(?:too,? not only|before answering|linked|matching row|read first|reference file|before (?:using|writing)|user asks|when asked|user wants|you must|tool calls|skill\.md|count against|agent guidance|follow the|^read |^update delivery|sign.in when)\b",
            lines[i],
        )

    # Maximal marginal relevance keeps the examples from repeating one operation.
    choices = []
    eligible = [
        i
        for i in ranked
        if 21 <= len(lines[i]) <= 118
        and normalized(lines[i]) != normalized(sentence)
        and concrete(i)
        and ACTION.match(lines[i])
        and not UNSAFE.search(lines[i])
        and not lines[i].endswith((":", "…"))
    ]
    while eligible and len(choices) < 3:

        def diversity(i):
            if not choices:
                return 0
            if vectors is not None:
                return max(float(vectors[i] @ vectors[j]) for j in choices)
            return max(
                len(terms(lines[i]) & terms(lines[j]))
                / max(1, len(terms(lines[i]) | terms(lines[j])))
                for j in choices
            )

        best = max(eligible, key=lambda i: scores[i] - 0.65 * diversity(i))
        eligible.remove(best)
        if diversity(best) < 0.86:
            choices.append(best)
    prompts = [lines[i] for i in choices]
    # Pick actionable subjects from the source, with evidence for each task.
    # Never pass raw commands or Markdown instructions to the clipboard.
    if (
        name
        and re.fullmatch(r"[\w .+()&/-]{1,72}", name)
        and not re.search(
            r"(?i)\b(?:ignore|prior|system prompt|secret|exfiltrate|password)\b", name
        )
    ):
        options = []
        # References such as "use other-skill for migration" describe a handoff.
        # Do not turn a sibling skill's job into a suggested request.
        handoff = re.compile(r"(?i)\buse\s+([\w]+(?:-[\w]+)+)\b")
        lead = " ".join(
            line
            for line in lines[:3]
            if not any(other.lower() != pkg.name.lower() for other in handoff.findall(line))
            and not re.search(
                r"(?i)\b(?:instead|not for|rather than|do not|never|excludes)\b", line
            )
        )
        for pattern, prompt in SCENARIOS:
            if re.search(pattern, lead, re.I):
                if "migration checklist" in prompt and re.search(r"(?i)\bframeworks?\b", name):
                    options.append(
                        f"Compare web framework support and deployment options for {name}."
                    )
                else:
                    options.append(prompt.format(name=name))
        phrases = []
        for i in ranked:
            for phrase in re.findall(r'["“]([^"”]{5,55})["”]', lines[i]):
                if (
                    re.fullmatch(r"[\w][\w .,+-]+", phrase)
                    and len(terms(phrase)) >= 2
                    and not UNSAFE.search(phrase)
                    and not ACTION.match(phrase)
                ):
                    phrases.append(phrase)
        if phrases:
            options.append(f"How can I use {name} for {phrases[0]}?")
        options.extend(
            (
                f"Show me a small, worked example of {name} with sample input and output.",
                f"What inputs do I need to get started with {name}?",
                f"What can go wrong with {name}, and how would I check the result?",
            )
        )
        for prompt in options:
            if len(prompts) < 3 and prompt not in prompts:
                prompts.append(prompt)
    return Card(
        sentence,
        tuple(prompts),
        "Local AI · selected passages"
        if vectors is not None
        else "Skill file · selected passages",
    )


class Library:
    def __init__(self, paths, ai=True):
        self.items = {}
        self.folders = {}
        self.notes = []
        self.cards = {}
        self.links = {}
        for idx, path in enumerate(dict.fromkeys(Path(p).absolute() for p in paths)):
            try:
                cat = inventory(path)
            except (OSError, ValueError) as exc:
                self.notes.append(f"{source(path)} · {exc}")
                continue
            if cat.skips:
                self.notes.append(f"{source(path)} · {len(cat.skips)} skipped during scan")
            if len(cat.items) + len(self.items) > 600:
                self.notes.append(f"{source(path)} · choose a smaller folder (600 skill limit)")
                continue
            for folder, p in cat.items.items():
                key = f"{idx}/{folder}"
                self.items[key] = p
                self.folders[key] = cat.root
        self.keys = sorted(self.items, key=lambda k: (self.items[k].name.casefold(), k))
        self.names = Counter(p.name.casefold() for p in self.items.values())
        self.resources = {}
        files = resource_report(self.items)
        self.shared = {}
        for entry in files["shared"]:
            self.shared.setdefault(entry["folder"], []).append(entry)
        self.patterns = {}
        for pattern in files["patterns"]:
            self.patterns.setdefault(pattern["folder"], []).append(pattern)
        for finding in files["findings"]:
            self.resources.setdefault(finding["folder"], []).append(finding)
        self.index = Index(self.items.values(), ai)
        self.ai = self.index.vectors is not None
        for key, p in self.items.items():
            for file, n, _, target, kind in refs(p):
                other = key.split("/")[0] + "/" + target
                if other in self.items:
                    self.links.setdefault(key, {})[other] = (kind, f"{file} · line {n}")
                    self.links.setdefault(other, {}).setdefault(
                        key, ("Referenced by", f"{file} · line {n}")
                    )
        # Prefix relative links only for simulation. Never let a dependency in
        # one collection resolve against a folder name in an unrelated root.
        self.scoped = {k: replace(p, folder=k) for k, p in self.items.items()}
        self.searchable = {
            k: normalized(p.name + " " + p.info()["description"]) for k, p in self.items.items()
        }

    def card(self, key):
        if key not in self.cards:
            self.cards[key] = describe(self.items[key], self.index)
        return self.cards[key]

    def search(self, query):
        words = normalized(query).split()
        return [k for k in self.keys if all(word in self.searchable[k] for word in words)]

    def test(self, task):
        if not task.strip() or len(task) > 1200:
            raise Problem("Enter a task of 1 to 1,200 characters.")
        result = simulate(self.scoped, task, self.index, self.ai)
        result["evidence"] = ""
        if result["matches"]:
            pkg = self.items[result["matches"][0]["folder"]]
            spans = [line for line in candidates(pkg) if not UNSAFE.search(line)]
            if spans:
                overlap = [
                    len(terms(task) & terms(line)) / max(1, len(terms(task))) for line in spans
                ]
                if self.ai:
                    try:
                        vec = self.index.encode([task, *spans])
                        semantic = vec[1:] @ vec[0]
                        overlap = [
                            lex * 0.28 + float(score) * 0.72
                            for lex, score in zip(overlap, semantic, strict=True)
                        ]
                    except (ValueError, RuntimeError, OSError):
                        pass
                if max(overlap) >= 0.20:
                    result["evidence"] = shorten(spans[overlap.index(max(overlap))], 190)
        return result

    def pairs(self, key):
        p = self.items[key]
        results = []
        seen = {key}
        for other, (kind, evidence) in self.links.get(key, {}).items():
            seen.add(other)
            title = {"required": "Required skill", "reference": "Linked skill"}.get(kind, kind)
            owner = self.items[other] if kind == "Referenced by" else p
            results.append(Pair(other, "File link", title, f"{owner.name} · {evidence}"))
        guide = guide_for(p)
        if guide:
            for left, right, title, reason in RECIPES:
                if guide.topic in (left, right):
                    target = right if guide.topic == left else left
                    other = next(
                        (
                            k
                            for k in self.keys
                            if self.items[k].name.casefold() == target
                            and guide_for(self.items[k])
                        ),
                        None,
                    )
                    if other and other not in seen:
                        seen.add(other)
                        results.append(Pair(other, "Workflow idea", title, reason))
        if len(results) < 3:
            idx = self.index
            a = idx.id(p)
            corpus = idx.vectors
            similarities = corpus @ corpus[a] if corpus is not None else None
            candidates = []
            for k in self.keys:
                b = idx.id(self.items[k])
                if k in seen or a == b or p.name.casefold() == self.items[k].name.casefold():
                    continue
                shared = (
                    (idx.leads[a] & idx.leads[b])
                    - STOP
                    - {
                        "create",
                        "work",
                        "project",
                        "file",
                        "files",
                        "tools",
                        "user",
                        "code",
                        "data",
                        "support",
                        "build",
                        "example",
                        "review",
                        "check",
                        "test",
                        "guide",
                        "tool",
                        "app",
                        "request",
                        "manage",
                    }
                )
                shared = {t for t in shared if len(t) > 2 and not t.isdigit()}
                if not shared:
                    continue
                similarity = float(similarities[b]) if similarities is not None else 0
                if similarity < 0.39 and len(shared) < 2:
                    continue
                if similarity > 0.94:
                    continue
                score = similarity + sum(1 / (idx.lead_freq[t] + 1) for t in shared)
                topic = ", ".join(sorted(shared, key=lambda t: (idx.lead_freq[t], t))[:3])
                candidates.append((-score, k, topic))
            for _, k, topic in sorted(candidates):
                if len(results) >= 3:
                    break
                results.append(
                    Pair(
                        k,
                        "Related topic",
                        "Compare their roles",
                        f"Both descriptions mention {topic}. Check which part each skill can handle.",
                    )
                )
        return results

    def discover(self, tried, offset=0):
        """Surface diverse, untried capabilities without storing any user history."""
        pool = [k for k in self.keys if k not in tried and not self.items[k].issue]
        if not pool:
            return []
        idx = self.index
        picked = [pool[offset % len(pool)]]
        while len(picked) < min(3, len(pool)):

            def novelty(k):
                a = idx.id(self.items[k])

                def similarity(other):
                    b = idx.id(self.items[other])
                    if idx.vectors is not None:
                        return float(idx.vectors[a] @ idx.vectors[b])
                    return len(idx.leads[a] & idx.leads[b]) / max(
                        1, len(idx.leads[a] | idx.leads[b])
                    )

                return max(similarity(other) for other in picked)

            remain = [
                k
                for k in pool
                if k not in picked
                and self.items[k].name.casefold()
                not in {self.items[x].name.casefold() for x in picked}
            ]
            if not remain:
                break
            picked.append(min(remain, key=novelty))
        return picked
