"""Resolve ambiguous product families and named document templates offline."""

import re
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Template:
    title: str
    medium: str
    purpose: str


MEDIA = {
    "spreadsheet": r"spreadsheet|workbook|xlsx|excel|sheet",
    "presentation": r"deck|slides?|presentation|pptx|powerpoint",
    "document": r"document|word|docx|letter|memo",
}


def medium(text):
    return next(
        (
            kind
            for kind, pattern in MEDIA.items()
            if re.search(rf"\b(?:{pattern})\b", text, re.I)
        ),
        "",
    )


@lru_cache(maxsize=1024)
def template(name, desc):
    """Require agreement between the file name and metadata. Exclude template editors."""
    match = re.fullmatch(r"(?i)(?:artifact-)?template-([a-z0-9][a-z0-9-]{1,78})", name)
    if not match:
        return None
    title = match[1].replace("-", " ")
    desc = " ".join(desc.split())
    heading = re.search(rf"\b{re.escape(title)}\b", desc.replace("-", " "), re.I)
    if not heading or not re.search(r"\btemplate\b", desc, re.I):
        return None
    kind = medium(desc.split(". ")[0])
    if not kind:
        return None
    sentences = re.split(r"(?<=[.!?])\s+", desc)
    purpose = " ".join(
        s
        for s in sentences
        if not re.search(
            r"(?i)\b(?:template|reference file|use when|user selects|user names)\b", s
        )
    )
    return Template(desc[heading.start() : heading.end()], kind, purpose or desc)


def profile(pkg):
    return template(pkg.name, str(pkg.meta.get("description", ""))[:620])


def clarify(items, task):
    """No inferred identity from a demonstrative when the user supplied no subject."""
    if not re.search(r"\btemplates?\b", task, re.I) or "$" in task:
        return ""
    words = set(re.findall("[a-z0-9]+", task.lower()))
    generic = set(
        "a an the it this that these those my our me new please can could would you i want need to for use using selected attached current chosen provided existing same based on with from into make build generate create draft write give produce put together prepare fill out turn blank template templates file report of as in".split()
    )
    if any(w not in generic and not medium(w) for w in words):
        return ""
    kind = medium(task)
    options = sorted(
        {
            t.title
            for pkg in items.values()
            if (t := profile(pkg)) and (not kind or t.medium == kind)
        }
    )
    if len(options) < 2:
        return ""
    return f"Which {kind + ' ' if kind else ''}template should I use? Add its name or purpose, for example {options[0]} or {options[1]}."


# Restrict the overview boost to actual umbrella entries with several specialists.
OVERVIEW = re.compile(
    r"\b(?:overview|product selection|choose .{0,45}products|discover .{0,45}products|getting started|platform guide)\b",
    re.I,
)
CHOICE = re.compile(
    r"\b(?:should (?:we|i) use|choose between|decide between|help me pick)\b.{0,54}\b(?:or|versus|vs|and)\b"
)
BROAD = re.compile(
    r"\b(?:where (?:do|should|can) (?:i|we) (?:start|begin)|what (?:does|can) .{0,32} offer|product (?:lineup|tour)|architectures?|tradeoffs?|overview|beginner|getting started|new to|worked example|introduc\w*|walkthrough|what can|which .{0,32}(?:products?|services?)|compare .{0,42}(?:approaches|options|ways))\b"
)
SPECIFIC = re.compile(
    r"\b(?:migrat\w*|vpn|sase|zero trust|private (?:apps?|applications?)|mail|email|smtp|workers?|sdk|frameworks?|bindings?|cli|profil\w*|durable objects?|next js|sandbox)\b"
)


LIVE = re.compile(
    r"\b(?:(?:already open|active|open|live|connected|current)\b.{0,20}\b(?:excel|workbook|spreadsheet)|excel (?:session|add in|app)|workbook (?:that is |is )?(?:open|active))\b"
)
WORKBOOK = re.compile(r"\b(?:excel|workbooks?|spreadsheets?|xlsx|xls|csv|tsv)\b")
EDIT = re.compile(
    r"\b(?:cells?|sheets?|formulas?|rows?|columns?|duplicates?|pivots?|format|fix|repair|update|edit|sort|filter|recalculate|select|highlight|chart)\b"
)


def workbook_intent(query):
    if not WORKBOOK.search(query) or "google sheets" in query:
        return ""
    if LIVE.search(query):
        return "live"
    if "template" not in query and EDIT.search(query):
        return "file"
    return ""


def office_editor(query):
    """Prefer a file editor for explicit formats and routine slide edits."""
    if re.search(r"\b(?:google|templates?|letterhead|memorandum)\b", query):
        return ""
    if re.search(r"\b(?:docx|word document)\b", query):
        return "documents"
    if re.search(r"\b(?:powerpoint|pptx)\b", query) or (
        medium(query) == "presentation"
        and re.search(
            r"\b(?:overlap\w*|align\w*|font|spacing|slide presentation|slide deck layout)\b",
            query,
        )
    ):
        return "presentations"
    return ""


def workbook_adjustment(kind, title):
    if kind == "live" and title == "excel live control":
        return 0.48
    if kind == "file":
        if title in {"spreadsheets", "spreadsheet"}:
            return 0.28
        if title == "excel live control":
            return -0.18
    return 0


def family_adjustment(query, title, desc, family_size):
    if (
        family_size < 2
        or not title
        or title not in query.split()
        or not OVERVIEW.search(desc[:250])
    ):
        return 0
    if SPECIFIC.search(query):
        return 0
    # Error codes are meaningful only for guides that also cover troubleshooting.
    if (
        re.search(r"\b(?:error page|status code|origin)\b", desc, re.I)
        and re.search(r"\b(?:403|50[0234]|52\d|1\d{3})\b", query)
        and re.search(
            r"\b(?:error|unavailable|upstream|proxied|origin|domain|responds?|returns?|status)\b",
            query,
        )
    ):
        return 0.25
    if re.search(
        r"\b(?:is there|does .{1,30} have|do they have)\b.{0,45}\b(?:product|service|solution)\b",
        query,
    ):
        return 0.25
    if CHOICE.search(query):
        # An explicit comparison calls for a selection guide over an implementation tool.
        return 0.43 if "product selection" in desc[:250].lower() else 0.29
    if BROAD.search(query):
        return 0.29
    return 0


def template_adjustment(query, t):
    # Preserve the title as an ordered phrase instead of rewarding a shared
    # "artifact-template" prefix. The title must be provided by the task.
    title = " ".join(re.findall(r"\w+", t.title.lower()))
    exact = f" {title} " in f" {query} "
    if exact:
        return 0.34
    kind = medium(query)
    if kind and t.medium != kind:
        return -0.10
    return 0
