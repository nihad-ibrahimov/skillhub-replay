# Task retrieval evaluation · 1.1

## Final test

The final test used **60 requests with a target skill** and eight unrelated controls. A single catalog contained 74 skill entries from Better Auth, Resend, Vercel Agent Browser, Expo and Cloudflare. These five collections were reserved for this ranking test. Some files had been used for unrelated static checks in 1.0. All labels were set before running either ranker. Each target has an English and a Turkish request. These are paired examples, not 60 independent products.

| First choice | English | Turkish | Combined | Within top three |
| --- | ---: | ---: | ---: | ---: |
| 1.0 with AI | 24/30 | 12/30 | 36/60 | 47/60 |
| 1.1 keywords | 22/30 | 14/30 | 36/60 | 41/60 |
| 1.1 with AI | 28/30 | 24/30 | 52/60 | 57/60 |

Both final AI runs returned identical ordered predictions. All eight unrelated controls received no suggestion. The ranker uses local pretrained encoders with weighted lexical and action cues. No weights were fitted on these tasks. A target counts only if its folder label appears in the returned positions. A different plausible answer still counts as a miss. Relevance scores are uncalibrated.

## Investigation of the original error

The original evaluation had twelve tasks. For the request to author reusable agent instructions, only one content word matched both candidates. The 1.0 English similarity score was 0.436 for the review tool and 0.383 for the authoring tool. Blending lexical evidence ranked them at 0.389 and 0.349. The revised ranker extracts an authoring cue and also encodes a short capability description with a multilingual model. It ranks the authoring tool first. Rerunning the original list gave 12/12 first choices. This is a regression check.

## All 288 prompts

The initial 64 tasks covered the installed and cached local entries plus two external collections. The subsequent 144 used nine other external collections. The first pass on those 144 scored 115 first choices, compared with 93 in 1.0. After examining the misses, the implementation grouped identical copies, reduced the bonus for generic product names and expanded Turkish vocabulary. Those 144 requests are now development data. Only the final 60 target requests and eight controls above were reserved for the final comparison.

| Group | Entries | Target prompts | 1.0 first | 1.1 first | 1.1 top three | Unrelated controls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| local | 68 | 40 | 20 | 40 | 40 | 0 |
| practice | 46 | 24 | 16 | 24 | 24 | 0 |
| web | 39 | 48 | 29 | 44 | 46 | 4 |
| cloud | 46 | 48 | 34 | 42 | 48 | 4 |
| data | 70 | 48 | 30 | 43 | 47 | 4 |
| transfer | 74 | 60 | 36 | 52 | 57 | 8 |
| All | 343 | 268 | 165 | 245 | 262 | 20 |

Entries include cached versions and copies. They were evaluated within the six listed catalogs. All 20 unrelated controls returned no match. Development results are not an estimate of accuracy for future users. This evaluation checks selection, not skill execution.

## Remaining first-choice misses

