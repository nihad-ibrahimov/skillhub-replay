import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from replay.conflicts import MODELS
from replay.engine import plan
from tests.test_replay import write
from tools.benchmark import CASES
from tools.evaluate import negative, positive


class ContextTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def check(self, left, right, ai=False):
        write(self.root, "alpha", left)
        write(self.root, "beta", right)
        return plan(self.root, ai=ai).report["analysis"]

    @unittest.skipUnless((MODELS / "tokenizer.json").exists(), "Requires local NLI")
    def test_previous_challenge(self):
        for expected, items in [(True, positive), (False, negative)]:
            for a, b in items:
                with self.subTest(a=a, b=b):
                    r = self.check(a, b, True)
                    self.assertFalse(r["warning"])
                    self.assertEqual(bool(r["findings"]), expected)

    @unittest.skipUnless((MODELS / "tokenizer.json").exists(), "Requires local NLI")
    def test_new_controls(self):
        for a, b, c in CASES:
            with self.subTest(sentence=a):
                self.assertTrue(self.check(a, b, True)["findings"])
                self.assertFalse(self.check(a, c, True)["findings"])

    def test_implicit_requirements_keep_their_subjects(self):
        for first, second in [
            ("Every handoff needs a signed receipt.", "Never create a signed receipt."),
            ("The company requires a release note.", "Never include a release note."),
            ("The default language for replies is German.", "Always reply in French."),
        ]:
            with self.subTest(first=first):
                self.assertEqual(self.check(first, second)["unchecked"], 1)
        for first, second in [
            ("The user needs to create a release note.", "Never create a release note."),
            ("A backup requires approval.", "Never create a backup."),
            ("The default language for alerts is German.", "Always send receipts in French."),
        ]:
            with self.subTest(first=first):
                self.assertEqual(self.check(first, second)["compared"], 0)

    def test_distinct_purposes(self):
        self.assertEqual(
            self.check(
                "Use the regional client to list pending invoices.",
                "Run the regional client to refresh account metadata.",
            )["compared"],
            0,
        )
        self.assertEqual(
            self.check(
                "Always use the local manager to run tests.",
                "Never use the local manager to run tests.",
            )["compared"],
            1,
        )

    def test_explicit_recipient_request(self):
        with patch("replay.conflicts.predict", return_value=[0.98, 0.98]):
            self.assertTrue(
                self.check(
                    "The user requests notifications in Italian.",
                    "Always send notifications in Dutch.",
                    True,
                )["findings"]
            )
            self.assertFalse(
                self.check(
                    "The user requests notifications in Italian.",
                    "Always send newsletters in Dutch.",
                    True,
                )["findings"]
            )

    def test_scope_keeps_parent_heading_and_inline_label(self):
        a = "# Upgrade Widget ORM 7\n## Guide\nAlways install the adapter."
        b = "- **Widget 6 MongoDB:** Read the migration notes. Never install the adapter."
        self.assertEqual(self.check(a, b)["compared"], 0)
        found = self.check(a, b.replace("Widget 6", "Widget 7"))["findings"]
        self.assertEqual(len(found), 1)
        self.assertIn("Widget 7", found[0]["a"]["section"])

    def test_unrelated_scope_axes_do_not_cancel(self):
        a = "# Windows\nAlways use npm."
        b = "# Production\nNever use npm."
        self.assertEqual(len(self.check(a, b)["findings"]), 1)
        self.assertFalse(self.check(a, b.replace("Production", "Linux"))["findings"])

    def test_environment_overrides_parent(self):
        a = "# Production\n## Testing\nAlways enable auto sync."
        b = "# Production\nAlways disable auto sync."
        self.assertFalse(self.check(a, b)["findings"])

    def test_language_negation(self):
        a = "Always send messages in French."
        self.assertEqual(len(self.check(a, "Never send messages in French.")["findings"]), 1)
        self.assertFalse(self.check(a, "Never send messages in Spanish.")["findings"])

    def test_conditions_and_recipients(self):
        for a, b in [
            ("For staff, always answer in German.", "For clients, always answer in English."),
            ("Always reply to clients in Italian.", "Always reply to vendors in French."),
            ("Always send alerts in Spanish.", "Always send receipts in German."),
            ("Always respond in English or French.", "Always reply in French."),
            ("A changelog is optional.", "Never create a changelog."),
            ("A changelog is not required.", "Do not create a changelog."),
            ("A changelog is mandatory.", "Never publish a changelog."),
            ("Never create a changelog.", "A changelog is forbidden."),
        ]:
            with self.subTest(a=a, b=b):
                self.assertEqual(self.check(a, b)["compared"], 0)

    def test_nli_required_for_inferred_obligations(self):
        for i in (4, 6):
            with self.subTest(i=i):
                a, b = positive[i]
                raw = self.check(a, b)
                self.assertEqual(raw["unchecked"], 1)
                self.assertFalse(raw["findings"])
                with patch("replay.conflicts.predict", return_value=[0.74, 0.999]):
                    self.assertFalse(self.check(a, b, True)["findings"])
                with patch("replay.conflicts.predict", return_value=[0.94, 0.95]) as model:
                    f = self.check(a, b, True)["findings"][0]
                    self.assertEqual(f["directional_scores"], [0.94, 0.95])
                    self.assertEqual(f["decision"], "bidirectional NLI")
                    self.assertCountEqual(model.call_args.args[0], [(a, b), (b, a)])

    def test_group_repeated_pairs_without_losing_other_alerts(self):
        for n in range(18):
            write(self.root, f"ban{n}", "Never create a summary.")
            write(self.root, f"need{n}", "A summary is mandatory.")
        with patch("replay.conflicts.predict", side_effect=lambda pairs: [0.98] * len(pairs)):
            r = self.check("Always answer in English.", "Always reply in French.", True)
        self.assertFalse(r["truncated"])
        self.assertEqual(r["model_pairs"], 2)
        self.assertEqual(r["grouped_repeats"], 323)
        self.assertEqual(sorted(f["occurrences"] for f in r["findings"]), [1, 324])
