import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from replay.engine import plan
from replay.intelligence import inspect_plan
from replay.inventory import inventory
from replay.pr_check import report, scan
from replay.similarity import body_review
from replay.studio import show_page
from tests.test_replay import write

TEMPLATE = "Read the message and check its original thread before drafting the next response. Confirm all recipients before sending the updated message."
REPLY = TEMPLATE + "\n```bash\nmail reply --draft\n```"
ALL = REPLY.replace("mail reply", "mail reply-all")


class BodyReviewTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.old = Path(t.name) / "base"
        self.root = Path(t.name) / "new"
        self.old.mkdir()
        self.root.mkdir()

    def review(self):
        return body_review(inventory(self.root).items)

    def test_group_even_with_different_headers_and_scripts(self):
        for name in ["alpha", "beta", "gamma"]:
            f = write(
                self.root,
                name,
                "Plan   the\nrelease." if name == "beta" else "Plan the release.",
            )
            (f.parent / "helper.py").write_text("raise RuntimeError()")
        write(self.root, "delta", "Plan the Release.")
        write(self.root, "blank", "   ")
        write(self.root, "bad").write_text("Missing header")
        a = self.review()
        self.assertEqual((a["compared"], a["unique"], a["extra"], a["skipped"]), (4, 2, 2, 2))
        self.assertEqual(a["groups"], [["alpha", "beta", "gamma"]])

    def test_template_with_different_commands_and_one_copy(self):
        write(self.root, "reply", REPLY)
        write(self.root, "reply-all", ALL)
        write(self.root, "second", REPLY)
        a = self.review()
        self.assertEqual(a["groups"], [["reply", "second"]])
        self.assertEqual(a["similar_count"], 1)
        self.assertEqual(a["similar"][0]["reason"], "Code examples differ")
        self.assertEqual(a["similar"][0]["percent"], 92)

    def test_one_shared_link_is_not_a_match(self):
        for name in ["slides", "mail", "calendar"]:
            write(self.root, name, f"Read ../shared/SKILL.md first. Then use {name}.")
        self.assertEqual(self.review()["similar_count"], 0)

    def test_rules_and_templates(self):
        for k in range(5):
            write(self.root, f"sample-{k}", TEMPLATE + f" Always check item {k}.")
        write(self.root, "other", TEMPLATE + " Never check item 1.")
        self.assertEqual(
            {r["reason"] for r in self.review()["similar"]},
            {"Rule wording differs", "Shared template"},
        )

    def test_desktop_and_inspect_render_without_source(self):
        for k, body in [("a", REPLY), ("b", ALL), ("c", REPLY)]:
            write(self.root, k, body)
        d = inspect_plan(plan(self.root))
        rows = []
        show_page(SimpleNamespace(page=3), d, lambda s, *args: rows.append(s))
        self.assertIn("Matching instruction text", rows)
        self.assertIn("Code examples differ", " ".join(rows))
        self.assertNotIn("mail reply", str(d["body_review"]))

    def test_pr_advisory_redacted_and_incremental(self):
        for root in (self.old, self.root):
            write(root, "b", REPLY)
            write(root, "c", REPLY)
        write(self.root, "a", REPLY)
        write(self.root, "reply-all", ALL)
        code, summary, rows = report(scan(self.old), scan(self.root), strict=True)
        self.assertEqual((code, rows), (0, []))
        self.assertIn("Code examples differ", summary)
        self.assertNotIn("mail reply", summary)
        self.assertIn("Extra copies 1 → 2", summary)
        self.assertEqual(summary.count("Same normalized text"), 1)
        self.assertNotIn("Same normalized text", report(scan(self.root), scan(self.root))[1])

    def test_fuzzy_budget_does_not_affect_exact_results(self):
        for name, body in [("a", REPLY), ("b", ALL), ("c", ALL)]:
            write(self.root, name, body)
        for budget in ["MAX_FEATURES", "MAX_HITS"]:
            with patch("replay.similarity." + budget, 0):
                a = self.review()
                self.assertTrue(a["limited"])
                self.assertEqual(a["groups"], [["b", "c"]])
                self.assertEqual(a["similar_count"], 0)

    def test_bounded_results(self):
        for k in range(20):
            write(self.root, f"sample-{k}", TEMPLATE + f" Review item {k}.")
        a = self.review()
        self.assertEqual(a["similar_count"], 190)
        self.assertEqual(len(a["similar"]), 100)
        self.assertEqual(a, self.review())
