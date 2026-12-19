"""Action and object cues shared across catalogs. Patterns run on folded text."""

import re

# Keep alternative spellings and inflections separate from skill identifiers.
# Matching an operation and an object together is stronger than a brand alone.
_RULES = [
    # Short requests often name an artifact rather than the tool.
    (r"\b(?:projeler arasi|oteki projeye|cross project)\b", "cross project configuration"),
    (r"\b(?:gorusme|arama|cagri)\w*\s+kay[di]\w*", "call recordings"),
    (r"\b(?:tek kullanimlik|onay kod\w*|one time code|otp)\b", "verify send otp"),
    (r"\b(?:mesaj\w*|message)\s+(?:at|yolla|gonder)\w*", "send message"),
    (
        r"\b(?:kanal\w*.{0,25}(?:sec|karsilastir)\w*|sms\b.{0,24}hangisi)\b",
        "messaging channel advisor",
    ),
    (r"\bbelge\w*.{0,25}\b(?:guncelle|uydur|yenile)\w*", "update docs"),
    (
        r"\b(?:dil model\w*|llm|model istek\w*)\b.{0,40}\b(?:izle\w*|izler\w*|observability)\b",
        "llm observability llmo",
    ),
    (r"\b(?:cloud logging|loglama)\b.{0,28}\b(?:costs?|maliyet\w*)\b", "logging finops"),
    (r"\b(?:grafik|grafigi)\w*", "chart"),
    (r"\b(?:sanal sunucu|sanal makine|vm)\b", "compute vm"),
    (r"\b(?:kql|adx)\b", "kusto"),
    (r"\b(?:surum|sku|paket)\w*\s+yukselt\w*|\bust paket\w*", "upgrade"),
    (r"\b(?:deploy|dagitim|yayin)\s+oncesi\b", "validate deployment"),
    (
        r"\b(?:canli ortam|prod|uretim ortami)\b.{0,35}\b(?:sorun|hata|cok)\w*",
        "production diagnostics",
    ),
    (r"\b(?:koda?|uygulama)\w*.{0,42}\b(?:uygun mu|hazir mi)\b", "prerequisites readiness"),
    (r"\b(?:ariza\w* dayanikli\w*|guvenilirlik)\b", "reliability"),
    (
        r"\b(?:bulut|cloud|aws|gcp|azure)\w*.{0,32}\b(?:bulut|cloud|aws|gcp|azure)\w*.{0,28}\btasima\w*",
        "cloud migration migrate",
    ),
    (r"\b(?:search|query|retrieve)\b.{0,30}\bdocuments?\b", "search documents"),
    (r"\b(?:video|animasyon)\w*.{0,28}\bdisa aktar\w*", "render export"),
    (r"\b(?:image classification|goruntu siniflandir\w*)", "vision classification"),
    (r"\b(?:evaluate|evaluating|evaluation)\b.{0,55}\bdataset\w*", "eval evaluation"),
    (r"\b(?:soru\w*|dogal dil\w*)\b.{0,40}\bsorgu\w*", "natural language querying"),
    (
        r"\b(?:veri\w*|data|sql)\b.{0,40}\b(?:bakal\w*|kostur\w*|incele|getir)\b",
        "query querying",
    ),
    (r"\b(?:hatalar\w*|kayitlar\w*|loglar\w*)\b.{0,36}\b(?:bul\w*|ara|getir)\b", "query logs"),
    (r"\b(?:kume\w*|cluster\w*|kafka)\b.{0,40}\bayar\w*", "managing cluster"),
    (r"\bambar\w*.{0,34}\b(?:alsak|alalim|tasi\w*)", "migrating warehouse"),
    (r"\b(?:haftalik|weekly)\b.{0,32}\b(?:ozet\w*|digest|summary)\b", "weekly digest"),
    (
        r"\b(?:forward (?:the |an? )?(?:mail|email)|(?:e ?posta|mail)\w*.{0,30}\bilet\w*)\b",
        "forward",
    ),
    (r"\bservice bus\b", "servicebus messaging"),
    (r"\breply\b.{0,28}\b(?:everyone|all)\b", "reply all"),
    (r"\bmail\w*.{0,32}\bbakma\w*|\bhangi mail\w*", "inbox triage unread"),
    (r"\b(?:drive|bulut)\w*.{0,20}\b(?:at|atsana|koy|yolla)\w*", "upload"),
    (r"\b(?:tablo\w*|sheets?)\b.{0,50}\b(?:satir|altina|sonuna)\w*", "sheets append row"),
    (r"\b(?:toplu\w*|listedeki\w*|hepsini)\b.{0,48}\b(?:davet|cagir)\w*", "batch invite event"),
    (r"\bform\w*.{0,30}\bdoldur\w*", "form responses collect"),
    (r"\bgonderici\w*.{0,46}\b(?:ayir|ayril|otomatik)\w*", "email filter"),
    (r"\b(?:izinde|tatild)\w*.{0,45}\b(?:cev|yanit|mail)\w*", "vacation responder"),
    (r"\b(?:teslim tarihi|suresi)\s+gec\w*|\bgeciken is\w*", "overdue tasks"),
    (
        r"\b(?:posta|mail|ileti)\w*\s+ek(?:i|ler|te)\w*|\bekte\b.{0,26}\b(?:gel|dosya|kaydet)\w*",
        "email attachments save",
    ),
    (r"\byinelen\w*", "recurring"),
    (r"\besitle\w*", "sync"),
    (r"\b(?:tablo\w*|hesap tablos\w*)\b", "sheet"),
    (r"\b(?:sorgu\s+(?:calistir|yaz)|sql\s+(?:yaz|calistir)|query)\w*", "query querying"),
    (r"\b(?:anrs?|yanit vermiyor\w*|donup kal\w*)\b", "anr application freeze"),
    (r"\b(?:kenardan kenara|durum cubugu\w*.{0,20}arkasi\w*)", "edge to edge display"),
    (r"\b(?:kaydir\w*|ekran\w*)\b.{0,26}\b(?:takil|kasi|donu)\w*", "performance scrolling"),
    (r"\btv\w*.{0,18}\byayin\w*", "cast streaming"),
    (r"\b(?:saatte|akilli saat\w*)\b.{0,30}\b(?:arac|widget|bilesen)\w*", "wear widget"),
    (r"\bfirca\w*", "brush"),
    (r"\b(?:write|draft|author)\b.{0,35}\bplans?\b", "writing plan"),
    (r"\bplan\w*.{0,18}\b(?:uygula|yurut)\w*", "execute plan"),
    (r"\b(?:pr|review|inceleme\w*)\b.{0,25}\byorum\w*", "receiving review feedback"),
    (r"\brequest\s+(?:a\s+)?(?:code\s+)?review", "requesting review"),
    (
        r"\b(?:bitti demeden|son kez|bitirmeden)\b.{0,25}\b(?:kontrol|kanit|dogrula)\w*",
        "verification completion",
    ),
    (r"\b(?:skill|beceri)\w*\s+(?:yap|uret)\w*", "writing skills"),
    (r"\banlik\s+(?:ilerleme|bilgi|durum|guncelle)\w*", "realtime updates"),
    (r"\bara katman\w*", "middleware"),
    (
        r"\b(?:eszamanli|ayni anda)\b.{0,42}\b(?:sinir|en fazla|limit)\w*",
        "concurrency flow control",
    ),
    (r"\bsifirdan\b.{0,28}\b(?:bagla|kur)\w*", "setup"),
    (
        r"\b(?:surum|versiyon|v\d|ucte)\w*.{0,25}\b(?:dorde|yukselt|gec)\w*",
        "version migration upgrade",
    ),
    (
        r"\b(?:speed up|optimi[sz]\w*|hizlandir\w*)\b.{0,35}\b(?:quer\w+|sorgu\w*)",
        "query optimization",
    ),
    (r"\b(?:yeniden indeks\w*|eski indeks\w*.{0,25}yeni\w*)", "reindex"),
    (r"\b(?:mapping|alan tip\w*)\b", "index design mapping"),
    (r"\balakasiz\w*.{0,32}\barama\w*|\barama\w*.{0,32}\balakasiz\w*", "search relevance"),
    (r"\bveri\w*\b.{0,32}\b(?:alim hatt\w*|girerken|yutma)\b", "ingest pipeline"),
    (r"\botomatik\w*\s+akis\w*", "workflow automation"),
    (r"\bbenzer (?:soru|istek)\w*.{0,55}\b(?:tekrar|cagir\w*|onbellek)\b", "semantic cache"),
    (r"\b(?:konusma|asistan|ajan)\w*.{0,45}\bhatirla\w*", "memory conversations"),
    (r"\b(?:niyet\w*|istegin amaci\w*)\b.{0,36}\b(?:yonlendir|yolla)\w*", "intent router"),
    (r"\bkullanici\w*.{0,24}\bsoru sor\w*", "survey"),
    (r"\b(?:musteri|hesa[bp])\w*.{0,44}\b(?:devir|devr)\w*", "account handover"),
    (r"\bkullanici\w*.{0,15}\bdetay\w*", "user deep dive"),
    (r"\b(?:satis firsat\w*|aday musteri\w*)", "inbound sales lead"),
    (
        r"\b(?:uygunsuz|sakincali|zararli)\s+iceri[kg]\w*",
        "contentsafety content safety moderation",
    ),
    (
        r"\b(?:goruntu|resim|fotograf|gorsel)\w*.{0,25}\b(?:analiz|ne oldug|tanimla)\w*",
        "vision image analysis",
    ),
    (r"\bfatura\w*.{0,24}\balan\w*", "invoice document extraction intelligence"),
    (r"\bkuyru[kg]\w*", "queue"),
    (r"\bortak klasor\w*|\bdosya paylasim\w*", "file share"),
    (r"\b(?:search|arama)\w*.{0,20}\bbelge\w*", "search documents"),
    (r"\b(?:cut|reduce|lower)\b.{0,38}\b(?:bill|costs?|spend)\b", "cost optimization"),
    (
        r"\b(?:konusmaci\w*|speaker labels?|kim ne dedi|diarization|uzun ses\w*|long (?:interview|recording))\b",
        "transcription diarization batch",
    ),
    (
        r"\b(?:positive and negative|memnun mu|olumlu mu|olumlu olumsuz)\b.{0,38}\b(?:reviews?|yorum\w*)",
        "sentiment analysis",
    ),
    (r"\bkurallara aykiri\w*", "compliance policy"),
    (r"\b(?:patliyor|cokuyor)\w*.{0,28}\b(?:sebep|sebeb|neden)\w*", "diagnosing bugs debug"),
    (r"\bterim\w*.{0,35}\bsozluk\w*", "domain glossary modeling"),
    (r"\bplan\w*.{0,38}\b(?:takip|parca)\w*.{0,22}\bisler\w*", "tickets break"),
    (r"\b(?:cumle\w*|metni|metin\w*)\b.{0,45}\b(?:cevir|tercume)\w*", "text translation"),
]

