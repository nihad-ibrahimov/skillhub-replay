# Task ranking evaluation · 1.2

## What changed

Replay uses a pretrained OPUS-MT model locally for Turkish queries when AI is enabled. A bounded translation contributes search terms and a secondary similarity score. Original names, multilingual embeddings and action cues remain available. The ranker recognizes ASCII spellings and case endings, prefers longer Turkish roots and checks explicit programming languages against SDK names. These changes affect task retrieval. The conflict model is unchanged. No model weights were fitted.

## Eight previous misses

Each row shows the first suggestion in 1.1 and the verified first suggestion in 1.2. These are regression tests after inspection.

| Original request | 1.1 | 1.2 | Diagnosis and change |
| --- | --- | --- | --- |
| Şirket üyelerini ve ekip rollerini Better Auth üzerinden yönet | best-practices | organization | General brand guidance outranked membership. Extract organization, team and role terms together. |
| Girişte iki aşamalı doğrulama kullan | none | twoFactor | The second factor was below the retrieval threshold. Match two-step and two-factor phrasing to 2FA. |
| Integrate Better Auth into a fresh application | best-practices | create-auth | Brand overlap favored general advice. Treat fresh application integration as scaffolding. |
| Gelen e-postalara göre işlem yapan bir asistan kur | emailAndPassword | agent-email-inbox | Email and setup language favored password login. Recognize incoming messages as an inbox workflow. |
| Manage Resend from the command line | resend | resend-cli | The product name outweighed the interface. Match command line to CLI and terminal. |
| Komut satırından Resend hesabını yönet | resend | resend-cli | The CLI was absent from the shortlist. Expand the inflected Turkish command-line phrase before retrieval. |
| Expo uygulamasını mağazaya gönder | expo-design-system | eas-app-stores | The Expo name favored design tools. Map store delivery to app store submission. |
| Cloudflare Worker işlemci kullanımını analiz et | frameworks-on-cloudflare | workers-profiling | A short root mapped processor to operation. Use the longer processor root and CPU profiling vocabulary. |

The 74-entry catalog now returns the target first on all 60 prompts, up from 52. A separate rerun caught two regressions. The possessive in “web sitesi” looked like the product Sites, and a request for subtitles favored generic video tools. Both have focused tests.

## Paired results

Each cell compares 1.1 → 1.2 on the same tasks and catalogs. A hit requires the labeled skill folder at the specified rank. A reasonable alternative still counts as a miss. Controls are unrelated requests where any suggestion counts as an error.

| Set | Labeled requests | First | First three | Gained first | Lost first | Unwanted suggestions / controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous suite | 268 | 245 → 257 | 262 → 267 | 12 | 0 | 0 → 0 / 20 |
| Previous suite · english | 134 | 129 → 131 | 134 → 134 | 2 | 0 | 0 → 0 / 10 |
| Previous suite · turkish | 134 | 116 → 126 | 128 → 133 | 10 | 0 | 0 → 0 / 10 |
| Development | 324 | 238 → 261 | 273 → 299 | 30 | 7 | 1 → 0 / 18 |
| Development · english | 108 | 94 → 94 | 106 → 106 | 1 | 1 | 1 → 0 / 6 |
| Development · turkish | 108 | 77 → 89 | 90 → 101 | 12 | 0 | 0 → 0 / 6 |
| Development · informal | 108 | 67 → 78 | 77 → 92 | 17 | 6 | 0 → 0 / 6 |
| Reserved platform | 108 | 80 → 91 | 92 → 99 | 13 | 2 | 0 → 0 / 12 |
| Reserved platform · english | 36 | 30 → 32 | 35 → 35 | 3 | 1 | 0 → 0 / 4 |
| Reserved platform · turkish | 36 | 22 → 30 | 28 → 34 | 8 | 0 | 0 → 0 / 4 |
| Reserved platform · informal | 36 | 28 → 29 | 29 → 30 | 2 | 1 | 0 → 0 / 4 |

The previous suite includes 40 labeled requests on 68 installed entries. The 342 new development prompts span three separate catalogs. Their results informed changes to Turkish handling. The 120 reserved prompts cover a fourth catalog from two additional repositories. Its results were kept separate from tuning. The final run repeats that check after fixing the two older regressions.

Each new intent has English, standard Turkish and informal Turkish variants, including ASCII typing. This gives 144 new labeled intents and 10 unrelated scenarios across 462 prompts. Wording is hand-authored. Variants are correlated and the sample cannot establish real-world accuracy. The catalogs are evaluated separately. Entry counts include related tools and possible copies.

## Remaining first-choice errors on the reserved catalog

