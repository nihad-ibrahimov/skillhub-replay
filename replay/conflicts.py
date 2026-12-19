"""Optional local English NLI. No remote inference or model auto-download."""

import os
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


def analyze(items, ai):
    from .directives import candidates

    pairs, stats = candidates(items)
    scores = []
    warning = ""
    engine = "rules"
    if ai:
        try:
            scores = predict(
                [(x["text"], y["text"]) for _, _, _, a, b in pairs for x, y in [(a, b), (b, a)]]
            )
            engine = "MiniLM NLI + rules"
        except Exception as exc:
            warning = (
                str(exc) if isinstance(exc, Problem) else "Model unavailable. Using rules."
            )
    findings = []
    for i, (_, kind, why, a, b) in enumerate(pairs):
        both = scores[2 * i : 2 * i + 2]
        score = round(sum(both) / 2, 3) if both else None
        # Partial matches require independent support in both inference directions.
        if kind in ("partial", "semantic") and (not both or min(both) < 0.75 or score < 0.85):
            continue
        findings.append(
            dict(
                a=a,
                b=b,
                reason=why + " Check that both apply to this task.",
                evidence=kind,
                contradiction_score=score,
            )
        )
    return dict(engine=engine, warning=warning, compared=len(pairs), findings=findings, **stats)
