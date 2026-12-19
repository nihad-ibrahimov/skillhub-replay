"""Regression tests for the read-only collection map and its local AI overlay."""

import os
import random
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from replay.__main__ import sample
from replay.engine import plan
from replay.graph import explore
from replay.inventory import inventory
from replay.network import H, Network, W, layout
from replay.ui import theme


def collection(root, links):
    for key, targets in links.items():
        directory = root / key
        directory.mkdir(parents=True)
        header = f"---\nname: {key}\ndescription: {key} tools\n---\n"
        refs = "".join(f"Requires ../{target}/SKILL.md\n" for target in targets)
        (directory / "SKILL.md").write_text(header + refs, encoding="utf8")
    return plan(root)


class MapData(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name)

    def test_all_skills_partition_and_stable_layout(self):
        links = {}
        for name, size in [("pdf", 3), ("react", 7), ("excel", 5)]:
            for i in range(size):
                links[f"{name}-{i}"] = [f"{name}-{(i - 1) // 2}"] if i else []
        n = Network(collection(self.path, links))
        self.assertEqual([len(g.members) for g in n.groups], [7, 5, 3])
        self.assertEqual(
            [g.label for g in n.groups], ["Web & UI", "Data & analytics", "Documents"]
        )
        self.assertEqual(n.isolated, [])
        for width in (460, 700, 1050):
            cards, points = layout(n, width)
            self.assertEqual(set(points), set(links))
            self.assertEqual((cards, points), layout(n, width))
            for (top, size, height, _, count), g in zip(cards, n.groups, strict=True):
                self.assertEqual(count, len(g.members))
                for key in g.members:
                    x, y = points[key]
                    self.assertTrue(
                        W / 2 <= x <= size - W / 2 and top + H / 2 <= y <= top + height - H / 2
                    )
                    for other, (u, v) in points.items():
                        if key != other:
                            self.assertTrue(abs(x - u) >= W or abs(y - v) >= H)

    def test_cycles_missing_duplicate_and_shared_missing_target(self):
        j = collection(
            self.path,
            {
                "a": ["b", "b"],
                "b": ["c"],
                "c": ["a"],
                "d": ["a", "c"],
                "e": ["missing"],
                "f": ["missing"],
                "g": [],
            },
        )
        n = Network(j)
        self.assertEqual(len(n.links), 5)
        self.assertEqual(len(n.links["a", "b"]), 2)
        self.assertEqual(n.impact("b"), {"a": 1, "d": 2, "c": 2})
        self.assertEqual(n.impact("a"), {"c": 1, "d": 1, "b": 2})
        self.assertEqual(n.missing, {"e": {"missing"}, "f": {"missing"}})
        self.assertEqual(n.isolated, ["e", "f", "g"])
        self.assertEqual(inventory(self.path).hash, j.current.hash)

    def test_removal_uses_the_projected_collection(self):
        collection(self.path, {"a": ["b"], "b": ["c"], "c": []})
        j = plan(self.path, remove=["b"])
        n = Network(j)
        self.assertEqual(n.names, ["a", "c"])
        self.assertEqual(n.missing, {"a": {"b"}})
        self.assertEqual(n.impact("c"), {})
        self.assertEqual(n.groups, [])
        self.assertTrue((self.path / "b/SKILL.md").exists())

    def test_conflicts_and_suggestions_never_join_groups(self):
        j = collection(self.path, {"a": ["b"], "b": [], "c": ["d"], "d": []})
        j.report["analysis"]["findings"] = [dict(a=dict(folder="a"), b=dict(folder="c"))]
        n = Network(j)
        self.assertEqual(n.conflicts, {("a", "c"): 1})
        self.assertEqual(n.impact("d"), {"c": 1})
        self.assertEqual(len(n.groups), 2)
        with patch("replay.semantic.embed", side_effect=RuntimeError):
            pairs, warning = n.suggestions(j.after)
        self.assertFalse(pairs)
        self.assertIn("unavailable", warning)

    def test_random_graphs_against_independent_reverse_closure(self):
        rng = random.Random(1042)
        for iteration in range(20):
            names = [f"s{i}" for i in range(15)]
            links = {
                k: [v for v in names if k != v and rng.random() < iteration / 100]
                for k in names
            }
            n = Network(collection(self.path / str(iteration), links))
            for start in names:
                reached = {start}
                for _ in names:
                    reached |= {
                        k for k, targets in links.items() if reached.intersection(targets)
                    }
                self.assertEqual(set(n.impact(start)), reached - {start})

    def test_empty(self):
        n = Network(plan(self.path))
        self.assertEqual(layout(n, 900), ([], {}))
        self.assertEqual(n.groups, [])


