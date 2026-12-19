# Task ranking evaluation · 1.3

## What changed

The local ranker restores common Turkish spellings for optional translation. It also embeds a short version of the request with the operation and product terms alongside the complete query. The original wording remains available. The focused representation can increase semantic similarity by a quarter of the gap. Ranking now compares unrounded scores before the display cap. Explicit skill references retain priority. Model weights are unchanged.

## All 17 first-choice misses from 1.2

Each original error was reproduced in its original 255-entry catalog before the change. The explanations describe observed retrieval behavior and the corrective signal. Several tasks have more than one plausible tool.

| Request | Previous first | Verified first | Evidence and correction |
| --- | --- | --- | --- |
| aks faturasini dusurmek istiyorum | none | aks-cost-optimization | Translation lost the AKS acronym and the cost objective. Recognize expenditure reductions before translating. |
| Troubleshoot failing pods on Azure Kubernetes Service | azure-kubernetes | aks-troubleshooting | Cluster creation beat incident recovery. Expand the service acronym and distinguish failing pods from setup. |
| AKS üzerinde başlamayan podları incele | azure-kubernetes-automatic-readiness | aks-troubleshooting | Readiness edged out troubleshooting. Connect failed starts and inflected pod names to incident analysis. |
| Python ile Azure AI üzerinden ses kaydını yazıya dök | azure-speech-to-text-rest-py | azure-ai-transcription-py | A generic speech REST client won on speech and text matches. Add transcription as a separate action. Short recordings remain ambiguous. |
| python azure ile dokuman cevirisi yap | azure-mgmt-fabric-py | azure-ai-translation-document-py | The translation lost both document and translation. Match the object with the conversion verb. |
| python azure ile yorumlarin duygusunu bul | azure-ai-language-conversations-py | azure-ai-textanalytics-py | Sentiment became a generic feeling. Match sentiment analysis independently from language conversations. |
| Query Azure Monitor logs from Java | azure-monitor-ingestion-java | azure-monitor-query-java | Both Java tools displayed 0.99 and folder order decided. Rank by full precision before clipping. |
| azure kaynak haritasi ciz | azure-local | azure-resource-visualizer | The ASCII verb for drawing was missed. Recognize resource diagrams and restore Turkish characters. |
| azure kota sinirini nereden gorurum | azure-local | azure-quotas | The ASCII request triggered no translation. Recognize the quota noun and informal question words. |
| Azure kaynaklarının uyumluluk durumunu denetle | azure-app-onboard-prereq | azure-compliance | Resource became source and compliance became compatibility. Preserve the compliance and audit intent. |
| Isolate the root cause of a recurring software defect | none | diagnosing-bugs | An English root-cause request returned nothing. Expand diagnosis while separating bug triage from debugging. |
| Tekrarlanan hatanın kök nedenini araştır | research | diagnosing-bugs | Generic research ranked above diagnosis. Prefer the cause of the error when both are present. |
| yazilimdaki bug neden oluyor bul | none | diagnosing-bugs | Translation lost the software defect. Retain the explicit bug and causal question. |
| İş alanı için ortak kavramları ve alan modelini oluştur | pydantic-models-py | domain-modeling | Domain became field and generic models won. Connect shared vocabulary with domain modeling. |
| Split this specification into independent work tickets | implement | to-tickets | Implementation outranked splitting work. Match a decomposition verb with the requested tickets. |
| speci ticketlara ayir | implement-spec | to-tickets | Inflected tickets and the ASCII verb for splitting were missed. Extract the action despite endings. |
| Çekme isteğinin açıklamasını hazırla | handoff | pr | Translation interpreted withdrawal literally. Combine pull request and body cues before translation. |

## Evaluation design

