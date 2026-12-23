"""Offline skill retrieval. No prompts, file names or embeddings leave this process."""

import re
from collections import Counter
from functools import lru_cache
from math import log

from .concepts import concepts, speech_direction
from .conflicts import MODELS
from .inventory import Problem, digest
from .phrasing import content, focused_query, phrase_index, supported_topic, topic_matches
from .routing import (
    clarify,
    family_adjustment,
    office_editor,
    profile,
    template_adjustment,
    workbook_adjustment,
    workbook_intent,
)

REV = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
BASE = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REV}/"
FILES = {
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "onnx/model_quint8_avx2.onnx": "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
}


RANK_REV = "a09144355adeed5f58c8ed011d209bf8ee5a1fec"
RANK_BASE = f"https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2/resolve/{RANK_REV}/"
RANK_FILES = {
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
    "onnx/model_quantized.onnx": "e9d8ebf845c413e981c175bfe49a3bfa9b3dcce2a3ba54875ee5df5a58639fbe",
}


def model_files(download=False, *, reranker=False):
    files, base, prefix = (
        (RANK_FILES, RANK_BASE, "rank-") if reranker else (FILES, BASE, "semantic-")
    )
    paths = []
    for name, expected in files.items():
        path = MODELS / (prefix + name.split("/")[-1])
        if download and not path.exists():
            from urllib.request import urlopen

            with urlopen(base + name, timeout=90) as response:
                data = response.read(120_000_000)
            if digest(data) != expected:
                raise Problem("Semantic model download checksum mismatch")
            MODELS.mkdir(exist_ok=True)
            with path.open("xb") as f:
                f.write(data)
        if not path.exists() or digest(path.read_bytes()) != expected:
            raise Problem("Missing or damaged semantic model")
        paths.append(path)
    return paths


@lru_cache(maxsize=2)
def encoder(reranker=False):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    vocab, weights = model_files(reranker=reranker)
    tok = Tokenizer.from_file(str(vocab))
    tok.enable_truncation(max_length=144)
    tok.enable_padding(pad_id=0, pad_token="[PAD]")
    ort.disable_telemetry_events()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(weights), opts, providers=["CPUExecutionProvider"])
    return tok, session


def embed(sentences):
    import numpy as np

    tok, session = encoder()
    out = []
    for i in range(0, len(sentences), 12):
        enc = tok.encode_batch(sentences[i : i + 12])
        ids = np.array([e.ids for e in enc], dtype=np.int64)
        mask = np.array([e.attention_mask for e in enc], dtype=np.int64)
        hidden = session.run(
            None, dict(input_ids=ids, attention_mask=mask, token_type_ids=np.zeros_like(ids))
        )[0]
        vec = (hidden * mask[..., None]).sum(axis=1)
        out.append(vec / np.maximum(np.linalg.norm(vec, axis=1, keepdims=True), 1e-9))
    return np.vstack(out)


STOP = set(
    "use uses using the and or for from with into to when this that an of in is by on a as at can you your should need needs want agent skill skills local help please do make my me it i".split()
)


def rerank(task, passages):
    """Jointly score each English request and candidate with a cross-encoder."""
    import numpy as np

    tok, session = encoder(True)
    pairs = tok.encode_batch([(task, p) for p in passages])
    inputs = {
        key: np.asarray([getattr(pair, attr) for pair in pairs], dtype=np.int64)
        for key, attr in (
            ("input_ids", "ids"),
            ("attention_mask", "attention_mask"),
            ("token_type_ids", "type_ids"),
        )
    }
    logits = session.run(["logits"], inputs)[0][:, 0]
    if not np.isfinite(logits).all():
        raise ValueError("Non-finite relevance scores")
    # Compress extreme logits. These scores are not calibrated probabilities.
    return 1 / (1 + np.exp(-np.clip(logits, -24, 24) / 3))


def expand(task):
    translations = []
    # Enrich short action-object requests before applying the same ranker.
    for pattern, phrase in [
        (
            r"\b(?:build|design|create|implement|redesign)\b.*\b(?:website|landing page|web app|homepage|dashboard|frontend|user interface)\b",
            "frontend UI design create a new website",
        ),
        (
            r"\b(?:pack|bundle|combine|package)\b.*\b(?:repository|codebase|repo)\b",
            "package repository files into one snapshot",
        ),
        (
            r"\b(?:debug|test|inspect)\b.*\b(?:website|page|browser|ui)\b",
            "frontend testing debugging browser",
        ),
    ]:
        if re.search(pattern, task, re.I):
            translations.append(phrase)
    return " ".join(dict.fromkeys(translations)) + " " + task if translations else task


