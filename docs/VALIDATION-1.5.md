# SkillHub Replay 1.5.0 · English task retrieval

Replay now uses English MiniLM candidate retrieval and local MS MARCO reranking. Both are pretrained models. The ranking logic changed without fine-tuning the weights. Version 1.4.0 at commit 12e39b3 is the baseline.

## New catalogs

The five catalogs contain 639 candidates from 11 public repositories. The fixture covers 225 labeled tasks and 15 unrelated controls, each written four ways. All 960 prompts are distinct within this set. One control about volleyball also occurs in a previous suite. The prompts are hand-written, not user traffic. Related phrasings are correlated and more than one skill may be useful. Each example has one expected folder name. A control expects an empty result.

Arrows run from 1.4 to 1.5. Fixed and lost count changes in the first suggestion. A lower control count is better. The work, accounts and production prompts informed development. The media and engineering catalogs were evaluated after freezing the ranking logic. Their prompts were written using catalog names, so direct requests can be unusually easy. None of the third-party skills ran during evaluation.

| Set | Labeled | Top 1 | Top 3 | Fixed | Lost | Controls with suggestions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Development | 540 | 412 → 441 | 471 → 484 | 42 | 13 | 1 → 0 / 36 |
| Held out | 360 | 291 → 295 | 329 → 320 | 16 | 12 | 1 → 1 / 24 |
| All five | 900 | 703 → 736 | 800 → 804 | 58 | 25 | 2 → 1 / 60 |

| Set | Labeled | Top 1 | Top 3 | Fixed | Lost | Controls with suggestions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| work (236 candidates) | 180 | 119 → 136 | 142 → 156 | 19 | 2 | 0 → 0 / 12 |
| accounts (64 candidates) | 180 | 142 → 155 | 162 → 163 | 18 | 5 | 0 → 0 / 12 |
| production (70 candidates) | 180 | 151 → 150 | 167 → 165 | 5 | 6 | 1 → 0 / 12 |
| media (57 candidates) | 180 | 141 → 147 | 163 → 160 | 13 | 7 | 0 → 0 / 12 |
| engineering_new (212 candidates) | 180 | 150 → 148 | 166 → 160 | 3 | 5 | 1 → 1 / 12 |

### Held-out prompts by style

| Set | Labeled | Top 1 | Top 3 | Fixed | Lost | Controls with suggestions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct | 90 | 85 → 87 | 90 → 90 | 2 | 0 | 0 → 0 / 6 |
| Brief | 90 | 81 → 85 | 89 → 89 | 4 | 0 | 0 → 0 / 6 |
| Conversational | 90 | 60 → 58 | 72 → 67 | 7 | 9 | 0 → 0 / 6 |
| Outcome | 90 | 65 → 65 | 78 → 74 | 3 | 3 | 1 → 1 / 6 |

First-place accuracy improved from 80.8% to 81.9% on held-out prompts. Top-three coverage fell from 91.4% to 88.9%. Questions and requests that only describe an outcome were harder. For best results, include the product and the operation, or specify the exact skill with a dollar sign. Both versions suggested team-composition-patterns for a control about moving chess pieces. Avoid automatic execution based on a suggestion.

### Development prompts by style

| Set | Labeled | Top 1 | Top 3 | Fixed | Lost | Controls with suggestions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Direct | 135 | 125 → 127 | 134 → 134 | 2 | 0 | 1 → 0 / 9 |
| Brief | 135 | 122 → 122 | 128 → 127 | 5 | 5 | 0 → 0 / 9 |
| Conversational | 135 | 68 → 95 | 93 → 109 | 31 | 4 | 0 → 0 / 9 |
| Outcome | 135 | 97 → 97 | 116 → 114 | 4 | 4 | 0 → 0 / 9 |

## Earlier English cases

| Set | Labeled | Top 1 | Top 3 | Fixed | Lost | Controls with suggestions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Field | 206 | 197 → 206 | 204 → 206 | 9 | 0 | 0 → 0 / 17 |
| Everyday and SDK | 157 | 157 → 156 | 157 → 157 | 0 | 1 | 0 → 0 / 15 |
| Technical | 144 | 132 → 143 | 142 → 144 | 11 | 0 | 0 → 0 / 10 |
| Legacy including local | 131 | 129 → 131 | 131 → 131 | 2 | 0 | 0 → 0 / 10 |
| All earlier English cases | 638 | 615 → 636 | 634 → 638 | 22 | 1 | 0 → 0 / 52 |

The installed inventory had 63 entries. Both versions ranked all 17 available local targets first. Three unavailable skills were excluded from both sides of this comparison (google-sheets, google-drive-comments and google-slides). The other catalogs use earlier snapshots. The AWS billing regression confuses reviewing existing charges with estimating future costs. The SaaS pricing prompt still favors offers. Both intended matches appear in the first three.

### Review of the previous field errors