- **Regression suite** includes 750 existing requests. All 40 labeled local tasks on 68 installed entries retained their correct first choice.
- **Development** uses 264 prompts on Google Workspace and AWS. Earlier results informed phrase handling and filtering. One unrelated cooking question shared only “how long” with a meeting description.
- **Reserved comparison** uses 356 prompts including 36 unrelated controls. The Android, development workflow and service catalogs use six other repositories. The Microsoft SDK catalog reuses the Microsoft snapshot with 20 new intents. Two targets also appeared in the older suite. The first comparison was recorded before using any of the three new misses that had previously been correct.
- **Follow-up** addresses those three regressions. Two ASCII requests missed Turkish detection and a request for code review was mistaken for writing a plan. Phone verification and asking for review now carry their own action cues. All three groups were rerun. The follow-up is a regression result.
- **Rephrasing** adds 68 prompts on the original platform catalog. These test 13 previously missed intents plus four nearby alternatives. The set tests different phrasing on known tasks.

The 688 new prompts consist of 157 labeled intents and 15 unrelated scenarios with four variants each. A group has a single reference folder for each labeled task. These are manually written requests and correlated paraphrases. Score changes on this sample may not generalize. The revised runner uses the same catalogs and prompts for both versions. Tests compare recommendation order without executing third-party skills.

## Results

Each arrow compares 1.2 with 1.3. Gains and losses count changes to the first choice. The last column counts unrelated prompts receiving any suggestion.

| Set | Labeled | First | First three | Gains | Losses | Unwanted / controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Legacy | 268 | 257 → 257 | 267 → 267 | 0 | 0 | 0 → 0 / 20 |
| Prior technical | 324 | 261 → 263 | 299 → 299 | 2 | 0 | 0 → 0 / 18 |
| Prior platform | 108 | 91 → 108 | 99 → 108 | 17 | 0 | 0 → 0 / 12 |
| Workspace | 120 | 80 → 106 | 92 → 114 | 27 | 1 | 1 → 0 / 12 |
| AWS | 120 | 94 → 107 | 106 → 114 | 14 | 1 | 0 → 0 / 12 |
| Development combined | 240 | 174 → 213 | 198 → 228 | 41 | 2 | 1 → 0 / 24 |
| ↳ English | 60 | 57 → 57 | 59 → 59 | 0 | 0 | 1 → 0 / 6 |
| ↳ Turkish | 60 | 49 → 54 | 55 → 59 | 5 | 0 | 0 → 0 / 6 |
| ↳ ASCII Turkish | 60 | 37 → 55 | 47 → 56 | 19 | 1 | 0 → 0 / 6 |
| ↳ Conversational Turkish | 60 | 31 → 47 | 37 → 54 | 17 | 1 | 0 → 0 / 6 |
| Android and workflows | 120 | 94 → 93 | 102 → 102 | 2 | 3 | 0 → 0 / 12 |
| Services | 120 | 98 → 100 | 109 → 109 | 2 | 0 | 0 → 0 / 12 |
| Azure SDK | 80 | 67 → 69 | 76 → 77 | 2 | 0 | 0 → 0 / 12 |
| ↳ English | 20 | 20 → 20 | 20 → 20 | 0 | 0 | 0 → 0 / 3 |
| ↳ Turkish | 20 | 18 → 19 | 20 → 20 | 1 | 0 | 0 → 0 / 3 |
| ↳ ASCII Turkish | 20 | 16 → 17 | 19 → 19 | 1 | 0 | 0 → 0 / 3 |
| ↳ Conversational Turkish | 20 | 13 → 13 | 17 → 18 | 0 | 0 | 0 → 0 / 3 |
| Reserved first comparison | 320 | 259 → 262 | 287 → 288 | 6 | 3 | 0 → 0 / 36 |
| ↳ English | 80 | 76 → 76 | 80 → 80 | 0 | 0 | 0 → 0 / 9 |
| ↳ Turkish | 80 | 67 → 68 | 72 → 72 | 2 | 1 | 0 → 0 / 9 |
| ↳ ASCII Turkish | 80 | 69 → 69 | 76 → 75 | 2 | 2 | 0 → 0 / 9 |
| ↳ Conversational Turkish | 80 | 47 → 49 | 59 → 61 | 2 | 0 | 0 → 0 / 9 |
| Reserved follow-up | 320 | 259 → 265 | 287 → 290 | 6 | 0 | 0 → 0 / 36 |
| Rephrasing | 68 | 38 → 54 | 48 → 60 | 16 | 0 | — |
| ↳ English | 17 | 14 → 14 | 16 → 16 | 0 | 0 | — |
| ↳ Turkish | 17 | 9 → 15 | 13 → 17 | 6 | 0 | — |
| ↳ ASCII Turkish | 17 | 7 → 16 | 10 → 17 | 9 | 0 | — |
| ↳ Conversational Turkish | 17 | 8 → 9 | 9 → 10 | 1 | 0 | — |
| All new including development and follow-up | 628 | 471 → 532 | 533 → 578 | 63 | 2 | 1 → 0 / 60 |
| ↳ English | 157 | 147 → 147 | 155 → 155 | 0 | 0 | 1 → 0 / 15 |
| ↳ Turkish | 157 | 125 → 138 | 140 → 148 | 13 | 0 | 0 → 0 / 15 |
| ↳ ASCII Turkish | 157 | 113 → 142 | 133 → 150 | 30 | 1 | 0 → 0 / 15 |
| ↳ Conversational Turkish | 157 | 86 → 105 | 105 → 125 | 20 | 1 | 0 → 0 / 15 |