# Inflections of the same English operation may occur in different parts of a
# title and description. Avoid a general stemmer on products and language SDKs.
_FAMILIES = [
    "query queries querying",
    "transcribe transcription",
    "write writing",
    "execute executing",
    "request requesting",
    "receive receiving",
    "launch launching",
    "manage managing management",
    "issue issues",
    "migrate migrating migration",
    "document documents",
    "widget widgets",
    "optimize optimization",
    "workflow workflows",
    "verify verification",
    "plan plans",
]
_FORMS = {word: group.split()[0] for group in _FAMILIES for word in group.split()}


def canonical(words):
    return {_FORMS.get(w, w) for w in words}


def cues(text):
    actions = []
    for pattern, words in _RULES:
        if re.search(pattern, text):
            actions.extend(words.split())
    # A specific operation or channel can rule out a generic verb match.
    if "otp" in actions and re.search(r"\b(?:switch|migrate|migration|tasima|gecis)\b", text):
        actions = [w for w in actions if w not in ("send", "otp")]
        actions.append("migrate")
    if "message" in actions and re.search(r"\b(?:chat|sohbet)\w*", text):
        actions = [w for w in actions if w not in ("send", "message")]
        actions.append("chat")
    if "recordings" in actions:
        actions = [w for w in actions if w not in ("logs", "query")]
    if "finops" in actions:
        actions = [w for w in actions if w != "optimization"]
    if re.search(r"\bpr\b.{0,35}\byorum\w*.{0,28}\b(?:duzelt|hallet|hallede|yanit)\w*", text):
        actions = [w for w in actions if w not in ("review", "receiving")]
        actions.extend(["address", "comments"])
    if re.search(r"\b(?:otel|opentelemetry)\b", text):
        if re.search(r"\b(?:aktar|export|yolla|gonder)\w*", text):
            actions.append("exporter")
        elif re.search(r"\b(?:kurul\w*|kuruldu)\b.{0,22}(?:kontrol|dogrula|mu\b)", text):
            actions.append("verify")
        elif re.search(r"\b(?:kur|yukle|sifirdan)\b", text):
            actions.append("install")
    elif "cross" not in actions and re.search(
        r"\b(?:logs?|loglar\w*|gunluk\w*|monitor)\b", text
    ):
        if re.search(r"\b(?:yukle|gonder|yolla|aktar|send|upload|ingest|push|aksin)\w*", text):
            actions.extend(["ingestion", "send", "logs"])
        elif re.search(
            r"\b(?:ara(?!si)|cek|getir|bul|oku|filtrele|sorgula|query|read|dun)\w*", text
        ):
            actions.extend(["query", "logs"])
    if "documents" in actions and "querying" in actions:
        actions = [w for w in actions if w not in {"query", "querying"}]
    if "servicebus" in actions and "queue" in actions:
        actions.remove("queue")
    return list(dict.fromkeys(actions))
