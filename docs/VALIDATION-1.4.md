# Task ranking evaluation · 1.4

## Scope

All 96 recorded first-choice errors from 1.3 were reproduced individually. For each request the investigation recorded the original first match, overlapping terms, translation where available, intended description and shortlist. The original examples informed the changes and are now regression tests. The attached case table gives the interpretation for each task.

The new sample has **892 requests** across six catalogs. Four phrasings per intent cover English, Turkish, informal ASCII Turkish and conversational Turkish. Wording was written for this evaluation. Closely related variants are correlated and single reference labels can penalize reasonable alternatives. No third-party skill was executed. The reference is the intended folder label. A hit in the first three counts only when that label is present.

- **Initial comparison** used 780 requests, including 60 unrelated controls. The first 720 labeled results are the comparison before inspecting errors on these tasks. Cloud operations, communications, IDE and telemetry groups use seven additional repositories. The Azure group uses new prompts in a previously seen Microsoft catalog.
- **Follow-up** repeated the same tasks after inspecting the twelve regressions and two unrelated matches. Those examples influenced the follow-up scores.
- **Separate office check** used 112 further requests in a different 430-entry catalog after the changes were complete. The selected targets cover everyday document and design tasks. The catalog includes related tools that may also be available elsewhere. No tuning followed that check.
- **All new, latest** pools the follow-up and office check for an error inventory. It includes development examples. For generalization use the initial comparison and the office check separately.

## Paired scores

Each arrow compares 1.3 with the indicated run. Gains and losses count changes at first choice. Unwanted suggestions count controls that received at least one suggestion.

| Comparison | Labeled | First | First three | Gains | Losses | Unwanted / controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Initial comparison | 720 | 559 → 569 | 628 → 643 | 22 | 12 | 2 → 2 / 60 |
| ↳ English | 180 | 167 → 168 | 178 → 178 | 2 | 1 | 1 → 1 / 15 |
| ↳ Turkish | 180 | 143 → 143 | 164 → 166 | 4 | 4 | 1 → 1 / 15 |
| ↳ Informal ASCII Turkish | 180 | 145 → 152 | 156 → 162 | 11 | 4 | 0 → 0 / 15 |
| ↳ Conversational Turkish | 180 | 104 → 106 | 130 → 137 | 5 | 3 | 0 → 0 / 15 |
| Follow-up | 720 | 559 → 606 | 628 → 656 | 47 | 0 | 2 → 0 / 60 |
| ↳ English | 180 | 167 → 171 | 178 → 178 | 4 | 0 | 1 → 0 / 15 |
| ↳ Turkish | 180 | 143 → 154 | 164 → 168 | 11 | 0 | 1 → 0 / 15 |
| ↳ Informal ASCII Turkish | 180 | 145 → 163 | 156 → 167 | 18 | 0 | 0 → 0 / 15 |
| ↳ Conversational Turkish | 180 | 104 → 118 | 130 → 143 | 14 | 0 | 0 → 0 / 15 |
| Separate office check | 104 | 89 → 90 | 98 → 99 | 3 | 2 | 0 → 0 / 8 |
| ↳ English | 26 | 26 → 26 | 26 → 26 | 0 | 0 | 0 → 0 / 2 |
| ↳ Turkish | 26 | 25 → 24 | 26 → 26 | 0 | 1 | 0 → 0 / 2 |
| ↳ Informal ASCII Turkish | 26 | 20 → 20 | 24 → 24 | 0 | 0 | 0 → 0 / 2 |
| ↳ Conversational Turkish | 26 | 18 → 20 | 22 → 23 | 3 | 1 | 0 → 0 / 2 |
| All new, latest | 824 | 648 → 696 | 726 → 755 | 50 | 2 | 2 → 0 / 68 |
| ↳ English | 206 | 193 → 197 | 204 → 204 | 4 | 0 | 1 → 0 / 17 |
| ↳ Turkish | 206 | 168 → 178 | 190 → 194 | 11 | 1 | 1 → 0 / 17 |
| ↳ Informal ASCII Turkish | 206 | 165 → 183 | 180 → 191 | 18 | 0 | 0 → 0 / 17 |
| ↳ Conversational Turkish | 206 | 122 → 138 | 152 → 166 | 17 | 1 | 0 → 0 / 17 |
| 1.3 regression set | 628 | 532 → 628 | 578 → 628 | 96 | 0 | 0 → 0 / 60 |

## Catalog breakdown

| Comparison | Labeled | First | First three | Gains | Losses | Unwanted / controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| cloudops · first | 144 | 110 → 110 | 123 → 128 | 3 | 3 | 1 → 1 / 12 |
| cloudops · repeat | 144 | 110 → 117 | 123 → 132 | 7 | 0 | 1 → 0 / 12 |
| contacts · first | 144 | 109 → 109 | 124 → 126 | 4 | 4 | 1 → 1 / 12 |
| contacts · repeat | 144 | 109 → 116 | 124 → 129 | 7 | 0 | 1 → 0 / 12 |
| ide · first | 144 | 107 → 109 | 119 → 121 | 5 | 3 | 0 → 0 / 12 |
| ide · repeat | 144 | 107 → 112 | 119 → 121 | 5 | 0 | 0 → 0 / 12 |
| telemetry · first | 144 | 115 → 120 | 129 → 133 | 6 | 1 | 0 → 0 / 12 |
| telemetry · repeat | 144 | 115 → 128 | 129 → 135 | 13 | 0 | 0 → 0 / 12 |
| azure · first | 144 | 118 → 121 | 133 → 135 | 4 | 1 | 0 → 0 / 12 |
| ↳ English | 36 | 35 → 35 | 36 → 36 | 0 | 0 | 0 → 0 / 3 |
| ↳ Turkish | 36 | 32 → 32 | 36 → 36 | 1 | 1 | 0 → 0 / 3 |
| ↳ Informal ASCII Turkish | 36 | 29 → 30 | 31 → 32 | 1 | 0 | 0 → 0 / 3 |
| ↳ Conversational Turkish | 36 | 22 → 24 | 30 → 31 | 2 | 0 | 0 → 0 / 3 |
| azure · repeat | 144 | 118 → 133 | 133 → 139 | 15 | 0 | 0 → 0 / 12 |
| ↳ English | 36 | 35 → 36 | 36 → 36 | 1 | 0 | 0 → 0 / 3 |
| ↳ Turkish | 36 | 32 → 35 | 36 → 36 | 3 | 0 | 0 → 0 / 3 |
| ↳ Informal ASCII Turkish | 36 | 29 → 35 | 31 → 35 | 6 | 0 | 0 → 0 / 3 |
| ↳ Conversational Turkish | 36 | 22 → 27 | 30 → 32 | 5 | 0 | 0 → 0 / 3 |

