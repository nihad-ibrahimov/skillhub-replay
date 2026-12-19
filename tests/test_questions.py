"""Question ranking, ambiguity and keyword fallback tests."""

import unittest
from pathlib import Path
from unittest.mock import patch

from replay.intelligence import close_choices
from replay.inventory import Package
from replay.phrasing import content, focused_query, phrase_index, topic_matches
from replay.semantic import Index


def catalog():
    docs = [
        ("stable", "Develop using the stable SDK."),
        ("sdk-migrations", "Migrate an existing stable SDK to the preview."),
        ("preview", "Develop new applications in the preview SDK."),
        ("traffic", "Track usage and cost on each server."),
        ("releases", "Gradual rollout using feature flags."),
    ]
    return {
        name: Package(name, Path("."), {}, {}, name, {"description": desc}, 0, "", name)
        for name, desc in docs
    }


class Questions(unittest.TestCase):
    def test_focus_does_not_lose_negation(self):
        self.assertEqual(
            focused_query("Why does our app not sync on Windows?"), "app not sync on Windows"
        )
        self.assertEqual(focused_query("Can I?"), "Can I?")

    def test_phrase_matching_is_bounded(self):
        phrases = phrase_index(
            [
                "release tool. Uses feature flags.",
                "other. " + "example " * 70 + "feature flags",
                "fake. Has no feature flagship.",
            ]
        )
        self.assertEqual(
            topic_matches("how do feature toggles work", phrases), {0: "feature flags"}
        )
        self.assertEqual(topic_matches("today's weather", phrases), {})

    def test_domain_terms_are_preserved(self):
        self.assertEqual(
            content({"queries", "agents", "aws", "ios", "kubernetes", "does"}),
            {"query", "agent", "aws", "ios", "kubernetes"},
        )

    def test_replacements_and_explicit_overrides(self):
        items = catalog()
        idx = Index(items.values(), False)
        self.assertEqual(
            idx.rank(items, "Can we replace the stable SDK with the preview?")[0]["folder"],
            "sdk-migrations",
        )
        self.assertEqual(
            idx.rank(items, "$stable replace the stable SDK with the preview")[0]["folder"],
            "stable",
        )
        self.assertFalse(idx.rank(items, "When do birds migrate?"))

    def test_description_evidence_respects_profile(self):
        items = catalog()
        idx = Index(items.values(), False)
        self.assertEqual(
            idx.rank(items, "Can I use a feature toggle?")[0]["folder"], "releases"
        )
        self.assertFalse(idx.rank({"stable": items["stable"]}, "Can I use a feature toggle?"))

    def test_choice_hint_respects_ambiguity_and_duplicates(self):
        items = catalog()
        rows = [{"folder": "stable", "score": 0.61}, {"folder": "preview", "score": 0.55}]
        self.assertEqual(close_choices(rows, items), ["stable", "preview"])
        self.assertEqual(close_choices(rows[:1], items), [])
        rows[0]["score"] = 0.85
        self.assertFalse(close_choices(rows, items))
        rows[0]["score"] = 1
        rows[1]["score"] = 0.99
        self.assertFalse(close_choices(rows, items))
        rows[0]["score"] = 0.99
        items["copy"] = items["stable"]
        self.assertFalse(close_choices(rows, items))
        del items["copy"]
        items["preview"].name = "invalid name"
        self.assertFalse(close_choices(rows, items))

    def test_short_question_lookup_is_local(self):
        class Weak:
            def __matmul__(self, other):
                return 0.10

        with patch(
            "replay.semantic.embed", side_effect=lambda texts: [Weak() for _ in texts]
        ) as embed:
            items = catalog()
            idx = Index(items.values(), True)
            idx.rank(items, "Why does my calendar disappear at midnight?")
            self.assertEqual(embed.call_args.args[0], ["calendar disappear at midnight"])
