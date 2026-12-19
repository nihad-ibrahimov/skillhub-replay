"""Regressions for spoken Turkish, catalog ranking and score saturation."""

import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from replay import turkish as tr
from replay.inventory import Package
from replay.semantic import Index


def sdk_catalog():
    return {
        key: Package(key, Path("."), {}, {}, name, {"description": desc}, 0, "", key)
        for key, name, desc in [
            ("aa", "cloud-monitor-ingestion-java", "Send logs from Java to Cloud Monitor."),
            ("zz", "cloud-monitor-query-java", "Read logs from Cloud Monitor in Java."),
        ]
    }


class EverydayTests(unittest.TestCase):
    def test_translation_input(self):
        self.assertEqual(
            tr.translation_input("reis bi CloudX icin kota sinirini goster"),
            "CloudX için kota sınırını göster",
        )
        self.assertEqual(tr.translation_input("API MySQL $abc Azure"), "API MySQL $abc Azure")
        self.assertFalse(tr.is_turkish("How is this API used in Power BI"))
        self.assertEqual(tr.translation_input("ya"), "ya")

    def test_contexts(self):
        for phrase, required in [
            ("gsm numarami dogrula", "verification"),
            ("degisiklikler icin inceleme iste", "requesting"),
            ("konu hakkinda bilgi derle", "research"),
            ("kume acilmiyor", "troubleshooting"),
            ("kota sinirini nereden gorurum", "quotas"),
            ("uyumluluk denetimi yap", "compliance"),
            ("kaynak haritasini ciz", "diagram"),
            ("şirketin masrafını düşür", "cost"),
            ("bu yazilim hatasinin kok nedeni ne", "debug"),
            ("çekme isteği açıklamasını yaz", "pr"),
            ("taslak plani gorevlere bol", "tickets"),
            ("yorumlarda duygu tespiti yap", "sentiment"),
            ("dokumanlari cevir", "translation"),
            ("iş alanı için ortak kavramlar", "glossary"),
            ("herkese yanıt ver", "reply"),
            ("geciken gorevlerim nerede", "overdue"),
        ]:
            with self.subTest(phrase=phrase):
                self.assertTrue(tr.is_turkish(phrase))
                self.assertIn(required, tr.concepts(phrase))

    def test_issue_triage_is_not_debugging(self):
        self.assertNotIn("debug", tr.concepts("Sort existing bug reports by priority"))
        self.assertNotIn("tickets", tr.concepts("Implement existing tickets"))
        self.assertNotIn("cost", tr.concepts("PDF faturasını oku"))

    def test_saturated_scores_use_full_precision(self):
        items = sdk_catalog()

        def embed(sentences, **kwargs):
            return np.ones((len(sentences), 1))

        with patch("replay.semantic.embed", side_effect=embed):
            idx = Index(items.values(), True)
            rows = idx.rank(items, "Query Cloud Monitor logs from Java")
            self.assertEqual([m["score"] for m in rows], [0.99, 0.99])
            self.assertEqual(rows[0]["folder"], "zz")
            self.assertFalse(any("priority" in m for m in rows))
            direct = idx.rank(
                items, "$cloud-monitor-ingestion-java query cloud monitor logs from Java"
            )
            self.assertEqual(direct[0]["folder"], "aa")
            self.assertEqual(direct[0]["score"], 1)

    def test_generic_question_overlap(self):
        item = Package(
            "duration",
            Path("."),
            {},
            {},
            "duration",
            {"description": "Report how long participants stayed in a meeting."},
            0,
            "",
            "duration",
        )
        with patch(
            "replay.semantic.embed",
            side_effect=lambda sentences, **_: np.zeros((len(sentences), 1)),
        ):
            idx = Index([item], True)
            self.assertFalse(idx.rank({"duration": item}, "How long do potatoes cook"))
            self.assertEqual(
                idx.rank({"duration": item}, "How long was the meeting")[0]["folder"],
                "duration",
            )

    def test_keyword_fallback(self):
        items = sdk_catalog()
        with patch("replay.semantic.embed", side_effect=AssertionError):
            idx = Index(items.values(), False)
            self.assertEqual(
                idx.rank(items, "Java Cloud Monitor loglari sorgula")[0]["folder"], "zz"
            )
