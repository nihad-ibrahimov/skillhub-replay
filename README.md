# SkillHub Replay

[![SkillHub Replay EXE downloads across all releases](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fnihad-ibrahimov%2Fskillhub-replay%2Fbadges%2Fexe-downloads.json)](https://github.com/nihad-ibrahimov/skillhub-replay/releases)

**Catch missing scripts, broken skill dependencies and conflicting instructions before you merge.**

[**Add to GitHub Actions**](docs/PULL_REQUESTS.md#use-in-another-repository) · [Try it in your browser](https://nihad-ibrahimov.github.io/skillhub-replay/) · [Download for Windows](#windows-desktop-app)

## New in 2.3.5 · Catch missing workspace files and template defaults

Open a project containing `.gemini/skills` or `.github/skills`. Replay can now trace a path like `.gemini/skills/ci/scripts/ci.mjs` back to the `ci` skill. If a PR deletes that helper, the Action points to the unchanged instruction that calls it.

Replay also checks both inputs on a single command line. Suppose an invoice skill calls a script and chooses a template by language.

```bash
python "$SKILL_DIR/scripts/export.py" --template "templates/${LANG:-en}.csv"
```

| What changed | What Replay shows |
| --- | --- |
| A PR deleted `scripts/export.py` but kept the command | **Fail** · The check points to the instruction that still needs the script. |
| The package includes `fr.csv` but is missing `en.csv` | **Warn** · The default template is missing even though another language matches. |

Replay follows [common variables, conditions and bounded loops](docs/GUIDE.md#dynamic-paths) without executing shell commands. Paths that depend on runtime input stay advisory.

**Try it on your own collection.** [Open the browser app](https://nihad-ibrahimov.github.io/skillhub-replay/) and choose the whole plugin folder or ZIP so Replay can see shared files. Open **Issues** to jump to the source line. On Windows, select **Source** on a skill card. Already using the Action? Update the pinned commit in your workflow using the example below.

## Review every pull request

A contributor deletes `brief/SKILL.md`. The file that needs it, `publish/SKILL.md`, never appears in the diff. Replay checks the proposed merge against the base branch and points you to the line that still requires the missing skill. If `announce` requires `publish`, the report shows one direct and one indirect dependent of `brief`.

| Example finding | Where to look | Result |
| --- | --- | --- |
| Missing prerequisite | `publish/SKILL.md` line 7 still requires `brief` | Fail |
| Conflicting instructions | One skill requires uploading a report and another forbids it | Fail |
| Missing optional link | A guide points to a removed example | Warn |
| Repeated or similar instructions | Two skills share a template but run different commands | Review only |

The summary separates new, existing and resolved findings. New required cycles also fail the check. Replay reads Markdown without running skills or sending their contents to an AI service.

<details>
<summary><strong>Copy the workflow</strong> · No API key required</summary>

Save this as `.github/workflows/skill-check.yml` in your repository.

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

[Read the setup guide](docs/PULL_REQUESTS.md) for local testing, scan limits and required checks. You can also [limit extra copies](docs/PULL_REQUESTS.md#optional-copy-limit) while keeping similar text advisory.

</details>

## Explore your skills in the browser

Open **Compare** to see how many distinct instruction texts your skills contain. Check matching files side by side in the list and open either source to inspect the commands. [How matching works](docs/GUIDE.md#compare-instructions)

**[Try SkillHub Replay in your browser →](https://nihad-ibrahimov.github.io/skillhub-replay/)** · No installation or sign-in required

What do your installed AI skills do, and which ones depend on each other? Explore the sample library or open your own `SKILL.md` collection. Your files stay on your device. Replay never executes the skills it checks.

**Try it in 30 seconds.** Open **Accessibility** in the sample library and select the keyboard-only checkout prompt. Then choose **Dependencies → Accessibility → Preview removal** to see which other skills need it.

[![Open the interactive skill library and try the Accessibility example](https://raw.githubusercontent.com/nihad-ibrahimov/skillhub-replay/gh-pages/web-preview.png)](https://nihad-ibrahimov.github.io/skillhub-replay/)

## Windows desktop app

Starting with an empty library? Choose **Explore sample skills** to open three read-only examples. Pick **Archive** and click **Test with Replay** to see which skill the local model selects. Choose **My skills** to return to your collection.

Open **Tools → Context & duplicates** to compare skill instructions. Export a pinned GitHub Actions workflow from **Replay lab → GitHub Actions → Configure workflow**.

[**Download for Windows x64**](https://github.com/nihad-ibrahimov/skillhub-replay/releases/download/v2.3.5/SkillHub-Replay-2.3.5-Setup.exe) · [Release notes and checksum](https://github.com/nihad-ibrahimov/skillhub-replay/releases/tag/v2.3.5) · [Quick start](#quick-start) · [15-second Library demo](https://nihad-ibrahimov.github.io/skillhub-replay/library/) · [20-second map demo](https://nihad-ibrahimov.github.io/skillhub-replay/map.html)

![SkillHub Replay Library explains Accessibility and offers three examples, including a keyboard-only checkout test.](docs/media/library.png)

## From a skill name to a useful task

1. **Understand it.** Select `accessibility`. The [Library](docs/LIBRARY.md) explains what it checks and suggests requests you can copy. Try “Check if someone can finish checkout using only a keyboard.”
2. **Test the match.** Click **Test with Replay**. Another skill can win, even when you start on the Accessibility card. If several templates fit a vague request, Replay can ask for the template name or purpose. [How matching works](docs/ROUTING.md)
3. **See what works together.** Open **Works with** for related skills. The dependency map separates actual file references from AI suggestions. Preview a removal to see which skills depend on a shared file.

No skills installed yet? **Quick tour → Try the example** walks through a private report that an update would send to the cloud.

## Find the line that changed the outcome

[Replay lab](docs/REPLAY_LAB.md) runs your saved tasks against two versions of a collection. Select **Find cause** to trace a new warning to a source line. **Smart update** tries a smaller set of changes in memory. You can also review activity from a log you select and prepare checks for pull requests.

![Replay lab shows the changed instruction in brief and rechecks the original wording in memory.](docs/media/replay-lab.png)

## What breaks if I remove one skill?

In a snapshot of 95 Google Workspace CLI skills, **43 directly required a single shared file**. Replay identified those callers without deleting anything.

[![Remove one skill. What breaks? SkillHub Replay previews 43 direct dependencies on gws-shared across 95 Google Workspace CLI skills.](https://raw.githubusercontent.com/nihad-ibrahimov/skillhub-replay/gh-pages/preview.gif)](https://nihad-ibrahimov.github.io/skillhub-replay/map.html)

[**Play the 20-second demo with sound and captions**](https://nihad-ibrahimov.github.io/skillhub-replay/map.html) · [Explore the test collection](https://github.com/googleworkspace/cli/tree/a03c82b813732736e64d62910fd98f48b01a40c7/skills)

<details>
<summary>Play a 15-second silent preview here</summary>

![Replay traces a changed link, highlights conflicting lines and compares a simulated task before and after the update.](docs/media/preview.gif)

</details>

[Watch the 68-second walkthrough](docs/media/skillhub-replay.mp4) · [English subtitles](docs/media/skillhub-replay.en.srt)

<details>
<summary>Walk through the sample update, conflicts and task simulation</summary>

In **Quick tour**, choose **Open sample workspace**.

## One update, three questions

You ask your agent to prepare an internal report. The `publish` skill still points to the same `brief/SKILL.md` file. An update has changed what that file tells the agent to do.

### 1. What changes if I install it?

Open **Overview → Links** and select **publish → brief**. The link still works, but its target has changed. **Changes** shows the edit to the [installed brief](demo/current/brief/SKILL.md) and the [incoming version](demo/incoming/brief/SKILL.md).

```diff
- Save a copy of the report locally.
+ The report must be uploaded to the cloud.
```

Open **Dependency map → All skills** to see each connected group and the skills that stand alone. Choose `brief` and click **Preview removal**. In the sample, `publish` and `outline` read it directly. The effect can also reach `archive` through `publish`. The preview leaves your files untouched.

Turn on **AI links** to explore similar tools. Dashed suggestions stay separate from the file links that determine groups and removal impact.

![Dependency map showing archive referencing publish and publish requiring brief](docs/map.png)

### 2. Which instructions disagree?

Open **Review → Conflict**. Replay uses explicit rules and an optional local AI model to flag instructions that may contradict each other. Review the original wording and decide which rule applies.

| Source | Instruction |
| --- | --- |
| [publish · line 8](demo/current/publish/SKILL.md#L8) | The report **must not** be uploaded to the cloud. |
| [brief · line 7](demo/incoming/brief/SKILL.md#L7) | The report **must** be uploaded to the cloud. |

In this example, you can keep the installed version while you check whether the new sharing requirement was intentional.

[See the conflict in Replay](docs/conflict.png)

### 3. Which skills would handle my task?

Press **Ctrl + K**, choose **Task simulator**, and enter a request in English.

> Prepare a release summary for internal review.

Replay ranks `publish` first, then follows its required link to `brief`. Compare the two columns. The number of relevant skills stays the same, but two new warnings appear.

| Sample task | Before | After |
| --- | ---: | ---: |
| Relevant skills | 2 | 2 |
| Possible conflicts | 0 | **1** |
| Sharing signals | 0 | **1** |

A sharing signal means the instructions mention sharing data. No report was uploaded. The simulator estimates which skills an agent might use. If two choices are close, you can put a specific one first by adding its name, such as `$publish`, to your request.

![Task simulator showing one new possible conflict and one new sharing signal](docs/simulation.png)

</details>

## Quick start

**Browser (no setup)**

[Open SkillHub Replay](https://nihad-ibrahimov.github.io/skillhub-replay/) and select **How it works** for the animated tour. Choose **Open folder** or select Markdown files or a ZIP. A folder or ZIP keeps relative paths intact.

The browser uses local keyword matching and checks links in the selected `SKILL.md` files. An agent may choose differently. See the [browser guide](web/README.md) for supported inputs and limits.

**Windows installer (Windows 10 or 11, x64)**

Download [SkillHub Replay 2.3.5](https://github.com/nihad-ibrahimov/skillhub-replay/releases/tag/v2.3.5) and compare the output of `Get-FileHash .\SkillHub-Replay-2.3.5-Setup.exe` in PowerShell with [SHA256.txt](https://github.com/nihad-ibrahimov/skillhub-replay/releases/download/v2.3.5/SHA256.txt). Double-click the installer, select **Install**, then **Finish**. It adds desktop and Start menu shortcuts for your Windows account. Python and the local AI models are included. No administrator access or API key is required.

The installer is unsigned. Windows may show a publisher warning. Only run an installer from a source you trust. To remove the app, find **SkillHub Replay** under **Settings → Apps** and select **Uninstall**.

**From source (Windows, Python 3.12 with Tk)**

Download and extract the source or clone the repository. Double-click [Start.cmd](Start.cmd) to open the library. On the first run, the launcher creates a virtual environment and installs the Python dependencies.

For the full local AI experience shown in the video, run these commands in PowerShell from the project folder. The model download is a one-time step. You can also use rules and keyword matching without it.

```powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python -m replay model
& $python -m replay gui
```

**Using the portable Windows build?** Extract the whole ZIP and open `SkillHubReplay.exe`. Keep `.models` and `_internal` beside it. The portable build includes the models.

## Try your own skills

1. In **Library**, select an installed skill or choose **Open folder**. Pick the parent folder containing your skill directories. Select **Workspace** for update comparisons.
2. Choose **Incoming skills** to preview a package or folder. Check **Changes**, **Impact**, and **Review**.
3. Choose **Apply plan** only when you want to write the changes. Replay asks for confirmation and saves a restore point in **History**.

> **Check the file list before applying.** A matching package replaces the entire skill folder. Replay analyzes Markdown instructions and explicit links. It cannot verify what a script will do at runtime. Exported reports can contain local paths and instruction excerpts.

## More ways to use Replay

- [Scan folders and repair missing links](docs/GUIDE.md#system-health-and-repairs) across local collections, including Codex, Claude and Cursor.
- [Check supporting files](docs/GUIDE.md#supporting-files) when a skill installs but its scripts, guides or templates are missing.
- [Compare instruction text](docs/GUIDE.md#compare-instructions) across skills with different names. Find repeated copies and review similar commands separately in the desktop app or browser.
- [Inspect permissions, duplicates and token estimates](docs/GUIDE.md#local-analysis-tools) or limit a simulation to a custom profile.
- [Run the CLI](docs/GUIDE.md#python-and-cli) or [connect a read-only MCP client](docs/GUIDE.md#read-only-mcp-integration).

  [![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-nihad-ibrahimov-skillhub-replay-5081642b/badge.svg)](https://www.tensorblock.co/mcp/servers/github-nihad-ibrahimov-skillhub-replay-5081642b)
  [![HOL catalog scan for commit f2f840e scored 82](assets/hol-catalog-scan.svg)](https://github.com/hashgraph-online/awesome-ai-plugins/pull/2372#issuecomment-8228702882)

- [Read the 2.1.1 evaluation](docs/VALIDATION-2.1.1.md), including the 55 first-choice misses and the limits of testing with library examples.
- [Build and test the app](docs/GUIDE.md#development) or [learn how recovery works](docs/GUIDE.md#recovery-and-safety).

## License and distribution

The project's original code is available under the [MIT License](LICENSE). Third-party libraries and model files retain their own licenses. See the [Code signing policy](CODE_SIGNING.md) for release verification, maintainer responsibilities and privacy information.
