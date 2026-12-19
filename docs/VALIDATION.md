# Validation notes · 0.1.0

Tested locally on Windows x64 with CPython 3.12. No live skill installation was changed. The testing process used temporary directories for all write scenarios.

## Automated checks

The local run passed 39 tests, including the optional model and desktop tests. The MCP test starts a separate Python process and uses a real stdio client. The hidden Tk workflow previews removal, confirms a change in a temporary collection and restores the original files. The packaged Windows app also runs its own startup check with the local tokenizer and ONNX weights.

The suite covers update and uninstall effects, nested and cyclic references, case and name checks, stale previews, rejected destination conflicts, excluded files, Windows junctions, YAML validation, backup tampering, rollback after a simulated rename failure, restore, redo, later edits, CLI confirmation, and offline model fallback. See [the tests](../tests).

## Public Markdown snapshots

Nine research snapshots contained 527 SKILL.md files. For this evaluation the files were materialized separately per repository in a temporary directory. Hidden .github and .system path components were mapped to visible equivalents to include all samples. Eight nested packages were indexed separately. The scan did not run any skill code or fetch supporting scripts.

| Public repository | Revision prefix | Files | Relative link occurrences | Resolved |
| --- | --- | ---: | ---: | ---: |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | 57d90c8b28 | 26 | 2 | 2 |
| [anthropics/skills](https://github.com/anthropics/skills) | c82f95bc9d | 20 | 0 | 0 |
| [backnotprop/pstack](https://github.com/backnotprop/pstack) | 9e96163f88 | 63 | 45 | 45 |
| [googleworkspace/cli](https://github.com/googleworkspace/cli) | a03c82b813 | 95 | 118 | 118 |
| [mattpocock/skills](https://github.com/mattpocock/skills) | 349eb10755 | 39 | 4 | 0 |
| [microsoft/skills](https://github.com/microsoft/skills) | a50fc3f32c | 216 | 11 | 10 |
| [obra/superpowers](https://github.com/obra/superpowers) | 522986dabe | 15 | 0 | 0 |
| [openai/skills](https://github.com/openai/skills) | 49f948faa9 | 44 | 14 | 14 |
| [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) | 18e8440f8e | 9 | 0 | 0 |
| **Total** | | **527** | **194** | **189** |

These are corpus counts. They do not measure algorithm accuracy. The 189 resolved occurrences correspond to 148 distinct caller-target pairs in 55 callers. Four additional references against the earlier research count were direct parent paths written as ../SKILL.md. Five targets were absent in these layouts. This can reflect example paths or missing context.

## Controlled changes

The reference copy used the pstack skills directory. The same 35 unique destinations in poteto-help were examined in each state.

| Step | Missing | Different | Renamed copies |
| --- | ---: | ---: | ---: |
| Original | 0 | 0 | 0 |
| Remove teach and tdd | 2 | 0 | 0 |
| Replace with same-named skills from mattpocock/skills | 0 | 2 | 0 |
| Add the originals with a pstack- prefix and adjusted name fields | 0 | 2 | 0 |
| Update both caller paths to use the renamed originals | 0 | 0 | 2 |

All five expected outcomes matched. The replacements were visible at lines 74 and 83 even though both paths still resolved. Simulating removal of gws-shared in the Google Workspace collection identified 43 distinct callers containing explicit prerequisite wording.

The public files and local user data are excluded from the repository. The bundled fictional sample demonstrates the same replacement mechanism. AI checks use a small set of positive and negative examples. No general accuracy claim, model training or independent user validation is implied.
