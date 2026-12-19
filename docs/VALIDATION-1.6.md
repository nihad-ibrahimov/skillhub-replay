# SkillHub Replay 1.6.0 · English ranking validation

## How well does it generalize?

The strongest evidence comes from 120 new English requests across 30 tasks, evaluated after the last ranking change. The first suggestion was correct in 95 cases (79.2%), up from 94 (78.3%). The correct skill appeared in the first three suggestions 110 times (91.7%), up from 107. No suggestions appeared for 20 unrelated control prompts. This small sample shows a modest change. It cannot establish a reliable real-world success rate.

| Suite | Labeled | Correct first | In first three | Fixed | Lost | Controls with suggestions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Final unseen requests | 120 | 94 → 95 | 107 → 110 | 1 | 0 | 0 → 0 / 20 |
| 1.5 development cases | 900 | 736 → 879 | 804 → 897 | 143 | 0 | 1 → 0 / 60 |
| New development cases | 200 | 140 → 188 | 158 → 197 | 48 | 0 | 3 → 0 / 40 |
| Earlier regression tests | 638 | 636 → 638 | 638 → 638 | 2 | 0 | 0 → 0 / 52 |

Each arrow compares version 1.5.0 (commit 6be1e51) with 1.6.0 on the same prompts. Fixed and lost refer to correct first choices. The final column counts unrelated prompts receiving any suggestion. Lower is better for this column. Prompts are hand-written. Each task has a single expected folder label even if other skills are useful. The four styles per task are correlated.

### Final test by wording

| Suite | Labeled | Correct first | In first three | Fixed | Lost | Controls with suggestions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct | 30 | 30 → 30 | 30 → 30 | 0 | 0 | 0 → 0 / 5 |
| Brief | 30 | 26 → 26 | 29 → 29 | 0 | 0 | 0 → 0 / 5 |
| Conversational | 30 | 17 → 17 | 22 → 23 | 0 | 0 | 0 → 0 / 5 |
| Outcome | 30 | 21 → 22 | 26 → 28 | 1 | 0 | 0 → 0 / 5 |

Short conversational questions were hardest. Give the product, operation and environment when possible. For ambiguous results, check the first three or explicitly select a known skill with a dollar sign. An empty list means the system could not find a strong enough match.

The web16 catalog combines 55 entries from five repositories. All 140 prompts are distinct from development and regression requests. Some frameworks and skill names also appear in earlier collections. These are held-out requests with known catalog names. No third-party instructions ran during testing.

## Development and regression results

The 900 labeled requests from 1.5 informed development, including its former holdout. Their first-place misses fell from 164 to 21. We then tested 200 more requests, reviewed their errors and refined the concepts and evidence checks. The two stages below separate initial transfer from the result after inspecting those requests.

| Suite | Labeled | Correct first | In first three | Fixed | Lost | Controls with suggestions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Additional requests before review | 200 | 140 → 141 | 158 → 161 | 1 | 0 | 3 → 4 / 40 |
| Same requests after review | 200 | 140 → 188 | 158 → 197 | 48 | 0 | 3 → 0 / 40 |

These development results measure specific fixes. Use the final web16 test above to assess transfer. The earlier 638 regression cases include 17 available targets from 63 locally discovered entries. Three missing local skills were excluded in both versions (google-sheets, google-drive-comments and google-slides). All 17 available local requests returned the expected skill first.

### Changes

- Match English concept aliases against terms in installed skill names. Distinguish narration from transcription and general SDKs from platform-specific ones.
- Admit more candidates for reranking, then remove low-evidence coincidences when both the embedding and reranker scores are weak. Keep direct skill references.
- Treat path-only Markdown placeholders conservatively. The business catalog has 67 such entries. Replay uses name evidence for those entries without following paths.
- Retain the existing local MiniLM and MS MARCO models. A trial with a second embedding model fixed 26 initial misses but lost 19 previously correct results on the 900 requests. It was excluded from the release. No model weights were trained.

## Reproducing the comparison

In the source checkout, install the dependencies from the README, then run the following in the project directory. The model command downloads missing verified weights. The ranking commands work offline from the pinned snapshots. Use a new filename for each output.

    python -m replay model
    python -m tools.ranking CACHE --group web16 --output final.json
    python -m tools.ranking CACHE --holdout --output all-new.json
    python -m tools.ranking CACHE --english --output prior.json
    python -m tools.ranking CACHE --group local
    python -m unittest discover -s tests

The holdout option runs all three additional catalogs including business16 and makers16, which were subsequently used for development. The group option isolates the final untouched web16 requests. Compare the previous version with the same fixtures and harness using the retrieval module from 6be1e51. Earlier suites use the catalogs in the archived validation reports. Test fixtures are in tools/english.psv and tools/holdout.psv.

For each repository, read the pinned ZIP archive in order, remove its root directory and collect up to 451 nested SKILL.md entries of at most 250,000 bytes. Decode UTF-8 with a leading BOM removed. Keep relative paths in the mapping and store the JSON array [repository, revision, mapping of path to text] in CACHE under the repository name with the slash replaced by an underscore and suffix .json. Preserve archived link text without resolving it. The loader prefers standalone skill directories when a label repeats within a repository. No copied skill text or local inventory is distributed.

