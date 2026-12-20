# SkillHub Replay

**Preview an AI skill update, catch conflicting instructions, and find the right skill for a task in plain English.**

SkillHub Replay is a Windows desktop app for collections of `SKILL.md` files. It compares installed and proposed skills on your computer. You can inspect the result without running a skill, changing your collection, or sending a prompt to a cloud service.

[**Download for Windows x64**](https://github.com/nihad-ibrahimov/skillhub-replay/releases/download/v1.8.0/SkillHub-Replay-1.8.0-Setup.exe) · [**Watch the 68-second demo**](docs/media/skillhub-replay.mp4) · [English subtitles](docs/media/skillhub-replay.en.srt) · [Quick start](#quick-start) · [User guide](docs/GUIDE.md)

[![Remove one skill. What breaks? SkillHub Replay previews 43 direct dependencies on gws-shared across 95 Google Workspace CLI skills.](https://raw.githubusercontent.com/nihad-ibrahimov/skillhub-replay/gh-pages/preview.gif)](https://nihad-ibrahimov.github.io/skillhub-replay/)

[**Play the 20-second demo with sound and captions**](https://nihad-ibrahimov.github.io/skillhub-replay/) · [Explore the test collection](https://github.com/googleworkspace/cli/tree/a03c82b813732736e64d62910fd98f48b01a40c7/skills)

<details>
<summary>Play a 15-second silent preview here</summary>

![Replay traces a changed link, highlights conflicting lines and compares a simulated task before and after the update.](docs/media/preview.gif)

</details>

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

## Quick start

**Windows installer (Windows 10 or 11, x64)**

Download [SkillHub Replay 1.8.0](https://github.com/nihad-ibrahimov/skillhub-replay/releases/tag/v1.8.0) and compare the output of `Get-FileHash .\SkillHub-Replay-1.8.0-Setup.exe` in PowerShell with [SHA256.txt](https://github.com/nihad-ibrahimov/skillhub-replay/releases/download/v1.8.0/SHA256.txt). Double-click the installer, select **Install**, then **Finish**. It adds desktop and Start menu shortcuts for your Windows account. Python and the local AI models are included. No administrator access or API key is required.

The installer is unsigned. Windows may show a publisher warning. Only run an installer from a source you trust. To remove the app, find **SkillHub Replay** under **Settings → Apps** and select **Uninstall**.

**From source (Windows, Python 3.12 with Tk)**

Download and extract the source or clone the repository. Double-click [Start.cmd](Start.cmd) to open the read-only sample. On the first run, the launcher creates a virtual environment and installs the Python dependencies.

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

1. Select **My skills** or choose **Installed skills** to open a local collection.
2. Choose **Incoming skills** to preview a package or folder. Check **Changes**, **Impact**, and **Review**.
3. Choose **Apply plan** only when you want to write the changes. Replay asks for confirmation and saves a restore point in **History**.

> **Check the file list before applying.** A matching package replaces the entire skill folder. Replay analyzes Markdown instructions and explicit links. It cannot verify what a script will do at runtime. Exported reports can contain local paths and instruction excerpts.

## More ways to use Replay

- [Scan folders and repair missing links](docs/GUIDE.md#system-health-and-repairs) across local collections, including Codex, Claude and Cursor.
- [Inspect permissions, duplicates and token estimates](docs/GUIDE.md#local-analysis-tools) or limit a simulation to a custom profile.
- [Run the CLI](docs/GUIDE.md#python-and-cli) or [connect a read-only MCP client](docs/GUIDE.md#read-only-mcp-integration).
- [Review the English ranking evaluation](docs/VALIDATION-1.7.md). On 60 held-out questions, the expected skill ranked first 48 times and appeared in the top three 53 times.
- [Build and test the app](docs/GUIDE.md#development) or [learn how recovery works](docs/GUIDE.md#recovery-and-safety).

## License and distribution

The project's original code is available under the [MIT License](LICENSE). Third-party libraries and model files retain their own licenses. See the [Code signing policy](CODE_SIGNING.md) for release verification, maintainer responsibilities and privacy information.
