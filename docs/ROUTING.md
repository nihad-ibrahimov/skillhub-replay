# How Replay chooses a skill

Replay estimates which installed skill fits an English request. A match does not run the skill. The desktop app uses the same prompt when you copy a request and when you test it. Selection in the library supplies no hidden answer.

## Start with a useful request

- Ask “Compare two Cloudflare architectures for a small team” for a platform overview. Ask “Move our VPN to Cloudflare One” for migration planning. An explicit product name and an action can identify a specialist within a product family.
- Ask “Write up our deal recommendation for the investment committee” when you know the goal. A specific template name also works.
- If several templates fit “Create a new document from this template”, Replay asks which one you want. Add the name or purpose to your request and test again. The question lists examples from the current library.
- An existing XLSX file and a workbook open in the active Excel session can use different skills. Mention the active session if it matters.

## What changed in 2.1.1

Replay prepares a shorter template description for the embedding model and the cross-encoder. It prioritizes the title, file type and distinguishing purpose. The library generates examples that carry the template title outside the card. This requires a recognizable template name and matching metadata. Generic instructions about selecting a template have little distinguishing value.

The ranker checks for broad product questions, a complete specialist name, and actions such as switching an existing VPN. An overview candidate needs supporting metadata and related skills in the collection. Examples also skip descriptions that direct a task to another skill. These are local ranking and prompt changes. The bundled model weights are unchanged.

### The original seven misses

| Card and example | Old first choice | Explanation and correction |
| --- | --- | --- |
| Cloudflare 2 | Cloudflare One | The shared product prefix weakened the overview. Comparing architectures now matches the general guide with the original wording. |
| Cloudflare 3 | Cloudflare App Bootstrap | A worked example was mistaken for application setup. The original question now matches the general guide. |
| Analytics Dashboard 1 | Financial Budget | The request specified only a spreadsheet. The card now names Analytics Dashboard. |
| Business Review 2 | Simple Light Mode | The request specified only a presentation. The new question asks about missing inputs for a Business Review. |
| Design Report 1 | Template Creator | The prompt provided no subject. The card now requests a Design Report. |
| Experiment Analysis 1 | Template Creator | The identical document request omitted the experiment. The new prompt carries the Experiment Analysis title. |
| Investment Committee Memo 1 | Template Creator | The same document request omitted the intended audience. The new prompt identifies the memo. |

The five original template requests have only three distinct texts. They now lead to clarification when multiple matching templates are installed. Correctly routing the revised examples does not mean that Replay recovered the intended template from the old text.

## Repeat the checks

From the project root, use Python with the local models installed and point the runner at the folder containing the Cloudflare skills. By default the second catalog is the local plugin collection. Use `--templates PATH [PATH ...]` to supply an alternative collection with matching names. A missing expected target or unavailable model makes the run fail.

```powershell
python -m unittest discover -s tests -p test_routing.py
foreach ($suite in 'main', 'transfer', 'check', 'validation') {
    python -m tools.family_benchmark --cloud "C:\path\to\cloudflare-skills" --suite $suite
    if ($LASTEXITCODE) { throw "Failed $suite" }
}
```

Each row specifies an expected first choice. A dash requires both an empty match list and a clarification. The four suites contain 158 prompts covering routing and ambiguity. All four have now been used for regression testing. Use fresh tasks to estimate behavior on unfamiliar phrasing. Different skill versions and overlapping capabilities can change the results.
