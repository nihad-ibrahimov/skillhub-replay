import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from replay.engine import plan
from replay.inventory import Problem, inventory
from replay.library import Library
from replay.path_expr import SLOT, candidates
from replay.pr_check import report, scan
from replay.resources import destinations, resource_report
from tests.test_replay import write


class ResourceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "skills"
        self.head = self.root.with_name("candidate")

    def test_dynamic_paths_shared_with_web(self):
        cases = json.loads(
            Path(__file__).with_name("dynamic_paths.json").read_text(encoding="utf8")
        )
        for case in cases:
            with self.subTest(case=case["label"]):
                paths = [t for _, t in destinations("\n".join(case["lines"]), 0, "demo")]
                self.assertEqual([t for t in paths if not SLOT.search(t)], case["exact"])
                self.assertEqual(
                    {t: candidates(t, case["files"]) for t in paths if SLOT.search(t)},
                    case["patterns"],
                )

    def test_gemini_workspace_deletion_and_restore(self):
        key = ".gemini/skills/ci"
        doc = write(
            self.root, key, "Run `node .gemini/skills/ci/scripts/ci.mjs [branch]`.", name="ci"
        )
        script = doc.parent / "scripts/ci.mjs"
        script.parent.mkdir()
        script.touch()
        base = scan(self.root)
        self.assertEqual(plan(self.root).report["resources"]["checked"], 1)
        shutil.copytree(self.root, self.head)
        (self.head / key / "scripts/ci.mjs").unlink()
        missing = scan(self.head)
        code, _, rows = report(base, missing)
        self.assertEqual(code, 1)
        self.assertEqual(
            [(f.kind, f.line, f.related) for f in rows],
            [("Removed resource", 5, key + "/scripts/ci.mjs")],
        )
        self.assertEqual(report(missing, base)[0], 0)
        self.assertEqual(report(missing, missing)[0], 0)
        write(self.head, ".gemini/private/ignored", name="ignored")
        library = Library([self.head], ai=False)
        self.assertEqual(library.keys, ["0/" + key])
        self.assertEqual(library.resources["0/" + key][0]["line"], 5)
        self.assertFalse(inventory(self.head, source=True).items)

    def test_readme_command_keeps_script_and_default_separate(self):
        body = '```bash\npython "$SKILL_DIR/scripts/export.py" --template "templates/${LANG:-en}.csv"\n```'
        path = write(self.root, "invoice", body).parent
        for name in ["scripts/export.py", "templates/en.csv", "templates/fr.csv"]:
            file = path / name
            file.parent.mkdir(exist_ok=True)
            file.touch()
        base = scan(self.root)
        (path / "templates/en.csv").unlink()
        code, _, rows = report(base, scan(self.root), strict=True)
        self.assertEqual(code, 0)
        self.assertEqual(
            [(f.kind, f.line, f.related) for f in rows],
            [("Missing default", 6, "templates/en.csv")],
        )
        (path / "scripts/export.py").unlink()
        code, _, rows = report(base, scan(self.root))
        self.assertEqual(code, 1)
        self.assertEqual({f.kind for f in rows}, {"Removed resource", "Missing default"})
        self.assertEqual(len(Library([self.root], ai=False).resources["0/invoice"]), 2)

    def test_scoped_shared_files(self):
        write(self.root, "review/legacy/demo", "Read `references/help.md`.", name="demo")
        shared = self.root / "review/_common/docs/references/help.md"
        shared.parent.mkdir(parents=True)
        shared.touch()
        user = Library([self.root], ai=False)
        self.assertEqual(
            user.shared["0/review/legacy/demo"][0]["path"],
            "review/_common/docs/references/help.md",
        )
        self.assertFalse(user.resources)
        self.assertFalse(resource_report(inventory(self.root, source=True).items)["shared"])
        sibling = write(self.root, "review/other", name="other").parent / "references"
        sibling.mkdir()
        (sibling / "help.md").touch()
        self.assertEqual(len(plan(self.root).report["resources"]["shared"]), 1)
        second = self.root / "review/_common/more/references/help.md"
        second.parent.mkdir(parents=True)
        second.touch()
        self.assertEqual(len(scan(self.root).findings), 1)
        shared.unlink()
        second.unlink()
        self.assertEqual(len(scan(self.root).findings), 1)

    def test_shared_candidate_cannot_conceal_removal(self):
        local = write(
            self.root, "plugins/docs/skills/demo", "Run `uv run scripts/test.py`.", name="demo"
        ).parent
        for d in (local, self.root / "plugins/docs"):
            (d / "scripts").mkdir()
            (d / "scripts/test.py").touch()
        shutil.copytree(self.root, self.head)
        (self.head / "plugins/docs/skills/demo/scripts/test.py").unlink()
        code, summary, rows = report(scan(self.root), scan(self.head))
        self.assertEqual(code, 1)
        self.assertEqual(rows[0].kind, "Removed resource")
        self.assertIn("plugins/docs/scripts/test.py", summary)

    def test_explicit_parent_deletion(self):
        write(
            self.root,
            "plugins/docs/skills/demo",
            "[helper](../../scripts/export.py)",
            name="demo",
        )
        script = self.root / "plugins/docs/scripts/export.py"
        script.parent.mkdir()
        script.touch()
        old = scan(self.root)
        self.assertEqual(old.shared[0]["path"], "plugins/docs/scripts/export.py")
        script.unlink()
        self.assertEqual(report(old, scan(self.root))[0], 1)

    def test_unknown_branch_is_advisory_but_known_loop_blocks(self):
        folder = write(
            self.root,
            "demo",
            '```bash\nif [ "$MODE" = prod ]; then cat references/extra.md; fi\nfor l in en fr; do cat "references/$l.md"; done\n```',
        ).parent
        files = folder / "references"
        files.mkdir()
        for lang in ("extra", "en", "fr"):
            (files / (lang + ".md")).touch()
        base = scan(self.root)
        (files / "extra.md").unlink()
        code, _, rows = report(base, scan(self.root), strict=True)
        self.assertEqual(code, 0)
        self.assertEqual(rows[0].kind, "Conditional path")
        (files / "fr.md").unlink()
        self.assertEqual(report(base, scan(self.root))[0], 1)

    def test_loop_limit(self):
        values = " ".join(str(i) for i in range(9))
        write(
            self.root,
            "demo",
            f"```sh\nfor i in {values}; do\nfor j in {values}; do\ncat references/$i-$j.txt\ndone\ndone\n```",
        )
        with self.assertRaisesRegex(Problem, "loop combinations"):
            scan(self.root)

    def test_missing_fallback_even_with_an_alternative(self):
        folder = write(
            self.root, "demo", '```bash\nL=${1:-en}; cat "$SKILL_DIR/templates/$L.csv"\n```'
        ).parent
        (folder / "templates").mkdir()
        (folder / "templates/fr.csv").touch()
        shutil.copytree(self.root, self.head)
        (self.head / "demo/templates/en.csv").touch()
        info = plan(self.root).report["resources"]
        self.assertEqual(info["patterns"][0]["matched"], 1)
        self.assertIn("templates/en.csv", info["findings"][0]["message"])
        before, after = scan(self.head), scan(self.root)
        code, _, rows = report(before, after, strict=True)
        self.assertEqual(code, 0)
        self.assertEqual([(f.kind, f.line) for f in rows], [("Missing default", 6)])
        self.assertFalse(plan(self.head).report["resources"]["findings"])

    def test_dynamic_regression_vs_unknown_runtime_value(self):
        folder = write(
            self.root,
            "demo",
            '```bash\npython "$SKILL_DIR/scripts/check.py"\n```\nUse `templates/{locale}.csv`.',
        ).parent
        (folder / "scripts").mkdir()
        (folder / "scripts/check.py").touch()
        (folder / "templates").mkdir()
        (folder / "templates/en.csv").touch()
        shutil.copytree(self.root, self.head)
        (self.head / "demo/templates/en.csv").unlink()
        sibling = write(self.head, "other", "Other skill").parent
        (sibling / "templates").mkdir()
        (sibling / "templates/en.csv").touch()
        before = scan(self.root)
        code, _, rows = report(before, scan(self.head))
        self.assertEqual(code, 0)
        self.assertEqual([(r.kind, r.line) for r in rows], [("Unmatched pattern", 8)])
        (self.head / "demo/scripts/check.py").unlink()
        code, _, rows = report(before, scan(self.head))
        self.assertEqual(code, 1)
        self.assertEqual((rows[0].kind, rows[0].line), ("Removed resource", 6))
        self.assertEqual(Library([self.root], ai=False).patterns["0/demo"][0]["matched"], 1)
        self.assertEqual(plan(self.head).report["resources"]["patterns"][0]["matched"], 0)

    def test_missing_and_misnamed(self):
        folder = write(
            self.root,
            "demo",
            (
                "Read [the guide](./references/Local%20Guide.md#top).\n"
                "Run `python3 scripts/check.py --info` then see `scripts/check.py`.\n"
                "Use ![icon](assets/icon.png)."
            ),
        ).parent
        (folder / "references").mkdir()
        (folder / "references/Local Guide.md").touch()
        (folder / "assets").mkdir()
        (folder / "assets/Icon.png").touch()
        result = plan(self.root).report
        self.assertEqual(result["resources"]["checked"], 3)
        missing, case = result["resources"]["findings"]
        self.assertEqual((missing["line"], missing["target"]), (6, "scripts/check.py"))
        self.assertEqual(case["actual"], "assets/Icon.png")
        self.assertIn("assets/Icon.png", result["issues"][1]["message"])
        self.assertFalse(result["blocked"])
        library = Library([self.root], ai=False)
        self.assertEqual(len(library.resources["0/demo"]), 2)
        self.assertEqual(library.resources["0/demo"][0]["target"], "scripts/check.py")

    def test_deletion_and_repair(self):
        folder = write(self.root, "demo", "Use [format](scripts/format.py)").parent
        (folder / "scripts").mkdir()
        script = folder / "scripts/format.py"
        script.write_bytes(b"raise AssertionError()")
        shutil.copytree(self.root, self.head)
        read = Path.read_bytes

        def markdown_only(path):
            self.assertNotEqual(path, script)
            return read(path)

        with patch.object(Path, "read_bytes", markdown_only):
            old = scan(self.root)
        (self.head / "demo/scripts/format.py").unlink()
        new = scan(self.head)
        code, summary, rows = report(old, new)
        self.assertEqual(code, 1)
        self.assertIn("demo/scripts/format.py", summary)
        self.assertEqual(rows[0].kind, "Removed resource")
        self.assertEqual(report(new, new)[0], 0)
        self.assertIn("| Missing resource | 0 | 0 | 1 |", report(new, old)[1])
        write(self.head, "demo", "No helper needed")
        self.assertEqual(report(old, scan(self.head))[0], 0)

    def test_ambiguous_references_are_advisory(self):
        self.head.mkdir()
        write(self.root, "demo", "Use `templates/form.txt`")
        code, _, rows = report(scan(self.head), scan(self.root))
        self.assertEqual(code, 0)
        self.assertEqual(rows[0].kind, "Missing resource")

    def test_wrapped_reference_to_another_skill(self):
        write(
            self.root,
            "demo",
            "Route to `mobile-store`; its\n  `references/ios.md` covers iOS.\n"
            "Read our own `references/guide.md`.",
        )
        results = plan(self.root).report["resources"]
        self.assertEqual(results["checked"], 1)
        self.assertEqual(results["findings"][0]["target"], "references/guide.md")

    def test_ignore_examples_placeholders_and_external_paths(self):
        write(
            self.root,
            "demo",
            """<!--
Use [old](scripts/old.py)
-->
~~~sh
python scripts/example.py
~~~
[remote](https://example.org/scripts/foo.py)
[outside](scripts/%2E%2E/private.txt) [peer](../not-ours.md)
Use `scripts/*.py`, `references/{id}.md` or `assets/<id>.jpg`.
[image](assets/folder/) and [anchor](#top)
- **Example**: `scripts/unrelated.py`
Create `assets/generated.png` from the user's input.
Copy the output to `references/rendered.png`.
See the other skill, its `references/doc.md`.
An analysis skill might need a `references/schema.md` guide.
""",
        )
        self.assertEqual(scan(self.root).findings, [])

    def test_same_file_in_another_package_is_not_a_match(self):
        write(self.root, "a", "Use [details](references/tips.md).")
        other = write(self.root, "b").parent / "references"
        other.mkdir()
        (other / "tips.md").touch()
        result = scan(self.root)
        self.assertEqual(result.findings[0].related, "a/references/tips.md")

    def test_explicit_skill_roots(self):
        write(
            self.root,
            "demo",
            "Use `<this-skill>/scripts/run.py` and `${CLAUDE_SKILL_DIR}/assets/icon.svg`.",
        )
        self.assertEqual(
            [f.related for f in scan(self.root).findings],
            ["demo/scripts/run.py", "demo/assets/icon.svg"],
        )

    def test_update_preview_and_case_only_change(self):
        body = "Run `scripts/run.sh --help`."
        for root, name in ((self.root, "run.sh"), (self.head, "RUN.sh")):
            directory = write(root, "a", body).parent / "scripts"
            directory.mkdir()
            (directory / name).touch()
        preview = plan(self.root, self.head).report
        self.assertEqual(preview["resources"]["findings"][0]["actual"], "scripts/RUN.sh")
        self.assertFalse(plan(self.root).report["resources"]["findings"])
        self.assertEqual(report(scan(self.root), scan(self.head))[0], 1)