## First comparison regressions and unrelated matches

The first run missed twelve requests that 1.3 placed first. Two unrelated questions also received suggestions in both versions. The follow-up handled each case. Specific fixes distinguish a call recording from a log record, a trace exporter from log ingestion and a verification migration from sending a verification code. Weak matches with little semantic support can now yield an empty list.

| Request | Expected | First comparison | Follow-up |
| --- | --- | --- | --- |
| Cut Cloud Logging costs | cloud-logging-finops | google-cloud-waf-cost-optimization | cloud-logging-finops |
| Projeler arası Cloud Logging yapılandır | cloud-logging-cross-project-configuration | cloud-logging-query-generation | cloud-logging-cross-project-configuration |
| gcp projeler arasi log aktar | cloud-logging-cross-project-configuration | compute-log-troubleshooting | cloud-logging-cross-project-configuration |
| Ofsayt kuralını açıkla | - | assuredworkloads-violation-remediation | none |
| twilio gorusme kayitlarini bul | twilio-call-recordings | twilio-cli-reference | twilio-call-recordings |
| Twilio Verify tek kullanımlık kod gönder | twilio-verify-send-otp | twilio-migrate-messaging-to-verify | twilio-verify-send-otp |
| whatsapp mesaj at | twilio-whatsapp-send-message | twilio-send-message | twilio-whatsapp-send-message |
| WhatsApp mı SMS mi bize hangisi gider | twilio-messaging-channel-advisor | twilio-send-message | twilio-messaging-channel-advisor |
| How to store bananas | - | connect-recommend | none |
| Kod değişmiş belgeleri de uydur | update-docs | docs-changelog | update-docs |
| gemini pr yorumlarini duzelt | pr-address-comments | async-pr-review | pr-address-comments |
| Gemini'ye açtığım PR'a yorum gelmiş halledelim | pr-address-comments | async-pr-review | pr-address-comments |
| Datadog dil modeli izlemeyi etkinleştir | dd-instrument-llmo | dd-instrument-lambda | dd-instrument-llmo |
| Java OpenTelemetry izlerini Azure Monitor'a aktar | azure-monitor-opentelemetry-exporter-java | azure-monitor-ingestion-java | azure-monitor-opentelemetry-exporter-java |

## Original 96 cases

Every row is a previously missed target that was verified at rank one in the full rerun. The previous position is within the shortlist of up to six. Observed cues explain the intervention. They do not isolate the causal effect of one rule or one encoder.

