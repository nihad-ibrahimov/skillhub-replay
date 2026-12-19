"""Offline skill retrieval. No prompts, file names or embeddings leave this process."""

import re
from collections import Counter
from functools import lru_cache
from math import log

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


def model_files(download=False, *, multi=False):
    files, base, prefix = (
        (MULTI_FILES, MULTI_BASE, "multi-") if multi else (FILES, BASE, "semantic-")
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
def encoder(multi=False):
    import onnxruntime as ort
    from tokenizers import Tokenizer

    vocab, weights = model_files(multi=multi)
    tok = Tokenizer.from_file(str(vocab))
    tok.enable_truncation(max_length=144)
    tok.enable_padding(pad_id=1 if multi else 0, pad_token="<pad>" if multi else "[PAD]")
    ort.disable_telemetry_events()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(weights), opts, providers=["CPUExecutionProvider"])
    return tok, session


def embed(sentences, *, multi=False):
    import numpy as np

    tok, session = encoder(multi)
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
    words = re.findall(r"\w+", task.lower())
    translations = [v for w in words for k, v in ALIASES.items() if w.startswith(k) and w != v]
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
        "eğit": "training",
        "sürüm": "version",
        "dönüştür": "convert",
        "veri": "data",
    }
)
TURKISH = re.compile(r"[çğıöşü]|\b(?:için|bir|ve|ile|yeni|kur|yaz|ekle|yap)\b", re.I)


def normalized(value):
    return " ".join(re.findall(r"[^\W_]+", value.casefold().replace("i\u0307", "i")))


def intent(value):
    return next((ACTIONS[w] for w in normalized(value).split() if w in ACTIONS), None)


def enrich(task):
    # Preserve original text for the multilingual encoder.
    parts = [expand(task)]
    if TURKISH.search(task):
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
        self.families = Counter(n.split()[0] for n in names if " " in n)
        self.ids = {t: i for i, t in enumerate(self.texts)}
        self.words = [terms(t) for t in self.texts]
        self.freq = Counter(w for group in self.words for w in group)
        self.short_vectors = None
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

    def rank(self, items, task):
        if not items or not task.strip():
            return []
        query = enrich(task)
        tokens = terms(query)
        raw = normalized(task)
        turkish = bool(TURKISH.search(task))
        action = intent(task) or intent(query)
        weight = {
            t: 1 + log((1 + len(self.texts)) / (1 + self.freq[t])) for t in sorted(tokens)
        }
        total = max(sum(weight.values()), 1)
        vector = embed([query])[0] if self.vectors is not None and tokens else None
        multilingual = self.multilingual(task) if vector is not None else None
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
            role = primary(p)
            aligned = action and role == action
            if not (
                direct
                or explicit
                or (vector is None and aligned and len(shared) >= 2)
                or cosine >= 0.42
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
            if direct:
                score = 1.0
            matches.append(
                dict(
                    folder=key,
                    score=1.0 if direct else round(min(0.99, score), 3),
                    semantic=round(cosine, 3) if vector is not None else None,
                    multilingual=round(multi, 3) if multi is not None else None,
                    action=action if aligned else None,
                    terms=sorted(shared)[:10],
                )
            )
        matches.sort(key=lambda m: (-m["score"], m["folder"]))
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
