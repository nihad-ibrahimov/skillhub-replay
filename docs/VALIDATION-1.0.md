# Local evaluation of SkillHub Replay 1.0

## Scope

Windows desktop, Python 3.12, local ONNX inference on CPU. The source test suite with both models passed 94 tests. The executable self-test exercises both models, task simulation, conflict review and tab navigation. Source-only checkouts skip optional model tests until weights are installed.

Two final passes used 25 local collections. They matched on collection fingerprints and the counts below. Every collection was fingerprinted again after inspection. No package scripts were executed. The sample files, local paths, task history and model weights are excluded from the source archive.

| Scope | Collections | Skill entries | Duplicate or similarity candidates | Permission signals | High-priority signals |
| --- | ---: | ---: | ---: | ---: | ---: |
| Discovered user folders and plugin cache | 3 | 68 | 3 | 110 | 0 |
| External samples | 22 | 817 | 108 | 876 | 2 |
| Total | 25 | 885 | 111 | 986 | 2 |

External samples were cached copies of skill documents from projects including Cloudflare, Expo, Stripe, Firebase, Composio, HashiCorp, Hugging Face and Vercel. For 17 collections the harness isolated individual SKILL.md documents in numbered folders. This tests the text analysis and changes relative paths. It cannot validate the original dependency layout. Entries can repeat and cached versions may be inactive. Counts cover individual collection scans. The additional system-wide local scan completed without errors or truncation and raised no conflict advisory.

## Retrieval

For twelve separately prepared English prompts, one target skill per prompt was manually assigned in advance from two installed collections. With keywords alone, the expected skill ranked first on 8 tasks and in the top three on 8. With semantic ranking it ranked first on 11 and in the top three on 12. The miss concerned authoring reusable instructions. A review skill outranked the authoring skill. This small check uses the same local catalogs as development and gives no general accuracy guarantee.

## Findings and controls

- A 451-entry collection used the same descriptions for many different services. The initial similarity pass returned 9,975 pairs. Filtering shared terms and separating service names left six likely naming variants. Manually check the implementations before consolidating.
- Parallel instructions to share two different deliverables using the same tool triggered a spurious conflict. The comparison now checks explicit action labels. A regression test covers the case. The sample install still changes the simulated conflict count from zero to one.
- High-priority signals were reviewed for negation, local transfers and examples. Two remaining signals involved credentials used in authenticated requests. They warrant context review and do not establish malicious behavior.
- Dedicated tests exercise positive and negative safety cases, semantic matches without shared terms, missing model fallback, repeated paragraphs, required-link cycles, profile exclusions, change monitoring and read-only simulation.
- These checks measure stability and selected examples. Most real documents have no ground-truth annotation. Zero flags cannot establish absence of conflicts. Text inspection cannot guarantee runtime safety.