def terms(value):
    return {w for w in re.findall(r"\w+", value.lower()) if len(w) > 1 and w not in STOP}


def path_only(pkg):
    """Some archives store a symbolic link as a single relative path.

    Never follow a link or use its path as a description of the skill.
    """
    if pkg.meta.get("description"):
        return False
    body = pkg.docs.get("SKILL.md", "").strip()
    return bool(re.fullmatch(r"(?:\.\.?[/\\])+[^\r\n]+\.md", body, re.I))


def summary(pkg):
    desc = str(pkg.meta.get("description", "")).strip()[:620]
    if t := profile(pkg):
        # Put the actual content into the embedding and cross-encoder window.
        return f"{t.title}. {t.medium.capitalize()} template. {t.purpose}"
    if not desc and not path_only(pkg):
        desc = " ".join(pkg.docs.get("SKILL.md", "").splitlines()[pkg.start :])[:360]
    return pkg.name[:100].replace("-", " ") + ". " + desc


# Action families are shared by queries and candidate names. An occurrence far
# down in a description need not represent the primary operation of the skill.
FAMILIES = {
    "create": "author authoring write writer writing create creates creating creator build builder generate generator",
    "review": "review reviewable reviewer review audit inspect check evaluate",
    "install": "install installer installation installs setup configure",
    "edit": "edit editing modify update updates upgrade change revise organize",
    "test": "test tests testing debug debugging diagnose troubleshoot",
    "export": "export render rendering output",
    "preview": "preview previews",
    "draw": "draw paint illustrate illustration imagegen",
}
ACTIONS = {word: group for group, words in FAMILIES.items() for word in words.split()}


# Short verb names can occur in ordinary questions with no tool intent.
VERB_TITLES = (
    set(ACTIONS)
    | {"migrate"}
    | set("start run test set find help search send read setup manage".split())
)


def normalized(value):
    return " ".join(re.findall(r"[^\W_]+", value.casefold().replace("i\u0307", "i")))


def intent(value):
    return next((ACTIONS[w] for w in normalized(value).split() if w in ACTIONS), None)


def enrich(task):
    parts = [expand(task)]
    for pattern, phrase in [
        (
            r"\b(?:reusable|agent|assistant|codex)\b.*\b(?:instructions|workflow|capability)\b",
            "skill instructions",
        ),
        (r"\b(?:author|authoring)\b", "create write"),
        (r"\b(?:quiz|self assessment|flashcards)\b", "generate practice questions"),
        (r"\b(?:reply to|respond to)\b.{0,45}\bfeedback\b", "reply comments"),
        (r"\b(?:new|create|write|author|build)\b.{0,70}\bskills?\b", "create skill"),
        (r"\b(?:paint|draw|illustrat\w*)\b", "generate image illustration"),
        (r"\b(?:screen reader)\b", "accessibility"),
        (r"\b(?:git|staged)\b.*\bmessage\b", "commit"),
        (
            r"\b(?:patch|code change|diff)\b.*\b(?:mistakes|defects|issues|bugs)\b",
            "review code changes",
        ),
    ]:
        if re.search(pattern, task, re.I):
            parts.insert(0, phrase)
    return " ".join(parts)


LANGUAGES = {
    "python": "py",
    "py": "py",
    "typescript": "ts",
    "ts": "ts",
    "dotnet": "dotnet",
    "javascript": "js",
    "js": "js",
    "java": "java",
    "rust": "rust",
    "golang": "golang",
    "kotlin": "kotlin",
    "php": "php",
    "swift": "swift",
    "ruby": "ruby",
    "scala": "scala",
}


PLATFORMS = {
    "android",
    "ios",
    "linux",
    "windows",
    "macos",
    "electron",
    "flutter",
    "unity",
    "react",
    "unreal",
}


def languages(value):
    parts = normalized(
        value.casefold().replace("c#", "dotnet").replace(".net", "dotnet")
    ).split()
    return {LANGUAGES[w] for w in parts if w in LANGUAGES}


