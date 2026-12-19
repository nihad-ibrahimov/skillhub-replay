"""Offline skill retrieval. No prompts, file names or embeddings leave this process."""

import re
from collections import Counter
from functools import lru_cache
from math import log

from . import operations
from . import turkish as tr
from .conflicts import MODELS
from .inventory import Problem, digest

REV = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
BASE = f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{REV}/"
FILES = {
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "onnx/model_quint8_avx2.onnx": "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
}


MULTI_REV = "2c4055b12046f11709e9df2c122e59ffbdc2f900"
MULTI_BASE = (
    f"https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2/resolve/{MULTI_REV}/"
)
MULTI_FILES = {
    "tokenizer.json": "b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441",
    "onnx/model_quantized.onnx": "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc",
}


E5_REV = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"
E5_BASE = f"https://huggingface.co/Xenova/multilingual-e5-small/resolve/{E5_REV}/"
E5_FILES = {
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
    "onnx/model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
}


def model_files(download=False, *, multi=False, e5=False):
    files, base, prefix = (
        (MULTI_FILES, MULTI_BASE, "multi-") if multi else (FILES, BASE, "semantic-")
    )
    if e5:
        files, base, prefix = E5_FILES, E5_BASE, "e5-"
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


@lru_cache(maxsize=3)
def encoder(multi=False, e5=False):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    vocab, weights = model_files(multi=multi, e5=e5)
    tok = Tokenizer.from_file(str(vocab))
    tok.enable_truncation(max_length=144)
    tok.enable_padding(
        pad_id=1 if multi or e5 else 0, pad_token="<pad>" if multi or e5 else "[PAD]"
    )
    ort.disable_telemetry_events()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(weights), opts, providers=["CPUExecutionProvider"])
    return tok, session


def embed(sentences, *, multi=False, e5=False):
    import numpy as np

    tok, session = encoder(multi, e5)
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
ALIASES = {
    "erişilebilirlik": "accessibility wcag",
    "performans": "performance",
    "hızlandır": "performance",
    "sunum": "presentation slides",
    "slayt": "slides",
    "belge": "document",
    "sayfa": "page",
    "site": "website",
    "tablo": "spreadsheet",
    "resim": "image",
    "görsel": "image",
    "test": "test",
    "tasarla": "design",
    "yayınla": "deploy publish",
    "yükle": "upload",
    "rapor": "report",
    "özet": "summary",
    "fotoğraf": "photo",
    "araştır": "research",
    "arayüz": "frontend",
    "tasarım": "design",
    "çiz": "draw",
    "oluştur": "create",
    "düzelt": "fix",
    "hazırla": "prepare",
    "hata": "debug",
    "hız": "speed",
    "arama": "search",
    "sıralama": "ranking",
    "veritabanı": "database",
    "modül": "module",
    "sağlayıcı": "provider",
    "dokümantasyon": "documentation",
    "uyarı": "warning",
    "gezinme": "navigation",
    "simülatör": "simulator",
    "oturum": "authentication login",
    "sunucusuz": "serverless",
    "fonksiyon": "function",
    "depolama": "storage",
    "uzaktan": "remote",
    "makale": "article paper",
    "geçit": "gateway",
    "sürücü": "driver",
    "adaptör": "adapter",
    "yapılandırma": "configuration",
    "taşı": "migrate",
    "kod": "code",
    "tarayıcı": "browser",
    "grafik": "chart",
}


def expand(task):
    words = re.findall(r"\w+", tr.fold(task))
    translations = []
    if tr.is_turkish(task):
        for word in words:
            match = next((k for k in ROOTS if word.startswith(k)), None)
            if match and word != ROOTS[match]:
                translations.append(ROOTS[match])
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


def summary(pkg):
    desc = str(pkg.meta.get("description", "")).strip()[:620]
    if not desc:
        desc = " ".join(pkg.docs.get("SKILL.md", "").splitlines()[pkg.start :])[:360]
    return pkg.name[:100].replace("-", " ") + ". " + desc


