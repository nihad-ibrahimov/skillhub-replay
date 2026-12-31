# Review skill changes on pull requests

The [workflow](../.github/workflows/skill-check.yml) checks the proposed merge against the base commit. It runs on open, reopen, new commits, edits and ready for review, including changes outside skill folders. GitHub must be able to create the merge commit. Some fork runs require maintainer approval.

## What reviewers see

Suppose `publish/SKILL.md` says `Prerequisite: Read ../brief/SKILL.md` on line 7. Someone deletes `brief`. The check fails even if nobody edited `publish`. The job summary lists both paths and suggests restoring the file or fixing the link.

| Finding | Result when introduced |
| --- | --- |
| Missing or invalid required skill, link outside the tree | Fail |
| Cycle of required links, including direct recursion | Fail |
| Invalid skill header or conflicting explicit instructions | Fail |
| Missing optional reference | Warn |
| Previously linked supporting file removed while the same path is still referenced | Fail |
| Newly referenced supporting file absent or spelled differently | Warn |
| Possible conflict from optional local AI | Warn |
| Incomplete scan or unavailable requested model | Fail with exit code 2 |

The overview counts new, existing and resolved findings. Only new problems affect the default status. File annotations and the summary list up to 25 new findings, with blocking ones first. GitHub can limit inline annotations to changed lines. The summary includes paths and line numbers without instruction text. Local output includes remaining findings.

For example, a skill runs `python scripts/export.py`. Removing the script while keeping that instruction fails the check. Updating the instruction and shipping its replacement together clears it. The check matches the exact skill path and referenced filename across snapshots. Moving the entire skill or introducing a new unresolved path produces a warning. See [supporting files](GUIDE.md#supporting-files) for the supported syntax. PR scans index non-Markdown files by name only.

The checker also reports [instruction similarity](GUIDE.md#compare-instructions) separately. It shows the number of distinct texts, the change in extra copies and up to ten pairs to review. New exact copies receive a notice at the top of the file. Moving a file alone does not introduce a copy. Similar pairs are always advisory.

### Affected skills

**Conditional path** indicates a reference in a branch whose condition depends on runtime input. It remains advisory. Shared candidates appear separately. Removing a previously verified local file still fails the check if an inferred shared copy remains. Explicit parent references within the selected collection are also tracked across revisions.

Since 2.3.5, a command such as `python scripts/export.py --template "templates/${LANG:-en}.csv"` checks both the script and `templates/en.csv`. A **Missing default** warning is advisory, even if the file was present before. A matching file for a different language does not clear that warning.

A resolved path such as `$SKILL_DIR/scripts/check.py` follows the same deletion rule as a literal path. An unresolved template such as `templates/{locale}.csv` with no matching files produces an advisory **Unmatched pattern**. This finding never blocks a merge, even in strict mode.

For each missing or invalid prerequisite the summary counts distinct direct and indirect dependents along required links. In a chain where `announce` requires `publish` and `publish` requires `brief`, deleting `brief` affects one direct and one indirect caller. An optional link to `publish` adds neither. The table shows up to ten affected targets and up to two examples of each kind per target. The counts use the full proposed collection.

This repository contains a deliberate conflict between the demo snapshots. It appears in the existing column. A second check runs the two trusted routing tasks against the proposed `demo/current` if the repository scan passes.

## Use in another repository

Save this as `.github/workflows/skill-check.yml` on the target repository's default branch. The example pins the [action to a specific commit](https://github.com/nihad-ibrahimov/skillhub-replay/blob/38fe7f9cd0d2a98cd26adbb99ba061f922cb7348/action.yml). Review changes before updating the pin.

```yaml
name: Review skills
on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review, edited]

permissions:
  contents: read

jobs:
  review:
    name: Skill dependencies and conflicts
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: nihad-ibrahimov/skillhub-replay@38fe7f9cd0d2a98cd26adbb99ba061f922cb7348
```

Use a dedicated job. The action checks out both snapshots into `replay-base` and `replay-merge`, selects Python 3.12 and installs PyYAML. It runs the pinned checker from the action directory. It needs no API key, write permission or comment bot. Keep the normal `pull_request` event. Review changes to workflow files before approving fork runs.

In SkillHub Replay itself, the checker and benchmark come from the trusted base branch. Make sure the base contains the new CLI before enabling the workflow for the first time. To enforce a passing check before merging, add **Skill dependencies and conflicts** to required checks in the repository ruleset after its first run.

## Optional copy limit

By default, even an exact match is advisory. To enforce a limit in the workflow above, add `with` under the action step. For example, to set a 20% ceiling, use

```yaml
      - uses: nihad-ibrahimov/skillhub-replay@38fe7f9cd0d2a98cd26adbb99ba061f922cb7348
        with:
          max-duplicate-share: '20'
```

The CLI equivalent is `--max-duplicate-share 20`. Use a whole percentage from 0 to 100. Compare the number of extra copies with the total number of valid non-empty skill bodies. Three matching bodies in ten files contribute two extra copies, or 20%. A share equal to the ceiling passes.

The check fails only when the proposed share exceeds the ceiling **and** both the number and the share of extra copies increase. This lets teams keep existing platform mirrors or remove unrelated files. Add `--strict` locally to enforce the ceiling against the whole collection. Invalid limits stop the check. The limit applies to normalized text only. Review scripts, code indentation and local paths before combining any files.

## Reproduce a review locally

Use two separate snapshots. From a trusted SkillHub Replay checkout with Python 3.12, run

```sh
python -m pip install --only-binary=:all: PyYAML==6.0.4
python -m replay pr-check --base ../base --head ../proposed
```

Use `--strict` to include existing blocking findings. Add `--summary ../review.md` to append Markdown outside both snapshots. Add `--annotations` to emit GitHub workflow commands. Exit 0 means no blocking findings under the selected policy, 1 means review required and 2 means incomplete or invalid input.

For optional local inference, install the full dependencies and verified model as described in the [quick start](../README.md#quick-start), then add `--ai`. The default Actions job uses deterministic rules. The optional model runs locally and inferred conflicts are advisory. No skill scripts are executed.

## Scope and limits

- Discovery includes a root skill, nested packages and dot folders such as `.agents/skills`, `.codex/skills` and `.claude/skills`. Git, Mercurial, Subversion, `node_modules`, `.venv` and `__pycache__` directories are excluded. Symlinks are never traversed. Linked Markdown makes the scan incomplete.
- Dependencies are explicit relative paths to `SKILL.md` in skill Markdown. Examples include `../helper/SKILL.md` and Markdown links like `[helper](helpers/one/SKILL.md)`. Required wording such as “must read”, “requires” and “prerequisite” marks mandatory links. Other references are advisory. Fenced examples are ignored. Names alone, external URLs and script-generated links are outside this check.
- Conflict detection compares English directives in `SKILL.md`, including explicit contradictions in one file. It considers headings and conditions. Review context when skills belong to unrelated workflows. It cannot prove how an agent will behave.
- Each snapshot has budgets of 600 skills, 24,000 directory entries, depth 28, 256 MiB of Markdown, 1,000,000 bytes per Markdown file, 25,000 links, 3,000 extracted directives and 192 candidate pairs. Narrow the local snapshots if a budget is exceeded.