| Group | Task | Expected | Returned first | Expected position |
| --- | --- | --- | --- | --- |
| transfer | Şirket üyelerini ve ekip rollerini Better Auth üzerinden yönet | organization | best-practices | 2 |
| transfer | Girişte iki aşamalı doğrulama kullan | twoFactor | No match | Outside shortlist |
| transfer | Integrate Better Auth into a fresh application | create-auth | best-practices | 2 |
| transfer | Gelen e-postalara göre işlem yapan bir asistan kur | agent-email-inbox | emailAndPassword | 2 |
| transfer | Manage Resend from the command line | resend-cli | resend | 2 |
| transfer | Komut satırından Resend hesabını yönet | resend-cli | resend | Outside shortlist |
| transfer | Expo uygulamasını mağazaya gönder | eas-app-stores | expo-design-system | Outside shortlist |
| transfer | Cloudflare Worker işlemci kullanımını analiz et | workers-profiling | frameworks-on-cloudflare | 3 |
| web | GitHub sorunlarını önceliklerine göre ayır | antfu-issue-triage | antfu-review | 2 |
| web | Vue çalışma zamanı uyarılarını çöz | vue-debug-guides | No match | Outside shortlist |
| web | React Native ekranları arasına gezinme ekle | react-navigation | react-native-tv-best-practices | 2 |
| web | Telefon simülatöründe otomatik dokunma işlemi yap | agent-device | No match | Outside shortlist |
| cloud | Document a Terraform provider resource | provider-docs | provider-resources | 3 |
| cloud | Terraform sağlayıcısını yeni eklenti çatısına taşı | provider-framework-migration | new-terraform-provider | 2 |
| cloud | Execute the provider acceptance test suite | run-acceptance-tests | provider-test-patterns | 2 |
| cloud | Firebase ile kullanıcı davranışlarını ölç | firebase-analytics | firebase-auth-basics | 3 |
| cloud | Firestore koleksiyonu için erişim kuralları oluştur | firestore-rules-creation | firebase-firestore | 2 |
| cloud | Firebase uzantısını düzenlenebilir fonksiyon koduna dönüştür | extension-to-functions-codebase | firebase-ai-logic-basics | 2 |
| data | Cümle benzerliği için gömme modeli eğit | train-sentence-transformers | trl-training | Outside shortlist |
| data | Migrate content between Sanity schemas | sanity-migration | sanity-best-practices | 2 |
| data | Sanity içeriklerini yeni şemaya taşı | sanity-migration | sanity-best-practices | 2 |
| data | Sanity Studio içinde tekil ayar belgesi oluştur | sanity-singletons | sanity-studio-listeners | 2 |
| data | Portable Text verilerini HTML olarak göster | portable-text-serialization | portable-text-conversion | 2 |

## Reproduction

The public prompts and target labels live in [ranking.psv](../tools/ranking.psv) and [transfer.psv](../tools/transfer.psv). No user skill content, private file paths or model weights are bundled with the source code. Use Python 3.12, install the pinned dependencies and run the model setup in the README.

Run `python -m tools.ranking CACHE --group transfer --output results.json` from the repository root. Select a new output file for each run. Add `--keywords` to disable the models. The harness reads existing local snapshots, without executing skill code. Run without a group to include the other catalogs. The local group requires matching installed skills.

CACHE contains JSON snapshots named by the group mapping in the harness, each holding an array of repository name, revision and a dictionary of relative SKILL.md paths to UTF-8 text. The transfer group also reads the neighboring newdata directory with expo_skills.sample and cloudflare_skills.sample as extracted skill roots. The evaluation used 25 entries from each of those two cached roots. Local inventories may change over time.

### JSON snapshot revisions

- better-auth/skills at 20c9e88a5c007461a703f1c213572b073196113e (6 documents)
- callstackincubator/agent-skills at 59e9d17446a248b21d86f078fcd0bd2d36db1ca4 (13 documents)
- getsentry/skills at c6bfe453920f579a497019f3b03e8adbf182c32d (32 documents)
- hashicorp/agent-skills at 5e30fa5c867ba6777c37e4206babfd08049c396f (20 documents)
- huggingface/skills at a36995947892afcd42e27f168c9d9962f54ff273 (28 documents)
- neondatabase/agent-skills at 49da82f58bd3e9d5dd843129597d34393cb7a0c8 (30 documents)
- prisma/skills at 76973cd0a86111a590b20fa3a2f7549b2eba0988 (11 documents)
- remotion-dev/skills at 5aa7ec5dea3e3f8dcb97345393b05a4f43648e1a (14 documents)
- resend/resend-skills at e37e4c923229999704626da79891910c1e28a9b8 (5 documents)
- antfu/skills at 33347c73b1227a4e15ee653fc4d617ac2e820b86 (18 documents)
- firebase/agent-skills at 6bacac67107360520b53232f54c1cd44e373a813 (15 documents)
- sanity-io/agent-toolkit at 28fe93318e5017f51b8e867afd8236745be93db5 (12 documents)
- vuejs-ai/skills at 198f0cd8f7f9c0a3d9b566ccc16de6677519ee78 (8 documents)
- vercel-labs/agent-browser at 725eacb50a95c5fc43163c8e23b4bfd9c554e70a (13 documents)
