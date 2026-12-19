# SkillHub Replay 0.2 · Validation

The local Windows x64 run passed 57 automated tests with the optional model installed, including GUI repair and undo, read-only MCP stdio, simulated rollback, Markdown comparisons, and checks against checksums and stale changes. The packaged GUI has a separate startup and inference smoke test. The local evaluation did not change live skills.

## Active collection and historical warnings

The previous release reproduced 25 manual-review alerts on 43 available skills. The baseline recorded each alert by its two source folders and line numbers outside the repository. The new scan inspected all 903 distinct package pairs and matched those same 25 records against the new results. No previous warning reappeared. No new conflict was flagged. The extractor found 1,373 directive candidates and sent 28 instruction pairs for bidirectional NLI. The analysis did not reach its limits. This measures the combined filtering and classification pipeline. It does not mean that the base model correctly classified each earlier alert.

Discovery found 68 package folders including inactive and cached copies. All three roots were readable. The score of 90 reflected five references to two missing optional documents. An isolated copy of all 15 personal folders was repaired with three new package directories, including a transitive reference. The post-repair scan found no missing links and scored 100. Restoring the snapshot reproduced the original package digests. Live digests matched before and after.

## Additional public inputs

These collections were acquired separately from the nine earlier link-analysis snapshots. Only SKILL.md files were used for these AI checks. Identical documents were deduplicated for inference. No external scripts were executed.

| Source | Revision | Files | Unique documents | Pairs sent to NLI | AI flags |
| --- | --- | ---: | ---: | ---: | ---: |
| [Web Quality](https://github.com/addyosmani/web-quality-skills/tree/afa8da942115f2961fdbfa80807ea0b232ff6c00) | afa8da9421 | 6 | 6 | 0 | 0 |
| [Cloudflare](https://github.com/cloudflare/skills/tree/632f781b4a1f889050af7dbf70e83375135ba1ad) | 632f781b4a | 25 | 25 | 9 | 0 |
| [Expo](https://github.com/expo/skills/tree/759923e0f388dbdab41d014a47fbf87a74bf6621) | 759923e0f3 | 25 | 25 | 2 | 0 |
| [Stripe](https://github.com/stripe/ai/tree/8d96446740143586ef7f4d88e65873669764ab8b) | 8d96446740 | 77 | 11 | 0 | 0 |
| [Supabase](https://github.com/supabase/agent-skills/tree/c9be0e931b7930f7d02126d04774d904c381e7d7) | c9be0e931b | 2 | 2 | 0 | 0 |
| **Total** | | **135** | **69** | **11** | **0** |

Stripe contains repeated provider layouts. Its 66 name-collision notices remain visible for manual review. The AI did not compare identical copies with each other. Public collections have no exhaustive conflict labels. Zero flags cannot establish zero real conflicts. In a separate run a synthetic positive pair and an unrelated directive were added in memory to each of the five collections. The one injected pair was detected in all five runs.

The [prior link tests](VALIDATION.md) were also rerun on 527 documents. Results remained at 194 explicit references, 189 resolved, all five replacement scenarios reproduced, and 43 prerequisite callers for the common Google Workspace package.

## Targeted examples and limitations

Sixteen basic contradictions and 25 compatible pairs are regression fixtures. A further 20 paraphrased conflicts were used during development, improving from 14 detected to 20. These are development checks.

One final separately written English holdout contained 12 conflicts and 12 compatible pairs. Without changing the rules after that run, Replay flagged 10 of the 12 conflicts and none of the 12 compatible examples. The two misses were a mandatory changelog versus a prohibition on creating one, and incompatible language requirements for outgoing messages. Run the evaluation with the local model installed using **python -m tools.evaluate** from this checkout. This small synthetic set does not establish population accuracy.

The MiniLM weights are unchanged. Filtering, action normalization, guard matching, format checks and the use of bidirectional scores changed. Unrecognized verbs, indirect requirements, different conditions and non-English directives can still be missed. Checks do not establish source authenticity or runtime safety.
