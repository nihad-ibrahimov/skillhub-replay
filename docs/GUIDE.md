# SkillHub Replay user guide

[Overview and video](../README.md) · [Using your collection](#inspect-your-collection) · [CLI](#python-and-cli) · [MCP](#read-only-mcp-integration) · [Recovery](#recovery-and-safety)

**Which installed skill will read a different file after this change?**

Replay compares a local collection of agent skills with a proposed install, update or removal. A link can still open after a package replacement while pointing to different instructions. Replay shows the calling file and line, the target before and after, and a reference copy when available.

![Preview of a replacement changing the brief read by publish](preview.png)

## Try the sample

The 2.3.4 installer is unsigned. See the [Code signing policy](../CODE_SIGNING.md) for build and privacy details.

After installation, open **SkillHub Replay** from the desktop or Start menu. If the library is empty, choose **Explore sample skills** to browse Archive, Brief and Publish. **My skills** takes you back to your local collection.

On Windows, run **Start.cmd**. The launcher uses a local build if available. A source checkout needs Python 3.12 with Tk. The launcher creates a local virtual environment and installs missing runtime dependencies on first use. To use a portable build, keep the entire extracted folder together and start **SkillHubReplay.exe**.

The desktop opens in [Library](LIBRARY.md). Select a skill, choose an example and press **Test with Replay**. To follow this walkthrough, choose **Quick tour** and open the sample workspace. Select the **publish → brief** row under **Links**. The incoming brief changes an instruction about uploading a report. **Changes** shows the Markdown patch and two supporting file changes. **Impact** shows how archive depends on publish. **Review** shows the two conflicting lines. Open **Dependency map** to explore callers and targets.

## Navigate the workspace

Use **Overview** for links, changes and impact. **Skills**, **Review** and **History** each open a separate list. Select a row for a summary, then open **Full details** for complete paths, hashes or evidence.

Press **Ctrl+F** to filter the current list and **Esc** to clear the filter. Use the arrow keys in the list to move between rows. **Ctrl+R** rescans the selected folders.

## Explore the dependency map

**All skills** shows the projected collection for the open folder. Each group contains skills connected by resolved relative links to another `SKILL.md`. Both required links and references count. Repeated links between the same caller and target count once. The suggested group names come from skill names and descriptions. **Isolated skills** have no resolved links in either direction. A tool can still work with others at runtime without declaring a file link.

Blue arrows point from a caller to the skill it reads. A double arrow means both skills read each other. An orange stub marks an unavailable target. Select the caller to inspect its missing paths. Red lines mark potential conflicts from **Review**.

Search by folder with **Ctrl+F**, then press **Enter** or select a match in the menu. Click a skill to focus its neighbors and inspect the sidebar. Drag to pan, scroll vertically, or use **Ctrl+wheel** to zoom. **Fit** frames the collection. **Esc** exits the preview, clears focus, then closes the window.

Select **brief → Preview removal** to see direct callers in orange and indirect callers in purple. This is a read-only simulation based on links. A reference may be optional. The count describes who might be affected, without predicting that a skill will fail.

**AI links** runs the optional local similarity model on demand for collections of up to 600 skills. Purple dashed lines suggest related tools, with at most two suggestions per skill. Similarity scores describe the text of the skills. They do not establish a dependency. Suggestions and conflicts never merge groups or affect the removal preview.

![Sample dependency map focused on brief and its callers](map.png)

## Local analysis tools

Press **Ctrl+K** or click **Tools**. Search by feature, use the arrow keys and press Enter. The read-only sample includes a release summary task.

![Task simulator showing an additional conflict and a sharing signal](simulation.png)

- **Task simulator** estimates the impact of a task on the installed and projected collections. It ranks up to six direct matches from skill names and descriptions, then follows required links. It lists missing or excluded dependencies. Relevance blends English embeddings, cross-encoder scores, action cues, name matches and weighted keyword overlap. Exact package copies without parent-relative Markdown references can share a result. Scores are ranking aids. Real agents may load different instructions.
- **Skill Doctor** links issues to recommended checks. Smart Merge combines source locations with conservative rule templates for review. Coverage suggestions use collection descriptions. No generated draft edits the originals.
- **Permissions** lists instruction overrides, deletion, command, network, sensitive sharing and consent signals with file and line evidence. It scans Markdown prose using English patterns. Examples, negations and unusual phrasing can still mislead it. Fenced code, script behavior and actual permissions are outside this check. Each package returns at most 250 signals. Verify the context before granting access.
- **Context & duplicates** groups repeated instruction text, lists similar pairs and shows package and purpose matches separately. The CLI includes the same report under `body_review` in `python -m replay inspect --root ./skills`. See [how to read a match](#compare-instructions). The optimizer highlights repeated paragraphs and estimates SKILL.md size at four UTF-8 bytes per token. Billing, runtime loading and tokenizer behavior vary.
- **Updates** compares files, extracted directives and permission signals. To watch a folder, open an installed collection without a pending preview, then select **Watch** in Tools. Replay polls every 15 seconds while open. It pauses during edits, stops on collection changes and retains only the latest monitored difference in memory.
- **Simulation profiles** provides Coding, Design and Research presets. Select folders and type a name to save a custom scope. Choose that profile in Task simulator. Profiles affect simulation only. Other analysis pages cover the whole preview. The local settings file at ~/.skillhub-replay/preferences.json stores theme and folder names. It never stores task text.
- **Agent compatibility** flags metadata, discovery and integration assumptions. Tools can open detected Codex, Claude, Cursor and other skill collections individually. This checks shared SKILL.md conventions only. It does not install adapters or certify runtime compatibility.
- **Dark mode** changes the desktop palette and preserves the current preview.

Task simulation supports English requests and skill descriptions. Replay combines keyword and action matches with MiniLM embeddings. Short phrases and abbreviations are expanded using terms found in the catalog. The simulator also compares symptoms with phrases in the opening lines of skill descriptions. When the first search is weak, it can retry with a shorter question. If the two leading results have similar scores and unique names, the simulator shows how to put one first using its `$name`. The ranker distinguishes conversion directions and checks for specific platform names. It compares the full request with up to eight distinct candidate summaries using a local MS MARCO cross-encoder. Long inputs can be truncated at 144 tokens per model input. If the reranker is missing, MiniLM still works. Without model files, Replay uses keywords and rules. A separate English NLI model checks instruction conflicts. Deep analysis supports up to 600 skill folders across both versions and task descriptions up to 1,200 characters.

The CLI exposes the same analysis through **inspect**. Repeat **--include** to scope the simulation by folder. Inspect output includes excerpts and file paths. Keep it private.

## Conflict review

![Conflict between the upload instructions in publish and brief](conflict.png)

When local AI is enabled, Replay checks implied requirements and conflicting language requests for the same output. It considers the section hierarchy, bold list labels, explicit conditions and product versions. For example, an instruction that a release note is mandatory can conflict with an instruction prohibiting its creation. An existing release note might satisfy both. Review the two source locations before deciding.

**Review → Conflict** shows the decision method, the two directional NLI scores and the original lines. A repeated pair is scored once with a representative location and occurrence count. Without the model, explicit rules still work. The **need AI** count identifies candidates that could not be scored. Enable **Local AI** in the portable app, or run **python -m replay model** before using **--ai** from a source checkout.

## System health and repairs

Choose **Scan all folders** to inspect standard user-level skill directories and the Codex and Claude plugin caches. Select a collection to see deductions, folder-level checks, and cross-collection conflict evidence. A cache can contain inactive versions. Open a collection to inspect individual edges. Managed caches and the Codex system directory are read-only. Add custom paths with the CLI or select an installed collection manually.

Each static health score starts at 100. An unresolved optional target costs 5 points, or 20 if required by any caller. Each mismatched reference target and invalid header costs 10. Each write blocker costs 15. The minimum is zero. A repeated link to the same missing target in a collection is counted only once. AI findings, unknown provenance, inactive copies and duplicate names are advisory. Read errors are displayed separately. Empty collections have no score. The score describes only the checks performed.

**Repair** appears for missing top-level targets in a writable collection. Select a trusted local source or opt in to a pinned catalog download when offered. The built-in catalog currently supports [Web Quality Skills](https://github.com/addyosmani/web-quality-skills/tree/afa8da942115f2961fdbfa80807ea0b232ff6c00). A caller's SKILL.md digest must match the catalog before a download is offered. This download uses GitHub's archive endpoint, verifies the allowlisted files against SHA-256 digests, and caches the verified collection under the user's .cache/skillhub-replay directory. Scans never download a catalog.

Review the additional dependencies and any scripts. **Apply repair** adds missing folders after confirmation. It cannot replace an existing package. **Undo** previews the latest completed operation, then **Restore** confirms it. The same recovery and stale-file checks apply to repairs.

## Supporting files

A skill can appear in the Library even when its installer copied only `SKILL.md`. Select **Check supporting files** on the skill card to open **Source** and see the missing paths and line numbers. **Workspace → Review** lists the findings across the collection, including proposed updates. Restore missing files from the same trusted package version, or fix the link and scan again. These checks are advisory on desktop. They never download files, run scripts or change the health score.

Replay checks Markdown links and inline code paths in the body of `SKILL.md`. It looks in `scripts/`, `references/`, `assets/` and `templates/`, plus linked Markdown files at the skill root. For example, `[guide](references/setup.md#start)` and `python scripts/export.py --help` point to two supporting files. It compares exact spelling, suggests case corrections and reports each target once per skill. The CLI returns the number checked and the findings in `resources`.

### Dynamic paths

In the 2.3.5 preview, open a project folder to include skills in `.gemini/skills` or `.github/skills`. A path like `.gemini/skills/ci/scripts/ci.mjs` in the `ci` skill is checked against that skill's files. The scanner leaves paths naming a different skill alone.

The preview also checks `--template PATH` and `--template=PATH` on recognized commands that run a bundled script. For example, `python "$SKILL_DIR/scripts/export.py" --template "templates/${LANG:-en}.csv"` checks both the script and the English fallback. An alternative language cannot satisfy that fallback. Output options and text quoted inside other arguments are ignored.

Replay recognizes common skill roots such as `$SKILL_DIR`, `${CLAUDE_SKILL_DIR}`, `%SKILL_DIR%` and `$CODEX_HOME/skills/<name>` for the current skill. In a labeled shell block, simple literal assignments apply only inside that block. For a skill named `invoice`, these commands resolve to `templates/en.csv`.

```bash
ROOT="$CODEX_HOME/skills/invoice"
LANG=en
cat "$ROOT/templates/$LANG.csv"
```

If the language is unknown, `templates/$LANG.csv` is a pattern. Open **Source** on desktop or **Dynamic paths** in the browser for the number of possible matches. The CLI lists these checks separately in `resources.patterns`. Each path segment accepts up to two nonempty placeholders separated by literal text. For example, `templates/{lang}-{region}.csv` matches `templates/en-US.csv`.

```bash
LANGUAGE=${1:-en} && cat "$SKILL_DIR/templates/$LANGUAGE.csv"
```

Here, the first command argument selects a language. Even when `fr.csv` is present, Replay will flag a missing `en.csv` because the command uses English by default. It checks the fallback when all remaining parts of the path are known.

Replay recognizes selected shell pipelines, chained commands, backslash continuations, `uv run` and PowerShell `Join-Path`. It treats `$(uname -s)` and `$(uname -m)` as placeholders for OS and architecture. It reads no environment values and executes no commands.

### Shared files

Open the containing folder or ZIP to include files outside a skill. **Shared files** shows possible matches and source lines on the skill card in the browser and under **Source** on Windows. Replay checks the local package first. It can follow an explicit path such as `../../scripts/report.py` within the selection. For an unqualified path such as `references/setup.md`, it checks the nearest ancestor with a single matching path, including `shared` and `_common` directories with an optional namespace. It excludes files belonging to other skills. Separate archives stay separate.

These matches are packaging hints. A shared file may need to be copied during installation or accessed from a particular working directory. Replay never copies it automatically. The CLI lists matches under `resources.shared`.

### Branches and loops

```bash
for lang in en de fr; do
  if [ "$lang" != fr ]; then
    cat "$SKILL_DIR/templates/$lang.csv"
  fi
done
```

Replay checks `en.csv` and `de.csv` in this block. It can compare literal values, follow common `if`, `elif`, `else` and simple `case` arms, and expand finite lists and short numeric ranges. It considers unknown branches and possible `while` or `until` bodies without running the loop. A missing file in a runtime-dependent branch is advisory. To keep scans bounded, at most 64 loop combinations are expanded at once. This is a static approximation. Arbitrary shell logic, generated files and runtime behavior still require review.

## Inspect your collection

1. **My skills** opens the first available local collection in the order Codex, Agents, Claude, Cursor. Or choose **Installed skills** and select the folder containing skill directories.
2. Choose **Incoming skills** for a single package or a local collection. The preview uses the last directory name as the installation name. Each incoming package replaces the entire matching directory, including obsolete files. Use the CLI for a subset.
3. Optionally select a **Trusted baseline** with the original directory layout. Compare caller, target and digest under **Links**. Mark a deliberate alternative with **Accept for this session**. A changed caller or target invalidates that acceptance.
4. To preview an uninstall, select an installed folder under **Skills** and choose **Preview removal**. Inspect **Impact** and **Links**. **Reset** clears pending operations.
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

Only the explicit model command downloads the pinned [MiniLM NLI model](https://huggingface.co/cross-encoder/nli-MiniLM2-L6-H768/tree/b95119ce93d3e065de6214e38cd4a97b0f2f2c6d) and [all-MiniLM-L6-v2 embedding model](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) and the [MS MARCO reranker](https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2/tree/a09144355adeed5f58c8ed011d209bf8ee5a1fec) with their tokenizers. Replay verifies all six SHA-256 digests before loading. Rules work without the download.

```powershell
& $python -m replay inspect --root demo/current --source demo/incoming --ai --task "Prepare a release summary for internal review"
& $python -m replay scan --root C:\Skills --baseline C:\Original
& $python -m replay plan --root C:\Skills --source C:\Candidate --only brief --ai --diff
& $python -m replay plan --root C:\Skills --remove brief
& $python -m replay history --root C:\Skills
```

For a system overview use **python -m replay scan-all --ai**. Repeat **--root** to supply a custom list of independent collection directories. To simulate a repair use **python -m replay repair --root C:\Skills --source C:\Catalog**. Use **--fetch** in place of the local source to opt in to the pinned archive. Repeat **--target** to narrow the selection. Confirm a repair by repeating the same command with **--confirm FULL_PREVIEW_ID --ack**.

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
- **AI review** uses the pretrained English MiniLM cross-encoder with local ONNX inference. Rules select related directive pairs and flag opposite language or limited tool choices. The score averages contradiction predictions in both directions. It is advisory. Context, conditional rules, non-English instructions and paraphrases need manual review. Replay uses headings as context, skips fenced code and table rows, matches actions and conditions, and compares identical documents only once. Exact opposing instructions and exclusive settings remain rule findings. Implied obligations, language differences and other semantic candidates require an average score of at least 0.85 and at least 0.75 in each direction. Limits are 3,000 directives, 1,500 qualifying pairs and 192 scored pairs. Check the truncation indicator.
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

The build runs a hidden desktop and model smoke test. The source tree provides the CLI and MCP server. The portable executable provides the GUI. See the [English task evaluation](VALIDATION-1.7.md) for results, limitations and instructions for reproducing the benchmark. Earlier reports describe previous releases.

## Compare instructions

Open **Tools → Context & duplicates** on desktop or **Compare** in the browser library. The check runs locally. It leaves skill selection, link resolution and the original files unchanged.

- **Matching text** groups valid, non-empty SKILL.md bodies after removing YAML and collapsing whitespace. Case and punctuation matter. Three copies count as one distinct text and two extra copies. The percentage divides extra copies by all compared files. Whitespace may affect code, and the same relative link can resolve differently in another folder. Review metadata, scripts and dependencies before consolidating files.
- **Similar pairs** compare one representative per group. Replay counts distinct adjacent pairs of lowercased whitespace-separated words. The score is twice the number of shared pairs divided by the sum of both set sizes. It shows scores from 75% up, capped at 99% for distinct texts. Changes in fenced examples and English rule words get a separate label. A shared template label means at least half the shared pairs occur in four or more distinct texts. These are text comparisons. For example, a mail reply and a reply to all recipients can share most of their instructions.
- **Limits** apply only to similarity matching. A body needs at least 12 distinct word pairs and at most 65,536 normalized characters. Replay indexes up to 500,000 word pairs across the collection and processes up to 12 million shared pair occurrences. The report indicates partial scans and lists up to the top 100 matches. Matching normalized text is still checked across all valid, non-empty bodies.