| Catalog | Source | Revision | Files |
| --- | --- | --- | ---: |
| work | anthropics/knowledge-work-plugins | [cda82fc853](https://github.com/anthropics/knowledge-work-plugins/tree/cda82fc853026cda5cfac488ea6d931cf5c89859) | 256 |
| accounts | anthropics/financial-services-plugins | [18162e3e89](https://github.com/anthropics/financial-services-plugins/tree/18162e3e891fc005e5e44523e392e73a1a202da8) | 112 |
| production | grafana/grafana-skills | [8fb72a5279](https://github.com/grafana/grafana-skills/tree/8fb72a527961f05e708f53d2a0500709e12d7970) | 54 |
| production | netlify/context-and-tools | [ad0f24fd0e](https://github.com/netlify/context-and-tools/tree/ad0f24fd0e373f67a7db9d28b9dea81c6ca67aa6) | 48 |
| media | n8n-io/skills | [626f50fdf2](https://github.com/n8n-io/skills/tree/626f50fdf2934116eea2c5469339e03d2d524e83) | 15 |
| media | elevenlabs/skills | [0b96c4747d](https://github.com/elevenlabs/skills/tree/0b96c4747da23706eb3dcd1a305f3424417d3c10) | 14 |
| media | obsidianmd/obsidian-skills | [43d0e1faa2](https://github.com/obsidianmd/obsidian-skills/tree/43d0e1faa2c671b07264cfd5e2406d6f5745eba5) | 7 |
| media | tavily-ai/skills | [7805c202e8](https://github.com/tavily-ai/skills/tree/7805c202e844e1542d54a2458dbcec8e08245eef) | 6 |
| media | atlassian/atlassian-mcp-server | [e7b96a3508](https://github.com/atlassian/atlassian-mcp-server/tree/e7b96a35085bcfcf1f7e62368b2069caee492fa4) | 21 |
| engineering_new | wshobson/agents | [ec7a90c03f](https://github.com/wshobson/agents/tree/ec7a90c03fcb6a453bf79e14de611b23d04c1c53) | 186 |
| engineering_new | addyosmani/agent-skills | [57d90c8b28](https://github.com/addyosmani/agent-skills/tree/57d90c8b288b6d87787e6451f24af6e095ef4488) | 26 |
| web16 | laravel/boost | [b68ee072e8](https://github.com/laravel/boost/tree/b68ee072e8c0842b9d324787b81ac833d3cc9400) | 5 |
| web16 | supabase/agent-skills | [c9be0e931b](https://github.com/supabase/agent-skills/tree/c9be0e931b7930f7d02126d04774d904c381e7d7) | 2 |
| web16 | vercel-labs/agent-skills | [18e8440f8e](https://github.com/vercel-labs/agent-skills/tree/18e8440f8e9eebe072fe1617bf19af957e942a97) | 9 |
| web16 | cloudflare/skills | [632f781b4a](https://github.com/cloudflare/skills/tree/632f781b4a1f889050af7dbf70e83375135ba1ad) | 25 |
| web16 | czlonkowski/n8n-skills | [f370a6c708](https://github.com/czlonkowski/n8n-skills/tree/f370a6c7085e52ed9749c53820ff495584ecfbf2) | 15 |
| business16 | alirezarezvani/claude-skills | [40b19f35db](https://github.com/alirezarezvani/claude-skills/tree/40b19f35dbeb989f87fae219f700cbc7af635a61) | 451 |
| makers16 | anthropics/claude-plugins-official | [c9308d8f85](https://github.com/anthropics/claude-plugins-official/tree/c9308d8f85c0dd11919e9c9620743e5246980241) | 62 |
| makers16 | apify/agent-skills | [64aa987a6c](https://github.com/apify/agent-skills/tree/64aa987a6c6d1609a09aa6ed717c5ba8687e1392) | 8 |
| makers16 | langfuse/skills | [e2b82c9d6b](https://github.com/langfuse/skills/tree/e2b82c9d6b83520c1cba5476c98b3f9973f0d42d) | 3 |
| makers16 | vercel-labs/skills | [97dc068369](https://github.com/vercel-labs/skills/tree/97dc068369c333513f644050f39315cb745d73d4) | 5 |
| makers16 | github/copilot-plugins | [b0216dbc8f](https://github.com/github/copilot-plugins/tree/b0216dbc8f6f7ac1cfce85e925dfa5d5e423876a) | 2 |

## Remaining first-choice errors on final requests

| Request | Expected | Suggested first | Expected rank |
| --- | --- | --- | --- |
| How can I give just the beta group access in Laravel? | pennant-development | laravel-best-practices | 2 |
| How can I center this card with utility classes? | tailwindcss-development | No suggestion | Outside list |
| Why are database reads taking so long in Supabase? | supabase-postgres-best-practices | supabase | 2 |
| Why does this React component render so often? | react-best-practices | composition-patterns | 3 |
| Avoid unnecessary React updates on the client | react-best-practices | supabase | 2 |
| Why did our Vercel invoice double last month? | vercel-optimize | No suggestion | Outside list |
| Bring down bandwidth charges for a live Vercel site | vercel-optimize | deploy-to-vercel | 2 |
| Can you audit my website for usability issues? | web-design-guidelines | web-perf | 2 |
| Is this help article clear enough for readers? | writing-guidelines | No suggestion | Outside list |
| Cloudflare AI agent | agents-sdk | cloudflare | 2 |
| How can I build a stateful assistant on Cloudflare? | agents-sdk | nextjs-on-cloudflare | 5 |
| Run an agent with persistent conversations on Workers | agents-sdk | workers-development | 3 |
| Can a Worker send an email notification? | cloudflare-email-service | No suggestion | Outside list |
| How can our staff securely access internal apps with Cloudflare? | cloudflare-one | cloudflare-app-bootstrap | 2 |
| SASE migration | cloudflare-one-migrations | cloudflare-one | 2 |
| Transition employees off the old gateway and onto Cloudflare One | cloudflare-one-migrations | cloudflare-one | 2 |
| Workers feature toggle | flagship | workers-development | Outside list |
| Roll out an experiment gradually to Cloudflare Workers users | flagship | workers-development | Outside list |
| sandbox migration to next | sandbox-migrate-to-next | sandbox-next | 2 |
| Can we replace the stable sandbox package with @next? | sandbox-migrate-to-next | sandbox-stable | 3 |
| Port the existing Cloudflare sandbox to SDK version 1 | sandbox-migrate-to-next | sandbox-next | 2 |
| How can I verify visitors without making them solve puzzles? | turnstile-spin | No suggestion | Outside list |
| Why is the first big image so slow to appear? | web-perf | No suggestion | Outside list |
| Reduce loading delays for visitors on mobile | web-perf | No suggestion | Outside list |
| Keep staging and production n8n connections separate | n8n-multi-instance | n8n-self-hosting | 2 |

## Remaining first-choice errors on development requests

| Request | Expected | Suggested first | Expected rank |
| --- | --- | --- | --- |
| Does this ad sound like us? | brand-review | brand-voice-enforcement | Outside list |
| Flag departures from our editorial guidelines | brand-review | brand-voice-enforcement | 2 |
| Add the Zoom meeting client to my product | meeting-sdk | client-view | 2 |
| Can you go through all unread client emails? | inbox-sweep | inbox-manager | 2 |
| restock planning | inventory-planner | restock | 2 |
| payroll checklist | payroll-prep | hiring-screener | 2 |
| Prioritize technical search visibility fixes | seo-audit | seo-ai-visibility | 2 |
| Review a vendor agreement for legal risk | contract-review | vendor-review | 2 |
| contract redlines | contract-review | review-contract | 2 |
| What's holding this opportunity back? | deal-review | deal-advance-gap | 3 |
| Find messages mentioning the March rollout | slack-search | search | 2 |
| Draft and post a message to the channel | slack-messaging | draft-content | 3 |
| What should we ask the founder during diligence? | dd-meeting-prep | dd-checklist | 2 |
| Which companies are slipping behind plan? | portfolio-monitoring | ai-readiness | Outside list |
| Which log labels are exploding in number? | loki-label-analyzer | loki | 2 |
| Send OpenTelemetry data to Grafana | opentelemetry | send-data | 2 |
| Can I run this Node handler on Netlify? | netlify-functions | netlify-edge-functions | 2 |
| Can I save this page without its menus? | defuddle | No suggestion | Outside list |
| Get the article as Markdown without ads | defuddle | obsidian-markdown | 2 |
| Which companies match these criteria in Tavily? | tavily-list | tavily-research | 3 |
| Can you look this up online quickly? | tavily-search | search-company-knowledge | 2 |
| Produce fresh copy for a paid social campaign | ad-creative | paid-ads | 2 |
| Which topics keep coming up in our calls? | meeting-analyzer | team-communications | Outside list |
| Finish the accounting period and reconcile outstanding items | month-end-close | meetings | 2 |
| How much should we charge for the pro version? | pricing-strategy | pricing-strategist | 2 |
| Should my team choose Django or Node for this service? | tech-stack-evaluator | senior-fullstack | Outside list |
| How do I create an assistant that handles one part of my workflow? | agent-development | skill-creator | 3 |
| Can you let me tweak the parameters in one web page? | playground | No suggestion | Outside list |
| Diagnose an equipment breakdown | breakdown-diagnosis | breakdown-to-next-report | 2 |
| Develop a new Apify Actor | apify-actor-development | apify-actor-runtime | 2 |
| How do I build my own crawler on Apify? | apify-actor-development | apify-integration-development | 2 |
| Can my existing scraper run as an Apify Actor? | apify-actorization | apify-api-to-server-actor | 3 |
| Package a local application to run on Apify | apify-actorization | apify-integration-development | 3 |
