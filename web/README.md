# SkillHub Replay in the browser

[Try the browser edition](https://nihad-ibrahimov.github.io/skillhub-replay/) with a sample collection or your own skills.

For offline use, open the built index.html in Chrome or Edge. It also works on a static host, including a subdirectory. The sample library runs through the same scanner as a personal collection. The app does not download a model or send files to a service.

Select **How it works** for a four-step walkthrough. Pause it, replay it or browse with the arrow keys. The tour uses only the sample data and respects reduced motion. **Privacy & limits** opens a separate reference.

## Working with skills

- Open the folder containing your skills, drag a folder or select a ZIP. A folder selection grants access to that selection. The app reads SKILL.md files, excluding version control data, virtual environments and dependency folders. In a ZIP the archive is read locally and selected Markdown entries are decompressed.
- For individual Markdown files the browser omits the directory path. Replay reconstructs each parent from the name. Prefer folders or ZIPs for accurate links.
- Search the Library, open a source file, or click an example to try the prompt against all distinct skills. The browser version uses English lexical scoring with topic rules. Examples are suggestions. Neither an agent nor skill code is run.
- In Dependencies, click Preview removal to follow required links through the current selection. A reference may point at the same file as a requirement. The preview counts distinct dependent files. A missing target might be outside the chosen folder. Issues include basic metadata errors, different files sharing a name, unresolved skill links and cycles. This is a partial static check, not an execution or safety guarantee.
- **Compare** groups matching instruction text across different filenames and YAML headers. Open either source to check the commands and requirements. Similar pairs are suggestions. The [comparison guide](../docs/GUIDE.md#compare-instructions) covers the score and limits.
- Export writes names, relative paths, links and findings to JSON. Review the report before sharing. Clear or reload discards the selection. No analytics or browser storage is used. The links to the project and the desktop release open GitHub when clicked.

## Limits

Folders and ZIPs also support [supporting file checks](../docs/GUIDE.md#supporting-files). Replay compares names locally without reading script or asset contents. Each archive has its own name index. Loose Markdown selections skip this check. Open **Issues** to find a missing path and jump to its source line.

Open **Dynamic paths** to inspect possible matches for patterns such as `templates/{lang}.csv`. The scanner recognizes common skill roots and simple assignments in labeled shell blocks. It never runs commands or reads environment variables. See [dynamic paths](../docs/GUIDE.md#dynamic-paths) for limits.

Markdown scanning is heuristic. Up to 1,500 skills, 1 MiB per file, 32 MiB of Markdown, 64 MiB of ZIP archives and 30,000 links including supporting files. For semantic matching, version comparisons and replay of task suites, use the desktop app.

## Development

With Node 24, run npm ci, npm test and npm run build in this directory. The production build in dist/index.html embeds its illustration, local font, worker, license notices and application code. For local development only, run npm run dev. The self-contained build sets a restrictive content security policy and disables network connections from the page.

Run node licenses.mjs after updating dependencies. The editorial guide data is exported from replay/guides.py. Personal files and QA fixtures are excluded from the build.
