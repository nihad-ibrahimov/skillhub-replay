"""Display checks using the read-only sample and an isolated collection."""

import os
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from replay.dashboard import dashboard
from replay.desktop import App
from replay.discovery import scan_all


@unittest.skipUnless(os.name == "nt" or os.getenv("DISPLAY"), "Needs a display")
class DesktopLayout(unittest.TestCase):
    def setUp(self):
        root = self.root = tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes("-alpha", 0)
        errors = []
        root.report_callback_exception = lambda _, exc, tb: errors.append(str(exc))
        self.addCleanup(self.assertEqual, errors, [])
        with tempfile.TemporaryDirectory() as d, patch("replay.desktop.MODELS", Path(d)):
            self.app = App(root)
            limit = time.monotonic() + 10
            while self.app.busy and time.monotonic() < limit:
                root.update()
                time.sleep(0.01)
        root.update()
        self.assertIsNotNone(self.app.job)

    def test_resize_and_scroll(self):
        app = self.app
        app.select("Changes")
        for size in ["980x640", "1280x788", "980x640"]:
            self.root.geometry(size)
            self.root.update()
            self.assertTrue(app.toggle.winfo_ismapped())
            self.assertTrue(app.path_btn["baseline"].winfo_ismapped())
            self.assertLessEqual(
                app.path_btn["baseline"].winfo_rooty()
                + app.path_btn["baseline"].winfo_height(),
                app.toggle.winfo_rooty(),
            )
            self.assertGreaterEqual(app.tree.page(), 2)
            app.tree.select(100)
            self.assertEqual(app.current(), app.visible[-1])
            self.assertLess(app.tree.index - app.tree.offset, app.tree.page())
            self.assertTrue(app.text.winfo_ismapped())

    def test_filter_and_selection(self):
        app = self.app
        self.assertEqual(str(app.apply_btn["state"]), "disabled")
        app.query.set("CHANGED")
        self.assertEqual(len(app.visible), 1)
        digest = app.current()["after"]["sha256"]
        self.assertIn(digest, app.raw)
        self.assertIn(digest[:10], app.text.get("1.0", "end"))
        app.query.set("zero-matching-rows")
        self.assertIsNone(app.current())
        self.assertFalse(app.raw)
        self.assertFalse(app.more.winfo_manager())
        app.select("Changes")
        self.assertEqual(app.query.get(), "")
        for tag in ("cut", "added"):
            self.assertTrue(app.text.tag_ranges(tag))

    def test_collection_report_lines(self):
        def children(widget):
            for child in widget.winfo_children():
                yield child
                yield from children(child)

        with tempfile.TemporaryDirectory() as directory:
            data = scan_all(roots=[directory])
            win = dashboard(self.root, data, self.fail)
            win.attributes("-alpha", 0)
            self.root.update()
            view = next(w for w in children(win) if isinstance(w, tk.Text))
            self.assertIn("System-wide instruction review", view.get("1.0", "end").splitlines())
            self.assertEqual(str(view["state"]), "disabled")
            win.destroy()