## Remaining first-choice errors across new tasks

The next table includes all misses in the latest run. A missing target is outside the returned list of up to six. The Java and Python SDK groups still expose confusion between related services. The transcription SDK and the short speech REST client are especially close. Unspecified products in conversational requests remain difficult.

| Set | Task | Target | First suggestion | Target rank |
| --- | --- | --- | --- | ---: |
| workspace | Reply to everyone on a Gmail thread | gws-gmail-reply-all | gws-gmail-reply | 2 |
| workspace | Bugün hangi maillere bakmam lazım | gws-gmail-triage | recipe-draft-email-from-doc | absent |
| workspace | pcdeki dosyayi drivea at | gws-drive-upload | none | absent |
| workspace | Google E-Tablolar belgesinin sonuna satır ekle | gws-sheets-append | gws-docs-write | 2 |
| workspace | Şunu da tablonun en altına yazalım | gws-sheets-append | gws-docs-write | 2 |
| workspace | Şu listedekilerin hepsini aynı toplantıya çağıralım | recipe-batch-invite-to-event | recipe-reschedule-meeting | 2 |
| workspace | Formu dolduranlar ne yazmış | recipe-collect-form-responses | gws-forms | 3 |
| workspace | Bu göndericiden gelenler otomatik ayrılsın | recipe-create-gmail-filter | none | absent |
| workspace | izindeyim otomatik mail cevabi kur | recipe-create-vacation-responder | recipe-draft-email-from-doc | absent |
| workspace | Teslim tarihi geçen ne kaldı | recipe-review-overdue-tasks | none | absent |
| workspace | Gelen e-posta eklerini Drive'a kaydet | recipe-save-email-attachments | recipe-email-drive-link | 2 |
| workspace | Faturalar ekte gelmiş Drive'a atsana | recipe-save-email-attachments | none | absent |
| workspace | Yinelenen takvim etkinliği oluştur | recipe-schedule-recurring-event | gws-calendar-insert | 2 |
| workspace | Google kişilerini tabloyla eşitle | recipe-sync-contacts-to-sheet | gws-people | 2 |
| aws | Run a query using Athena | querying-aws-athena | querying-data-lake | 2 |
| aws | Athena üzerinden sorgu çalıştır | querying-aws-athena | querying-data-lake | 2 |
| aws | Şu veriye Athena'dan bakalım | querying-aws-athena | querying-data-lake | 2 |
| aws | Dünün hatalarını CloudWatch'ta bulsana | querying-aws-cloudwatch | troubleshooting-application-failures | 5 |
| aws | Query my Redshift database | querying-aws-redshift | redshift-guide | 4 |
| aws | Redshift veritabanında sorgu çalıştır | querying-aws-redshift | redshift-guide | 6 |
| aws | redshift sql sonucu getir | querying-aws-redshift | querying-data-lake | 2 |
| aws | Şu SQL'i Redshift'te koştursana | querying-aws-redshift | querying-data-lake | 2 |
| aws | AWS'de düzgün ayarlarla bir EC2 kaldıralım | launching-ec2-instance-with-best-practices | setting-up-ec2-instance-profiles | 2 |
| aws | msk kafka kumesi ayarla | managing-amazon-msk | migrate-to-msk | absent |
| aws | Kafka zaten MSK'de ayarlarına bakalım | managing-amazon-msk | migrate-to-msk | absent |
| aws | Ambarı artık Redshift'e alsak | migrating-to-amazon-redshift | redshift-guide | 2 |
| aws | gcpden awse gecelim | gcp-to-aws | migrate-to-msk | 6 |
| development | Investigate Android ANRs | anr-audit-and-fix | android-profiler | 2 |
| development | Android yanıt vermiyor hatasını gider | anr-audit-and-fix | testing-setup | 6 |
| development | Uygulama donup yanıt vermiyor diyor | anr-audit-and-fix | inngest-api | absent |
| development | Android'de ekranı kenardan kenara kullan | edge-to-edge | ios-to-android | absent |
| development | İçerik durum çubuğunun arkasına kadar uzansın | edge-to-edge | none | absent |
| development | Compose'da kaydırırken çok takılıyor | jetpack-compose-performance | none | absent |
| development | Media3 oynatıcıdan TV'ye yayın atalım | media3-cast-integration | leanback-to-compose-tv-migration | 2 |
| development | Saatte küçük bir araç gözüksün | wear-widgets | none | absent |
| development | ink firca yap | ink-custom-brush-builder | ink-app-builder | 2 |
| development | Ink'te kendi fırçamı nasıl yaparım | ink-custom-brush-builder | ink-app-builder | 2 |
| development | Write a detailed implementation plan | writing-plans | executing-plans | 2 |
| development | Hazır geliştirme planını uygula | executing-plans | finishing-a-development-branch | 4 |
| development | review yorumlarina bak | receiving-code-review | none | absent |
| development | PR'a yorum gelmiş haklılar mı bakalım | receiving-code-review | verification-before-completion | absent |
| development | Request a review of my implementation | requesting-code-review | receiving-code-review | 2 |
| development | bitti demeden kontrol et | verification-before-completion | none | absent |
| development | Oldu mu son kez kanıtıyla bakalım | verification-before-completion | none | absent |
| development | Bunu bir daha kullanmak için skill yapalım | writing-skills | brainstorming | absent |
| development | Inngest çalışırken ekranda anlık ilerleme görelim | inngest-realtime | inngest-steps | 2 |
| development | Inngest ara katmanı ekle | inngest-middleware | inngest-setup | absent |
| development | Inngest eşzamanlı çalışma sınırını ayarla | inngest-flow-control | inngest-steps | 2 |
| development | Inngest'te aynı anda en fazla beş iş dönsün | inngest-flow-control | inngest-steps | absent |
| development | Inngest'i sıfırdan bağlayalım | inngest-setup | inngest-api | absent |
| development | Inngest üçte kalmış dörde alalım | inngest-v3-v4-migration | none | absent |
| services | Speed up Elasticsearch queries | elasticsearch-query-optimization | elasticsearch-esql | 2 |
| services | Elasticsearch dizinini yeniden indeksle | elasticsearch-reindex | elasticsearch-search-relevance | 6 |
| services | Elastic'te eski indeksi yenisine aktaralım | elasticsearch-reindex | elasticsearch-index-design | 2 |
| services | elastic mapping hazirla | elasticsearch-index-design | elasticsearch-onboarding | 3 |
| services | Elastic'te alan tiplerini nasıl kurgulasak | elasticsearch-index-design | elasticsearch-onboarding | absent |
| services | Alakasız şeyler aramada en üste geliyor | elasticsearch-search-relevance | none | absent |
| services | Elasticsearch veri alım hattı kur | elasticsearch-ingest | elasticsearch-onboarding | absent |
| services | Veri Elastic'e girerken işlensin | elasticsearch-ingest | elasticsearch-esql | 5 |
| services | Bu işi Kibana'da otomatik akışa bağlayalım | kibana-workflows | kibana-context-engine | 2 |
| services | Benzer sorulara tekrar model çağırmadan Redis'ten dönelim | redis-semantic-cache | redis-core | absent |
| services | Asistan eski konuşmaları Redis'te hatırlasın | add-agent-memory | add-redis-iris | 2 |
| services | Redis ile istekleri niyete göre yönlendir | add-intent-router | redis-connections | 5 |
| services | Redis isteğin amacına bakıp doğru yere yollasın | add-intent-router | redis-observability | 4 |
| services | PostHog'dan kullanıcılara bir soru soralım | posthog-survey-creator | user-deep-dive | 2 |
| services | Müşteri hesabı için devir notu hazırla | account-handover | posthog-customer-deep-dive | 2 |
| services | musteri hesap devri yap | account-handover | posthog-customer-deep-dive | 2 |
| services | Bu müşteriyi başka ekip arkadaşıma devrediyorum | account-handover | posthog-customer-deep-dive | absent |
| services | kullanici detay analizi yap | user-deep-dive | workload-analysis | 2 |
| services | Gelen satış fırsatını değerlendir | inbound-lead | none | absent |
| services | Bize yazan bu aday müşteriyle ilgilenelim | inbound-lead | posthog-customer-deep-dive | absent |
| sdk | TypeScript uygulamamda Azure sakıncalı içeriği ayıklasın | azure-ai-contentsafety-ts | azure-cosmos-ts | absent |
| sdk | python azure uygunsuz icerik kontrolu | azure-ai-contentsafety-py | azure-messaging-webpubsubservice-py | absent |
| sdk | Python ile Azure üzerinden görüntü analizi yap | azure-ai-vision-imageanalysis-py | azure-ai-contentunderstanding-py | 2 |
| sdk | Python'da fotoğrafta ne olduğunu Azure söylesin | azure-ai-vision-imageanalysis-py | azure-ai-contentunderstanding-py | 2 |
| sdk | Azure'da faturayı alanlarına ayıran TypeScript örneği var mı | azure-ai-document-intelligence-ts | azure-storage-queue-ts | absent |
| sdk | java azure monitor log yukle | azure-monitor-ingestion-java | azure-monitor-query-java | 2 |
| sdk | python azure monitor loglarda ara | azure-monitor-query-py | azure-monitor-ingestion-py | 2 |
| sdk | Dünkü logları Azure Monitor'dan Python'la çekelim | azure-monitor-query-py | azure-monitor-ingestion-py | 2 |
| sdk | TypeScript'te Azure Storage kuyruğuna bakalım | azure-storage-queue-ts | azure-storage | 2 |
| sdk | Azure Files'taki ortak klasöre Python'dan bakayım | azure-storage-file-share-py | azure-storage-file-datalake-py | 2 |
| sdk | Python'dan Azure AI Search'te belge nasıl bulurum | azure-search-documents-py | azure-ai | 2 |
| rephrased | Cut the AKS bill | aks-cost-optimization | aks-troubleshooting | 2 |
| rephrased | AKS harcamalarını nasıl azaltabiliriz | aks-cost-optimization | cost-optimization | 2 |
| rephrased | Transcribe a long interview with speaker labels in Python using Azure | azure-ai-transcription-py | azure-speech-to-text-rest-py | 2 |
| rephrased | Python kullanarak Azure ile konuşmacılara göre ses kaydını metne aktar | azure-ai-transcription-py | azure-speech-to-text-rest-py | 2 |
| rephrased | azure python uzun ses kaydini yaziya cevir | azure-ai-transcription-py | azure-speech-to-text-rest-py | 2 |
| rephrased | Python'da Azure toplantıyı kim ne dedi diye yazsın | azure-ai-transcription-py | azure-mgmt-botservice-py | absent |
| rephrased | Use Azure with Python to classify positive and negative reviews | azure-ai-textanalytics-py | azure-ai-contentsafety-py | 5 |
| rephrased | Azure ve Python'la müşteriler memnun mu yorumlardan anlayalım | azure-ai-textanalytics-py | azure-mgmt-apicenter-py | absent |
| rephrased | Java'dan Azure Monitor'a bakıp dün ne olmuş çekelim | azure-monitor-query-java | azure-monitor-ingestion-java | 2 |
| rephrased | Azure kaynaklarında kurallara aykırı bir şey var mı | azure-compliance | azure-local | absent |
| rephrased | Uygulama arada bir patlıyor bunun sebebi ne | diagnosing-bugs | troubleshoot-observability | absent |
| rephrased | Bu işte kullandığımız terimleri tek sözlükte oturtalım | domain-modeling | none | absent |
| rephrased | Şu plandan tek tek takip edilecek işler çıkar | to-tickets | wayfinder | absent |
| rephrased | Python'dan Azure'a tek bir cümle yollayıp çevirelim | azure-ai-translation-text-py | azure-ai-transcription-py | 6 |

