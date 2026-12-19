"""Regression checks for catalog-aware English ranking and weak matches."""

import unittest
from pathlib import Path
from unittest.mock import patch

from replay.concepts import concepts, speech_direction
from replay.inventory import Package
from replay.semantic import Index


def packages(*names):
    return {
        n: Package(n, Path("."), {}, {}, n, {"description": "Available tool."}, 0, "", n)
        for n in names
    }


class WeakVector:
    def __matmul__(self, other):
        return 0.23


class EnglishConcepts(unittest.TestCase):
    def test_vocabulary_gates_expansion(self):
        self.assertEqual(concepts("review our swagger file", {"openapi", "lint"}), {"openapi"})
        self.assertEqual(concepts("review our swagger file", {"linter"}), set())
        self.assertEqual(concepts("hotel booking", {"opentelemetry"}), set())
        self.assertEqual(concepts("export otel traces", {"opentelemetry"}), {"opentelemetry"})

    def test_direction_survives_unordered_token_overlap(self):
        items = packages("speech-to-text", "text-to-speech")
        idx = Index(items.values(), False)
        for request, expected in [
            ("Read the newsletter aloud", "text-to-speech"),
            ("Transcribe a voice memo", "speech-to-text"),
            ("Generate text-to-speech for a podcast", "text-to-speech"),
            ("Convert speech to text for a podcast", "speech-to-text"),
            ("$speech-to-text read it aloud", "speech-to-text"),
        ]:
            with self.subTest(request=request):
                self.assertEqual(idx.rank(items, request)[0]["folder"], expected)

    def test_narrative_does_not_mean_narration(self):
        self.assertIsNone(speech_direction("write a narrative"))
        self.assertEqual(speech_direction("narrate a book"), "text to speech")

    def test_platform_unspecified_and_explicit(self):
        items = packages("video-sdk", "video-sdk-ios", "video-sdk-linux")
        idx = Index(items.values(), False)
        for req, answer in [
            ("Use the video SDK", "video-sdk"),
            ("Use the video SDK on Linux", "video-sdk-linux"),
            ("$video-sdk-ios", "video-sdk-ios"),
        ]:
            self.assertEqual(idx.rank(items, req)[0]["folder"], answer)

    def test_low_confidence_requires_both_models(self):
        items = packages("quick-menu")
        items["quick-menu"].meta["description"] = "Plan a dinner menu with several courses."
        with patch(
            "replay.semantic.embed", side_effect=lambda texts: [WeakVector() for _ in texts]
        ):
            idx = Index(items.values(), True)
            with patch("replay.semantic.rerank", return_value=[0.01]):
                self.assertEqual(idx.rank(items, "plan several courses"), [])
                self.assertEqual(idx.rank(items, "$quick-menu")[0]["score"], 1)
            with patch("replay.semantic.rerank", return_value=[0.88]):
                self.assertEqual(
                    idx.rank(items, "plan several courses")[0]["folder"], "quick-menu"
                )

    def test_qualified_operation_over_ambiguous_word(self):
        items = packages(
            "incident-runbook", "postmortem", "debugging", "oncall", "call-summary"
        )
        idx = Index(items.values(), False)
        for task, expected in [
            ("Prepare a report after an outage", "postmortem"),
            ("Who gets paged tonight?", "oncall"),
            ("Write the recovery guide", "incident-runbook"),
        ]:
            self.assertEqual(idx.rank(items, task)[0]["folder"], expected)

    def test_archived_link_cannot_trigger_on_its_path(self):
        items = packages("map")
        pkg = items["map"]
        pkg.meta = {}
        pkg.docs = {"SKILL.md": "../../commands/recipes.md"}
        idx = Index(items.values(), False)
        self.assertNotIn("recipes", idx.texts[0])
        self.assertEqual(idx.rank(items, "Find recipes"), [])
        self.assertEqual(idx.rank(items, "$map")[0]["folder"], "map")
