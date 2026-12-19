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


# Informal requests often arrive without capitals, punctuation or diacritics.
# Match whole Turkish words so English identifiers are left intact.
RESTORE = {
    fold(w): w
    for w in """
aç açalım açılmıyor başlat bağlantı bağlantıları başlık başka bütün bugün
çalışmıyor çalıştır çıkart çıkar çevir çevirisi çiz düşür düşürmek düzenle
dosyaları düştü dök gönder göreyim görürüm göster göre görsel görselleştir
güncelle hangi hakkında hazırlayalım hazırla hızlı içine için işlemi kayıt
kullanımı nasıl nereden niye oluştur oluşturalım önce ölç özgün özet öğren
paylaş sil şu sınırı sınırını şuna takım Türkçe verileri yazı yazıya yapacağım
yapalım yükle yönlendir yönet görüntüle lazım ayır değiştir değişmiş başlıyor böl doğrula iste
toplantı hatayı sayfası saati faturasını kaynakları doküman çalışsın yapabilir
açıklamasını açıklama gönderir misin mısın düzeltebilir bakar çıkıyor gösterir
""".split()
}
HINTS |= set(RESTORE) | set(
    "baksana gorebilir miyim biraz reis bunu nerede nerde nedir nasil hangi yapar eder ayir bakayim isterim olmus oluyo olmuyor istiyom yapcam gelsin ekler misin bana bize kotu neden acaba falan yok var dusursek gonderelim gecelim alsak kaldiralim bakalim kaydet at atsana koy tasiyalim dosyayi oraya cikaralim indiriyorum yukleyelim cektim acamiyorum alamiyorum islemiyor bitir suan kalsin donuyor gorelim bulsana aktaralim geciyor yarin olustursana atsana gelse nasilsa edelim alalim kuralim bakalim".split()
)
CHAT_PREFIX = re.compile(
    r"^(?:(?:ya|hadi|reis|abi|kanka|lutfen|lütfen|bi|bana)\b[\s,]+)+", re.I
)


def translation_input(task):
    """Clean only the optional translation input. Keep literal queries for matching."""
    clean = CHAT_PREFIX.sub("", task.strip())

    def restore(match):
        word = match.group()
        return RESTORE.get(word, word)

    return re.sub(r"\b[a-z]+\b", restore, clean) or task


def is_turkish(text):
    return bool(
        re.search("[çğıöşüÇĞİÖŞÜ]", text) or HINTS.intersection(re.findall(r"\w+", fold(text)))
    )