Of the previous 128 first-place errors, nine were in English. The other 119 belonged to retired language variants and are outside this evaluation. Restricting the scope does not resolve those errors. The nine examples below were used during development.

| Request | Expected | Previous first | Current first | Current rank |
| --- | --- | --- | --- | --- |
| Register an agent on Agent Platform | agent-platform-agent-registry | agent-platform-skill-registry | agent-platform-agent-registry | 1 |
| Send a code through Twilio Verify | twilio-verify-send-otp | twilio-migrate-messaging-to-verify | twilio-verify-send-otp | 1 |
| Get a Twilio phone number | twilio-numbers-senders | twilio-lookup-phone-intelligence | twilio-numbers-senders | 1 |
| Integrate metrics and tracing | observability-integrator | metrics | observability-integrator | 1 |
| Author a behavioral evaluation for Gemini CLI | behavioral-evals | tui-tester | behavioral-evals | 1 |
| Open a new pull request | pr-creator | yeet | pr-creator | 1 |
| Manage Gemini CLI memory | memory | tui-tester | memory | 1 |
| Set up my Datadog account | dd-account-setup | dd-aws-integration | dd-account-setup | 1 |
| Track GitHub spend with Datadog | dd-github-costs-onboarding | dd-github-onboarding | dd-github-costs-onboarding | 1 |

The earlier suggestions confused two registry object types, sending verification codes with migrating a service, and acquiring a number with looking it up. The next three cases needed combined telemetry intent, behavioral evaluation and pull request creation. The final three needed the specific memory, account setup and cost tracking actions despite matching product names.

## Reproduction

Use the source archive with the verified local models and the pinned catalog snapshots below. The benchmark reads Markdown as data. To construct a snapshot, use the repository ZIP at its listed revision. Drop the archive root and collect UTF-8 files ending in /SKILL.md up to 250,000 bytes each. Strip a leading UTF-8 BOM. Save each snapshot as JSON in CACHE with the three-element array [repository, revision, mapping of relative paths to file contents]. Replace the slash in the repository name with an underscore for the JSON filename, as in n8n-io_skills.json. The loader prefers standalone skill paths when folder labels repeat within a repository.

    python -m replay model
    python -m tools.ranking CACHE --english --output results.json
    python -m tools.ranking CACHE --group local
    python -m unittest discover -s tests

The first command downloads model files if absent. Evaluation is offline. Use a fresh output filename. To compare the old ranker, use the same evaluation harness and snapshots with the 1.4 retrieval modules and their models. The full 1.5 run without the development vector cache reproduced all 960 saved results. Small variations are possible across inference runtimes and local inventories.

| Group | Repository | Revision | Documents |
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

## Held-out first-place misses

The table includes all 65 labeled misses. A dash means no suggestion. Current rank refers to the displayed list of up to six candidates.