# Action families are shared by queries and candidate names. An occurrence far
# down in a description need not represent the primary operation of the skill.
FAMILIES = {
    "create": "author authoring write writer writing create creates creating creator build builder generate generator",
    "review": "review reviewable reviewer review audit inspect check evaluate incele denetle",
    "install": "install installer installation installs setup configure kur yükle",
    "edit": "edit editing modify update updates upgrade change revise organize düzenle değiştir güncelle",
    "test": "test tests testing debug debugging diagnose troubleshoot",
    "export": "export render rendering output",
    "preview": "preview previews",
    "draw": "draw paint illustrate illustration imagegen çiz",
}
ACTIONS = {word: group for group, words in FAMILIES.items() for word in words.split()}
ALIASES.update(
    {
        "beceri": "skill",
        "talimat": "instructions",
        "yönerge": "instructions",
        "incele": "review",
        "denetle": "audit",
        "değişiklik": "changes",
        "düzenle": "edit",
        "değiştir": "modify",
        "güncelle": "update",
        "yükselt": "upgrade",
        "yaz": "write",
        "yeni": "new",
        "kurulum": "setup",
        "paketle": "package repository",
        "dosya": "file",
        "sınav": "quiz",
        "soru": "questions",
        "yorum": "comments",
        "evcil": "pet",
        "çevir": "convert",
        "altyazı": "captions",
        "önizleme": "preview",
        "harita": "maps",
        "dışa": "export",
        "depo": "repository",
        "sadeleştir": "simplify",
        "bileşen": "component",
        "kaynak": "source",
        "çalıştır": "run",
        "kullanıcı": "user",
        "erişim": "access",
        "güvenlik": "security",
        "uygulama": "application",
        "geliştir": "develop",
        "ölç": "measure",
        "dağıtım": "deployment",
        "işlem": "operation",
        "işlemci": "cpu",
        "bağlantı": "connection",
        "havuz": "pool",
        "paketler": "packages",
        "paketi": "package",
        "sorgu": "query",
        "yavaş": "slow",
        "şema": "schema",
        "yol": "path",
        "satır": "line",
        "kapsama": "coverage",
        "ortam": "environment",
        "izole": "isolated sandbox",
        "rakip": "competitor",
        "karşılaştır": "compare",
        "araştırma": "research",
        "müşteri": "customer",
        "ziyaretçi": "visitor",
        "görüşme": "interview",
        "pazarlama": "marketing",
        "içerik": "content",
        "planı": "plan",
        "strateji": "strategy",
        "iyileştir": "improve",
        "yazı": "text",
        "metin": "text",
        "metn": "text",
        "bayrak": "flag",
        "yardım": "help",
        "araç": "tool",
        "belgeler": "documentation",
        "tanıtım": "promotional",
        "video": "video",
        "istek": "request",
        "cevapla": "reply",
        "aktar": "convert",
        "hücre": "cell",
        "kayıt": "record",
        "sayı": "number",
        "durum": "status",
        "haftalık": "weekly",
        "görev": "task",
        "izle": "monitor",
        "sıfırdan": "new",
        "geliştirme": "development",
        "danış": "consult",
        "açıklama": "description",
        "entegrasyon": "integration",
        "geçmek": "migrate",
        "asistan": "agent assistant",
        "doğrulama": "verification",
        "mağaza": "app store",
        "kullanım": "usage",
        "gönder": "send submit",
        "takım": "team",
        "eğit": "training",
        "sürüm": "version",
        "dönüştür": "convert",
        "veri": "data",
    }
)
ROOTS = {tr.fold(k): v for k, v in sorted(ALIASES.items(), key=lambda x: -len(x[0]))}


def normalized(value):
    return " ".join(re.findall(r"[^\W_]+", value.casefold().replace("i\u0307", "i")))


def intent(value):
    return next((ACTIONS[w] for w in normalized(value).split() if w in ACTIONS), None)


