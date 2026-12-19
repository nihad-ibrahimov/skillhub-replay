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


def model_files(download=False):
    paths = []
    for name, expected in FILES.items():
        path = MODELS / ("semantic-" + name.split("/")[-1])
        if download and not path.exists():
            from urllib.request import urlopen

            with urlopen(BASE + name, timeout=90) as response:
                data = response.read(32_000_000)
            if digest(data) != expected:
                raise Problem("Semantic model download checksum mismatch")
            MODELS.mkdir(exist_ok=True)
            with path.open("xb") as f:
                f.write(data)
        if not path.exists() or digest(path.read_bytes()) != expected:
            raise Problem("Missing or damaged semantic model")
        paths.append(path)
    return paths


@lru_cache(maxsize=1)
def encoder():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    vocab, weights = model_files()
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
    "veritabanı": "database",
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


class Index:
    """Index both sides once. Identical summaries get the same vector on both sides."""

    def __init__(self, packages, ai):
        self.texts = list(dict.fromkeys(summary(p) for p in packages))
        self.ids = {t: i for i, t in enumerate(self.texts)}
        self.words = [terms(t) for t in self.texts]
        self.freq = Counter(w for group in self.words for w in group)
        self.vectors = None
        self.warning = ""
        if ai and self.texts:
            try:
                self.vectors = embed(self.texts)
            except Exception:
                self.warning = "Semantic model unavailable. Using keyword matches."

    def id(self, pkg):
        return self.ids[summary(pkg)]

    def rank(self, items, task):
        query = expand(task)
        tokens = terms(query)
        weight = {
            t: 1 + log((1 + len(self.texts)) / (1 + self.freq[t])) for t in sorted(tokens)
        }
        vector = None
        if self.vectors is not None and tokens:
            vector = embed([query])[0]
        matches = []
        for key, p in items.items():
            idx = self.id(p)
            shared = tokens & self.words[idx]
            lexical = sum(weight[t] for t in sorted(shared)) / max(sum(weight.values()), 1)
            similarity = float(self.vectors[idx] @ vector) if vector is not None else 0
            name = p.name.lower().strip()
            explicit = name in tokens or (len(name) > 3 and name in query.lower().split())
            if (
                not explicit
                and similarity < 0.42
                and not (shared and (similarity >= 0.27 or lexical >= 0.28))
            ):
                continue
            score = max(
                0.93 if explicit else 0,
                0.76 * similarity + 0.24 * lexical if vector is not None else lexical,
            )
            matches.append(
                dict(
                    folder=key,
                    score=round(score, 3),
                    semantic=round(similarity, 3) if vector is not None else None,
                    terms=sorted(shared)[:10],
                )
            )
        matches.sort(key=lambda m: (-m["score"], m["folder"]))
        if not matches:
            return []
        return [m for m in matches[:6] if m["score"] >= min(matches[0]["score"] * 0.64, 0.41)]
