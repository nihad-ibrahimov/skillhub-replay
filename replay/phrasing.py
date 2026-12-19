"""Recover operations described through symptoms rather than skill names."""

import re

# Only add a phrase when it occurs in the catalog. One phrase group represents
# one concept even if multiple aliases match the same candidate.
TOPICS = (
    (
        r"keyboard (?:navigation|access)|(?:keyboard|screen reader).{0,25}(?:form|page|button)|(?:text|colors?).{0,24}readable",
        ("accessibility review", "accessibility audit"),
    ),
    (
        r"company.{0,32}(?:pitch|sales call)|decision makers?.{0,30}account",
        ("account research", "research a company"),
    ),
    (r"(?:customers|accounts).{0,24}tiers?|tier(?:ing)? accounts", ("account tiering",)),
    (r"ads?|advertising|paid campaigns?", ("ad manager", "ads consultant", "ad performance")),
    (
        r"dashboard.{0,20}(?:sales|revenue|metrics|numbers)",
        ("build dashboard", "interactive dashboard"),
    ),
    (
        r"(?:salary|salaries|wages)|(?:our |their )?pay compare|pay bands?",
        ("compensation", "salary benchmarking"),
    ),
    (
        r"cash (?:balance|remaining|will be left)|money coming in|cover.{0,16}bills",
        ("cash flow",),
    ),
    (r"(?:frustrated|upset|angry) (?:client|customer)", ("customer escalation", "escalate")),
    (
        r"customers?.{0,36}(?:renewal|leave|leaving|at risk)",
        ("customer health", "churn prevention"),
    ),
    (
        r"(?:figma|design).{0,30}(?:engineer\w*|developers?)|engineers?.{0,24}figma",
        ("design handoff", "developer handoff"),
    ),
    (r"(?:design|color|spacing) tokens|component library", ("design system",)),
    (r"(?:offer letter|job offer|employment offer)", ("offer letter", "draft offer")),
    (r"profit and loss|income statement", ("financial statements", "income statement")),
    (r"(?:ongoing|active|current) (?:outage|incident)|service is down", ("incident response",)),
    (
        r"acronyms?|shorthand|long term (?:working )?context",
        ("memory management", "memory system"),
    ),
    (
        r"standard operating procedure|sops?|document.{0,25}process",
        ("process doc", "document a business process"),
    ),
    (
        r"(?:database|schema).{0,25}(?:downtime|change)|migrate.{0,20}database",
        ("database migration",),
    ),
    (
        r"(?:pdf|word file|documents?).{0,30}(?:markdown|format|pdf)|format of.{0,18}documents",
        ("file conversion", "convert files"),
    ),
    (
        r"bm25.{0,24}(?:embedding|vector)|(?:keyword|full text).{0,20}semantic",
        ("hybrid search",),
    ),
    (r"celery|job queue|background tasks?", ("background jobs", "task queue")),
    (
        r"feature (?:toggle|flag)s?|gradual(?:ly)? roll(?:out| out)|roll out .{0,40}gradually|beta (?:group|users?|access)|only .{0,24}(?:group|users?)",
        ("feature flags", "feature flag", "feature toggles"),
    ),
    (r"utility (?:classes|css)|utility first", ("tailwind", "tailwindcss")),
    (
        r"(?:database|queries|query|sql|reads).{0,30}(?:slow|too long|taking so long)|slow (?:database|queries|sql)",
        ("postgres", "query optimization", "database performance"),
    ),
    (
        r"(?:render|renders|rendering|re render).{0,20}(?:often|too much|again)|unnecessary (?:\w+ )?(?:updates|renders|rendering)|re renders",
        ("performance optimization", "rendering performance"),
    ),
    (
        r"(?:bill|invoice|costs?|charges?).{0,24}(?:doubl\w+|ris\w+|increas\w+|spike|high)|(?:reduce|cut|lower|bring down|save on).{0,24}(?:costs?|charges?|spend\w*|bill\w*)",
        ("cost optimization", "cost and performance", "optimize", "savings"),
    ),
    (
        r"usability|user experience|ui review|review .{0,20}interface",
        ("review ux", "web design", "design review", "ux audit"),
    ),
    (
        r"(?:article|prose|writing|docs?).{0,28}(?:clear|tone|style|readable)|clear.{0,18}readers",
        ("writing guidelines", "writing style", "copy editing"),
    ),
    (
        r"(?:stateful|conversational|ai) (?:agent|assistant)|agent.{0,30}(?:persistent conversations?|conversations?)",
        ("agents sdk", "ai agents", "conversational ai"),
    ),
    (
        r"(?:send|deliver).{0,20}(?:mail|emails?|notification)|(?:email|mail) notifications?",
        ("email sending", "send email", "email service"),
    ),
    (
        r"(?:securely access|remote access|access internal|private access|zero trust)",
        ("zero trust", "remote access"),
    ),
    (
        r"migrations?|(?:transition|switch|port|replace).{0,60}(?:from|onto| to|off|with)\b",
        ("migration", "migrations", "migrate"),
    ),
    (
        r"(?:verify|validate|check) (?:visitors|humans|bots)|bot(?:s| verification| detection)|captcha",
        ("bot verification", "captcha", "bot detection"),
    ),
    (
        r"(?:image|page|website|site).{0,40}(?:slow|loading time|load time)|(?:loading delays?|slow loading|page load|lighthouse|web vitals)",
        ("website loading", "core web vitals", "web performance"),
    ),
    (
        r"(?:production|prod).{0,25}staging|staging.{0,25}(?:production|prod)|multiple environments",
        ("multi instance", "multiple environments"),
    ),
)