| # | Task | Previous suggestion | Previous position of target | Verified first | Diagnosis and signal |
| ---: | --- | --- | ---: | --- | --- |
| 1 | Reply to everyone on a Gmail thread | gws-gmail-reply | 2 | gws-gmail-reply-all | Everyone was lost in a generic reply match. Expand the audience to all recipients. |
| 2 | Bugün hangi maillere bakmam lazım | recipe-draft-email-from-doc | absent | gws-gmail-triage | Inbox prioritization was missing. Checking today's mail implies triage in this catalog. |
| 3 | pcdeki dosyayi drivea at | none | absent | gws-drive-upload | ASCII transfer to a cloud drive was undetected. Restore the directional suffix and upload verb. |
| 4 | Google E-Tablolar belgesinin sonuna satır ekle | gws-docs-write | 2 | gws-sheets-append | A row in a table was treated as document text. Pair rows with append. |
| 5 | Şunu da tablonun en altına yazalım | gws-docs-write | 2 | gws-sheets-append | Bottom of a table implies adding a row. Preserve the spreadsheet object. |
| 6 | Şu listedekilerin hepsini aynı toplantıya çağıralım | recipe-reschedule-meeting | 2 | recipe-batch-invite-to-event | The invitation cue lacked group size. Distinguish a list of invitees from rescheduling. |
| 7 | Formu dolduranlar ne yazmış | gws-forms | 3 | recipe-collect-form-responses | A filled form implies submitted responses. Read the object and its completed action together. |
| 8 | Bu göndericiden gelenler otomatik ayrılsın | none | absent | recipe-create-gmail-filter | Automatic sorting by sender had no email term. A sender condition suggests filtering. |
| 9 | izindeyim otomatik mail cevabi kur | recipe-draft-email-from-doc | absent | recipe-create-vacation-responder | Leave and automated replies were separated by intervening words. Recognize the vacation context. |
| 10 | Teslim tarihi geçen ne kaldı | none | absent | recipe-review-overdue-tasks | A past deadline suggested overdue without the task object. Expand both terms. |
| 11 | Gelen e-posta eklerini Drive'a kaydet | recipe-email-drive-link | 2 | recipe-save-email-attachments | Incoming mail overpowered its attachments. Save and attachments distinguish the operation from sharing a link. |
| 12 | Faturalar ekte gelmiş Drive'a atsana | none | absent | recipe-save-email-attachments | The noun for an enclosed file was translated as invoice. Restore the enclosed-file action. |
| 13 | Yinelenen takvim etkinliği oluştur | gws-calendar-insert | 2 | recipe-schedule-recurring-event | A recurring schedule matched a one-time insertion. Supply the recurrence concept. |
| 14 | Google kişilerini tabloyla eşitle | gws-people | 2 | recipe-sync-contacts-to-sheet | Contacts were detected without a sync operation. Add synchronization to the table destination. |
| 15 | Run a query using Athena | querying-data-lake | 2 | querying-aws-athena | A broad data lake also offers queries. Reward the operation and named engine together. |
| 16 | Athena üzerinden sorgu çalıştır | querying-data-lake | 2 | querying-aws-athena | Translation turned a database query into an interrogation. Normalize running a query before translation. |
| 17 | Şu veriye Athena'dan bakalım | querying-data-lake | 2 | querying-aws-athena | Translation distorted Athena. Preserve the name while interpreting inspecting data as querying. |
| 18 | Dünün hatalarını CloudWatch'ta bulsana | troubleshooting-application-failures | 5 | querying-aws-cloudwatch | Searching yesterday's errors was treated as incident repair. Looking up historical errors implies a log query. |
| 19 | Query my Redshift database | redshift-guide | 4 | querying-aws-redshift | Generic database guidance won. Normalize query and querying to the same action. |
| 20 | Redshift veritabanında sorgu çalıştır | redshift-guide | 6 | querying-aws-redshift | Preserve the requested warehouse while linking running a query to its verbal form. |
| 21 | redshift sql sonucu getir | querying-data-lake | 2 | querying-aws-redshift | SQL output was a broad data lake match. Prefer an engine-specific title when both terms align. |
| 22 | Şu SQL'i Redshift'te koştursana | querying-data-lake | 2 | querying-aws-redshift | Translation lost SQL and the engine. Use the literal engine and normalized run verb. |
| 23 | AWS'de düzgün ayarlarla bir EC2 kaldıralım | setting-up-ec2-instance-profiles | 2 | launching-ec2-instance-with-best-practices | Instance profiles outranked launching. E5 provides additional evidence for the provisioning intent. |
| 24 | msk kafka kumesi ayarla | migrate-to-msk | absent | managing-amazon-msk | Migration matched the Kafka brand. Configuring an existing cluster points to management. |
| 25 | Kafka zaten MSK'de ayarlarına bakalım | migrate-to-msk | absent | managing-amazon-msk | The existing-cluster context was weak. Favor ongoing management over a migration workflow. |
| 26 | Ambarı artık Redshift'e alsak | redshift-guide | 2 | migrating-to-amazon-redshift | The warehouse was translated as a barn. Pair moving it with migration vocabulary. |
| 27 | gcpden awse gecelim | migrate-to-msk | 6 | gcp-to-aws | The short cloud names carried Turkish case endings. Recover the names and retain direction in the raw query. |
| 28 | Investigate Android ANRs | android-profiler | 2 | anr-audit-and-fix | The plural of ANR missed its acronym. Recognize unresponsive application terminology. |
| 29 | Android yanıt vermiyor hatasını gider | testing-setup | 6 | anr-audit-and-fix | Not responding triggered the reply concept. Preserve application freeze as an alternative reading. |
| 30 | Uygulama donup yanıt vermiyor diyor | inngest-api | absent | anr-audit-and-fix | A frozen application was translated with negation. The unresponsive state is a direct ANR cue. |
| 31 | Android'de ekranı kenardan kenara kullan | ios-to-android | absent | edge-to-edge | The edge-to-edge Turkish phrase lost its layout meaning. Recognize it before translation. |
| 32 | İçerik durum çubuğunun arkasına kadar uzansın | none | absent | edge-to-edge | Extending content behind a status bar implies edge-to-edge layout. |
| 33 | Compose'da kaydırırken çok takılıyor | none | absent | jetpack-compose-performance | Stuttering while scrolling was translated as hanging around. Preserve the performance symptom. |
| 34 | Media3 oynatıcıdan TV'ye yayın atalım | leanback-to-compose-tv-migration | 2 | media3-cast-integration | Casting from a player was confused with migrating a TV app. Pair TV and broadcast. |
| 35 | Saatte küçük bir araç gözüksün | none | absent | wear-widgets | Watch and small tool were ambiguous. A wearable widget fits this catalog but needs human confirmation. |
| 36 | ink firca yap | ink-app-builder | 2 | ink-custom-brush-builder | The ASCII spelling for brush was missed. Add the tool noun to the original product name. |
| 37 | Ink'te kendi fırçamı nasıl yaparım | ink-app-builder | 2 | ink-custom-brush-builder | The possessive brush form lost its object in translation. Match the root. |
| 38 | Write a detailed implementation plan | executing-plans | 2 | writing-plans | Writing and executing plans shared the same topic. Distinguish authorship. |
| 39 | Hazır geliştirme planını uygula | finishing-a-development-branch | 4 | executing-plans | An existing plan and an instruction to apply it imply execution. |
| 40 | review yorumlarina bak | none | absent | receiving-code-review | Reading review comments is receiving feedback. Preserve the direction of review. |
| 41 | PR'a yorum gelmiş haklılar mı bakalım | verification-before-completion | absent | receiving-code-review | Discussion of incoming PR comments implies assessing feedback. |
| 42 | Request a review of my implementation | receiving-code-review | 2 | requesting-code-review | Asking for review is distinct from receiving it. Match the request verb. |
| 43 | bitti demeden kontrol et | none | absent | verification-before-completion | A before-completion check lacks a literal test name. Capture final verification. |
| 44 | Oldu mu son kez kanıtıyla bakalım | none | absent | verification-before-completion | The last check asks for evidence. Recognize completion verification. |
| 45 | Bunu bir daha kullanmak için skill yapalım | brainstorming | absent | writing-skills | Making a reusable skill was translated ambiguously. Include authorship. |
| 46 | Inngest çalışırken ekranda anlık ilerleme görelim | inngest-steps | 2 | inngest-realtime | Live progress was not linked to realtime updates. Normalize the time cue. |
| 47 | Inngest ara katmanı ekle | inngest-setup | absent | inngest-middleware | An intermediate layer was translated as an interface. Map the complete phrase to middleware. |
| 48 | Inngest eşzamanlı çalışma sınırını ayarla | inngest-steps | 2 | inngest-flow-control | A limit on simultaneous work implies concurrency and flow control. |
| 49 | Inngest'te aynı anda en fazla beş iş dönsün | inngest-steps | absent | inngest-flow-control | The number is incidental. Match simultaneous work with a maximum. |
| 50 | Inngest'i sıfırdan bağlayalım | inngest-api | absent | inngest-setup | Connecting from scratch implies setup in this catalog. |
| 51 | Inngest üçte kalmış dörde alalım | none | absent | inngest-v3-v4-migration | A numeric version change needs a migration signal that retains the product. |
| 52 | Speed up Elasticsearch queries | elasticsearch-esql | 2 | elasticsearch-query-optimization | An ES query language tool outranked performance work. Pair speed with optimization. |
| 53 | Elasticsearch dizinini yeniden indeksle | elasticsearch-search-relevance | 6 | elasticsearch-reindex | The index was mistaken for a folder. Rebuilding an index implies reindexing. |
| 54 | Elastic'te eski indeksi yenisine aktaralım | elasticsearch-index-design | 2 | elasticsearch-reindex | Moving an old index into a new one is a reindex operation. |
| 55 | elastic mapping hazirla | elasticsearch-onboarding | 3 | elasticsearch-index-design | Mapping is part of index design. Preserve schema context. |
| 56 | Elastic'te alan tiplerini nasıl kurgulasak | elasticsearch-onboarding | absent | elasticsearch-index-design | Choosing field types indicates mapping design. |
| 57 | Alakasız şeyler aramada en üste geliyor | none | absent | elasticsearch-search-relevance | Irrelevant top results imply relevance tuning. |
| 58 | Elasticsearch veri alım hattı kur | elasticsearch-onboarding | absent | elasticsearch-ingest | A data intake line was translated literally. Restore pipeline and ingestion. |
| 59 | Veri Elastic'e girerken işlensin | elasticsearch-esql | 5 | elasticsearch-ingest | Processing data while it enters indicates ingestion. |
| 60 | Bu işi Kibana'da otomatik akışa bağlayalım | kibana-context-engine | 2 | kibana-workflows | An automatic flow needs workflow semantics instead of generic context. |
| 61 | Benzer sorulara tekrar model çağırmadan Redis'ten dönelim | redis-core | absent | redis-semantic-cache | Reusing responses without invoking the model is semantic caching. |
| 62 | Asistan eski konuşmaları Redis'te hatırlasın | add-redis-iris | 2 | add-agent-memory | Remembering earlier conversations signals persistent memory. |
| 63 | Redis ile istekleri niyete göre yönlendir | redis-connections | 5 | add-intent-router | Intent was translated generically. Its combination with routing is distinctive. |
| 64 | Redis isteğin amacına bakıp doğru yere yollasın | redis-observability | 4 | add-intent-router | The destination depends on the request's purpose. Combine object and action. |
| 65 | PostHog'dan kullanıcılara bir soru soralım | user-deep-dive | 2 | posthog-survey-creator | Asking users questions is a survey signal in a product catalog. |
| 66 | Müşteri hesabı için devir notu hazırla | posthog-customer-deep-dive | 2 | account-handover | An account transfer note signals handover rather than analysis. |
| 67 | musteri hesap devri yap | posthog-customer-deep-dive | 2 | account-handover | Recognize the inflected transfer noun alongside account. |
| 68 | Bu müşteriyi başka ekip arkadaşıma devrediyorum | posthog-customer-deep-dive | absent | account-handover | A customer moving to a teammate is also a handover. |
| 69 | kullanici detay analizi yap | workload-analysis | 2 | user-deep-dive | Individual user detail differs from workload analysis. |
| 70 | Gelen satış fırsatını değerlendir | none | absent | inbound-lead | An incoming sales opportunity is a lead. |
| 71 | Bize yazan bu aday müşteriyle ilgilenelim | posthog-customer-deep-dive | absent | inbound-lead | A prospective customer contacting the team implies inbound qualification. |
| 72 | TypeScript uygulamamda Azure sakıncalı içeriği ayıklasın | azure-cosmos-ts | absent | azure-ai-contentsafety-ts | The softened consonant in the inflected word for content hid the moderation cue. |
| 73 | python azure uygunsuz icerik kontrolu | azure-messaging-webpubsubservice-py | absent | azure-ai-contentsafety-py | ASCII harmful content needs a safety concept plus the requested Python runtime. |
| 74 | Python ile Azure üzerinden görüntü analizi yap | azure-ai-contentunderstanding-py | 2 | azure-ai-vision-imageanalysis-py | Image analysis was confused with broad content understanding. Emphasize vision. |
| 75 | Python'da fotoğrafta ne olduğunu Azure söylesin | azure-ai-contentunderstanding-py | 2 | azure-ai-vision-imageanalysis-py | Describing the contents of a photo is a visual analysis request. |
| 76 | Azure'da faturayı alanlarına ayıran TypeScript örneği var mı | azure-storage-queue-ts | absent | azure-ai-document-intelligence-ts | Splitting an invoice into fields implies document extraction. |
| 77 | java azure monitor log yukle | azure-monitor-query-java | 2 | azure-monitor-ingestion-java | Uploading logs is ingestion. Preserve Java independently. |
| 78 | python azure monitor loglarda ara | azure-monitor-ingestion-py | 2 | azure-monitor-query-py | Distinguish searching stored logs from submitting them. |
| 79 | Dünkü logları Azure Monitor'dan Python'la çekelim | azure-monitor-ingestion-py | 2 | azure-monitor-query-py | Pulling logs from a service indicates read direction. |
| 80 | TypeScript'te Azure Storage kuyruğuna bakalım | azure-storage | 2 | azure-storage-queue-ts | A queue with a softened final consonant was missed. Retain the TypeScript cue. |
| 81 | Azure Files'taki ortak klasöre Python'dan bakayım | azure-storage-file-datalake-py | 2 | azure-storage-file-share-py | An Azure Files shared folder is a file share. |
| 82 | Python'dan Azure AI Search'te belge nasıl bulurum | azure-ai | 2 | azure-search-documents-py | Find a document in a search index. A product family alone is too broad. |
| 83 | Cut the AKS bill | aks-troubleshooting | 2 | aks-cost-optimization | A bill reduction is cost optimization. Preserve the cluster acronym. |
| 84 | AKS harcamalarını nasıl azaltabiliriz | cost-optimization | 2 | aks-cost-optimization | Generic cost advice lost the named cluster. Reward topic and operation together. |
| 85 | Transcribe a long interview with speaker labels in Python using Azure | azure-speech-to-text-rest-py | 2 | azure-ai-transcription-py | Speaker labels and long recordings favor transcription with diarization. |
| 86 | Python kullanarak Azure ile konuşmacılara göre ses kaydını metne aktar | azure-speech-to-text-rest-py | 2 | azure-ai-transcription-py | Per-speaker attribution disambiguates the short speech endpoint. |
| 87 | azure python uzun ses kaydini yaziya cevir | azure-speech-to-text-rest-py | 2 | azure-ai-transcription-py | The duration cue favors batch transcription. |
| 88 | Python'da Azure toplantıyı kim ne dedi diye yazsın | azure-mgmt-botservice-py | absent | azure-ai-transcription-py | Who said what is a request for speaker separation. |
| 89 | Use Azure with Python to classify positive and negative reviews | azure-ai-contentsafety-py | 5 | azure-ai-textanalytics-py | Classifying positive and negative opinions is sentiment analysis. |
| 90 | Azure ve Python'la müşteriler memnun mu yorumlardan anlayalım | azure-mgmt-apicenter-py | absent | azure-ai-textanalytics-py | Customer satisfaction inferred from reviews is sentiment analysis. |
| 91 | Java'dan Azure Monitor'a bakıp dün ne olmuş çekelim | azure-monitor-ingestion-java | 2 | azure-monitor-query-java | Retrieving history from a monitor is a query. Preserve the Java client. |
| 92 | Azure kaynaklarında kurallara aykırı bir şey var mı | azure-local | absent | azure-compliance | Checking for a policy violation implies compliance. |
| 93 | Uygulama arada bir patlıyor bunun sebebi ne | troubleshoot-observability | absent | diagnosing-bugs | An intermittent crash plus a cause question implies bug diagnosis. |
| 94 | Bu işte kullandığımız terimleri tek sözlükte oturtalım | none | absent | domain-modeling | Putting terms into a shared dictionary implies domain vocabulary. |
| 95 | Şu plandan tek tek takip edilecek işler çıkar | wayfinder | absent | to-tickets | Individually tracked work items from a plan imply tickets. |
| 96 | Python'dan Azure'a tek bir cümle yollayıp çevirelim | azure-ai-transcription-py | 6 | azure-ai-translation-text-py | A single sentence is text translation. Preserve the Python language. |

