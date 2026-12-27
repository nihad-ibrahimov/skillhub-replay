import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

from replay.pr_check import Finding, annotation, report, scan
from tests.test_replay import write

ROOT = Path(__file__).resolve().parents[1]
DENY = "The report must not be uploaded to the cloud."
ALLOW = "The report must be uploaded to the cloud."


class PullRequestTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        self.base = self.tmp / "base"
        self.head = self.tmp / "merge"
        self.base.mkdir()
        self.head.mkdir()
        self.summary = self.tmp / "summary.md"

    def review(self, **kw):
        return report(scan(self.base), scan(self.head), **kw)

    def cli(self, *options):
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "replay",
                "pr-check",
                "--base",
                str(self.base),
                "--head",
                str(self.head),
                "--summary",
                str(self.summary),
                "--annotations",
                *options,
            ],
            env=dict(os.environ, PYTHONUTF8="1"),
            cwd=ROOT,
            capture_output=True,
            encoding="utf8",
            timeout=20,
        )

    def test_no_skill_and_first_skill(self):
        self.assertIn("No SKILL.md", self.review()[1])
        for key in (".agents/skills/a", ".claude/skills/a", ".codex/skills/gamma"):
            write(self.head, key)
        self.assertEqual(scan(self.head).count, 3)
        self.assertEqual(self.review()[0], 0)

    def test_handoff_pr_reports_both_problems_and_clears_after_repair(self):
        skills = self.head / ".agents" / "skills"
        link = "\nPrerequisite: Read [the index](../index/SKILL.md).\n"
        write(skills, "handoff", link + "Always upload the release checklist.")
        write(skills, "privacy", "\nNever upload the release checklist.")

        failed = self.cli()
        self.assertEqual(failed.returncode, 1, failed.stderr)
        for folder, line, kind in (
            ("handoff", 6, "Missing prerequisite"),
            ("handoff", 7, "Instruction conflict"),
            ("privacy", 6, "Instruction conflict"),
        ):
            self.assertIn(
                f"::error file=.agents/skills/{folder}/SKILL.md,line={line},title={kind}::",
                failed.stdout,
            )
        self.assertIn("2 blocking", self.summary.read_text("utf8"))

        # The follow-up commit is checked against the same PR base.
        write(skills, "index", "\nReview the checklist before handing it off.")
        write(skills, "handoff", link + "Save the release checklist locally.")
        self.summary = self.tmp / "repaired.md"
        repaired = self.cli()
        self.assertEqual(repaired.returncode, 0, repaired.stderr)
        self.assertEqual(repaired.stdout.strip(), "")
        self.assertIn("0 blocking", self.summary.read_text("utf8"))

    def test_deleting_transitive_dependency_in_unchanged_caller(self):
        write(self.base, "skills/a", "Must use ../b/SKILL.md")
        write(self.base, "skills/b", "Requires [helper](../c/SKILL.md#intro)")
        write(self.base, "skills/c")
        shutil.copytree(self.base, self.head, dirs_exist_ok=True)
        (self.head / "skills/c/SKILL.md").unlink()
        result = self.cli()
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("::error file=skills/b/SKILL.md,line=5", result.stdout)
        self.assertIn("skills/c/SKILL.md", self.summary.read_text("utf8"))
        self.assertEqual(len(self.review()[2]), 1)

    def test_nested_skills_root_and_relative_file(self):
        write(self.head, ".", "Requires [child](nested/one/SKILL.md)", name="parent")
        file = write(self.head, "nested/one", name="one")
        (file.parent / "guide.md").write_text("See ../../SKILL.md", encoding="utf8")
        a = scan(self.head)
        self.assertEqual((a.count, a.links, a.findings), (2, 2, []))

    def test_impact_counts_callers_once_and_ignores_optional(self):
        write(self.head, "one", "Requires ../absent/SKILL.md\nRequires ../absent/SKILL.md")
        write(self.head, "two", "Requires ../absent/SKILL.md")
        write(self.head, "both", "Requires ../one/SKILL.md\nRequires ../two/SKILL.md")
        write(self.head, "far", "Requires ../both/SKILL.md")
        write(self.head, "optional", "Optional ../far/SKILL.md")
        result = self.cli()
        self.assertEqual(result.returncode, 1)
        self.assertIn("2 direct and 2 indirect", result.stdout)
        summary = self.summary.read_text("utf8")
        self.assertEqual(summary.count("| <code>absent/SKILL.md</code> | 2 | 2 |"), 1)
        self.assertIn("far/SKILL.md", summary)
        self.assertNotIn("optional/SKILL.md", summary)

    def test_impact_handles_supporting_files_cycles_and_baseline(self):
        f = write(self.head, "one", "Requires ../two/SKILL.md")
        (f.parent / "ref.md").write_text("Requires ../missing/SKILL.md", encoding="utf8")
        write(self.head, "two", "Requires ../one/SKILL.md")
        self.assertIn("missing/SKILL.md</code> | 1 | 1 |", self.review()[1])
        shutil.copytree(self.head, self.base, dirs_exist_ok=True)
        self.assertNotIn("Affected skills", self.review()[1])

    def test_copy_location_and_percentage_boundary(self):
        for root in (self.base, self.head):
            write(root, "original", "PRIVATE EXAMPLE")
        write(self.head, "a,copy%0A", "PRIVATE   EXAMPLE", name="copy")
        result = self.cli("--max-duplicate-share", "50")
        self.assertEqual(result.returncode, 0)
        self.assertIn("::notice file=a%2Ccopy%250A/SKILL.md", result.stdout)
        self.assertNotIn("PRIVATE", result.stdout + self.summary.read_text("utf8"))
        result = self.cli("--max-duplicate-share", "49")
        self.assertEqual(result.returncode, 1)
        self.assertIn("::error title=Extra copy limit", result.stdout)
        self.assertIn("50.00%", self.summary.read_text("utf8"))

    def test_limit_is_opt_in_and_ignores_similar_pairs(self):
        body = "Use the current account to create a draft then check the recipients and confirm all attachments before sending."
        write(self.head, "short", body)
        write(self.head, "extended", body + " Check again.")
        self.assertEqual(self.review(max_duplicate_share=0)[0], 0)
        self.assertIn("Similar pairs found 1", self.review()[1])
        write(self.head, "copy", body)
        self.assertEqual(self.review(strict=True)[0], 0)
        self.assertEqual(self.review(max_duplicate_share=0)[0], 1)
        self.assertEqual(self.review(max_duplicate_share=100)[0], 0)

    def test_moves_and_shrinking_denominator(self):
        write(self.base, "old", "Same text")
        write(self.base, "two", "Same text")
        write(self.base, "unique", "Other text")
        write(self.head, "new", "Same text")
        write(self.head, "two", "Same text")
        code, body, _ = self.review(max_duplicate_share=10)
        self.assertEqual(code, 0)
        self.assertNotIn("Same normalized text", body)
        self.assertIn("Above the limit", body)
        self.assertEqual(self.review(max_duplicate_share=10, strict=True)[0], 1)

    def test_representative_rename_does_not_repeat_similarity_warning(self):
        text = "Use the current account to create a draft then check the recipients and confirm all attachments before sending."
        for root in (self.base, self.head):
            write(root, "beta", text)
            write(root, "other", text + " Check again.")
        write(self.head, "alpha", text)
        body = self.review()[1]
        self.assertIn("Same normalized text", body)
        self.assertNotIn("Similar wording", body)

    def test_redirected_windows_output_is_utf8(self):
        write(self.head, "東京", "check")
        write(self.head, "second", "check")
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "replay",
                "pr-check",
                "--base",
                str(self.base),
                "--head",
                str(self.head),
            ],
            env=dict(os.environ, PYTHONIOENCODING="cp1254"),
            cwd=ROOT,
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("東京/SKILL.md", result.stdout.decode("utf8"))

    def test_invalid_share_fails_closed(self):
        for value in ("-1", "101", "20.5", "20%", "ten", "0 --strict"):
            with self.subTest(value=value):
                self.assertEqual(self.cli("--max-duplicate-share=" + value).returncode, 2)

    def test_optional_link_and_example(self):
        write(
            self.head,
            "a",
            "See ../gone/SKILL.md\n~~~\nRequires ../ignored/SKILL.md\n~~~\nSee [remote](https://example.org/x/SKILL.md)",
        )
        ret = self.cli()
        self.assertEqual(ret.returncode, 0)
        self.assertIn("::warning file=a/SKILL.md,line=5", ret.stdout)
        self.assertEqual(scan(self.head).links, 1)

    def test_required_cycle_and_self_link(self):
        for x, y in [("a", "b"), ("b", "c"), ("c", "a"), ("d", "b"), ("e", "e")]:
            write(self.head, x, f"Must read ../{y}/SKILL.md")
        code, _, rows = self.review()
        self.assertEqual(code, 1)
        self.assertEqual([f.path for f in rows], [f"{x}/SKILL.md" for x in "abce"])
        write(self.head, "c", "See ../a/SKILL.md")
        write(self.head, "e", "See ../e/SKILL.md")
        self.assertEqual(self.review()[0], 0)

    def test_existing_issue_shift_strict_and_repair(self):
        write(self.base, "a", "Requires ../b/SKILL.md")
        write(self.head, "a", "\n\nRequires ../b/SKILL.md")
        self.assertEqual(self.review()[0], 0)
        self.assertEqual(self.review(strict=True)[0], 1)
        write(self.head, "b")
        self.assertIn("| Missing prerequisite | 0 | 0 | 1 |", self.review()[1])

    def test_conflict_in_duplicate_and_within_skill(self):
        for root in (self.base, self.head):
            write(root, "publish", DENY)
            write(root, "brief", ALLOW)
        write(self.head, "extra", ALLOW, name="brief")
        code, _, rows = self.review()
        self.assertEqual((code, len(rows)), (1, 1))
        self.assertEqual(
            (rows[0].path, rows[0].related), ("extra/SKILL.md", "publish/SKILL.md")
        )
        write(self.head, "extra", ALLOW + "\n" + DENY)
        self.assertTrue(any(f.path == f.related for f in self.review()[2]))

    def test_distinct_contexts_and_changed_scope(self):
        write(self.head, "a", "# Linux\nAlways use npm.")
        write(self.head, "b", "# Windows\nNever use npm.")
        self.assertEqual(self.review()[0], 0)
        write(self.head, "a", "# Windows\nAlways use npm.")
        self.assertEqual(self.review()[0], 1)

    def test_cli_redacts_and_never_imports_proposed_code(self):
        marker = self.tmp / "ran"
        (self.head / "sitecustomize.py").write_text(
            f"from pathlib import Path\nPath({str(marker)!r}).touch()", encoding="utf8"
        )
        write(self.head, "a", DENY + "\n::error::SENSITIVE_VALUE")
        write(self.head, "b", ALLOW)
        ret = self.cli()
        self.assertEqual(ret.returncode, 1, ret.stderr)
        output = ret.stdout + self.summary.read_text("utf8")
        self.assertIn("Instruction conflict", output)
        self.assertIn("b/SKILL.md", output)
        self.assertNotIn("uploaded", output)
        self.assertNotIn("SENSITIVE_VALUE", output)
        self.assertFalse(marker.exists())

    def test_invalid_and_outside(self):
        write(self.head, "a", "Required ../../outside/SKILL.md")
        write(self.head, "b").write_text("invalid", encoding="utf8")
        self.assertEqual(
            {f.kind for f in self.review()[2]}, {"Outside collection", "Invalid skill"}
        )

    def test_workflow_command_and_markdown_escaping(self):
        f = Finding("Invalid skill", "x%0A,y:\n::warning::</code>|![x](https://bad)", 1)
        line = annotation(f)
        self.assertEqual(len(line.splitlines()), 1)
        self.assertIn("x%250A%2Cy%3A", line)
        a = scan(self.head)
        a.findings = [f]
        md = report(scan(self.base), a)[1]
        self.assertNotIn("![x]", md)
        self.assertNotIn("</code>|", md)

    def test_incomplete_scans_do_not_pass(self):
        file = write(self.head, "a")
        file.write_bytes(b"\xff")
        self.assertEqual(self.cli().returncode, 2)
        self.assertIn("Incomplete scan", self.summary.read_text("utf8"))
        file.unlink()
        with patch("replay.pr_check.analyze", return_value={"truncated": True, "warning": ""}):
            with self.assertRaisesRegex(ValueError, "limit"):
                scan(self.head)

    def test_summary_cannot_overwrite_inputs(self):
        self.summary = write(self.head, "a")
        data = self.summary.read_bytes()
        self.assertEqual(self.cli().returncode, 2)
        self.assertEqual(data, self.summary.read_bytes())

    def test_ai_failure_is_explicit(self):
        with patch("replay.conflicts.predict", side_effect=ValueError("unavailable")):
            with self.assertRaisesRegex(ValueError, "model"):
                scan(self.head, ai=True)

    def test_backlink_from_supporting_doc_is_not_recursive(self):
        folder = write(self.head, "reader").parent
        (folder / "notes.md").write_text(
            "Required reading [parent](./SKILL.md#setup)", encoding="utf8"
        )
        self.assertEqual(self.review()[2], [])

    def test_required_heading_and_negated_link(self):
        write(
            self.head,
            "a",
            "## Prerequisites\n- [helper](../helper/SKILL.md)\n## Notes\nNot required [example](../other/SKILL.md)",
        )
        self.assertEqual(
            [f.kind for f in self.review()[2]], ["Missing prerequisite", "Missing reference"]
        )

    def test_possible_conflict_is_advisory(self):
        write(self.head, "a", "A deployment checklist is required.")
        write(self.head, "b", "Never generate a deployment checklist.")
        with patch("replay.conflicts.predict", return_value=[0.96, 0.98]):
            after = scan(self.head, ai=True)
        code, _, rows = report(scan(self.base), after, ai=True)
        self.assertEqual(code, 0)
        self.assertEqual([f.kind for f in rows], ["Possible conflict"])

    def test_distinct_fields_and_partial_local_context(self):
        write(
            self.head,
            "a",
            "Always include localhost and 127.0.0.1.\nA production value must not include localhost or 127.0.0.1.",
        )
        with patch("replay.conflicts.predict", side_effect=lambda pairs: [0.99] * len(pairs)):
            self.assertFalse(scan(self.head, ai=True).findings)

    def test_existing_skills_are_never_executed_or_installed(self):
        path = write(self.head, ".agents/skills/sample")
        (path.parent / "setup.py").write_text("raise RuntimeError()", encoding="utf8")
        self.assertEqual(self.cli().returncode, 0)
        self.assertEqual(list(self.base.iterdir()), [])

    def test_action_and_workflow_use_trusted_scanner(self):
        def load(path):
            return yaml.load((ROOT / path).read_text("utf8"), Loader=yaml.BaseLoader)

        workflow = load(".github/workflows/skill-check.yml")
        self.assertEqual(set(workflow["on"]), {"pull_request"})
        trigger = workflow["on"]["pull_request"]
        self.assertFalse({"paths", "paths-ignore", "branches"} & set(trigger))
        self.assertTrue({"opened", "synchronize", "reopened"} <= set(trigger["types"]))
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        action = load("action.yml")
        self.assertEqual(action["runs"]["using"], "composite")
        for steps in [workflow["jobs"]["benchmark"]["steps"], action["runs"]["steps"]]:
            checkouts = [
                s["with"] for s in steps if s.get("uses", "").startswith("actions/checkout@")
            ]
            self.assertEqual(
                [c["ref"] for c in checkouts],
                ["${{ github.event.pull_request.base.sha }}", "${{ github.sha }}"],
            )
            self.assertTrue(all(c["persist-credentials"] == "false" for c in checkouts))
            for s in steps:
                if "uses" in s:
                    self.assertRegex(s["uses"], r"@[0-9a-f]{40}$")
            check = next(s for s in steps if "replay pr-check" in s.get("run", ""))
            self.assertTrue(
                check.get("working-directory") == "trusted"
                or 'cd "$GITHUB_ACTION_PATH"' in check["run"]
            )
            self.assertIn("--annotations", check["run"])
            self.assertIn('"$GITHUB_STEP_SUMMARY"', check["run"])
