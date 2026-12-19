# SkillHub Replay

**Which installed skill will read a different file after this change?**

Replay compares a local collection of agent skills with a proposed install, update or removal. A link can still open after a package replacement while pointing to different instructions. Replay shows the calling file and line, the target before and after, and a reference copy when available.

![Preview of a replacement changing the brief read by publish](docs/preview.png)

## Try the sample

On Windows, run **Start.cmd**. The local build opens the packaged desktop app. A source checkout needs Python 3.12 with Tk. The launcher creates a local virtual environment and installs missing runtime dependencies on first use. To use a portable build, keep the entire extracted folder together and start **SkillHubReplay.exe**.

The desktop opens a read-only sample. Select the **publish → brief** row under **Links**. The incoming brief changes an instruction about uploading a report. **Changes** shows the Markdown patch and two supporting file changes. **Impact** shows how archive depends on publish. **Review** shows the two conflicting lines. Open **Dependency map** to explore callers and targets.

## Inspect your collection

1. **Scan my skills** opens the first available local collection in the order Codex, Agents, Claude, Cursor. Or choose **Installed collection** and select the folder containing skill directories.
2. Choose **Incoming skills** for a single package or a local collection. The preview uses the last directory name as the installation name. Each incoming package replaces the entire matching directory, including obsolete files. Use the CLI for a subset.
3. Optionally select a **Trusted baseline** with the original directory layout. Compare caller, target and digest under **Links**. Mark a deliberate alternative with **Accept for this session**. A changed caller or target invalidates that acceptance.
4. To preview an uninstall, select an installed folder under **Skills** and choose **Preview removal**. Inspect **Impact** and **Links**. **Reset preview** clears pending operations.
5. **Apply plan** requires a separate confirmation. Review the full file list and any risks first. **History → Preview restore → Restore** reverses a completed transaction if the affected folders still match. Every restore also creates a restore point.

Local scanning and inference require no network. JSON reports may include file names, descriptions, rule excerpts and optional patches. Keep sensitive reports private. Scanning never executes skill scripts. Installing a package may make it available to an agent that executes scripts later.

## Python and CLI

Run these commands in the project directory on Windows. PowerShell activation is optional.

```powershell
py -3.12 -m venv .venv
$python = ".\.venv\Scripts\python.exe"
& $python -m pip install -r requirements.txt
& $python -m replay demo --diff
& $python -m replay model
& $python -m replay gui
```

Only the explicit model command downloads the pinned [MiniLM NLI model](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768/tree/b95119ce93d3e065de6214e38cd4a97b0f2f2c6d) and tokenizer. Replay verifies both digests before loading. Rules work without the download.

```powershell
& $python -m replay scan --root C:\Skills --baseline C:\Original
& $python -m replay plan --root C:\Skills --source C:\Candidate --only brief --ai --diff
& $python -m replay plan --root C:\Skills --remove brief
& $python -m replay history --root C:\Skills
```

The top-level `id` identifies a preview. To write changes, repeat the plan options using `apply` and add `--confirm FULL_PREVIEW_ID --ack`. For a restore, run `restore SNAPSHOT_ID --root C:\Skills`, review the JSON and repeat with the **new** preview ID and `--ack`. Repeat `--only` or `--remove` for multiple folders. `--accept EDGE_ID` records an explicit alternative for one invocation. CLI results are JSON on stdout. Invalid requests exit nonzero.

## Read-only MCP integration

Choose the collection and optional source at process startup. Example client configuration for a checkout at `C:\Tools\skillhub` follows. Adapt it to the host's configuration format. Replay never modifies client settings.

```json
{
  "mcpServers": {
    "skillhub-replay": {
      "command": "C:\\Tools\\skillhub\\.venv\\Scripts\\python.exe",
      "args": ["-m", "replay", "mcp", "--root", "C:\\Skills", "--source", "C:\\Candidate"],
      "cwd": "C:\\Tools\\skillhub"
    }
  }
}
```

The stdio tools are `scan`, `preview_install` and `preview_remove`. Request a section such as `edges`, `changes` or `impacted` with an optional offset. Responses include at most 25 rows and 20 file records per changed folder. The tools omit raw Markdown, descriptions, absolute collection paths and instruction text. Folder names and relative paths are still shared with the client. Use a trusted client.

## What the results mean

- **Required** is inferred from English prerequisite wording on the reference line. Other links are marked **Reference**. Both count toward possible impact. Impact lists one shortest path per affected caller across both layouts.
- **Expected source** uses a user-selected baseline or a matching sibling of an incoming caller. Replay matches literal paths first, then the single earlier reference on the same line if a path changed. Moved lines can invalidate that inference. **Unknown** means insufficient evidence. A changed digest alone cannot establish authorship, trust or intent.
- **Match** compares SKILL.md bytes. A renamed copy allows a changed name field. Supporting file changes are tracked separately. Replay analyzes explicit relative paths ending in SKILL.md in UTF-8 Markdown, including illustrative examples. Dynamically constructed paths, verbal calls, aliases and agent-specific runtime routing can be missed.
- **AI review** uses the pretrained English MiniLM cross-encoder with local ONNX inference. Rules select related directive pairs and flag opposite language or limited tool choices. The score averages contradiction predictions in both directions. It is advisory. Context, conditional rules, non-English instructions and paraphrases need manual review. Limits are 1,000 directive lines, 3,000 candidate pairs and 48 scored pairs. Check the truncation indicator.
- **Scope** excludes system, hidden and tooling directories except curated and experimental collections, links and junctions. Skips are listed. Writable targets must be ordinary top-level folders. A scan allows 24,000 entries, 28 levels, 256 MiB total and 32 MiB per file. Markdown over 1 MB is excluded from text analysis.

## Recovery and safety

Changes are staged and checked against the preview. Originals are retained next to the collection in `.<collection>-replay/<snapshot>/original`. Protect this directory like your source files. Backups contain full copies and remain until manually archived. Interrupted or failed operations can leave staged copies.

Replay attempts rollback after a normal error. Multiple directory renames are not a single atomic operation. Close other installers before applying. After power loss or forced termination, preserve the collection and history, inspect `pending.json`, `original` and `staging`, and reconcile affected directories from backups. A stale lock or pending journal blocks further writes. Do not remove them until the data is reconciled and no process is active. Digests cover file bytes and relative paths. Empty directories, access controls, alternate data streams and metadata changes are outside that check.

## Development

```powershell
& $python -m pip install -r requirements-dev.txt
& $python -m unittest discover -s tests -v
& $python -m ruff check replay tests desktop_entry.py
& $python -m ruff format --check replay tests desktop_entry.py
.\tools\build.ps1
```

The build runs a hidden desktop and model smoke test. The source tree provides the CLI and MCP server. The portable executable provides the GUI. See [validation notes](docs/VALIDATION.md) for results and scope.
