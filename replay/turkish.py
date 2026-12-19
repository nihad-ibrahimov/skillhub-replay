"""Local Turkish query normalization and optional OPUS-MT inference for retrieval."""

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

from .conflicts import MODELS
from .inventory import Problem, digest

REV = "78247f41f354af036d24e6f0f8a3d02c6806f96e"
BASE = f"https://huggingface.co/Xenova/opus-mt-tr-en/resolve/{REV}/"
FILES = {
    "tokenizer.json": "1aef432629956f2df4e06b2c7e703daaddcaf0c23ab45c7bfd5d253be954f32f",
    "onnx/encoder_model_quantized.onnx": "b9b73903b99de7303f3c465b335a9cb695ba6c9c93ef527064f5fe2cf7a3235f",
    "onnx/decoder_model_quantized.onnx": "70a8a968a4fe8cbf75733fb287957e53c204f17513ff7445e5a68e66874f1ec4",
}


def model_files(download=False):
    paths = []
    for name, sha in FILES.items():
        path = MODELS / ("tr-" + Path(name).name)
        if download and not path.exists():
            from urllib.request import urlopen

            with urlopen(BASE + name, timeout=90) as response:
                data = response.read(70_000_000)
            if digest(data) != sha:
                raise Problem("Turkish model download checksum mismatch")
            MODELS.mkdir(exist_ok=True)
            with path.open("xb") as f:
                f.write(data)
        if not path.is_file() or digest(path.read_bytes()) != sha:
            raise Problem("Turkish translation model unavailable")
        paths.append(path)
    return paths


@lru_cache(maxsize=1)
def translator():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    vocab, encoder, decoder = model_files()
    spec = json.loads(vocab.read_bytes())
    # The pinned conversion has no precompiled map and lists '.' as its unknown ID.
    # Normalize consistently and use the actual unknown piece from the vocabulary.
    spec["normalizer"] = {"type": "NFKC"}
    spec["model"]["unk_id"] = next(
        i for i, (piece, _) in enumerate(spec["model"]["vocab"]) if piece == "<unk>"
    )
    tok = Tokenizer.from_str(json.dumps(spec))
    tok.enable_truncation(max_length=80)
    ort.disable_telemetry_events()
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1

    def session(path):
        return ort.InferenceSession(str(path), opts, providers=["CPUExecutionProvider"])

    return tok, session(encoder), session(decoder)


def translate(task):
    """A bounded greedy decode. Never persist or execute generated text."""
    import numpy as np

    tok, encoder, decoder = translator()
    ids = np.array([tok.encode(task).ids], dtype=np.int64)
    mask = np.ones_like(ids)
    hidden = encoder.run(["last_hidden_state"], dict(input_ids=ids, attention_mask=mask))[0]
    output = [tok.token_to_id("<pad>")]
    for _ in range(min(36, ids.shape[1] * 2 + 3)):
        logits = decoder.run(
            ["logits"],
            dict(
                encoder_attention_mask=mask,
                encoder_hidden_states=hidden,
                input_ids=np.array([output], dtype=np.int64),
            ),
        )[0]
        token = int(logits[0, -1].argmax())
        if token == 0 or token == output[0]:
            break
        output.append(token)
        if len(output) > 6 and output[-3:] == output[-6:-3]:
            break
    return tok.decode(output[1:]).strip()


def fold(text):
    text = unicodedata.normalize("NFC", text).casefold().replace("i\u0307", "i")
    return text.translate(str.maketrans("çğıöşü", "cgiosu"))


HINTS = frozenset(
    "ac aktar analiz analizi ayarla bak baslat bir bugun bul calisan calistir cek cevapla cevir degistir deneyelim donustur duzelt duzenle edelim ediyorum ekle et gonder goreyim goster hazirla icin ile istiyorum kac kullan kur kuralim kurmak kurulum lazim nasil ne nedir oku okut olmali olsun olustur ornegi sorunu tasarla tasi uret uygula uyusmuyor ve ver yap yapalim yapmak yayinla yaz yazalim yeni yonet yukle".split()
)