def title_match(title, query):
    if not title:
        return False
    return f" {title} " in f" {query} "


def primary(pkg):
    name = normalized(pkg.name)
    desc = normalized(str(pkg.meta.get("description", ""))[:115])
    return intent(name) or intent(desc)


# Expand short requests with action terms shared across providers.
PHRASES = [
    (r"\b(?:newer|latest|next)\b.{0,32}\b(?:release|version)\b", "upgrade upgrading"),
    (r"\bdocument\b.{0,35}\bresource\b", "docs documentation"),
    (r"\b(?:execute|run)\b.{0,38}\bacceptance tests?", "run acceptance tests"),
    (r"\b(?:complaint|support request|customer issue)\b", "support ticket triage"),
    (r"\b(?:vacation|pto|parental leave|carry over)\b", "policy leave"),
    (r"\b(?:room for|take (?:on )?another|workload|spare hours)\b", "capacity planning"),
    (r"\b(?:milestones|project health)\b", "status report"),
    (r"\b(?:product requirements|feature requirements)\b", "write spec prd"),
    (r"\b(?:what did|promis\w*)\b.{0,36}\bcall\b", "call summary"),
    (r"\b(?:schedule|book|find a time|when can we)\b.{0,28}\bmeet\w*", "schedule meeting"),
    (r"\b(?:meetings?|accounts?)\b.{0,25}\btoday\b", "daily briefing"),
    (r"\b(?:unread|unanswered)\b.{0,25}\b(?:email|mail|threads)\w*", "inbox triage"),
    (r"\b(?:search results|organic traffic)\b", "seo"),
    (r"\b(?:help page|help center|knowledge base)\b", "kb article"),
    (r"\b(?:where|find|locate)\b.{0,32}\b(?:discuss|thread|messages)\w*", "search"),
    (r"\b(?:tell everyone|post a message|send an announcement)\b", "messaging"),
    (r"\b(?:ask|questions)\b.{0,35}\bcandidate\b", "interview prep"),
    (
        r"\b(?:incurred|outstanding)\b.{0,26}\b(?:unpaid|not paid|expenses?)\b",
        "accrual schedule",
    ),
    (r"\b(?:compare|compared)\b.{0,34}\b(?:rivals|competitors)\b", "competitive analysis"),
    (r"\b(?:businesses|companies)\b.{0,15}\bto buy\b", "deal sourcing"),
    (r"\bslides\b.{0,28}\bup to date\b", "deck refresh"),
    (r"\b(?:raised capital|funding rounds?)\b", "funding digest"),
    (r"\b(?:bond book|bond allocation)\b", "fixed income portfolio"),
    (r"\b(?:leverage|debt)\b.{0,22}\bacquisition\b", "lbo model"),
    (r"\b(?:buying|acquisition)\b.{0,38}\bearnings per share\b", "merger model"),
    (r"\bmarkets?\b.{0,18}\bbefore the open\b", "morning note"),
    (r"\breuse\b.{0,30}\bslides\b", "ppt template"),
    (r"\b(?:investment|portfolio)\b.{0,20}\bperform\b", "returns analysis"),
    (r"\bmetrics\b.{0,36}\b(?:one|single)\b.{0,16}\bscreen\b", "dashboarding"),
    (r"\b(?:bill|invoice)\b.{0,20}\b(?:high|jump|spike)\b", "cost management"),
    (r"\b(?:sign in|sign into|log into)\b", "login identity"),
    (r"\bconference call", "conference calls"),
    (r"\b(?:migrate|switch)\b.{0,42}\b(?:to|from)\b", "migration migrate"),
    (r"\bsend\b.{0,30}\bmessage\b", "send message"),
    (r"\bdevelopment container", "devcontainer"),
    (r"\bllm observability", "llmo"),
    (r"\b(?:kql|adx)\b", "kusto"),
    (r"\bquery\b", "querying"),
    (r"\bmanage\b.{0,30}\bclusters?\b", "managing"),
    (r"\btranslate\b.{0,35}\b(?:text|string|sentence)\b", "translation text"),
    (r"\bevaluate\b.{0,60}\bdataset\b", "eval evaluation"),
    (r"\b(?:spoken|recorded|audio)\b.{0,50}\btranscript", "transcribe transcription"),
    (r"\b(?:comments?|feedback)\b.{0,48}\bpull request\b", "address comments"),
    (r"\b(?:pricing|price tiers)\b", "pricing"),
    (r"\bsocial media creators?\b", "influencer marketing"),
    (r"\b(?:improve|revise|polish)\b.{0,45}\b(?:copy|paragraph|wording)\b", "copy editing"),
    (r"\b(?:ai generated answers|answer engines?)\b", "ai seo"),
    (r"\b(?:compare|analyze)\b.{0,38}\bcompetitors?\b", "competitor analysis"),
    (r"\bembedding\b.{0,34}\breferencing\b", "schema design"),
    (r"\bstart\b.{0,44}\blocally\b", "run"),
    (r"\bregister (?:a |an )?agent\b", "registry"),
    (r"\b(?:send (?:a |an )?code|one.time (?:password|code)|otp)\b", "send otp verification"),
    (
        r"\b(?:get|rent|buy|purchase|provision)\b.{0,36}\bphone number",
        "numbers senders provisioning",
    ),
    (r"\bmetrics\b.{0,24}\btracing\b", "observability integration"),
    (r"\bbehavio[u]?ral eval", "behavioral evals"),
    (r"\b(?:open|create|raise|submit)\b.{0,28}\b(?:pr|pull request)\b", "pr creator"),
    (r"\b(?:manage|persist|save)\b.{0,40}\bmemory\b", "memory"),
    (r"\b(?:set up|configure|setup)\b.{0,32}\baccount\b", "account setup"),
    (r"\b(?:spend|spending|expenses)\b", "costs"),
    (
        r"\b(?:second login factor|2fa|two.factor|authenticator codes)\b",
        "two factor authentication",
    ),
    (r"\b(?:command line|terminal)\b", "cli"),
    (r"\b(?:speech to text|transcribe|speaker labels|diarization)\b", "transcription"),
    (r"\b(?:incoming email|incoming mail)\b", "inbox"),
    (r"\b(?:root cause|software defect)\b", "diagnosing bugs debug"),
    (r"\b(?:split|break)\b.{0,64}\btickets\b", "tickets"),
    (r"\b(?:query|search|read)\b.{0,48}\blogs\b", "query"),
    (r"\b(?:push|send|ingest)\b.{0,36}\blogs\b", "ingestion"),
    (r"\b(?:cut|reduce|lower)\b.{0,35}\b(?:bill|costs?|spend)\b", "cost optimization"),
    (r"\b(?:troubleshoot|crashing|failing pods)\b", "troubleshooting"),
    (r"\b(?:positive and negative|sentiment)\b", "sentiment analysis textanalytics"),
    (r"\b(?:new|fresh)\s+(?:app|application|project)\b", "create integration"),
    (r"\b(?:speed up|optimize)\b.{0,40}\bqueries\b", "query optimization"),
    (r"\b(?:request|ask for)\s+(?:a\s+)?(?:code\s+)?review", "requesting review"),
    (r"\b(?:reply to (?:everyone|all))\b", "reply all"),
    (r"\b(?:write|draft)\b.{0,32}\bplan\b", "writing plans"),
]