## Remaining first-choice misses on new prompts

The first five groups use the follow-up run. Office uses the separate check. The table preserves errors even when another useful tool was suggested. Flags indicate whether 1.3 had the expected first choice.

| Catalog | Request | Expected | Suggested | Expected rank | Previously correct |
| --- | --- | --- | --- | ---: | --- |
| cloudops | agent platform izin denetimi yap | agent-platform-access-audit | agent-platform-agent-registry | absent | no |
| cloudops | Ajan platformunda kimin neye yetkisi var | agent-platform-access-audit | iam-helper-for-code-aware-access | 5 | no |
| cloudops | Register an agent on Agent Platform | agent-platform-agent-registry | agent-platform-skill-registry | 2 | no |
| cloudops | Yeni ajanı platformun kataloğuna koyalım | agent-platform-agent-registry | agent-platform-architecture | absent | no |
| cloudops | Agent Platform'da sorun olunca haber gelsin | agent-platform-alert-configuration | agent-platform-deploy | absent | no |
| cloudops | Ajanı Agent Platform'a yayımla | agent-platform-deploy | agent-platform-architecture | absent | no |
| cloudops | Ajanı Google'ın platformunda canlıya çıkaralım | agent-platform-deploy | google-cicd-deploy | 3 | no |
| cloudops | Agent Platform hatalarını incele | agent-platform-troubleshooting | agent-platform-deploy | 2 | no |
| cloudops | Agent Platform sürekli patlıyor bir bakar mısın | agent-platform-troubleshooting | agent-platform-architecture | 3 | no |
| cloudops | Platformdaki modelleri nereden yönetiyoruz | agent-platform-model-registry | agent-platform-tuning | 2 | no |
| cloudops | Agent Platform istemlerini düzenle | agent-platform-prompt-management | agent-platform-model-registry | 3 | no |
| cloudops | Google'da ajan komutlarının sürümlerini tutalım | agent-platform-prompt-management | agent-platform-agent-registry | absent | no |
| cloudops | Application Integration akışı hazırla | application-integration-authoring | application-integration-basics | 2 | no |
| cloudops | Google Application Integration'da bir akış çizelim | application-integration-authoring | application-integration-basics | 2 | no |
| cloudops | SQL sorgularını BigQuery sözdizimine dönüştür | bigquery-migration-sql-translator | bigquery-observability | 2 | no |
| cloudops | Eski SQL'i BigQuery'nin anlayacağı hale getir | bigquery-migration-sql-translator | bigquery-observability | 2 | no |
| cloudops | BigQuery geçişinin doğruluğunu denetle | bigquery-migration-validator | bigquery-observability | 2 | no |
| cloudops | bigquery tasima kontrolu | bigquery-migration-validator | bigquery-observability | absent | no |
| cloudops | Aktardıktan sonra BigQuery'deki rakamlar tutuyor mu | bigquery-migration-validator | bigquery-basics | 4 | no |
| cloudops | bigquery sorgu hizlandir | bigquery-optimization | bigquery-migration-sql-translator | absent | no |
| cloudops | BigQuery'de bu sorgu hem pahalı hem yavaş | bigquery-optimization | bigquery-observability | 3 | no |
| cloudops | Google loglarında bu satırları nasıl ararım | cloud-logging-query-generation | google-cloud-scc-query | 2 | no |
| cloudops | gcp metrik anomali bul | cloud-monitoring-metric-anomaly | cloud-monitoring-metric-selection | 3 | no |
| cloudops | Cloud Run giderse bana haber versin | cloud-run-alert-configuration | cloud-run-basics | 2 | no |
| cloudops | Yük arttı ama MIG neden büyümedi | compute-mig-autoscaling-troubleshooting | none | absent | no |
| cloudops | İleri tarihli işlem kapasitesi ayır | compute-future-reservations | compute-on-demand-reservations | absent | no |
| cloudops | Gelecek ay için şimdiden VM ayıralım | compute-future-reservations | compute-vm-creation | absent | no |
| contacts | twilio toplu arama yap | twilio-conference-calls | twilio-enterprise-knowledge | absent | no |
| contacts | Telefonda üç kişiyi aynı görüşmeye alalım | twilio-conference-calls | twilio-call-recordings | absent | no |
| contacts | Aynı mesajı şablondan atalım Twilio'da | twilio-content-template-builder | twilio-send-message | 2 | no |
| contacts | Twilio'da müşteri ne konuştuğumuzu tekrar anlatmasın | twilio-conversation-memory | twilio-customer-support-architect | 6 | no |
| contacts | Aramalarda ne konuşulmuş Twilio çıkarsın | twilio-conversation-intelligence | twilio-call-recordings | 4 | no |
| contacts | Twilio ile telefon operatörünü sorgula | twilio-lookup-phone-intelligence | twilio-conversation-intelligence | absent | no |
| contacts | Bu hat hangi operatörde Twilio'dan baksana | twilio-lookup-phone-intelligence | twilio-cli-reference | 3 | no |
| contacts | Send a code through Twilio Verify | twilio-verify-send-otp | twilio-migrate-messaging-to-verify | 2 | no |
| contacts | Twilio ile dış arama başlat | twilio-voice-outbound-calls | twilio-enterprise-knowledge | absent | no |
| contacts | twilio dis arama yap | twilio-voice-outbound-calls | twilio-enterprise-knowledge | absent | no |
| contacts | Twilio bu numarayı arasın | twilio-voice-outbound-calls | twilio-account-setup | absent | no |
| contacts | WhatsApp göndericisini Twilio'ya kaydet | twilio-whatsapp-manage-senders | twilio-whatsapp-send-message | 2 | no |
| contacts | WhatsApp'tan göndereceğimiz hattı tanıtalım | twilio-whatsapp-manage-senders | twilio-whatsapp-send-message | 2 | no |
| contacts | Twilio üzerinden WhatsApp mesajı yolla | twilio-whatsapp-send-message | twilio-send-message | 2 | no |
| contacts | Şunu WhatsApp'tan müşteriye iletiver | twilio-whatsapp-send-message | twilio-whatsapp-manage-senders | 2 | no |
| contacts | SendGrid ile gelen e-postayı ayrıştır | twilio-sendgrid-inbound-parse | twilio-sendgrid-email-send | 5 | no |
| contacts | SendGrid'e gelen mailin gövdesini nasıl alırım | twilio-sendgrid-inbound-parse | twilio-sendgrid-email-send | 6 | no |
| contacts | SendGrid mail teslim olunca sunucumuza söylesin | twilio-sendgrid-webhooks | twilio-sendgrid-email-send | absent | no |
| contacts | SendGrid engellenen alıcı listesini yönet | twilio-sendgrid-suppressions | twilio-sendgrid-deliverability-advisor | 2 | no |
| contacts | SendGrid kimlere artık mail atmıyor | twilio-sendgrid-suppressions | twilio-sendgrid-email-send | absent | no |
| contacts | SendGrid mailleri neden gereksize düşüyor | twilio-sendgrid-deliverability-advisor | twilio-sendgrid-email-send | 2 | no |
| contacts | TaskRouter işi boşta olan temsilciye yönlendirsin | twilio-taskrouter-routing | twilio-whatsapp-send-message | 2 | no |
| contacts | Get a Twilio phone number | twilio-numbers-senders | twilio-lookup-phone-intelligence | 2 | no |
| contacts | twilio numara al | twilio-numbers-senders | twilio-voice-twiml | absent | no |
| contacts | Twilio'dan yeni bir hat lazım | twilio-numbers-senders | twilio-cli-reference | absent | no |
| contacts | Twilio kuruluş ayarlarını yapılandır | twilio-organizations-setup | twilio-account-setup | 2 | no |
| contacts | Stripe'ı bağlamadan önce adımları yazalım | stripe-implementation-planner | stripe-apps | 5 | no |
| contacts | stripe connect dogrulama bilgileri | connect-required-verification-information | connect-recommend | 2 | no |
| ide | kutuphane surum cakismasi | dependency-conflict-resolver | none | absent | no |
| ide | İki paket farklı sürüm istiyor ne yapalım | dependency-conflict-resolver | none | absent | no |
| ide | Geliştirme konteynerini ayarla | devcontainer | ci-cd-containerization-advisor | absent | no |
| ide | Projeyi konteynerde geliştirelim | devcontainer | ci-cd-containerization-advisor | absent | no |
| ide | Spring kodunu Kotlin kurallarına göre düzenle | kotlin-idiomatic-refactorer-spring-aware | spring-kotlin-code-review | 2 | no |
| ide | Spring'deki bu kod daha Kotlin gibi olsun | kotlin-idiomatic-refactorer-spring-aware | spring-kotlin-code-review | 2 | no |
| ide | Bu uzun hata çıktısında asıl neresi patlamış | stacktrace-log-triage | none | absent | no |
| ide | Bu işlemler hep beraber geri alınsın nasıl kurgularız | transaction-consistency-designer | none | absent | no |
| ide | Canlı ortam kesintisine müdahale et | production-incident-responder | none | absent | no |
| ide | Canlı sistem gitmiş ilk neye bakalım | production-incident-responder | none | absent | no |
| ide | Integrate metrics and tracing | observability-integrator | metrics | 2 | no |
| ide | İz ve ölçümleri uygulamaya entegre et | observability-integrator | effort | absent | no |
| ide | Sürümü artırınca nereler bozulur | upgrade-breaking-change-navigator | none | absent | no |
| ide | Projeye genel bir kod denetimi lazım | codebase-audit | code-reviewer | 5 | no |
| ide | Komut satırı aracını uçtan uca test et | cli-e2e-test | tui-tester | 2 | no |
| ide | Terminal aracını gerçek kullanıcı gibi deneyelim | cli-e2e-test | agent-tui | 3 | no |
| ide | Author a behavioral evaluation for Gemini CLI | behavioral-evals | tui-tester | absent | no |
| ide | Gemini CLI davranış değerlendirmesi yaz | behavioral-evals | tui-tester | absent | no |
| ide | gemini davranis testi | behavioral-evals | tui-tester | absent | no |
| ide | Gemini'nin nasıl davrandığını ölçen örnek hazırlayalım | behavioral-evals | gemini-interactions-api | absent | no |
| ide | Bu özellik projenin neresinde çalışıyor | code_explorer | implement-feature | 3 | no |
| ide | Open a new pull request | pr-creator | yeet | 2 | no |
| ide | Değişiklikleri PR yapalım | pr-creator | prs | absent | no |
| ide | Aynı işi iki yerde mi yapmışız | review-duplication | none | absent | no |
| ide | Teknik şartname oluştur | spec_generator | pr-creator | absent | no |
| ide | spec hazirla | spec_generator | none | absent | no |
| ide | Fikri teknik gereksinimlere dökelim | spec_generator | effort | absent | no |
| ide | arayuz metin kontrolu | string-reviewer | none | absent | no |
| ide | Ekranda yazan cümleler anlaşılır mı | string-reviewer | gws-slides | absent | no |
| ide | Manage Gemini CLI memory | memory | tui-tester | 3 | no |
| ide | Gemini CLI hafızasını yönet | memory | tui-tester | 2 | no |
| ide | Gemini bunu sonraki sefer de hatırlasın | memory | none | absent | no |
| telemetry | Datadog ajanını yükle | agent-install | datadog-app | 5 | no |
| telemetry | Makineye Datadog'u bağlayalım | agent-install | datadog-app | absent | no |
| telemetry | Datadog maliyet artışını araştır | cost-spike-investigation | dd-openai-usage-and-cost | 2 | no |
| telemetry | datadog fatura artti neden | cost-spike-investigation | dd-github-costs-onboarding | 4 | no |
| telemetry | Datadog'a bu ay ne oldu da bu kadar yazdı | cost-spike-investigation | onboarding-summary-otel | absent | no |
| telemetry | Set up my Datadog account | dd-account-setup | dd-aws-integration | absent | no |
| telemetry | Datadog hesabımı yapılandır | dd-account-setup | dd-orchestrator | absent | no |
| telemetry | datadog hesap ayarlari | dd-account-setup | datadog-app | absent | no |
| telemetry | Google faturamı Datadog'da izlemek istiyorum | dd-gcp-ccm | dd-gcp-integration | absent | no |
| telemetry | Track GitHub spend with Datadog | dd-github-costs-onboarding | dd-github-onboarding | 2 | no |
| telemetry | github fatura datadog bagla | dd-github-costs-onboarding | dd-github-onboarding | 2 | no |
| telemetry | Testlerin kapsadığı satırları Datadog'da görelim | dd-instrument-code-coverage | dd-instrument-test-optimization | 2 | no |
| telemetry | Datadog'da dün ne yazmış bulsana | dd-logs | onboarding-summary-otel | absent | no |
| telemetry | OTel'den veri akmıyor bi bak | troubleshoot-otel | verify-otel | 2 | no |
| telemetry | clickhouse mimari oner | clickhouse-architecture-advisor | infra-clickhouse | 3 | no |
| telemetry | ClickHouse'u kaç makineye nasıl kuralım | clickhouse-architecture-advisor | infra-clickhouse | 3 | no |
| azure | Azure'un bana önerdiği ilk düzeltmeler neler | azure-advisor | azure-local | absent | no |
| azure | azure oncesi kod hazir mi | azure-app-onboard-prereq | azure-kubernetes-automatic-readiness | absent | no |
| azure | Altyapıya dokunmadan uygulama Azure'a uygun mu bak | azure-app-onboard-prereq | azure-kubernetes-automatic-readiness | 6 | no |
| azure | Azure'da bana bir sunucu kaldıralım | azure-compute | azure-local | 3 | no |
| azure | Azure'daki uygulama az önce çöktü sebebi ne | azure-diagnostics | aks-troubleshooting | 2 | no |
| azure | Mevcut AKS kümesine API yayımla | azure-kubernetes-app-deploy | azure-kubernetes | 2 | no |
| azure | Azure'da neler açık hepsini göster | azure-resource-lookup | azure-local | 2 | no |
| azure | Azure'a basmadan ayarlar sağlam mı bakalım | azure-validate | azure-local | 2 | no |
| azure | Python'da Azure kullanıcının ne istediğini anlasın | azure-ai-language-conversations-py | azure-ai-ml-py | absent | no |
| azure | Python'dan Azure tablosuna bakacağım | azure-data-tables-py | azure-ai-ml-py | 4 | no |
| azure | Azure tabloya Java'dan yeni kayıt atalım | azure-data-tables-java | azure-ai-formrecognizer-java | 2 | no |
| office | adobe toplu fotograf renk ayari | adobe-batch-edit-photos | adobe-retouch-portraits | 3 | no |
| office | Adobe'de hepsinin ışığını bir seferde eşitleyelim | adobe-batch-edit-photos | adobe-retouch-portraits | 4 | no |
| office | canva marka uyum kontrolu | canva-brand-check | canva-implement-feedback | 2 | no |
| office | canva tasarimimi yorumla | canva-design-feedback | canva-implement-feedback | absent | no |
| office | Canva'daki afişte sence neyi düzeltmeliyim | canva-design-feedback | canva-edit-design | 3 | yes |
| office | canvada baslik duzelt | canva-edit-design | none | absent | no |
| office | Bu tablodaki verilere güvenebilir miyim | analyze-data-quality | visualize-data | 5 | no |
| office | raporu google docs yap | report-to-google-doc | google-docs | 2 | no |
| office | rapordan google slides hazirla | report-to-google-slides | google-slides | 2 | no |
| office | Dropbox karmakarışık dosyaları gruplasana | organize-dropbox-folder | collect-files-with-request | 2 | no |
| office | Figma üzerinde akış diyagramı oluştur | figma-generate-diagram | figma-generate-design | 2 | no |
| office | Bu akışı Figma'da kutularla göstersene | figma-generate-diagram | figma-generate-design | 3 | no |
| office | Figma ekranını SwiftUI'a dönüştür | figma-swiftui | swiftui-performance-audit | 2 | yes |
| office | Drive'da bırakılan nota dönelim | google-drive-comments | none | absent | no |