def is_turkish(text):
    return bool(
        re.search("[çğıöşüÇĞİÖŞÜ]", text) or HINTS.intersection(re.findall(r"\w+", fold(text)))
    )


# Match concepts independently of vendor and skill folder names.
PHRASES = [
    (
        r"\b(?:iki|cift|2) (?:adim|asama|faktor|kadem)\w*|\b(?:2fa|mfa|totp)\b",
        "two factor authentication 2FA",
    ),
    (
        r"\b(?:komut (?:satir|istem)\w*|terminal\w*|konsoldan|command[ -]line|cli)\b",
        "terminal cli",
    ),
    (
        r"\b(?:gelen (?:e ?posta|mail)|gelen kutu|inbound (?:mail|email))",
        "incoming email inbox agent",
    ),
    (r"\b(?:e ?posta|mail)\w*", "email"),
    (r"\b(?:magaza\w*|app store|play store)\b", "app stores submission"),
    (r"\b(?:islemci\w*|cpu)\b", "cpu usage profiling"),
    (r"\b(?:bellek|hafiza)\w*", "memory"),
    (r"\b(?:kimlik dogrula\w*|oturum ac\w*|giris yap\w*)", "authentication login"),
    (r"\b(?:yonetic|yetki|izinler)\w*", "permissions"),
    (r"\b(?:sirket|kurulus|organizasyon)\w*", "organization"),
    (r"\bekip\w*", "teams"),
    (r"\buye\w*", "members"),
    (r"\brol(?:u|ler)\w*\b|\brol\b", "roles"),
    (r"\b(?:hata ayikla\w*|sorun gider\w*)", "troubleshoot debug"),
    (r"\b(?:birim testi\w*|unit tests?)", "unit testing"),
    (r"\b(?:canliya al\w*|yayina al\w*)", "deploy"),
    (
        r"\b(?:integrate|implement|add)\b.{1,60}\b(?:fresh|new|existing)\s+(?:application|app|project)\b",
        "create scaffold implement integration",
    ),
    (
        r"\b(?:sifirdan|yeni)\b.{1,50}\b(?:uygulama|proje)\w*.{0,50}\b(?:entegre|ekle|kur)",
        "create scaffold implement integration",
    ),
    (r"\b(?:o?nyuz|on yuz|kullanici arayuzu)\w*", "frontend UI"),
    (r"\b(?:is akisi|is akislar)\w*", "workflow"),
    (r"\b(?:veri tabani|veritabani)\w*", "database"),
    (
        r"\b(?:metn\w*|yazi\w*)\s+ses\w*|\b(?:seslendir|sesli oku)\w*",
        "text to speech narration",
    ),
    (r"\b(?:ses|konusma)\w*.*\b(?:yazi|metn)\w*", "transcribe audio speech to text"),
    (r"\balt ?yazi\w*", "subtitles captions"),
    (r"\bekran goruntu\w*", "screenshot screen capture"),
    (r"\b(?:ses kaydi|ses dosya)\w*", "audio recording"),
    (r"\b(?:komut dosyasi|betik)\w*", "script"),
]


def concepts(task):
    query = fold(task).replace("-", " ")
    return list(
        dict.fromkeys(
            word
            for pattern, phrase in PHRASES
            if re.search(pattern, query)
            for word in phrase.lower().split()
        )
    )


# Product names often carry Turkish case endings even in ASCII-only requests.
SUFFIX = re.compile(r"(?:y?[aeiu]|[dt][ae](?:n|ki)?|n?[iu]n|y?l[ae])")


def products(task, vocabulary):
    found = set()
    for word in re.findall(r"[a-z0-9]+", fold(task)):
        # The possessive ending of a Turkish noun can look like an English
        # plural plus a vowel. A site description is not a product reference.
        if word in vocabulary or len(word) < 5 or word.startswith("sitesi"):
            continue
        for end in range(len(word) - 1, max(3, len(word) - 6), -1):
            if word[:end] in vocabulary and SUFFIX.fullmatch(word[end:]):
                found.add(word[:end])
                break
    return sorted(found)
