# Replay lab

Replay lab compares two collections on your computer. You can see which skill would be recommended, which instructions changed and whether a smaller update passes the same checks. The simulator reads files. It never runs a skill.

![Replay lab traced the warning to line 7 in brief and tested the original instruction in memory.](media/replay-lab.png)

## First time here?

From **Library**, choose **Quick tour** and then **Try the example**. Compare the two tasks, select **Find cause** and then **Find passing updates**. The tour uses the built-in rules and sample files, even when local AI is available. Your own collection and unsaved tasks stay separate. Use **Back** to revisit a step or **Exit tour** to leave. Press **F1** in the main window to start again.

At the end, choose the parent folder containing your skill folders. For example, choose `skills` when your file is `skills/review/SKILL.md`. You can also explore **Replay lab** with the built-in example.

## Test a request

Choose **Workspace** from the library or **Open sample workspace** from the tour, then **Test a task**. Type a request in English and press **Enter**. For example, try “Archive last month’s release notes for the team” in the sample. Select **Details** to see the ranking. Without an expected skill, a pass means a skill matched and Replay found no new issues. Use **Edit** to specify which skill should win.

## Try the sample in a minute

1. Open **Replay lab** from the sidebar. The sample checks two tasks automatically.
2. Select the release summary. The first choice stays **publish**, but a change to **brief** asks the agent to upload a report that must stay local.
3. Choose **Find cause**. Replay reproduces the warning with just **brief**. Restoring line 7 in memory clears the warning. The original files stay intact.
4. Open **Smart update** and select **Find passing updates**. The sample includes **outline** and holds **brief**. The sample workspace is read only.
5. In **Activity**, select the simulated error and choose **Turn into test**. Review the task and expected skill before saving it. Review the result in **My benchmark**.

Use **Ctrl + 1** through **Ctrl + 4** for the tabs. Use **Tab** to move between controls, the arrow keys to select rows and **Esc** to close.

## Test your own workflow

Choose **Installed skills** in the main window. Add an **Incoming skills** folder for a comparison. With only the installed folder, both sides show the same collection. A trusted baseline helps identify files you edited locally.

In **My benchmark**, choose **Add task** and enter an English request. Set the expected first skill by folder or name. Use the folder when names repeat. Leave it blank to watch for a change in the first match. Use a single hyphen to expect no match. Choose **Save JSON** for a reusable JSON file outside your skill folders. Unsaved tasks are kept per collection until the app closes.

```json
{
  "version": 1,
  "tasks": [
    {"task": "Check this form for keyboard traps.", "expected": "accessibility"},
    {"task": "Review keyboard focus order on the checkout page.", "expected": "accessibility", "example": true}
  ]
}
```

The first row is scored. The second is a teaching example. Local AI uses example similarity to adjust the order of the first three candidates. The model weights stay unchanged. Explicit skill calls, strong competing evidence and ambiguous examples limit the adjustment. Keep separate prompts for teaching and evaluation. Each benchmark supports up to 100 rows including examples, 1,200 characters per prompt and at most 600 skills across both collections.

| Result | Meaning |
| --- | --- |
| Pass | The expected route holds and this task has no new alert. |
| Improved | The proposed collection meets a previously missed expectation. |
| Changed | A route or instruction changed in a way that needs review. |
| Review | Check an unmet expectation, close match or incomplete analysis. |

A passing task can coexist with a collection alert. Review the full plan before making changes. Scores indicate relative fit. The actual agent may choose differently.

## Investigate changes

**Find cause** tries individual updates and then groups of updates. It looks for a change that reproduces at least one of the observed symptoms. Several independent causes can exist. It tries up to 24 alternative groups in the search, checks the remainder and tries up to 12 individual Markdown reversions. Very large diffs and newly added files may only yield folder evidence. A suggested edit shows whether the complete set of checks passed with that edit in memory. Review the underlying text before changing it yourself.

**Smart update** looks for the largest passing subset of up to five changed folders. For larger plans it tries up to 32 combinations and returns the best passing group it found. Non-Markdown changes and detected local edits are held for manual review. A partial scan can block selection. With no tests, only collection checks apply. A passing result cannot certify safety or compatibility.