def enrich(task):
    # Preserve original text for the multilingual encoder.
    parts = [expand(task)]
    if tr.is_turkish(task):
        for pattern, phrase in [
            (
                r"\b(?:web sitesi\w*|arayüz\w*)\b.*\b(?:tasarla|oluştur|hazırla)",
                "build new frontend website",
            ),
            (
                r"\b(?:skill\w*|beceri\w*)\b.*\b(?:yaz|oluştur|hazırla)",
                "create skill instructions",
            ),
            (r"\bgerçek zaman", "realtime"),
            (r"\bveri küme", "dataset"),
            (r"\byapay zeka", "AI"),
            (r"\bçekme iste", "pull request"),
            (r"\barama motor\w*", "search engine optimization"),
            (r"\b(?:git\s+)?(?:dal|dallar)\b.*\baç", "create git branch"),
            (r"\b(?:sına\w*|alıştırma\w*)\b.*\bsoru\w*", "practice quiz questions"),
            (
                r"\b(?:tekrar|çalışma)\b.*\b(?:hafta\w*|planla|takvim\w*)",
                "study revision schedule",
            ),
        ]:
            if re.search(pattern, task, re.I):
                parts.insert(0, phrase)
    for pattern, phrase in [
        (
            r"\b(?:reusable|agent|assistant|codex)\b.*\b(?:instructions|workflow|capability)\b",
            "skill instructions",
        ),
        (r"\b(?:author|authoring)\b", "create write"),
        (r"\b(?:quiz|self assessment|flashcards)\b", "generate practice questions"),
        (r"\b(?:reply to|respond to)\b.{0,45}\bfeedback\b", "reply comments"),
        (r"\b(?:new|create|write|author|build)\b.{0,70}\bskills?\b", "create skill"),
        (r"\b(?:beceri\w*|skill\w*)\b.*\bkur\b", "install skill"),
        (r"\b(?:paint|draw|illustrat\w*|çiz)\b", "generate image illustration"),
        (r"\b(?:ekran okuyucu|screen reader)\b", "accessibility"),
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


class Index:
    """Index both sides once. Identical summaries get the same vector on both sides."""

    def __init__(self, packages, ai):
        packages = list(packages)
        self.texts = list(dict.fromkeys(summary(p) for p in packages))
        names = {normalized(p.name) for p in packages}
        self.vocabulary = set().union(*(terms(name) for name in names))
        self.families = Counter(n.split()[0] for n in names if " " in n)
        self.ids = {t: i for i, t in enumerate(self.texts)}
        self.words = [terms(t) for t in self.texts]
        self.freq = Counter(w for group in self.words for w in group)
        self.translation = None
        self.translation_failed = False
        self.short_vectors = None
        self.retrieval_vectors = None
        self.retrieval_failed = False
        self.multilingual_failed = False
        self.vectors = None
        self.warning = ""
        if ai and self.texts:
            try:
                self.vectors = embed(self.texts)
            except Exception:
                self.warning = "Semantic model unavailable. Using keyword matches."

    def id(self, pkg):
        return self.ids[summary(pkg)]

    def multilingual(self, task):
        """Load the second encoder only for task search, not duplicate scans."""
        if self.vectors is None or self.multilingual_failed:
            return None
        try:
            if self.short_vectors is None:
                self.short_vectors = embed([t[:240] for t in self.texts], multi=True)
            return self.short_vectors @ embed([task], multi=True)[0]
        except Exception:
            self.multilingual_failed = True
            self.warning = "Multilingual model unavailable. Using English embeddings."
            return None

    def retrieval(self, task):
        """E5 learns asymmetric query/passage representations. Its absolute
        similarities are tightly clustered, so also compare the catalog median."""
        if self.vectors is None or self.retrieval_failed:
            return None
        try:
            import numpy as np

            if self.retrieval_vectors is None:
                self.retrieval_vectors = embed(
                    ["passage: " + t[:340] for t in self.texts], e5=True
                )
            sim = self.retrieval_vectors @ embed(["query: " + task], e5=True)[0]
            return sim, float(np.median(sim)), float(sim.max())
        except Exception:
            self.retrieval_failed = True
            self.warning = self.warning or "E5 unavailable. Using MiniLM retrieval."
            return None

    def rank(self, items, task):
        if not items or not task.strip():
            return []
        extra = operations.cues(tr.fold(task).replace("-", " "))
        concepts = list(dict.fromkeys(tr.concepts(task) + extra))
        action_terms = operations.canonical(extra)
        turkish = tr.is_turkish(task)
        products = tr.products(task, self.vocabulary) if turkish else []
        query = " ".join([*products, *concepts, enrich(task)])
        translated = ""
        if self.vectors is not None and turkish and not self.translation_failed:
            try:
                if not self.translation or self.translation[0] != task:
                    self.translation = (task, tr.translate(tr.translation_input(task)))
                translated = self.translation[1]
            except Exception:
                self.translation_failed = True
                self.warning = "Turkish translation unavailable. Using local retrieval."
        tokens = terms(query)
        translated_terms = terms(translated) - tokens
        # Avoid giving a generic hallucinated term the same vote as user text.
        translated_terms -= {
            "following",
            "available",
            "currently",
            "then",
            "please",
            "get",
            "would",
            "like",
            "file",
            "there",
            "up",
            "out",
            "set",
        }
        # Only use translated words found in this catalog. Retain the original names.
        tokens.update(translated_terms & self.freq.keys())
        raw = normalized(task)
        requested = languages(task)
        action = intent(task) or intent(query)
        weight = {
            t: 1 + log((1 + len(self.texts)) / (1 + self.freq[t])) for t in sorted(tokens)
        }
        for token in translated_terms & weight.keys():
            weight[token] *= 0.6
        total = max(sum(weight.values()), 1)
        vector = english = focus_scores = None
        if self.vectors is not None and tokens:
            # A short English paraphrase lets the encoder compare the requested
            # operation to long SDK summaries without losing literal product names.
            focus = list(
                dict.fromkeys(
                    [
                        *products,
                        *concepts,
                        *[
                            w
                            for w in normalized(task).split()
                            if w in self.vocabulary and w not in STOP
                        ],
                    ]
                )
            )
            focused = turkish and bool(concepts) and len(focus) >= 2
            embeddings = embed([query, " ".join(focus)] if focused else [query])
            vector = embeddings[0]
            if focused:
                focus_scores = self.vectors @ embeddings[1]
            if translated:
                english = self.vectors @ embed([translated])[0]
        multilingual = self.multilingual(task) if vector is not None else None
        retrieval = self.retrieval(task) if multilingual is not None else None
        matches = []
        for key, p in items.items():
            idx = self.id(p)
            shared = tokens & self.words[idx]
            lexical = sum(weight[t] for t in sorted(shared)) / total
            title = normalized(p.name)
            title_words = terms(title)
            hits = title_words & tokens
            coverage = len(hits) / max(1, len(title_words))
            # Title coverage alone can favor a generic tool over a specific phrase.
            if len(title_words) > 1 and len(hits) == 1:
                coverage *= 0.45
            explicit = title_match(title, raw) and (len(title_words) > 1 or len(title) > 2)
            # Mentioning a product shared by several tools is weak evidence for its overview.
            if self.families[title] >= 2 and raw != title:
                explicit = False
                coverage *= 0.12
            direct = (
                task.strip().lower().strip("$") == p.name.strip().lower()
                or "$" + p.name.lower() in task.lower().split()
            )
            cosine = float(self.vectors[idx] @ vector) if vector is not None else 0
            multi = float(multilingual[idx]) if multilingual is not None else None
            semantic = cosine
            if multi is not None:
                alpha = 0.67 if turkish else 0.23
                semantic = (1 - alpha) * cosine + alpha * multi
                if turkish and cosine > multi and shared:
                    semantic = 0.65 * cosine + 0.35 * multi
            if english is not None:
                # A local translation can distort names. Prefer direct evidence when
                # the translation disagrees with strong original-language evidence.
                translated_score = float(english[idx])
                weight_tr = 0.27 if translated_score >= semantic else 0.10
                semantic = (1 - weight_tr) * semantic + weight_tr * translated_score
            if focus_scores is not None:
                semantic += 0.25 * max(0, float(focus_scores[idx]) - semantic)
            # Require both strong absolute evidence and separation before E5
            # alone can admit a candidate missed by the original encoders.
            rescued = False
            relative = 0.0
            if retrieval is not None:
                sims, median, peak = retrieval
                sim = float(sims[idx])
                relative = max(-0.10, 1.25 * (sim - peak))
                rescued = (
                    sim >= 0.805
                    and sim - median >= 0.055
                    and peak - sim < 0.012
                    and (shared or sim >= 0.83 or cosine > 0.22)
                )
            # "How long" or "how many" shared with a description provides
            # little evidence without either topical or semantic overlap.
            if (
                not turkish
                and not rescued
                and not (shared - {"how", "long", "many", "much", "often"})
                and not direct
                and not explicit
                and vector is not None
                and cosine < 0.25
                and semantic < 0.35
            ):
                continue
            role = primary(p)
            aligned = action and role == action
            if not (
                direct
                or rescued
                or explicit
                or (vector is None and aligned and len(shared) >= 2)
                or cosine >= 0.42
                or (english is not None and english[idx] >= 0.48 and shared)
                or aligned
                and cosine >= 0.35
                or multi is not None
                and multi >= 0.46
                or shared
                and (semantic >= 0.24 or lexical >= 0.28 or coverage >= 0.5)
            ):
                continue
            score = 0.66 * semantic + 0.26 * lexical if vector is not None else 0.70 * lexical
            score += 0.115 * coverage
            if turkish and products and title_words.intersection(products):
                score += 0.05
            specific = set(concepts) & (shared | title_words)
            if specific:
                score += min(0.17, 0.042 * len(specific) + 0.045 * len(specific & title_words))
            if self.families[title] and concepts and raw != title:
                score -= 0.08
            if len(shared) > 1:
                score += min(len(shared) - 1, 3) * 0.024
            if "skill" in query.lower().split() and "skill" in title.split():
                score += 0.09
            if aligned:
                score += 0.075
            elif (
                action
                and role
                and action in ("create", "install", "review")
                and role in ("create", "install", "review")
            ):
                score -= 0.055
            if explicit:
                score += 0.15 if len(title_words) > 1 else 0.08
            if requested and (supported := languages(p.name)):
                score += 0.10 if requested & supported else -0.14
            score += relative
            if action_terms:
                title_hits = action_terms & operations.canonical(title_words)
                score += min(0.15, 0.075 * len(title_hits))
                if title_hits and (title_words & terms(task)) - set(concepts):
                    score += 0.095
            # An isolated weak association should not force a suggestion.
            if (
                retrieval is not None
                and not direct
                and not explicit
                and not specific
                and score < 0.18
                and sim < 0.78
            ):
                continue
            if direct:
                score = 1.0
            elif (
                len(shared) == 1
                and semantic < 0.26
                and not explicit
                and not specific
                and not rescued
                and vector is not None
            ):
                continue
            matches.append(
                dict(
                    folder=key,
                    priority=(direct, score),
                    retrieval=round(float(retrieval[0][idx]), 3)
                    if retrieval is not None
                    else None,
                    score=1.0 if direct else round(max(0, min(0.99, score)), 3),
                    semantic=round(cosine, 3) if vector is not None else None,
                    multilingual=round(multi, 3) if multi is not None else None,
                    action=action if aligned else None,
                    concepts=sorted(specific),
                    translated_similarity=round(float(english[idx]), 3)
                    if english is not None
                    else None,
                    terms=sorted(shared)[:10],
                )
            )
        # Multiple strong candidates can saturate the display score. Preserve
        # their unrounded ordering and always honor explicit skill references.
        matches.sort(key=lambda m: (not m["priority"][0], -m["priority"][1], m["folder"]))
        for match in matches:
            del match["priority"]
        if not matches:
            return []
        # Preserve independently resolved relative dependencies. Group only exact
        # package copies without parent-relative links in the indexed Markdown.
        selected = []
        seen = {}
        cutoff = min(matches[0]["score"] * 0.65, 0.43)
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