def cues(task):
    return list(
        dict.fromkeys(
            word
            for pattern, phrase in PHRASES
            if re.search(pattern, task, re.I)
            for word in phrase.split()
        )
    )


class Index:
    """Index both sides once. Identical summaries get the same vector on both sides."""

    def __init__(self, packages, ai):
        packages = list(packages)
        self.texts = list(dict.fromkeys(summary(p) for p in packages))
        names = {normalized(p.name) for p in packages}
        self.vocabulary = set().union(*(terms(name) for name in names))
        self.families = Counter(n.split()[0] for n in names if " " in n)
        self.phrases = phrase_index(self.texts)
        self.ids = {t: i for i, t in enumerate(self.texts)}
        self.words = [terms(t) for t in self.texts]
        self.leads = [content(terms(t[:210])) for t in self.texts]
        self.lead_freq = Counter(w for words in self.leads for w in words)
        self.freq = Counter(w for group in self.words for w in group)
        self.reranked = False
        self.reranker_failed = False
        self.vectors = None
        self.warning = ""
        if ai and self.texts:
            try:
                self.vectors = self.encode(self.texts)
            except Exception:
                self.warning = "Semantic model unavailable. Using keyword matches."

    def encode(self, texts):
        return embed(texts)

    def score_pairs(self, task, texts):
        return rerank(task, texts)

    def id(self, pkg):
        return self.ids[summary(pkg)]

    def rank(self, items, task):
        if not items or not task.strip():
            return []
        if clarify(items, task):
            return []
        raw = normalized(task)
        workbook = workbook_intent(raw)
        editor = office_editor(raw)
        literal = set(raw.split())
        # In a visual brief a lighthouse can be scenery, not the web auditing tool.
        topic_query = raw
        if (
            "lighthouse" in literal
            and literal
            & {
                "illustration",
                "illustrate",
                "paint",
                "draw",
                "sketch",
                "portrait",
                "picture",
                "watercolor",
                "watercolour",
                "photo",
            }
            and not literal
            & {"audit", "performance", "vitals", "website", "score", "pagespeed"}
        ):
            topic_query = re.sub(r"\blighthouse\b", "", raw)
        topics = topic_matches(topic_query, self.phrases)
        extra = concepts(raw, self.vocabulary)
        direction = speech_direction(raw)
        if (
            "cloudflare" in literal
            and re.search(r"[\w.+-]+@[\w.-]+\.[a-z]{2,}", task, re.I)
            and literal & {"messages", "forward", "receive", "inbound", "sent"}
        ):
            extra.update({"cloudflare", "email", "service"} & self.vocabulary)
        if direction and (
            "transcription" not in self.vocabulary or direction == "text to speech"
        ):
            extra.update(terms(direction) & self.vocabulary)
        hints = set(cues(task)) | extra
        if (
            literal & {"paint", "illustrate", "sketch", "draw"}
            and literal
            & {
                "illustration",
                "picture",
                "watercolor",
                "watercolour",
                "portrait",
                "painting",
                "photo",
                "image",
            }
            and not literal & {"diagram", "chart", "graph", "audit", "performance"}
        ):
            hints.add("imagegen")
        if "postmortem" in extra:
            hints.discard("debugging")
        if "database" in literal and "latency" in literal:
            hints.discard("performance")
        if "upgrading" in hints:
            hints.difference_update({"migrate", "migration"})
        if "oncall" in hints:
            hints.difference_update({"call", "summary"})
        if "migrate" in hints:
            hints.difference_update({"otp", "send", "verification"})
        # Strip conversational lead-ins only for retrieval. The cross-encoder
        # still sees the complete request, including qualifiers and negation.
        short = (
            re.sub(
                r"^(?:please\s+)?(?:(?:can|could|would|will) (?:we|you|i)|how (?:do|can|should) (?:we|i)|i (?:need|want) to)\s+",
                "",
                task.strip(),
                flags=re.I,
            )
            or task
        )
        query = " ".join([*sorted(hints), enrich(short)])
        if workbook == "file" and self.vocabulary & {"spreadsheet", "spreadsheets"}:
            query += " spreadsheet file"
        if workbook == "live" and "excel" in self.vocabulary:
            query += " active workbook live control"
        tokens = terms(query)
        requested = languages(task)
        action = intent(task) or intent(query)
        weights = {
            w: 1 + log((1 + len(self.texts)) / (1 + self.freq[w])) for w in sorted(tokens)
        }
        total = max(sum(weights.values()), 1)
        vector = self.encode([query])[0] if self.vectors is not None and tokens else None
        matches = []
        questions = task.rstrip().endswith("?") or short != task.strip()
        keywords = content(terms(task)) if questions else set()
        rare = {w for w in keywords if 0 < self.lead_freq[w] <= max(2, len(self.leads) * 0.04)}
        focus = focused_query(task) if questions else task
        # A shortened question can lose details. Reserve the extra lookup for
        # weak retrieval and keep the original prompt for the cross-encoder.
        indexed = {key: self.id(pkg) for key, pkg in items.items()}
        similarities = {}
        if vector is not None:
            similarities = {i: float(self.vectors[i] @ vector) for i in set(indexed.values())}
            if focus not in (task, query) and max(similarities.values()) < 0.32:
                second = self.encode([focus])[0]
                for i, base in similarities.items():
                    alt = float(self.vectors[i] @ second)
                    similarities[i] += 0.60 * max(0.0, alt - base)
        preferred = set()
        titles = {key: normalized(pkg.name) for key, pkg in items.items()}
        named_families = {
            name.split()[0]
            for name in titles.values()
            if " " in name and title_match(name, raw)
        }
        for key, p in items.items():
            idx = indexed[key]
            shared = tokens & self.words[idx]
            lexical = sum(weights[t] for t in sorted(shared)) / total
            title = titles[key]
            title_words = terms(title)
            hits = title_words & tokens
            coverage = len(hits) / max(1, len(title_words))
            if len(title_words) > 1 and len(hits) == 1:
                coverage *= 0.45
            explicit = title_match(title, raw) and (len(title_words) > 1 or len(title) > 2)
            if questions and title in VERB_TITLES:
                explicit = False
                coverage *= 0.12
            template = profile(p)
            adjustment = (
                template_adjustment(raw, template)
                if template
                else family_adjustment(
                    raw, title, str(p.meta.get("description", "")), self.families[title]
                )
            )
            if title in named_families:
                adjustment = 0
            if workbook == "live" and template and "template" not in literal:
                adjustment = -0.2
            adjustment += workbook_adjustment(workbook, title)
            if editor and title == editor:
                adjustment += 0.26
            if explicit and " " in title and not (title_words < extra):
                # Prefer a named product unless a more specific intent is present.
                adjustment += 0.085
            if adjustment > 0:
                preferred.add(key)
            if self.families[title] >= 2 and raw != title:
                explicit = False
                coverage *= 0.12
            direct = (
                task.strip().lower().strip("$") == p.name.strip().lower()
                or "$" + p.name.lower() in task.lower().split()
            )
            if path_only(p) and not (
                direct or explicit or (title_words and title_words <= tokens)
            ):
                continue
            # Only count inflections not already rewarded by lexical overlap.
            evidence = (rare & self.leads[idx]) - content(shared) if rare else set()
            if evidence and not (evidence & content(title_words) or len(evidence) > 1):
                evidence.clear()
            topic = supported_topic(topics.get(idx), title_words, literal, shared)
            specific = hints & title_words
            # Require a complete, distinctive title stem for implicit intent.
            anchored = bool(title_words) and title_words <= extra
            if title.endswith(" local") and len(title_words) == 1 and title_words <= literal:
                # Local tool wrappers may add "-local" to the tool's actual name.
                if len(next(iter(title_words))) >= 6:
                    specific = specific | title_words
                    anchored = True

            cosine = similarities.get(idx, 0.0)
            if (
                vector is not None
                and not (direct or explicit or anchored or specific or topic or adjustment > 0)
                and not evidence
                and cosine < 0.21
                and not hits
            ):
                continue
            if (
                vector is None
                and questions
                and not (direct or explicit or anchored or specific or topic or adjustment > 0)
                and shared
                and shared <= VERB_TITLES
                and len(tokens - shared) > 0
            ):
                continue
            role = primary(p)
            aligned = action and role == action
            if not (
                direct
                or explicit
                or anchored
                or adjustment > 0
                or (topic and (shared or cosine >= 0.14 or " " in topic))
                or (evidence and cosine >= 0.235)
                or cosine >= (0.32 if questions else 0.35)
                or (aligned and cosine >= 0.35)
                or shared
                and (cosine >= 0.24 or lexical >= 0.28 or coverage >= 0.5)
                or (vector is None and aligned and len(shared) >= 2)
            ):
                continue
            if (
                vector is not None
                and not (direct or explicit or anchored or specific or topic or adjustment > 0)
                and not evidence
                and cosine < 0.26
                and len(shared) <= 1
            ):
                continue
            score = 0.66 * cosine + 0.26 * lexical if vector is not None else 0.70 * lexical
            score += 0.115 * coverage + 0.024 * min(max(len(shared) - 1, 0), 3)
            if evidence:
                score += 0.035 * min(len(evidence), 3)
                if evidence & content(title_words):
                    score += 0.025
            if topic:
                score += 0.24
                if title_match(topic, title):
                    score += 0.12 if topic != title else 0.25
                if title_words & literal:
                    score += 0.075
            if direction and title == direction:
                score += 0.46
            elif (
                direction
                and not title_match(direction, title)
                and ("text to speech" in title or "speech to text" in title)
            ):
                score -= 0.32
            if len(title_words) == 1 and title_words == hints:
                score += 0.13
            if extra & title_words:
                score += 0.095
            # Avoid favoring platform-specific SDK variants without a platform request.
            if (
                "sdk" in hits
                and title_words & PLATFORMS
                and not title_words & PLATFORMS & literal
            ):
                score -= 0.17
            score += adjustment
            if anchored:
                score += 0.18
                # Shared words alone must not give the parent product the same
                # intent bonus as a complete specialist phrase.
                if len(title_words) >= 2 and title_words == extra and len(extra) >= 3:
                    score += 0.14
            if specific:
                score += min(0.25, 0.135 * len(specific))
                if (title_words & literal) - hints:
                    score += 0.075
            # Registry names often begin with a product family. The noun
            # immediately before registry identifies the type being registered.
            if "registry" in hints and title.endswith(" registry"):
                score += 0.14 if title.split()[-2] in literal else -0.10
            if len(hits) > 1:
                score += 0.035 * min(3, len(hits) - 1)
            if "skill" in literal and "skill" in title.split():
                score += 0.09
            if aligned:
                score += 0.075
            elif action in ("create", "install", "review") and role in (
                "create",
                "install",
                "review",
            ):
                score -= 0.055
            if explicit:
                score += 0.15 if len(title_words) > 1 else 0.08

            if requested and (supported := languages(p.name)):
                score += 0.10 if requested & supported else -0.14
            matches.append(
                dict(
                    folder=key,
                    priority=(direct, score),
                    semantic=round(cosine, 3) if vector is not None else None,
                    relevance=None,
                    action=action if aligned else None,
                    concepts=sorted(specific | ({topic} if topic else set())),
                    terms=sorted(shared)[:10],
                )
            )

        def order(m):
            direct, score = m["priority"]
            return not direct, -score, m["folder"]

        matches.sort(key=order)
        if matches and vector is not None and not self.reranker_failed:
            # Deduplicate before reranking so identical installed copies do
            # not consume all slots. Keep the full list for dependency resolution.
            chosen = list(dict.fromkeys(self.id(items[m["folder"]]) for m in matches))[:8]
            try:
                scores = self.score_pairs(task, [self.texts[i] for i in chosen])
                relevance = dict(zip(chosen, scores, strict=True))
                self.reranked = True
            except Exception:
                self.warning = "Reranker unavailable. Using MiniLM embeddings."
                self.reranker_failed = True
            else:
                for m in matches:
                    direct, base = m["priority"]
                    rel = relevance.get(self.id(items[m["folder"]]))
                    if rel is not None:
                        m["relevance"] = round(float(rel), 3)
                    strength = 0.34 if questions else 0.22
                    m["priority"] = (direct, (1 - strength) * base + strength * float(rel or 0))
                # Drop a weak lexical coincidence only when both models agree.
                # Never suppress an explicitly requested skill or a title match.
                matches = [
                    m
                    for m in matches
                    if m["priority"][0]
                    or m["semantic"] >= 0.30
                    or m["relevance"] is None
                    or m["relevance"] >= 0.04
                    or m["concepts"]
                    or m["folder"] in preferred
                    or title_match(normalized(items[m["folder"]].name), raw)
                ]
                matches.sort(key=order)
        for match in matches:
            direct, score = match.pop("priority")
            match["score"] = 1.0 if direct else round(min(0.99, max(0, score)), 3)
        if not matches:
            return []
        # Preserve independently resolved relative dependencies. Group only exact
        # package copies without parent-relative links in the indexed Markdown.
        selected = []
        seen = {}
        cutoff = min(matches[0]["score"] * 0.48, 0.36)
        for match in matches:
            if match["score"] < cutoff:
                break
            pkg = items[match["folder"]]
            identity = (pkg.name, pkg.hash)
            if identity in seen:
                seen[identity].setdefault("copies", []).append(match["folder"])
                continue
            if len(selected) >= 6:
                continue
            selected.append(match)
            if pkg.files and pkg.hash and not any("../" in body for body in pkg.docs.values()):
                seen[identity] = match
        return selected