# Match concepts independently of vendor and skill folder names.
PHRASES = [
    (r"\b(?:telefon|gsm|cep)\b.{0,24}\b(?:dogrula|onayla)\w*", "phone number verification"),
    (r"\b(?:inceleme|degerlendirme|review)\w*\s+(?:iste|talep)\w*", "requesting review"),
    (r"\bbilgi\w* (?:topla|derle)\w*", "research"),
    # Colloquial actions have different meanings depending on their object.
    (r"\b(?:tumune|herkese|hepsine|tumu)\b.{0,32}\b(?:don|yanit|cevap)\w*", "reply all"),
    (r"\b(?:ilet|iletir|yonlendir|pasla)\w*\b", "forward"),
    (r"\b(?:okunmamis|okunmayan)\w*", "unread inbox triage"),
    (r"\b(?:mail|posta)\w*.{0,36}\b(?:isler|yapilacak|gorev)\w*", "email task"),
    (r"\b(?:otomatik|tatil)\w*.{0,24}\b(?:yanit|cevap)\w*", "auto responder vacation"),
    (r"\b(?:katilimci|katilan)\w*", "participants attendees"),
    (r"\b(?:geciken|gecikmis|suresi gec\w*|tarihi gec\w*)\b", "overdue"),
    (r"\b(?:anket\w*|geri bildirim\w*)", "feedback survey"),
    (r"\b(?:odaklan\w*|odak suresi)\b", "focus time"),
    (r"\b(?:klasor|dizin)\w*", "folder"),
    (r"\b(?:klasor|dosya)\w*.{0,40}\b(?:bilgisayar|pc)\w*", "download"),
    (r"\b(?:dokuman|evrak)\w*", "document"),
    (r"\b(?:rehber|kisiler)\w*", "contacts"),
    (r"\b(?:en altina|sonuna|son satir\w*)\b", "append write"),
    (
        r"\b(?:aralig\w*|sutun\w*|hucre\w*)\b.{0,35}\b(?:getir|oku|goster|ne var)\b",
        "read range",
    ),
    (r"\b(?:takvim\w*|ajanda\w*)\b.{0,30}\b(?:neler|ne var|program\w*)\b", "agenda"),
    (
        r"\b(?:tekrarla\w*|her (?:hafta|ay|gun|pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar))\b.{0,50}\b(?:takvim|toplanti|etkinlik)\w*",
        "recurring event",
    ),
    (r"\b(?:davet|cagir)\w*", "invite"),
    (r"\b(?:deneyelim|test edelim|sinayalim)\b", "testing test"),
    (r"\b(?:tasiyalim|tasimak|gecelim|gecis)\b", "migrate migration"),
    (r"\b(?:zaman asim\w*|sure\w* as\w*|timeout\w*)", "timeout"),
    (r"\b(?:akisi|akislar\w*|akis)\b", "stream workflow"),
    (r"\b(?:ayaga kaldir\w*|canliya cik\w*)", "deploy launch"),
    (
        r"\b(?:taranmis|taradig\w*)\b.{0,40}\b(?:evrak|belge|yazi)\w*",
        "ocr document recognition",
    ),
    (
        r"\b(?:ne kadar tut\w*|kaca (?:patlar|gelir|cikar)|maliyet\w* (?:tahmin|hesap|hesabi)\w*)",
        "cost estimate estimating",
    ),
    (r"\b(?:fazla ode\w*|fatura\w* (?:art\w*|yuksek))", "billing cost"),
    (r"\bsql\b.{0,30}\b(?:calistir|kostur|sonuc)\w*", "query querying"),
    (r"\b(?:yanit|cevap)\w* (?:ver|yaz)\w*|\b(?:yanitla|cevapla)\w*", "reply"),
    (r"\b(?:saat|tarih)\w* (?:degistir|kaydir)\w*|\bertele\w*", "reschedule"),
    (r"\b(?:bosta|bosuz|musait\w*|bos (?:vakit|saat|zaman)\w*)\b", "free time availability"),
    (r"\b(?:sunucu|servis)\w* (?:kesinti\w*|coktu)\b", "service outage incident"),
    (r"\b(?:uyari|alarm|bildirim)\w*", "alert notification"),
    (r"\b(?:gecikme|yavas\w*)\b", "latency performance"),
    (r"\b(?:kume|kumesi|kumesini|kumede)\b", "cluster"),
    (r"\b(?:olay|etkinlik)\w*", "event"),
    (r"\b(?:maliyet|masraf|harcama)\w*", "cost"),
    (r"\b(?:gunlukler|loglar)\w*", "logs"),
    (r"\b(?:resim|fotograf|gorsel)\w* (?:analiz|tani|incele)\w*", "image analysis"),
    (
        r"\b(?:fatura|masraf|maliyet|harcama|ucret)\w*.{0,38}\b(?:azalt|dusur|kis\b|optimi|ucuz|tasarruf)|\b(?:tasarruf|ucuzlat)\w*",
        "cost optimization savings",
    ),
    (r"\b(?:azure kubernetes service|aks)\b", "aks"),
    (r"\b(?:pods?|podlar\w*|podu\w*)\b", "pod"),
    (
        r"\b(?:troubleshoot\w*|crashloop\w*|acilmiyor\w*|baslam\w*yor|baslamayan|calismiyor\w*|coktu|patladi|ayaga kalkmi\w*|failing pods?)\b",
        "troubleshooting debug incident",
    ),
    (
        r"\b(?:kok neden\w*|root cause|yazilim hatasi|bugs? (?:neden|niye|sebeb\w*)|software defect\w*|hata\w* (?:neden|niye|sebeb)\w*)\b",
        "diagnosing bugs debug",
    ),
    (
        r"\b(?:dokuman|belge|document)\w*.{0,36}\b(?:cevir|tercume|translat)\w*|\b(?:cevir|tercume|translat)\w*.{0,30}\b(?:dokuman|belge|document)\w*",
        "document translation",
    ),
    (r"\b(?:duygu\w*|sentiment)\b", "sentiment analysis"),
    (r"\b(?:kota\w*|quotas?)\b", "quotas usage limit"),
    (
        r"\b(?:kaynak\w*|altyapi\w*|resources?)\b.{0,50}\b(?:harita|gorsellestir|diyagram|diagram|visualiz|sema)\w*",
        "resource visualizer diagram",
    ),
    (r"\b(?:uyumluluk|mevzuat|compliance)\w*", "compliance audit"),
    (
        r"\b(?:alan modeli\w*|is alani\w*|domain model\w*|ortak kavram\w*)",
        "domain modeling glossary",
    ),
    (
        r"\b(?:spec\w*|plan\w*|sartname\w*|split|break)\b.{0,55}\b(?:ticket\w*|is kay\w*|gorev\w*)\b.{0,35}\b(?:ayir|bol|parcala)\w*|\b(?:split|break|divide)\b.{0,65}\btickets?\b",
        "break spec tickets",
    ),
    (
        r"\b(?:cekme iste\w*|pull request|pr)\b.{0,30}\b(?:acikla\w*|body|description|metn\w*)\b|\bbody of (?:a |the )?pull request",
        "pr body description",
    ),
    (
        r"\b(?:logs?|kayit\w*|gunluk\w*)\b.{0,28}\b(?:ara|sorgula\w*|filtrele|listele)\b",
        "query logs",
    ),
    (r"\b(?:sorgula\w*|query)\b", "query"),
    (r"\b(?:randevu|toplanti)\w*", "meeting"),
    (r"\b(?:takvim|ajanda)\w*", "calendar"),
    (r"\b(?:paylas|paylastir)\w*", "share"),
    (r"\b(?:yukle|upload)\w*", "upload"),
    (r"\b(?:indir\w*|download)\b", "download"),
    (r"\b(?:yedekle\w*|yedek al\w*)", "backup"),
    (r"\b(?:temizle|kaldir|sil)\b", "remove"),
    (r"\b(?:onizle\w*|on izleme)\b", "preview"),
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
    (
        r"\b(?:ses|konusma)\w*.*\b(?:yazi|metn)\w*",
        "transcription transcribe audio speech to text",
    ),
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
        for end in range(len(word) - 1, max(2, len(word) - 6), -1):
            if (
                word[:end] in vocabulary
                and SUFFIX.fullmatch(word[end:])
                and (end > 3 or len(word) - end >= 2)
            ):
                found.add(word[:end])
                break
    return sorted(found)