| Request | Expected | Suggested | Expected rank |
| --- | --- | --- | ---: |
| aks faturasini dusurmek istiyorum | aks-cost-optimization | none | absent |
| Troubleshoot failing pods on Azure Kubernetes Service | aks-troubleshooting | azure-kubernetes | 2 |
| AKS üzerinde başlamayan podları incele | aks-troubleshooting | azure-kubernetes-automatic-readiness | 2 |
| Python ile Azure AI üzerinden ses kaydını yazıya dök | azure-ai-transcription-py | azure-speech-to-text-rest-py | 3 |
| python azure ile dokuman cevirisi yap | azure-ai-translation-document-py | azure-mgmt-fabric-py | absent |
| python azure ile yorumlarin duygusunu bul | azure-ai-textanalytics-py | azure-ai-language-conversations-py | absent |
| Query Azure Monitor logs from Java | azure-monitor-query-java | azure-monitor-ingestion-java | 2 |
| azure kaynak haritasi ciz | azure-resource-visualizer | azure-local | absent |
| azure kota sinirini nereden gorurum | azure-quotas | azure-local | absent |
| Azure kaynaklarının uyumluluk durumunu denetle | azure-compliance | azure-app-onboard-prereq | 4 |
| Isolate the root cause of a recurring software defect | diagnosing-bugs | none | absent |
| Tekrarlanan hatanın kök nedenini araştır | diagnosing-bugs | research | 2 |
| yazilimdaki bug neden oluyor bul | diagnosing-bugs | none | absent |
| İş alanı için ortak kavramları ve alan modelini oluştur | domain-modeling | pydantic-models-py | 2 |
| Split this specification into independent work tickets | to-tickets | implement | 2 |
| speci ticketlara ayir | to-tickets | implement-spec | 2 |
| Çekme isteğinin açıklamasını hazırla | pr | handoff | absent |

## Rerun

Use the AI files from the model command. The prompt sets are in `tools/technical.psv` and `tools/platform.psv`. Cache each repository as UTF-8 JSON with an array of repository name, commit and a dictionary mapping repository-relative SKILL.md paths to raw text. Keep each cache file outside the project. Snapshots and local skills are excluded from the source archive. The benchmark reads metadata without executing third-party instructions.

```powershell
& $python -m tools.ranking $cache --technical
& $python -m tools.ranking $cache --group platform
```

| Catalog | Cache file | Repository and commit | Entries |
| --- | --- | --- | ---: |
| engineering | flutter_skills.json | [flutter/skills · 4525385100](https://github.com/flutter/skills/tree/4525385100af3536abbe04230bcf2fea265ae56d) | 31 |
| engineering | docker_skills.json | [docker/skills · 8dda0341f9](https://github.com/docker/skills/tree/8dda0341f9789928a2bc94d76b5fa822500ad830) | 11 |
| engineering | denoland_skills.json | [denoland/skills · d5f6ace6b1](https://github.com/denoland/skills/tree/d5f6ace6b113aee71ba5286612fa1bde34c7d102) | 5 |
| engineering | mongodb_agent-skills.json | [mongodb/agent-skills · 8ac2ad547e](https://github.com/mongodb/agent-skills/tree/8ac2ad547e92e29c2c4e4ceb692088a214e14967) | 27 |
| engineering | planetscale_database-skills.json | [planetscale/database-skills · f6ed002d03](https://github.com/planetscale/database-skills/tree/f6ed002d03084cb39c01d1d58904d47a36f5322a) | 4 |
| creative | openai_skills.json | [openai/skills · 49f948faa9](https://github.com/openai/skills/tree/49f948faa9258a0c61caceaf225e179651397431) | 44 |
| creative | anthropics_skills.json | [anthropics/skills · c82f95bc9d](https://github.com/anthropics/skills/tree/c82f95bc9d46711013adb11f692bcd915f559ce0) | 20 |
| creative | google-labs-code_stitch-skills.json | [google-labs-code/stitch-skills · 10b1e077b1](https://github.com/google-labs-code/stitch-skills/tree/10b1e077b1f59054af29a3bce87988741f4784e3) | 16 |
| operations | google-gemini_gemini-skills.json | [google-gemini/gemini-skills · f4f25e3c8b](https://github.com/google-gemini/gemini-skills/tree/f4f25e3c8b55af599231b0a00f97dfd56d031cb2) | 6 |
| operations | langchain-ai_langchain-skills.json | [langchain-ai/langchain-skills · 0bcf6cae16](https://github.com/langchain-ai/langchain-skills/tree/0bcf6cae1656b34312d653cbed319982fee79e46) | 31 |
| operations | browserbase_skills.json | [browserbase/skills · bac30e2664](https://github.com/browserbase/skills/tree/bac30e266488dc133cb8fa6d45638a05600acfe4) | 19 |
| operations | coreyhaines31_marketingskills.json | [coreyhaines31/marketingskills · 90606af73c](https://github.com/coreyhaines31/marketingskills/tree/90606af73c0848bc7d86e011a2e305c83961e0b3) | 53 |
| platform | microsoft_skills.json | [microsoft/skills · a50fc3f32c](https://github.com/microsoft/skills/tree/a50fc3f32c922763fef923d8ce4623fd5badbf73) | 216 |
| platform | mattpocock_skills.json | [mattpocock/skills · 6634aff341](https://github.com/mattpocock/skills/tree/6634aff3416b6cd9cc6ac825ab68349096ff35eb) | 39 |
