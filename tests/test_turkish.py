"""Regression cases for local query interpretation, including ASCII input."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from replay import turkish as tr
from replay.inventory import Package, Problem
from replay.semantic import Index, expand, languages


def fixture():
    descriptions = {
        "roles": "Manage organization teams, members and custom roles.",
        "login": "Two factor authentication with OTP, 2FA and backup codes.",
        "mail": "Create an assistant with an inbox for incoming email.",
        "general": "General purpose Cloudbox developer services.",
        "cli": "Cloudbox CLI. Manage the account in the terminal.",
        "cpu": "Measure CPU usage through profiling.",
        "release": "Submit apps to app stores and publish mobile releases.",
        "start": "Create and scaffold authentication integration for an application.",
    }
    return {
        k: Package(k, Path("."), {}, {}, k, {"description": v}, 0, "", k)
        for k, v in descriptions.items()
    }


class TurkishTests(unittest.TestCase):
    def test_ascii_and_unicode(self):
        for text, words in [
            ("iki asamali dogrulama kullan", {"2fa", "authentication"}),
            ("Çift faktörlü kimlik doğrulamayı aç", {"factor", "authentication"}),
            ("Komut satırından hesabımı yönet", {"cli", "terminal"}),
            ("uygulamayi magazaya gonder", {"stores", "submission"}),
            ("Gelen e-postalara yanıt ver", {"email", "inbox"}),
            ("Şirket ekibine yeni üyeler ekle", {"members", "organization"}),
            ("İşlemci süresini ölç", {"cpu", "profiling"}),
            ("Görüntüyü değil ses kaydını metne aktar", {"transcribe"}),
        ]:
            with self.subTest(text=text):
                self.assertTrue(tr.is_turkish(text))
                self.assertLessEqual(words, set(tr.concepts(text)))

    def test_longest_root(self):
        self.assertIn("cpu", expand("islemci kullanimini analiz et"))
        self.assertNotIn("operation", expand("İşlemci kullanımını azalt"))
        self.assertEqual(tr.concepts("Koşulları kontrol et"), [])

    def test_possessive_and_captions(self):
        self.assertFalse(tr.products("Bir web sitesi tasarla", {"sites"}))
        self.assertIn("captions", tr.concepts("altyazilari duzenle"))

    def test_product_endings(self):
        self.assertEqual(tr.products("Atlas'ta eksik veri", {"atlas"}), [])
        self.assertEqual(tr.products("cloudboxdaki veriyi bul", {"cloudbox"}), ["cloudbox"])
        self.assertEqual(tr.products("oranges", {"orange"}), [])

    def test_different_toolchains(self):
        self.assertEqual(
            languages("Python Rust Java C# TypeScript"), {"py", "rust", "java", "dotnet", "ts"}
        )
        self.assertEqual(languages("javascript"), {"js"})
        self.assertEqual(languages("Go to your dashboard"), set())

    def test_tampered_model(self):
        with TemporaryDirectory() as d, patch.object(tr, "MODELS", Path(d)):
            (Path(d) / "tr-tokenizer.json").write_bytes(b"corrupt")
            with self.assertRaises(Problem):
                tr.model_files()

    def test_no_translation_when_disabled(self):
        items = fixture()
        with patch.object(tr, "translate", side_effect=AssertionError) as model:
            rows = Index(items.values(), False).rank(items, "İki aşamalı doğrulama kur")
            model.assert_not_called()
            self.assertEqual(rows[0]["folder"], "login")
            self.assertIsNone(rows[0]["translated_similarity"])

    @unittest.skipUnless(
        (tr.MODELS / "semantic-model_quint8_avx2.onnx").is_file(), "Optional English model"
    )
    def test_translation_failure(self):
        items = fixture()
        with patch.object(tr, "translate", side_effect=Problem("missing")) as model:
            idx = Index(items.values(), True)
            self.assertEqual(
                idx.rank(items, "Cloudbox komut satırını kullan")[0]["folder"], "cli"
            )
            self.assertTrue(idx.translation_failed)
            idx.rank(items, "İki aşamalı doğrulama")
            self.assertEqual(model.call_count, 1)

    @unittest.skipUnless(
        (tr.MODELS / "tr-decoder_model_quantized.onnx").is_file(), "Optional translation model"
    )
    def test_translation_online_independent(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError):
            self.assertIn("company", tr.translate("Şirket üyelerini yönet").lower())

    @unittest.skipUnless(
        all(
            (tr.MODELS / f).is_file()
            for f in [
                "tr-decoder_model_quantized.onnx",
                "semantic-model_quint8_avx2.onnx",
                "multi-model_quantized.onnx",
            ]
        ),
        "Optional ranking models",
    )
    def test_intents_with_unrelated_folder_names(self):
        items = fixture()
        idx = Index(items.values(), True)
        for task, goal in [
            ("Şirket üyelerini ve ekip rollerini yönet", "roles"),
            ("Giriş için iki adımlı doğrulama kullan", "login"),
            ("Integrate authentication into a new application", "start"),
            ("Gelen postaları işleyen bir asistan kur", "mail"),
            ("Manage Cloudbox from the command line", "cli"),
            ("Cloudbox hesabımı komut satırından yönet", "cli"),
            ("Mobil uygulamayı mağazaya gönder", "release"),
            ("islemci kullanimini analiz et", "cpu"),
        ]:
            with self.subTest(task=task):
                self.assertEqual(idx.rank(items, task)[0]["folder"], goal)