## Reproduce the new evaluations

Use the cache format in [the 1.2 report](VALIDATION-1.2.md). Load the four pretrained models with the explicit model command. Run `python -m tools.ranking CACHE --everyday` or select one group with `--group`. Labels and prompts are in `tools/everyday.psv` and `tools/rephrased.psv`. The two prompt files are evaluation data only. The desktop ranker does not load either file.

For new catalogs, prefer standalone skill paths and keep one folder per repository and label. The rephrasing group retains the old platform catalog without deduplication. The final check repeated the platform and installed collections, the operations group and queries affected by the question-word and spelling fixes. Catalog snapshots stay outside the archive.

| Group | Cache filename | Revision | Candidates |
| --- | --- | --- | ---: |
| workspace | googleworkspace_cli.json | [googleworkspace/cli · a03c82b813](https://github.com/googleworkspace/cli/tree/a03c82b813732736e64d62910fd98f48b01a40c7) | 95 |
| aws | aws_agent-toolkit-for-aws.json | [aws/agent-toolkit-for-aws · 2811a318fb](https://github.com/aws/agent-toolkit-for-aws/tree/2811a318fb6df2d47f7c39f0126e1937d3ed64ec) | 187 |
| development | android_skills.json | [android/skills · 8e780adf75](https://github.com/android/skills/tree/8e780adf75c24cefcd8d0f239c4b9cd0a4227724) | 44 |
| development | obra_superpowers.json | [obra/superpowers · 522986dabe](https://github.com/obra/superpowers/tree/522986dabe61efd8bee711a6ffe30df679cf6195) | 15 |
| development | inngest_inngest-skills.json | [inngest/inngest-skills · 082798a627](https://github.com/inngest/inngest-skills/tree/082798a627bbe9c3ed3a6638a9f56116a035f122) | 15 |
| services | elastic_agent-skills.json | [elastic/agent-skills · de813e5313](https://github.com/elastic/agent-skills/tree/de813e531355b243860a66a94565fd36a49012e2) | 30 |
| services | redis_agent-skills.json | [redis/agent-skills · 74708dab4b](https://github.com/redis/agent-skills/tree/74708dab4b3f81a9845803c3f642a4f7d443af69) | 14 |
| services | posthog_skills.json | [posthog/skills · 0a7ea109ca](https://github.com/posthog/skills/tree/0a7ea109cac72c6ea1afa974b536b2a16714dc49) | 13 |
| sdk | microsoft_skills.json | [microsoft/skills · a50fc3f32c](https://github.com/microsoft/skills/tree/a50fc3f32c922763fef923d8ce4623fd5badbf73) | 214 |
| rephrased | microsoft_skills.json | [microsoft/skills · a50fc3f32c](https://github.com/microsoft/skills/tree/a50fc3f32c922763fef923d8ce4623fd5badbf73) | 216 |
| rephrased | mattpocock_skills.json | [mattpocock/skills · 6634aff341](https://github.com/mattpocock/skills/tree/6634aff3416b6cd9cc6ac825ab68349096ff35eb) | 39 |
