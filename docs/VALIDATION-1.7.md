# SkillHub Replay 1.7.0 · English questions

## Results

The 60 held-out questions target 20 skills that were not previous test answers. Version 1.6.0 (99cc679) and 1.7.0 both returned the expected answer first 48 times (80%) and in the first three 53 times (88.3%). Both abstained on all 18 unrelated controls. The experiment shows improvements on reviewed tasks. It does not establish better accuracy on unseen tasks.

| Suite | Labeled | Correct first | In first three | Fixed | Lost | Controls with suggestions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Held-out questions | 60 | 48 → 48 | 53 → 53 | 0 | 0 | 0 → 0 / 18 |
| Additional development questions | 120 | 80 → 109 | 97 → 117 | 29 | 0 | 1 → 0 / 24 |
| Former web16 holdout | 120 | 95 → 120 | 110 → 120 | 25 | 0 | 0 → 0 / 20 |
| Other earlier cases | 1738 | 1705 → 1705 | 1732 → 1732 | 0 | 0 | 0 → 0 / 152 |

Arrows compare 1.6 with 1.7. Fixed and lost refer to the first suggestion. The control column counts prompts with at least one suggestion. All prompts were written by hand and use a single expected folder label. Some competing answers are plausible. The three phrasings per task are correlated. These counts are not independent user sessions.

### New question groups

| Suite | Labeled | Correct first | In first three | Fixed | Lost | Controls with suggestions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| work17 | 60 | 28 → 52 | 43 → 59 | 24 | 0 | 1 → 0 / 12 |
| accounts17 | 27 | 22 → 22 | 23 → 23 | 0 | 0 | 0 → 0 / 6 |
| production17 | 24 | 19 → 19 | 22 → 22 | 0 | 0 | 0 → 0 / 6 |
| media17 | 9 | 7 → 7 | 8 → 8 | 0 | 0 | 0 → 0 / 6 |
| engineering17 | 60 | 52 → 57 | 54 → 58 | 5 | 0 | 0 → 0 / 12 |

The first 120 new questions used work17 and engineering17. Before reviewing those misses, the first draft scored 80/120, equal to the baseline. After review it scored 109/120. All 25 previously missed web16 questions now rank first. Both sets informed development. The final three groups used 60 new questions and 18 controls, scored only after the ranking changes were locked. The catalogs themselves were previously available. The local regression suite includes 17 available tasks out of 20 expected skills. Missing google-sheets, google-drive-comments and google-slides were skipped in both versions.

## What changed

- Compare user symptoms with phrases in the first 275 characters of each summary. Check the product context before allowing broad migration or cost terms to promote a candidate.
- Compare regular plural forms against uncommon terms in the beginning of a skill description. Avoid rewarding a literal match twice.
- For questions with a weak initial embedding match, optionally score a shortened question. Keep the original wording for the cross-encoder. All inference uses the existing local models.
- The simulator offers explicit skill names for the top two projected matches when their displayed scores differ by at most 0.06, the names are safe and unique, and there is no explicit winner. This threshold is a display heuristic. It does not measure confidence. Adding a suggested name prefixed with a dollar sign gives that skill priority.

## Reproduce

Use the source checkout and the snapshot format below. Run the commands in the project folder with the documented dependencies. The model command verifies or downloads pinned weights. Ranking then runs offline. Use a new output filename each time.

    python -m replay model
    python -m tools.ranking CACHE --group accounts17 --group production17 --group media17 --output held.json
    python -m tools.ranking CACHE --group work17 --group engineering17 --output development.json
    python -m tools.ranking CACHE --group web16 --output previous.json
    python -m unittest discover -s tests

For the baseline, keep the 1.7 evaluation harness with the 1.6 retrieval module. Each row of tools/questions.psv contains three alternate questions using the existing runner's column names. Evaluate them as one set. For each pinned repository, read up to 451 nested SKILL.md entries in ZIP order with a maximum of 250,000 bytes per entry, decoding UTF-8 without a leading BOM. Strip the archive root. Put a JSON array [repository, revision, mapping of relative paths to text] into CACHE. Replace the repository slash with an underscore in the filename and append .json. Keep link placeholders as text. The loader deduplicates repeated labels within a repository. Skill instructions were not executed. Historical catalog details are in the archived source reports.

