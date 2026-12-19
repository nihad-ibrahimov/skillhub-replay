"""Offline E5, Turkish action and short-product regression tests."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np

from replay import operations, semantic
from replay import turkish as tr
from replay.inventory import Package, Problem


def catalog():
    return {
        slug: Package(slug, Path("."), {}, {}, title, {"description": description}, 0, "", slug)
        for slug, title, description in [
            ("send", "violet-ingestion-py", "Send custom logs to Violet."),
            ("read", "violet-query-py", "Read existing logs with Violet."),
            ("short", "violet-rest-py", "Speech service for a short recording."),
            ("long", "violet-transcription-py", "Batch transcription and speaker diarization."),
        ]
    }


class OperationTests(unittest.TestCase):
    def test_direction_and_duration(self):
        items = catalog()
        index = semantic.Index(items.values(), False)
        for text, expected in [
            ("Violet logları gönder Python", "send"),
            ("violet loglari getir python", "read"),
            ("Python Violet konuşmacılara göre uzun ses kaydını yazıya aktar", "long"),
        ]:
            with self.subTest(task=text):
                self.assertEqual(index.rank(items, text)[0]["folder"], expected)

    def test_distinguish_similar_operations(self):
        for text, want, avoid in [
            ("switch from messaging otp to verification", "migrate", "send"),
            ("chat mesaj yolla", "chat", "send"),
            ("opentelemetry izlerini monitor servisine aktar", "exporter", "ingestion"),
            ("projeler arasi log aktar", "cross", "query"),
            ("service bus kuyruguna mesaj ekle", "servicebus", "queue"),
            ("query documents with search", "documents", "querying"),
            ("pod yanit vermiyor", "anr", "inbox"),
            ("loglari yukle", "ingestion", "query"),
            ("loglari geri cekelim", "query", "ingestion"),
            ("gelen posta eklerini kaydet", "attachments", "forward"),
        ]:
            words = operations.cues(text)
            self.assertIn(want, words)
            self.assertNotIn(avoid, words)
        self.assertFalse(operations.cues("raporu sakla"))
        self.assertEqual(operations.canonical(["queries", "querying"]), {"query"})

    def test_product_suffix(self):
        self.assertIn("gcp", tr.products("gcpden", {"gcp"}))
        self.assertFalse(tr.products("metadata", {"me"}))

    def test_checksum(self):
        with TemporaryDirectory() as tmp, patch.object(semantic, "MODELS", Path(tmp)):
            (Path(tmp) / "e5-tokenizer.json").write_bytes(b"invalid")
            with self.assertRaises(Problem):
                semantic.model_files(e5=True)

    def test_e5_only_loaded_once_per_catalog(self):
        items = catalog()
        calls = []

        def fake(texts, *, multi=False, e5=False):
            if e5:
                calls.append(texts)
            return np.ones((len(texts), 1))

        with patch("replay.semantic.embed", side_effect=fake):
            idx = semantic.Index(items.values(), True)
            self.assertEqual(calls, [])
            for task in ["query logs", "send logs"]:
                rows = idx.rank(items, task)
                self.assertIsNotNone(rows[0]["retrieval"])
            self.assertEqual(len(calls), 3)
            self.assertTrue(all(t.startswith("passage: ") for t in calls[0]))
            self.assertEqual(calls[1], ["query: query logs"])

    def test_unavailable_e5_falls_back(self):
        items = catalog()
        attempts = []

        def fake(texts, *, multi=False, e5=False):
            if e5:
                attempts.append(1)
                raise Problem("missing")
            return np.ones((len(texts), 1))

        with patch("replay.semantic.embed", side_effect=fake):
            idx = semantic.Index(items.values(), True)
            for _ in range(2):
                row = idx.rank(items, "$violet-query-py")[0]
                self.assertEqual(row["folder"], "read")
                self.assertIsNone(row["retrieval"])
            self.assertIn("E5", idx.warning)
            self.assertEqual(len(attempts), 1)

    @unittest.skipUnless((semantic.MODELS / "e5-model_quantized.onnx").exists(), "Optional E5")
    def test_actual_embeddings(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError):
            x = semantic.embed(
                [
                    "query: Toplantıdaki kişileri bul",
                    "passage: Meeting participants",
                    "passage: Configure a SQL server",
                ],
                e5=True,
            )
            self.assertEqual(x.shape, (3, 384))
            self.assertGreater(x[0] @ x[1], x[0] @ x[2])
            np.testing.assert_allclose(np.linalg.norm(x, axis=1), 1, atol=1e-5)