**Review selection** rechecks the files on disk before returning to the main preview. The normal apply confirmation and backup process still applies. Read-only workspaces, monitoring, restore and repair previews support analysis only. **Reset** clears the preview.

## Skill Black Box

Activity is opt-in. Open one local JSONL file. Clear the import or close Replay lab to discard it. Tasks explicitly copied into the benchmark stay there. Built-in sample events are simulated.

- Claude assistant tool calls named `Skill` count as calls. The call alone establishes no successful outcome.
- Codex `exec_command` events starting with `cat`, `type` or `Get-Content` and referencing a skill file count as references only.
- A custom event can provide a task, expected skill, status, date and optional session. Only calls with the same explicit session are grouped. Grouping does not establish a dependency.

```json
{"type":"skill","timestamp":"2026-01-06","session":"review-1","skill":"brief","expected":"publish","status":"error","task":"Write a release summary for internal review."}
```

Use one JSON object per line. Status may be `called`, `success` or `error`. Chat bodies and tool results are ignored. The importer accepts up to 16 MiB, 50,000 lines and 5,000 recognized events. Unsupported records and lines over 256 KiB are skipped. A missing skill in one file does not establish that it is unused.

## Command line and GitHub Actions

From the source checkout, use Python 3.12 with the project dependencies. The sample comparison intentionally requests review.

```sh
python -m replay check --root demo/current --source demo/incoming --suite demo/benchmark.json --smart --investigate
python -m replay activity --root demo/current --log demo/activity.jsonl
```

Add `--ai` for installed local models. Add `--json` for a private report containing prompts, names and excerpts. Avoid uploading it. The default text and `--summary` reports show aggregate counts and numbered tests. Exit codes are 0 for pass, 1 for review and 2 for invalid input.

The [workflow](../.github/workflows/skill-check.yml) compares complete, flat collections with `--snapshot`, including removals. Normal `--source` mode overlays the proposed folders. The workflow uses the checker and benchmark from the base revision and reads proposed skill files as data. The job runs with read-only repository permissions, pinned actions, Python and PyYAML. It uses rules and keywords, so results can differ from local AI.

In **GitHub Actions → Configure workflow**, choose **Save workflow** for the [standalone, pinned action](PULL_REQUESTS.md). It only writes a local file. Review it before adding it to your repository. Choose **Benchmark template** for the repository example above. Include the trusted `replay` package on the base branch and replace the demo paths with your skill folder and public-safe benchmark.

## Repeat the ranking checks

Run `python -m tools.replay_benchmark PATH_TO_V15_CACHE` with local models and the existing research snapshots. Use `python -m tools.replay_benchmark . local` for installed collections alone. The tool prints counts only. The variants exercise alternate phrasings of taught tasks. Questions come from a separate prompt file. Both exclude normalized exact matches to teaching prompts. These development cases have informed tuning. They measure ranking against labeled examples, not live execution success.

## Local preview results

| Prompt set | Tasks | First choice without examples | First choice with examples | In first three with examples |
| --- | ---: | ---: | ---: | ---: |
| Installed skills, combined | 17 | 17 | No examples supplied | 17 |
| External variants | 915 | 886 | 889 | 909 |
| External questions | 180 | 157 | 157 | 170 |

The installed check used 67 entries from three folders. The same tasks also matched when evaluated in their respective folders. Two managed collections reported skipped entries, so those scans are partial. No installed skill file was edited.

External counts cover eight cached skill collections, including Grafana, Netlify, n8n, ElevenLabs, Obsidian, Tavily, Anthropic and other sources. Only tasks with present targets were scored. The extra examples improved first place for three more variants overall. They produced no net change on the question set. The reranker only reorders the leading three candidates, so the number of correct choices in the top three stays fixed.

A separate Google Workspace CLI snapshot at revision `a03c82b813732736e64d62910fd98f48b01a40c7` contained 95 skills. Simulating removal of `gws-shared` flagged 43 new missing prerequisites. Smart update held the removal. The collection digest was unchanged.

The Windows preview passed its bundled self-test. A local run with only PyYAML available to the checker returned 0 for an unchanged snapshot and 1 for a conflicting edit. The [hosted verification PR](https://github.com/nihad-ibrahimov/skillhub-replay/pull/6) tested missing requirements, copy limits and similar commands. Activity was tested with synthetic events.
