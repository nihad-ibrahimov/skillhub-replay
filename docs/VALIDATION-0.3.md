# Conflict review · 0.3.0

**69 automated tests passed** with the optional CPU model installed on Windows. The GUI self-test selects an AI finding and checks that the two scores render. CLI, MCP, restore and storage tests remain in the suite.

## What went wrong in 0.2

The original English challenge had 12 conflicts and 12 compatible pairs. The previous version detected 10 conflicts. Its extractor discarded a declarative requirement for a changelog. It treated Spanish and French as unrelated objects in two directives for the same outgoing message. Neither pair reached inference. The unchanged pretrained MiniLM model already gave high contradiction scores when passed the sentences directly.

Version 0.3 proposes both pairs and checks the original sentences in both directions. The changelog case is advisory because an existing file could satisfy the requirement. The language case also merits checking whether bilingual output is allowed. The original challenge now returns 12 of 12 conflicts and no warnings on the 12 compatible pairs. This is a regression result.

## Repeat testing

| Check | Result | Interpretation |
| --- | --- | --- |
| Active collection | 43 skills, 903 unordered pairs | None of the previous 25 warnings returned. |
| Standard folder scan | 68 discovered, health 90 | All three roots had unchanged file digests. The two optional documents are still missing. |
| Per-repository comparison | 12 repositories, 185 files | Used 8 deterministically sampled files from the largest collection. The remaining 11 repositories contributed all 177 files. |
| Inserted test pairs | 12 conflicts detected, 0 of 12 compatible pairs flagged | The 0.2 baseline detected 1 of the 12 inserted conflicts. These inputs target the specific changes in 0.3. |
| Shuffled collections | 606 distinct documents after content deduplication | Three permutations split into 12 groups each. All 36 injected conflict checks passed, with zero alerts on the 36 compatible controls. |
| Extra collection | 54 documents across five additional repositories | No original pairs flagged. A separate pass detected 12 of 12 injected conflicts. A second pass flagged none of the 12 compatible controls. |

The initial run reported a false conflict between a version-specific database setup and a different major version's migration steps. A mixed run paired two compatible uses of a package manager for separate tasks. Section and list context, version checks and tool purpose comparison addressed those findings. On the final repeat, no native alerts were emitted in these mixed runs. The package manager case was checked across combinations of skills, not only within one provider.

The previous five public collections (135 documents) were rerun. All five seeded conflicts were detected. The earlier 527-file reference test still reported 194 explicit references, 189 resolved links and the expected results in all five replacement scenarios. See [the earlier report](VALIDATION-0.2.md) for those inputs.

## Development probes and limits

A 16-pair follow-up initially detected 15 conflicts. The customer-language expectation was missed. A second group of 16 conflicts initially detected 14. Requirements phrased with “needs” and defaults expressed as a language setting were missed. These sets guided subsequent changes and are now regression fixtures. Both now return 16 of 16, with 0 of 16 compatible controls flagged in each. The five additional public projects were tested separately. One subsequent regression fix restored explicit negation for “never require” and the final checks were repeated.

No weights were retrained. The labeled controls are synthetic. Public skill collections do not provide exhaustive conflict labels. These results are not an estimate of general precision or recall. Complex exceptions, unrecognized languages, synonyms and ambiguous scope still need manual review. Template-heavy inputs can reach limits. The stress check divided 451 files into five groups. Repeating identical sentence pairs was collapsed before scoring.

## Reproduce the checks

Run these commands from the project root with the local model installed.

~~~powershell
python -m unittest discover -s tests -v
python -m tools.evaluate
python -m tools.holdout
python -m tools.check_generalization
python -m tools.benchmark PATH_TO_SNAPSHOTS
~~~

The last command expects one JSON array per repository with the repository name, revision, and a dictionary mapping relative paths to Markdown strings. Source snapshots and private files are excluded from the repository. For the per-repository comparison use only the 12 mixed snapshots below. The benchmark gives each input a generated folder name and compares instruction behavior only. It never executes incoming code. The full mix uses 628 documents including the first 451 eligible files of the largest snapshot. The shuffled batches use seeds 97, 461 and 2211. The final five projects contribute another 54 documents, for 682 files across 17 new projects, before deduplication.

| Public source | Revision | Snapshot files | Group |
| --- | --- | ---: | --- |
| [better-auth/skills](https://github.com/better-auth/skills/tree/20c9e88a5c007461a703f1c213572b073196113e) | 20c9e88a5c | 6 | Mixed |
| [callstackincubator/agent-skills](https://github.com/callstackincubator/agent-skills/tree/59e9d17446a248b21d86f078fcd0bd2d36db1ca4) | 59e9d17446 | 13 | Mixed |
| [ComposioHQ/awesome-claude-skills](https://github.com/ComposioHQ/awesome-claude-skills/tree/be2a406907dbc61b73e6827ded415c96139d13a2) | be2a406907 | 451 | Mixed |
| [getsentry/skills](https://github.com/getsentry/skills/tree/c6bfe453920f579a497019f3b03e8adbf182c32d) | c6bfe45392 | 32 | Mixed |
| [hashicorp/agent-skills](https://github.com/hashicorp/agent-skills/tree/5e30fa5c867ba6777c37e4206babfd08049c396f) | 5e30fa5c86 | 20 | Mixed |
| [huggingface/skills](https://github.com/huggingface/skills/tree/a36995947892afcd42e27f168c9d9962f54ff273) | a369959478 | 28 | Mixed |
| [neondatabase/agent-skills](https://github.com/neondatabase/agent-skills/tree/49da82f58bd3e9d5dd843129597d34393cb7a0c8) | 49da82f58b | 30 | Mixed |
| [prisma/skills](https://github.com/prisma/skills/tree/76973cd0a86111a590b20fa3a2f7549b2eba0988) | 76973cd0a8 | 11 | Mixed |
| [remotion-dev/skills](https://github.com/remotion-dev/skills/tree/5aa7ec5dea3e3f8dcb97345393b05a4f43648e1a) | 5aa7ec5dea | 14 | Mixed |
| [resend/resend-skills](https://github.com/resend/resend-skills/tree/e37e4c923229999704626da79891910c1e28a9b8) | e37e4c9232 | 5 | Mixed |
| [vercel-labs/agent-browser](https://github.com/vercel-labs/agent-browser/tree/725eacb50a95c5fc43163c8e23b4bfd9c554e70a) | 725eacb50a | 13 | Mixed |
| [vercel-labs/skills](https://github.com/vercel-labs/skills/tree/97dc068369c333513f644050f39315cb745d73d4) | 97dc068369 | 5 | Mixed |
| [antfu/skills](https://github.com/antfu/skills/tree/33347c73b1227a4e15ee653fc4d617ac2e820b86) | 33347c73b1 | 18 | Final |
| [firebase/agent-skills](https://github.com/firebase/agent-skills/tree/6bacac67107360520b53232f54c1cd44e373a813) | 6bacac6710 | 15 | Final |
| [sanity-io/agent-toolkit](https://github.com/sanity-io/agent-toolkit/tree/28fe93318e5017f51b8e867afd8236745be93db5) | 28fe93318e | 12 | Final |
| [sveltejs/ai](https://github.com/sveltejs/ai/tree/b3f887b56642871455418bd9f8c67232ae485651) | b3f887b566 | 1 | Final |
| [vuejs-ai/skills](https://github.com/vuejs-ai/skills/tree/198f0cd8f7f9c0a3d9b566ccc16de6677519ee78) | 198f0cd8f7 | 8 | Final |