| Request | Expected | Previous first | Current first | Current rank |
| --- | --- | --- | --- | --- |
| Pass a PDF between n8n nodes | n8n-binary-and-data-official | n8n-ai-nodes-official | n8n-ai-nodes-official | 3 |
| Preserve image bytes through an n8n workflow | n8n-binary-and-data-official | n8n-ai-nodes-official | n8n-ai-nodes-official | 3 |
| Keep tokens out of my exported n8n workflow | n8n-credentials-and-security-official | n8n-workflow-lifecycle-official | n8n-workflow-lifecycle-official | 2 |
| Can you find the broken node in my n8n run? | n8n-debugging-official | n8n-node-configuration-official | n8n-node-configuration-official | 4 |
| Can n8n retry failed requests? | n8n-error-handling-official | n8n-debugging-official | n8n-debugging-official | 2 |
| Notify me whenever an n8n run fails | n8n-error-handling-official | n8n-debugging-official | n8n-debugging-official | 2 |
| Fill a parameter from the previous step dynamically | n8n-expressions-official | — | — | Outside list |
| Give me a looping piano backing track | music | n8n-loops-official | — | Outside list |
| Get ElevenLabs credentials working locally | setup-api-key | onboarding | onboarding | 2 |
| Can you make a thunder noise for my game? | sound-effects | — | — | Outside list |
| audio transcription | speech-to-text | migration | migration | 2 |
| Read a script aloud with ElevenLabs | text-to-speech | onboarding | speech-to-text | 3 |
| Can you narrate this article? | text-to-speech | — | — | Outside list |
| Produce a spoken recording of this text | text-to-speech | speech-to-text | speech-to-text | 2 |
| Can I save this page without its menus? | defuddle | — | — | Outside list |
| Get the article as Markdown without ads | defuddle | defuddle | obsidian-markdown | 2 |
| Which companies match these criteria in Tavily? | tavily-list | tavily-list | tavily-research | 3 |
| Can you watch the web for news about our brand? | tavily-monitor | search-company-knowledge | — | Outside list |
| Alert me when new articles appear about this topic | tavily-monitor | — | — | Outside list |
| Deliver a detailed cited report based on web research | tavily-research | tavily-entity | tavily-entity | 4 |
| How do I use Tavily in my Node app? | tavily-sdk | tavily-sdk | tavily-monitor | 4 |
| Can you look this up online quickly? | tavily-search | search-company-knowledge | — | Outside list |
| Find this function in our Bitbucket code | atlassian-mcp-code-search | how-it-works | how-it-works | 2 |
| Where is the checkout class defined in our repositories? | atlassian-mcp-code-search | — | — | Outside list |
| Atlassian daily digest | catch-up | atlassian-design | atlassian-design | 2 |
| Who decided to postpone the migration? | decision-trace | migration | migration | Outside list |
| Find the discussion behind our architectural decision | decision-trace | decision-trace | search-company-knowledge | Outside list |
| What teams are blocking this work? | dependency-map | dependency-map | — | Outside list |
| Show which issues depend on one another | dependency-map | triage-issue | triage-issue | Outside list |
| Where is our onboarding guide documented? | search-company-knowledge | onboarding | onboarding | Outside list |
| Find the internal page about expense approvals | search-company-knowledge | search-company-knowledge | — | Outside list |
| Can you break this PRD into tickets? | spec-to-backlog | spec-to-backlog | — | Outside list |
| How are these people and projects connected in Atlassian? | teamwork-graph-context | how-it-works | before-you-start | 6 |
| ADR template | architecture-decision-records | documentation-and-adrs | documentation-and-adrs | 2 |
| How should I document this tradeoff in an ADR? | architecture-decision-records | documentation-and-adrs | documentation-and-adrs | Outside list |
| Capture context and consequences of choosing this architecture | architecture-decision-records | architecture-patterns | architecture-patterns | 6 |
| Collect monthly fees and handle failed renewals | billing-automation | — | — | Outside list |
| Can we derive release notes from Git history? | changelog-automation | git-advanced-workflows | git-advanced-workflows | 3 |
| Publish a change summary with every version | changelog-automation | git-workflow-and-versioning | git-workflow-and-versioning | 4 |
| How do I detect bad rows before loading them? | data-quality-frameworks | debugging-and-error-recovery | — | Outside list |
| Prevent malformed datasets from reaching production | data-quality-frameworks | dataset-curation | dataset-curation | Outside list |
| Can you explain these results as a story? | data-storytelling | data-storytelling | — | Outside list |
| Help executives understand the message behind this chart | data-storytelling | helm-chart-scaffolding | — | Outside list |
| Where is this request spending time between services? | distributed-tracing | distributed-tracing | cost-optimization | 2 |
| How should we handle a right to erasure request? | gdpr-data-handling | — | — | Outside list |
| What steps should responders follow when the database goes down? | incident-runbook-templates | database-migration | database-migration | 2 |
| Give managers a quick view of business performance | kpi-dashboard-design | startup-metrics-framework | startup-metrics-framework | 5 |
| How big is the potential market for this product? | market-sizing-analysis | market-sizing-analysis | competitive-landscape | Outside list |
| Swagger schema | openapi-spec-generation | postgresql-table-design | — | Outside list |
| Describe all endpoints in a machine-readable API contract | openapi-spec-generation | api-and-interface-design | api-and-interface-design | 2 |
| incident retrospective | postmortem-writing | incident-runbook-templates | incident-runbook-templates | 2 |
| Can you document what went wrong after the outage? | postmortem-writing | incident-runbook-templates | incident-runbook-templates | Outside list |
| Summarize the incident timeline and preventive actions | postmortem-writing | incident-runbook-templates | incident-runbook-templates | 2 |
| How can others pip install my library? | python-packaging | spark-environment-setup | spark-environment-setup | 2 |
| Keep data synchronized across React components | react-state-management | react-modernization | react-modernization | 2 |
| How can I check what VoiceOver announces? | screen-reader-testing | — | — | Outside list |
| Verify that blind users can navigate the form by audio | screen-reader-testing | accessibility-engineering | — | Outside list |
| Why is the database doing a full table scan? | sql-optimization-patterns | scan | scan | Outside list |
| Make this expensive join use an index | sql-optimization-patterns | vector-index-tuning | — | Outside list |
| How do I switch from pip to uv? | uv-package-manager | uv-package-manager | database-migration | 3 |
| How do I stop my assistant losing context? | context-engineering | context-engineering | on-call-handoff-patterns | 2 |
| Give the model the right information without wasting tokens | context-engineering | vision-sft | trace-to-training-data | Outside list |
| Can we flesh out this vague app concept? | idea-refine | mobile-ios-design | mobile-ios-design | Outside list |
| Can we build this one working slice at a time? | incremental-implementation | interview-me | — | Outside list |
| Is this feature ready to ship? | shipping-and-launch | parallel-feature-development | observability-and-instrumentation | 2 |