## Implementation and reproduction

The additional local model is multilingual E5 small, a pretrained quantized ONNX encoder. Queries and passages use separate prefixes. E5 can adjust ordering by up to 0.10. Candidate admission considers absolute similarity and separation from the catalog median. Action and object cues, inflected names and SDK languages remain separate inputs. Exact skill requests retain priority. Model weights were not trained on these prompts. Repeated public benchmark runs reused unchanged embedding batches and translations in a temporary external cache. The app performs local inference and does not depend on that cache.

With all model files installed, run `python -m tools.ranking CACHE --field` or add `--group office` to select the office check. The additional prompts are in `tools/field.psv`. They are not read by the desktop ranker. The baseline used the same runner and snapshot files with the 1.3 retrieval implementation. Use the [cache format](VALIDATION-1.2.md) from the earlier evaluation. Each repository contributes at most one candidate per folder label with preference given to standalone skills. Counts describe each group separately. No global deduplication is implied.

| Group | File | Pinned snapshot | Entries |
| --- | --- | --- | ---: |
| cloudops | google_skills.json | [google/skills · 4f45609398](https://github.com/google/skills/tree/4f45609398939b38c39045e4c1d0a184b99838ac) | 243 |
| contacts | twilio_skills.json | [twilio/skills · 0deeebc505](https://github.com/twilio/skills/tree/0deeebc5056035b3c2ad79542d0d2847d89a82ae) | 57 |
| contacts | stripe_ai.json | [stripe/ai · 8d96446740](https://github.com/stripe/ai/tree/8d96446740143586ef7f4d88e65873669764ab8b) | 11 |
| ide | jetbrains_skills.json | [jetbrains/skills · 3f53782dec](https://github.com/jetbrains/skills/tree/3f53782dec7b5424bf6e8efbb90a46ee26f31798) | 130 |
| ide | google-gemini_gemini-cli.json | [google-gemini/gemini-cli · 84cf74b131](https://github.com/google-gemini/gemini-cli/tree/84cf74b131c2fce9c57d6f7aa7fff2602149b146) | 25 |
| telemetry | datadog-labs_agent-skills.json | [datadog-labs/agent-skills · 372b6edd88](https://github.com/datadog-labs/agent-skills/tree/372b6edd884d134670e8c7a88f9d12deb3d3d4f3) | 103 |
| telemetry | clickhouse_agent-skills.json | [clickhouse/agent-skills · 1b0fead245](https://github.com/clickhouse/agent-skills/tree/1b0fead245915cea4521b5dd1afc880401e32dfa) | 11 |
| azure | microsoft_skills.json | [microsoft/skills · a50fc3f32c](https://github.com/microsoft/skills/tree/a50fc3f32c922763fef923d8ce4623fd5badbf73) | 214 |
| office | openai_plugins.json | [openai/plugins · 9eb71b6f05](https://github.com/openai/plugins/tree/9eb71b6f05d57134d5f7ec35875f9e6bf0338eb4) | 430 |
