"""Test English ranking behavior independently of optional model downloads."""

import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from replay.inventory import Package, Problem
from replay.semantic import MODELS, Index, rerank


class Vector:
    def __matmul__(self, other):
        return 0.55


def vectors(texts):
    return [Vector() for text in texts]


def sample():
    return {
        key: Package(
            key, Path("."), {}, {}, key, {"description": "Analyze sales reports."}, 0, "", key
        )
        for key in [f"reports-{x}" for x in range(12)]
    }


class Reranking(unittest.TestCase):
    def test_no_download_or_rerank_in_keyword_mode(self):
        items = sample()
        with patch("replay.semantic.encoder") as model, patch("replay.semantic.rerank") as rank:
            self.assertTrue(Index(items.values(), False).rank(items, "sales reports"))
            model.assert_not_called()
            rank.assert_not_called()

    def test_missing_embeddings(self):
        items = sample()
        with patch("replay.semantic.embed", side_effect=Problem("missing")):
            idx = Index(items.values(), True)
            self.assertIn("keyword", idx.warning)
            self.assertEqual(idx.rank(items, "$reports-3")[0]["folder"], "reports-3")

    @patch("replay.semantic.embed", vectors)
    def test_shortlist_deduplicates_and_keeps_original_question(self):
        items = sample()
        for i in range(10):
            key = f"copy-{i}"
            items[key] = replace(items["reports-0"], folder=key)
        task = "Can you analyze sales reports?"
        idx = Index(items.values(), True)
        with patch("replay.semantic.rerank", return_value=[0.5] * 8) as model:
            rows = idx.rank(items, task)
            request, passages = model.call_args.args
            self.assertEqual(task, request)
            self.assertEqual(len(passages), 8)
            self.assertEqual(len(set(passages)), 8)
            self.assertTrue(idx.reranked)
            self.assertEqual(rows[0]["relevance"], 0.5)

    @patch("replay.semantic.embed", vectors)
    def test_reranker_reorders_ties_but_respects_explicit_name(self):
        items = sample()
        idx = Index(items.values(), True)
        with patch("replay.semantic.rerank", return_value=[0.0, 1.0] + [0.0] * 6):
            self.assertEqual(idx.rank(items, "sales reports")[0]["relevance"], 1.0)
            self.assertEqual(
                idx.rank(items, "$reports-7 sales reports")[0]["folder"], "reports-7"
            )

    @patch("replay.semantic.embed", vectors)
    def test_invalid_batch_falls_back_once(self):
        items = sample()
        idx = Index(items.values(), True)
        with patch("replay.semantic.rerank", return_value=[]) as model:
            for _ in range(2):
                self.assertIsNone(idx.rank(items, "sales reports")[0]["relevance"])
            model.assert_called_once()
            self.assertTrue(idx.reranker_failed)

    def test_sdk_language_preference(self):
        pkg = sample()["reports-0"]
        items = {
            name: replace(pkg, name=name, folder=name)
            for name in ("storage-java", "storage-python")
        }
        idx = Index(items.values(), False)
        for lang in ("Java", "Python"):
            self.assertEqual(
                idx.rank(items, f"Configure storage in {lang}")[0]["folder"],
                "storage-" + lang.lower(),
            )

    @unittest.skipUnless((MODELS / "rank-model_quantized.onnx").exists(), "Optional reranker")
    def test_local_relevance_direction(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("network")):
            good, bad = rerank(
                "How can I see my cloud bill?",
                [
                    "View monthly cloud costs and account billing.",
                    "Edit a photo and apply filters.",
                ],
            )
        self.assertTrue(0 <= bad < good <= 1)
