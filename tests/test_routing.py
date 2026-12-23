"""Offline regression cases for product families and document templates."""

import tempfile
import unittest
from pathlib import Path

from replay.checks import compact, compare
from replay.library import Library
from replay.routing import template, workbook_intent
from replay.semantic import normalized, summary


class Routing(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)

    def add(self, name, description, body=""):
        path = self.base / name
        path.mkdir()
        (path / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: {description}\n---\n{body}", encoding="utf8"
        )

    def templates(self):
        for kind in ["document", "presentation", "spreadsheet"]:
            for topic in ["Garden Plan", "Transit Plan"]:
                name = f"artifact-template-{topic.lower().replace(' ', '-')}-{kind}"
                self.add(
                    name,
                    f"{topic} {kind} template. Includes {topic} milestones. Use when the user selects this template.",
                    f"Create a new {kind} from this template.",
                )
        return Library([self.base], False)

    def test_title_survives_copy_and_embedding(self):
        lib = self.templates()
        seen = set()
        for key in lib.keys:
            pkg = lib.items[key]
            self.assertNotIn("user selects", summary(pkg))
            self.assertIn("milestones", summary(pkg))
            for prompt in lib.card(key).prompts:
                self.assertNotIn(prompt, seen)
                seen.add(prompt)
                self.assertEqual(lib.test(prompt)["matches"][0]["folder"], key)
        self.assertEqual(len(seen), 18)

    def test_ambiguous_examples_reach_replay_and_checks(self):
        lib = self.templates()
        for kind in ["document", "presentation", "spreadsheet"]:
            task = f"Create a new {kind} from this template."
            result = lib.test(task)
            self.assertEqual(result["matches"], [])
            self.assertIn("Garden Plan", result["clarification"])
            self.assertIn("Transit Plan", result["clarification"])
            snapshot = compact(task, lib.scoped, lib.index, False)
            report = compare(
                {"task": task, "expected": ""}, snapshot, snapshot, lib.scoped, lib.scoped
            )
            self.assertIn(result["clarification"], report["reasons"])
            self.assertEqual(report["state"], "Review")

    def test_explicit_name_and_goal_are_not_suppressed(self):
        lib = self.templates()
        for task in [
            "$artifact-template-garden-plan-document create a document from this template.",
            "Make a document from this template for garden planning.",
        ]:
            self.assertFalse(lib.test(task).get("clarification"))
        self.assertEqual(
            lib.test("Make a document using the Garden Plan document template.")["matches"][0][
                "folder"
            ],
            "0/artifact-template-garden-plan-document",
        )

    def test_single_option_and_template_editor(self):
        self.add(
            "artifact-template-annual-letter",
            "Annual Letter document template. Covers annual news.",
        )
        self.add("template-creator", "Create a document template from a file.")
        lib = Library([self.base], False)
        self.assertFalse(lib.test("Create a document from this template.").get("clarification"))
        self.assertIsNone(
            template("template-creator", "Create a document template from a file.")
        )

    def test_product_family(self):
        self.add("nimbus", "Overview of Nimbus services and product selection.")
        self.add("nimbus-charts", "Use Nimbus Charts for data visualization.")
        self.add("nimbus-images", "Process and resize photos with Nimbus Images.")
        lib = Library([self.base], False)
        for task, name in [
            ("Compare Nimbus architectures and tradeoffs.", "nimbus"),
            ("Introduce the Nimbus platform.", "nimbus"),
            ("Should we use queues or streams on Nimbus?", "nimbus"),
            ("Introduce Nimbus Charts.", "nimbus-charts"),
            ("Show a worked example of Nimbus Charts.", "nimbus-charts"),
            ("Resize a photo with Nimbus Images.", "nimbus-images"),
        ]:
            self.assertEqual(lib.test(task)["matches"][0]["folder"], "0/" + name)

    def test_file_and_live_sessions(self):
        for task, kind in [
            ("Fix a formula in an Excel workbook", "file"),
            ("Edit cells in my already open Excel workbook", "live"),
            ("Fix the formula in Google Sheets", ""),
            ("Make an Excel chart template", ""),
        ]:
            self.assertEqual(workbook_intent(normalized(task)), kind)

    def test_handoffs_do_not_become_examples(self):
        self.add(
            "nimbus-edge",
            "Configure Nimbus Edge for deployments. Use nimbus-transition for migration planning.",
        )
        lib = Library([self.base], False)
        self.assertNotIn("migration", " ".join(lib.card(lib.keys[0]).prompts).lower())

    def test_suggestions_do_not_need_selection_context(self):
        lib = self.templates()
        task = "Please use this template to make a presentation."
        a = lib.test(task)
        lib.scoped = dict(reversed(list(lib.scoped.items())))
        b = lib.test(task)
        self.assertEqual(a["clarification"], b["clarification"])
        self.assertEqual(a["matches"], b["matches"])