PATTERNS = [(re.compile(r"\b(?:" + pattern + r")\b"), words) for pattern, words in TOPICS]


def topic_matches(query, phrases):
    """Look up candidate ids by phrase, without executing any skill content."""
    hits = {}
    for pattern, aliases in PATTERNS:
        if not pattern.search(query):
            continue
        for alias in aliases:
            for i in phrases.get(alias, ()):
                hits.setdefault(i, alias)
    return hits


def phrase_index(texts):
    index = {}
    # Search the opening section only. Later text often compares other tools.
    aliases = {phrase for _, group in TOPICS for phrase in group}
    for i, text in enumerate(texts):
        opening = " " + " ".join(re.findall(r"[a-z0-9]+", text[:275].casefold())) + " "
        for phrase in aliases:
            if f" {phrase} " in opening:
                index.setdefault(phrase, []).append(i)
    return index


LEAD = re.compile(
    r"^(?:(?:how|why|when|where|what) )?(?:can|could|do|does|did|will|should|would|is|are) (?:you |we |i |my |our |the |this )?",
    re.I,
)


def focused_query(request):
    """Retain word order, platform and negation in a second retrieval view."""
    trimmed = LEAD.sub("", request.strip()).rstrip(" ?")
    return trimmed if len(trimmed.split()) >= 3 else request


MIGRATION = {"migration", "migrations", "migrate"}
GENERIC = {
    "app",
    "apps",
    "application",
    "project",
    "existing",
    "move",
    "onto",
    "from",
    "with",
    "off",
    "workflow",
    "new",
    "service",
    "data",
    "this",
    "migration",
    "migrate",
    "migrations",
}
COST = {"cost optimization", "cost and performance", "optimize", "savings"}


def supported_topic(topic, title_words, literal, shared):
    # A generic operation cannot identify the destination service by itself.
    if topic in MIGRATION and (
        not title_words & MIGRATION or not (((title_words | shared) & literal) - GENERIC)
    ):
        return None
    if topic in COST:
        # Avoid double counting an existing cost-specific title hint. A generic
        # optimization skill must match the named platform.
        if not (title_words & literal) or title_words & {"cost", "costs"}:
            return None
    return topic


QUESTION_WORDS = set(
    "does did could would will why when what which where how who is are have has should can my "
    "we need us get me you our with these those do know before after through about".split()
)


def singular(word):
    """Conservative regular plurals for title and lead-sentence evidence."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if (
        (len(word) > 3 or word == "ads")
        and word not in {"kubernetes", "postgres", "redis", "windows", "sales", "news", "teams"}
        and word.endswith("s")
        and not word.endswith(("ss", "is", "us", "ics", "js", "os", "as"))
    ):
        return word[:-1]
    return word


def content(words):
    return {singular(t) for t in words if t not in QUESTION_WORDS}
