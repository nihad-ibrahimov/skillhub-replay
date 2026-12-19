"""Optional local English NLI. No remote inference or model auto-download."""

import os
import re
import sys
from functools import lru_cache
from pathlib import Path

from .inventory import Problem, digest

HOME = (
    Path(sys.executable).parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1]
)
MODELS = HOME / ".models"
REV = "b95119ce93d3e065de6214e38cd4a97b0f2f2c6d"
URL = f"https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768/resolve/{REV}/"
FILES = {
    "tokenizer.json": "82139106e603ee4e1d5bc99d056ccbed5a92bc24848b1b5a7137c26e00d0dbf6",
    "onnx/model_quint8_avx2.onnx": "44391a5241a62e0083c1a8899a71e69a092b95aea5ba89e14062925468eceac7",
}


def model_files(download=False):
    paths = []
    for key, expected in FILES.items():
        path = MODELS / Path(key).name
        if not path.exists() and download:
            from urllib.request import urlopen

            with urlopen(URL + key, timeout=90) as response:
                data = response.read(100_000_000)
            if digest(data) != expected:
                raise Problem("Model download checksum mismatch")
            MODELS.mkdir(exist_ok=True)
            with path.open("xb") as out:
                out.write(data)
        if not path.exists():
            raise Problem("Optional model missing. Run python -m replay model.")
        if digest(path.read_bytes()) != expected:
            raise Problem("Model checksum mismatch. Remove damaged model and reinstall.")
        paths.append(path)
    return paths


@lru_cache(maxsize=1)
def load_model():
    tokens, weights = model_files()
    os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    import onnxruntime as ort
    from tokenizers import Tokenizer

    ort.disable_telemetry_events()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(weights), opts, providers=["CPUExecutionProvider"])
    tok = Tokenizer.from_file(str(tokens))
    tok.enable_truncation(max_length=128)
    tok.enable_padding(pad_id=1, pad_token="<pad>")
    return tok, session


def predict(pairs):
    tok, session = load_model()
    import numpy as np

    scores = []
    for i in range(0, len(pairs), 8):
        enc = tok.encode_batch(pairs[i : i + 8])
        logits = session.run(
            None,
            {
                "input_ids": np.array([e.ids for e in enc], dtype=np.int64),
                "attention_mask": np.array([e.attention_mask for e in enc], dtype=np.int64),
            },
        )[0]
        values = np.exp(logits - logits.max(axis=1, keepdims=True))
        scores.extend((values[:, 0] / values.sum(axis=1)).tolist())
    return scores


NEG = re.compile(r"\b(never|avoid|not|don't|cannot|forbidden|prohibited)\b", re.I)
DIRECTIVE = re.compile(
    r"\b(always|must|shall|should|only|never|avoid|required|don't|do not|cannot|forbidden|prohibited)\b",
    re.I,
)
STOP = set(
    "always must shall should only never avoid required don do not cannot forbidden prohibited you your it on in of from to the is that this an for and with by use be or all when before after are any can without every if file files".split()
)


def instructions(items):
    for key, pkg in sorted(items.items()):
        code = False
        for n, text in enumerate(pkg.docs.get("SKILL.md", "").splitlines(), 1):
            if n <= pkg.start:
                continue
            if text.lstrip().startswith(("~~~", "```")):
                code = not code
                continue
            if code or len(text) > 320 or not DIRECTIVE.search(text):
                continue
            clean = re.sub(r"[*`_]", "", text.strip("- >*\t"))
            words = set(re.findall("[a-z]{3,}", clean.lower())) - STOP
            if words:
                yield (
                    dict(folder=key, file="SKILL.md", line=n, text=clean),
                    words,
                    bool(NEG.search(clean)),
                )


# Short, exclusive directives often have no shared content words.
CHOICE = re.compile(
    r"^(?:always use|only use|use only|you must use|must use) (npm|yarn|pnpm|bun|json|yaml|toml|xml)(?: only)?[.!]?$",
    re.I,
)
MANAGERS = {"npm", "pnpm", "yarn", "bun"}


def choice(text):
    match = CHOICE.fullmatch(text.strip())
    return match[1].lower() if match else ""


def analyze(items, ai):
    from itertools import islice

    entries = list(islice(instructions(items), 1001))
    pairs = []
    picks = [choice(row["text"]) for row, _, _ in entries]
    for i, (a, x, neg) in enumerate(entries[:1000]):
        for j, (b, y, other) in enumerate(entries[:i]):
            if a["folder"] == b["folder"]:
                continue
            overlap = x & y
            left, right = picks[i], picks[j]
            exclusive = (
                left and right and left != right and (left in MANAGERS) == (right in MANAGERS)
            )
            exact_opposites = x == y and neg != other
            if exclusive:
                pairs.append((2.1, a, b, [left, right]))
            elif exact_opposites or (
                len(overlap) >= 2 and len(overlap) / min(len(x), len(y)) >= 0.48
            ):
                rank = (neg != other) + len(overlap) / len(x | y)
                pairs.append((rank, a, b, sorted(overlap)[:6]))
            if len(pairs) >= 3000:
                break
        if len(pairs) >= 3000:
            break
    candidates = sorted(pairs, key=lambda p: -p[0])[:48]
    engine = "rules"
    warning = ""
    scores = []
    if ai:
        try:
            scores = predict(
                [
                    (x["text"], y["text"])
                    for _, a, b, _ in candidates
                    for x, y in [(a, b), (b, a)]
                ]
            )
            engine = "MiniLM NLI + rules"
        except Exception as exc:
            warning = (
                str(exc) if isinstance(exc, Problem) else "Model unavailable. Using rules."
            )
    findings = []
    for i, (rank, a, b, common) in enumerate(candidates):
        score = round(sum(scores[2 * i : 2 * i + 2]) / 2, 3) if scores else None
        if rank <= 1 and (score is None or score < 0.8):
            continue
        why = (
            "Opposite wording about "
            if rank > 1
            else "NLI suggests incompatible instructions about "
        )
        if rank > 2:
            why = "Different tool or format choices: "
        findings.append(
            dict(
                a=a,
                b=b,
                reason=why + ", ".join(common) + ". Check if both apply to the same task.",
                contradiction_score=score,
            )
        )
    return dict(
        engine=engine,
        warning=warning,
        compared=len(candidates),
        truncated=len(entries) > 1000 or len(pairs) > 48,
        findings=findings,
    )
