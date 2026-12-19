"""Intent and multilingual ranking regressions. Fixtures have unrelated folder names."""

import unittest
from pathlib import Path
from unittest.mock import patch

from replay.inventory import Package, Problem
from replay.semantic import MODELS, Index, embed, model_files


def catalog():
    rows = [
        (
            "blue",
            "authoring-tool",
            "Create reusable skills and write custom instructions for an assistant.",
        ),
        (
            "orange",
            "review-tool",
            "Review an agent's code changes for bugs, using delegated instructions.",
        ),
        ("green", "installer", "Install existing skills from a trusted repository."),
        ("red", "editor", "Edit a presentation and arrange the slides."),
    ]
    return {
        k: Package(k, Path("."), {}, {}, name, {"description": desc}, 0, "", k)
        for k, name, desc in rows
    }


class Retrieval(unittest.TestCase):
    def setUp(self):
        self.items = catalog()

    def test_distinguish_create_review_install(self):
        idx = Index(self.items.values(), False)
        for task, answer in [
            ("help me author reusable agent instructions", "blue"),
            ("review the agent code changes for bugs", "orange"),
            ("install existing skills from a repository", "green"),
        ]:
            with self.subTest(task=task):
                self.assertEqual(idx.rank(self.items, task)[0]["folder"], answer)

    def test_opt_out_never_loads_models(self):
        with patch("replay.semantic.encoder") as loader:
            idx = Index(self.items.values(), False)
            rows = idx.rank(self.items, "Yeniden kullanmak için özel bir beceri yaz")
            self.assertEqual(rows[0]["folder"], "blue")
            self.assertIsNone(rows[0]["multilingual"])
            loader.assert_not_called()

    def test_empty_and_excluded(self):
        idx = Index(self.items.values(), False)
        self.assertEqual(idx.rank(self.items, "    "), [])
        self.assertEqual(idx.rank({}, "review code"), [])
        self.assertEqual(idx.rank(self.items, "bake a birthday cake"), [])
        rows = idx.rank({"green": self.items["green"]}, "$review-tool")
        self.assertFalse(any(r["folder"] == "orange" for r in rows))

    def test_explicit_request_beats_lexical_overlap(self):
        idx = Index(self.items.values(), False)
        rows = idx.rank(self.items, "$review-tool create a skill")
        self.assertEqual(rows[0]["folder"], "orange")
        self.assertEqual(rows[0]["score"], 1)

    def test_multilingual_checksum(self):
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as d, patch("replay.semantic.MODELS", Path(d)):
            (Path(d) / "multi-tokenizer.json").write_bytes(b"damaged")
            with self.assertRaises(Problem):
                model_files(multi=True)

    @unittest.skipUnless(
        (MODELS / "semantic-model_quint8_avx2.onnx").exists(), "Optional English model"
    )
    def test_partial_model_failure_keeps_english(self):
        idx = Index(self.items.values(), True)

        def missing(texts, *, multi=False):
            if multi:
                raise Problem("missing")
            return embed(texts)

        with patch("replay.semantic.embed", side_effect=missing):
            row = idx.rank(self.items, "help me author reusable agent instructions")[0]
            self.assertIsNone(row["multilingual"])
            self.assertIsNotNone(row["semantic"])
            self.assertIn("Multilingual", idx.warning)

    @unittest.skipUnless(
        all(
            (MODELS / f).is_file()
            for f in ["multi-model_quantized.onnx", "semantic-model_quint8_avx2.onnx"]
        ),
        "Optional embedding models",
    )
    def test_bilingual_intent(self):
        idx = Index(self.items.values(), True)
        for task, answer in [
            ("help me author reusable agent instructions", "blue"),
            ("Create a new skill with custom instructions", "blue"),
            ("Sıfırdan bir beceri yaz", "blue"),
            ("Edit this slide presentation", "red"),
            ("Sunumumdaki slaytları düzenle", "red"),
            ("Review a code change as instructed", "orange"),
            ("Install a skill from a repository", "green"),
        ]:
            with self.subTest(task=task):
                row = idx.rank(self.items, task)[0]
                self.assertEqual(row["folder"], answer)
                self.assertIsNotNone(row["multilingual"])
                self.assertTrue(0 <= row["score"] <= 1)

    def test_identical_copies_do_not_fill_the_shortlist(self):
        from dataclasses import replace

        tool = self.items["blue"]
        tool.hash = "same"
        tool.files = {"SKILL.md": "digest"}
        items = {key: replace(tool, folder=key) for key in ["left", "right", "extra"]}
        idx = Index(items.values(), False)
        matches = idx.rank(items, "$authoring-tool")
        self.assertEqual(len(matches), 1)
        self.assertEqual(set(matches[0]["copies"] + [matches[0]["folder"]]), set(items))
        self.assertNotIn("copies", idx.rank({"left": items["left"]}, "$authoring-tool")[0])
        for item in items.values():
            item.docs = {"SKILL.md": "Read [guide](../guide/SKILL.md)"}
        self.assertEqual(len(idx.rank(items, "$authoring-tool")), 3)

    def test_product_overview_does_not_hide_specialists(self):
        from dataclasses import replace

        items = {
            name: replace(self.items["blue"], name=name, meta={"description": description})
            for name, description in [
                ("product", "Overview of product features including images and charts"),
                ("product-charts", "Plot charts for product"),
                ("product-images", "Edit images for product"),
            ]
        }
        idx = Index(items.values(), False)
        self.assertEqual(
            idx.rank(items, "Edit images for product")[0]["folder"], "product-images"
        )
        self.assertEqual(idx.rank(items, "$product")[0]["folder"], "product")