| Group | Repository | Revision | Documents |
| --- | --- | --- | ---: |
| work17 | anthropics/knowledge-work-plugins | [cda82fc853](https://github.com/anthropics/knowledge-work-plugins/tree/cda82fc853026cda5cfac488ea6d931cf5c89859) | 256 |
| accounts17 | anthropics/financial-services-plugins | [18162e3e89](https://github.com/anthropics/financial-services-plugins/tree/18162e3e891fc005e5e44523e392e73a1a202da8) | 112 |
| production17 | grafana/grafana-skills | [8fb72a5279](https://github.com/grafana/grafana-skills/tree/8fb72a527961f05e708f53d2a0500709e12d7970) | 54 |
| production17 | netlify/context-and-tools | [ad0f24fd0e](https://github.com/netlify/context-and-tools/tree/ad0f24fd0e373f67a7db9d28b9dea81c6ca67aa6) | 48 |
| media17 | n8n-io/skills | [626f50fdf2](https://github.com/n8n-io/skills/tree/626f50fdf2934116eea2c5469339e03d2d524e83) | 15 |
| media17 | elevenlabs/skills | [0b96c4747d](https://github.com/elevenlabs/skills/tree/0b96c4747da23706eb3dcd1a305f3424417d3c10) | 14 |
| media17 | obsidianmd/obsidian-skills | [43d0e1faa2](https://github.com/obsidianmd/obsidian-skills/tree/43d0e1faa2c671b07264cfd5e2406d6f5745eba5) | 7 |
| media17 | tavily-ai/skills | [7805c202e8](https://github.com/tavily-ai/skills/tree/7805c202e844e1542d54a2458dbcec8e08245eef) | 6 |
| media17 | atlassian/atlassian-mcp-server | [e7b96a3508](https://github.com/atlassian/atlassian-mcp-server/tree/e7b96a35085bcfcf1f7e62368b2069caee492fa4) | 21 |
| engineering17 | wshobson/agents | [ec7a90c03f](https://github.com/wshobson/agents/tree/ec7a90c03fcb6a453bf79e14de611b23d04c1c53) | 186 |
| engineering17 | addyosmani/agent-skills | [57d90c8b28](https://github.com/addyosmani/agent-skills/tree/57d90c8b288b6d87787e6451f24af6e095ef4488) | 26 |

## Remaining first-choice misses on unseen tasks

| Request | Expected | Suggested first | Expected rank |
| --- | --- | --- | --- |
| Which onboarding records need enhanced due diligence? | kyc-rules | dd-checklist | Outside list |
| How do I find interesting equities based on their financial ratios? | idea-generation | comps-analysis | 2 |
| Which stocks might be worth adding to my watchlist? | idea-generation | thesis-tracker | Outside list |
| Could you update our original reasons for buying these shares? | thesis-tracker | No suggestion | Outside list |
| What should we improve after buying this business? | value-creation-plan | buyer-list | Outside list |
| How can I link my AWS account to Grafana Cloud? | cloud-integrations | private-connectivity | 2 |
| What time series cost the most to ingest? | dpm-finder | No suggestion | Outside list |
| Can Grafana route a critical alert to our incident team? | alerting-irm | oncall-irm | 2 |
| Is there a way to combine our collectors in a single Alloy config? | alloy | fleet-management | 2 |
| Can we trace gRPC calls with eBPF without changing my code? | beyla | pyroscope | Outside list |
| How can I connect a language model to my n8n workflow? | n8n-ai-nodes-official | using-n8n-skills-official | 2 |
| How can we make our mockup look consistent with Jira? | atlassian-design | jira-sprint-dashboard | Outside list |

## Remaining first-choice misses on reviewed questions

| Request | Expected | Suggested first | Expected rank |
| --- | --- | --- | --- |
| Do we have enough money coming in to cover this month's bills? | cash-flow-snapshot | close-month | 2 |
| Which CRM records are out of date? | crm-hygiene-check | crm-autopilot | 2 |
| Which customers look likely to leave? | customer-health | review-reputation | 2 |
| Could you write an offer letter for our new hire? | draft-offer | job-post-builder | 2 |
| How do we refresh our Zoom access tokens? | oauth | setup-zoom-oauth | 2 |
| Which Zoom authorization flow should my app use? | oauth | build-zoom-meeting-app | 2 |
| Which supplier bills need paying this week? | pay-the-bills | ap-processor | 2 |
| How do I settle these unpaid invoices from vendors? | pay-the-bills | invoice-chase | Outside list |
| Can you write a browser test for the whole signup journey? | e2e-testing-patterns | browser-testing-with-devtools | Outside list |
| How do I combine BM25 and embeddings? | hybrid-search-implementation | embedding-strategies | Outside list |
| How do I expose a pod with a Kubernetes Service? | k8s-manifest-generator | k8s-security-policies | 2 |