@unittest.skipUnless(os.name == "nt" or os.getenv("DISPLAY"), "Needs a display")
class MapWindow(unittest.TestCase):
    def setUp(self):
        self.root = r = tk.Tk()
        r.withdraw()
        theme(r)
        self.addCleanup(r.destroy)
        errors = []
        r.report_callback_exception = lambda _, exc, tb: errors.append(str(exc))
        self.addCleanup(self.assertEqual, errors, [])
        self.job = sample(False)
        w = self.win = explore(r, self.job)
        w.attributes("-alpha", 0)
        w.geometry("1050x650")
        r.update()
        self.v = w.map_view

    def test_click_preview_escape_and_search(self):
        v = self.v
        self.assertEqual(v.select.get(), "All skills")
        self.assertEqual(len(v.net.conflicts), 1)
        self.assertFalse(v.side.winfo_ismapped())
        x, y = v.points["brief"]
        for action in ("<ButtonPress-1>", "<ButtonRelease-1>"):
            v.canvas.event_generate(
                action, x=round(v.left + x * v.scale), y=round(v.top + y * v.scale)
            )
        self.root.update()
        self.assertTrue(v.side.winfo_ismapped())
        self.assertEqual(v.key, "brief")
        self.assertIn("Changed link", v.details.get("1.0", "end"))
        v.action.invoke()
        self.assertEqual(v.affected, {"publish": 1, "outline": 1, "archive": 2})
        self.assertIn("2 direct", v.details.get("1.0", "end"))
        v.escape(None)
        self.assertFalse(v.preview)
        v.escape(None)
        self.root.update()
        self.assertIsNone(v.key)
        v.query.set("PUB")
        self.assertEqual(v.matches, ["publish"])
        v.first_match(None)
        self.assertEqual(v.key, "publish")
        v.select.current(0)
        v.select.event_generate("<<ComboboxSelected>>")
        self.root.update()
        self.assertIsNone(v.key)
        self.assertEqual(self.job.options["remove"], [])

    def test_zoom_pan_resize_and_ai(self):
        v = self.v
        self.win.geometry("840x490")
        self.root.update()
        v.zoom(2)
        v.canvas.event_generate("<ButtonPress-1>", x=470, y=240)
        v.canvas.event_generate("<B1-Motion>", x=200, y=200)
        v.canvas.event_generate("<ButtonRelease-1>", x=200, y=200)
        self.assertGreater(v.canvas.xview()[0], 0)
        self.assertIsNone(v.key)
        v.fit_button.invoke()
        self.root.update()
        self.assertEqual(v.canvas.xview(), (0.0, 1.0))
        with patch.object(
            Network, "suggestions", return_value=({("archive", "outline"): 0.89}, "")
        ):
            v.ai_button.invoke()
            limit = time.monotonic() + 3
            while v.pending and time.monotonic() < limit:
                self.root.update()
                time.sleep(0.01)
        self.assertTrue(v.ai.get())
        self.assertEqual(v.pairs, {("archive", "outline"): 0.89})
        v.choose("outline")
        self.assertIn("89%", v.details.get("1.0", "end"))
        v.action.invoke()
        self.assertEqual(v.affected, {})
        v.action.invoke()
        v.ai_button.invoke()
        self.assertNotIn("89%", v.details.get("1.0", "end"))
