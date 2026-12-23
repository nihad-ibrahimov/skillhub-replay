"""Exercise onboarding without using a real preferences file or changing installed skills."""

import os
import shutil
import tempfile
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from replay import preferences
from replay.desktop import App
from replay.inventory import inventory
from replay.palette import set_theme


@unittest.skipUnless(os.name == "nt" or os.getenv("DISPLAY"), "Needs a display")
class FirstRun(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.settings = self.home / "prefs" / "preferences.json"
        self.enterContext(patch("replay.preferences.SETTINGS", self.settings))
        self.enterContext(patch("replay.desktop.MODELS", self.home))

        self.errors = []
        self.addCleanup(self.assertEqual, self.errors, [])

    def launch(self):
        root = tk.Tk()
        root.attributes("-alpha", 0)
        root.report_callback_exception = lambda _, exc, tb: self.errors.append(str(exc))
        self.addCleanup(root.destroy)
        app = App(root)
        root.geometry("980x640+0+0")
        self.wait(app)
        app.quick_tour(first_run=app.first_run)
        return app

    def wait(self, app):
        end = time.monotonic() + 12
        while app.busy and time.monotonic() < end:
            app.win.update()
            time.sleep(0.01)
        app.win.update()
        self.assertFalse(app.busy)
        self.assertEqual([], self.errors)

    def through(self, tour):
        for step in range(5):
            tour.win.update()
            self.assertEqual(tour.step, step)
            for w in (tour.footer, tour.body, tour.next, tour.right):
                self.assertTrue(w.winfo_ismapped())
                self.assertLessEqual(w.winfo_reqwidth(), w.winfo_width() + 2)
                self.assertLessEqual(w.winfo_reqheight(), w.winfo_height() + 2)
            if step == 1:
                tour.results[1].invoke()
                self.assertIn("archive", tour.route["text"])
                tour.next.invoke()
                self.assertEqual(tour.selected, 0)
                self.assertIn("publish", tour.route["text"])
            if step == 2:
                self.assertEqual(tour.cause["edits"][0]["line"], 7)
                tour.back()
                tour.next.invoke()
            if step == 3:
                self.assertEqual(tour.plan["held"], ["brief"])
                self.assertEqual(tour.plan["selected"], ["outline"])
            if step < 4:
                tour.next.invoke()

    def test_first_launch_and_reopen(self):
        app = self.launch()
        tour = app.tour
        self.assertTrue(tour.first_run)
        self.assertIs(tour, app.quick_tour())
        self.through(tour)
        with patch.object(app, "lab") as lab:
            tour.enter_lab()
            lab.assert_called_once_with()
        self.assertTrue(self.settings.is_file())
        self.assertIsNone(app.tour)
        app.open_demo()
        self.wait(app)
        self.assertIsNone(app.tour)
        app.win.withdraw()
        other = self.launch()
        self.assertFalse(other.tour.first_run)
        self.assertIsNone(other.win.grab_current())
        self.assertTrue(other.win.bind("<F1>"))
        original = self.settings.read_bytes()
        reopened = other.quick_tour()
        self.assertEqual(reopened.step, 0)
        reopened.skip.invoke()
        self.assertIsNone(other.tour)
        self.assertIsNone(other.win.grab_current())
        self.assertEqual(original, self.settings.read_bytes())

    def test_existing_collection_preserves_pending_plan_and_profiles(self):
        prefs = {"dark": True, "profiles": {"Work": ["brief"]}}
        preferences.save(prefs)
        app = self.launch()
        self.addCleanup(set_theme, False)
        self.assertFalse(app.tour.first_run)
        app.tour.skip.invoke()
        demo = app.job.current.root
        dest = self.home / "local"
        shutil.copytree(demo, dest)
        app.demo = False
        app.paths = {"root": str(dest), "source": str(demo.parent / "incoming")}
        app.reset(keep=True)
        self.wait(app)
        app.benchmarks[str(dest)] = [{"task": "Keep this draft"}]
        original = app.job
        before = inventory(dest).hash
        tour = app.quick_tour()
        self.through(tour)
        self.assertEqual(tour.next["text"], "Return to workspace")
        tour.next.invoke()
        self.assertIs(original, app.job)
        self.assertEqual(inventory(dest).hash, before)
        self.assertEqual(app.benchmarks[str(dest)], [{"task": "Keep this draft"}])
        self.assertEqual(preferences.read(), prefs)

    def test_cancel_then_choose_parent(self):
        app = self.launch()
        tour = app.tour
        self.through(tour)
        dest = self.home / "installed"
        shutil.copytree(app.job.current.root, dest)
        with patch(
            "replay.tour.filedialog.askdirectory",
            side_effect=["", str(dest / "brief"), str(dest)],
        ):
            tour.next.invoke()
            self.assertIs(app.tour, tour)
            tour.next.invoke()
            self.assertIn("parent", tour.note["text"])
            self.assertTrue(app.demo)
            tour.next.invoke()
        self.wait(app)
        self.assertIsNone(app.tour)
        self.assertEqual(app.job.current.root, dest.resolve())
        self.assertFalse(app.demo)
        self.assertFalse(app.job.report["changes"])

    def test_skip_and_settings_write_failure(self):
        app = self.launch()
        with patch("replay.tour.preferences.save", side_effect=PermissionError):
            app.tour.skip.invoke()
        self.assertIsNone(app.tour)
        self.assertIn("Could not save", app.status["text"])
        self.assertIsNone(app.win.grab_current())
        self.assertIsNotNone(app.job)

    def test_preview_is_independent_from_release(self):
        release = preferences.settings_path(self.home, False)
        preview = preferences.settings_path(self.home, True)
        self.assertNotEqual(release.parent, preview.parent)
        with patch("replay.preferences.SETTINGS", release):
            preferences.save({"dark": True, "profiles": {"private": ["mine"]}})
        before = release.read_bytes()
        with patch("replay.preferences.SETTINGS", preview):
            app = self.launch()
            self.assertTrue(app.tour.first_run)
            self.assertFalse(app.settings["dark"])
            app.tour.skip.invoke()
            self.assertTrue(preview.is_file())
        self.assertEqual(before, release.read_bytes())

    def test_no_agent_install_and_invalid_folder(self):
        with patch("replay.desktop.defaults", return_value=[]):
            app = self.launch()
        app.tour.skip.invoke()
        self.wait(app)
        self.assertTrue(app.quick_btn.winfo_ismapped())
        self.assertEqual(app.quick_btn["text"], "Choose folder")
        old = app.job
        dest = self.home / "Deneme alanı" / "skills"
        shutil.copytree(app.job.current.root, dest)
        with (
            patch(
                "replay.desktop.filedialog.askdirectory",
                side_effect=["", str(dest / "brief"), str(dest)],
            ),
            patch("replay.desktop.messagebox.showinfo") as notice,
        ):
            app.quick_btn.invoke()
            self.assertIs(app.job, old)
            app.quick_btn.invoke()
            notice.assert_called_once()
            self.assertIs(app.job, old)
            app.quick_btn.invoke()
            self.wait(app)
            self.assertEqual(app.job.current.root, dest.resolve())
            self.assertFalse(app.job.report["changes"])

    def test_save_and_reload_across_sessions(self):
        app = self.launch()
        app.tour.skip.invoke()
        lab = app.lab()
        lab.win.attributes("-alpha", 0)
        self.wait(lab)
        btns = lab.tools.winfo_children()
        self.assertEqual(btns[-1]["text"], "Save JSON")
        self.assertTrue(all(b.winfo_width() >= b.winfo_reqwidth() - 2 for b in btns))
        lab.rows.append(
            {
                "task": "Archive last month's release notes for the team.",
                "expected": "archive",
                "example": False,
            }
        )
        lab.invalidate(2)
        path = self.home / "Görev listesi.json"
        with patch("replay.lab.filedialog.asksaveasfilename", return_value=str(path)):
            lab.save()
        self.assertTrue(path.is_file())
        lab.win.destroy()
        app.win.withdraw()
        other = self.launch()
        other.tour.skip.invoke()
        new_lab = other.lab()
        new_lab.win.attributes("-alpha", 0)
        self.wait(new_lab)
        self.assertEqual(len(new_lab.rows), 2)
        with (
            patch("replay.lab.filedialog.askopenfilename", return_value=str(path)),
            patch("replay.lab.messagebox.askyesno", return_value=True),
        ):
            new_lab.open()
        self.assertEqual(new_lab.rows, lab.rows)
        new_lab.check()
        self.wait(new_lab)
        self.assertEqual(new_lab.result.current["tests"][-1]["state"], "Pass")
        new_lab.win.destroy()

    def test_home_to_real_folder_without_tour(self):
        app = self.launch()
        dest = self.home / "Beceri klasörü"
        shutil.copytree(app.job.current.root, dest)
        with patch("replay.tour.filedialog.askdirectory", return_value=str(dest)):
            app.tour.choose.invoke()
        self.wait(app)
        self.assertIsNone(app.tour)
        self.assertEqual(app.job.current.root, dest.resolve())
        self.assertTrue(app.workspace.winfo_ismapped())
        self.assertFalse(app.demo)
        self.assertFalse(app.job.report["changes"])

    def test_direct_task_duplicate_and_cancel_exit(self):
        app = self.launch()
        app.tour.skip.invoke()
        lab = app.lab()
        lab.win.attributes("-alpha", 0)
        lab.win.geometry("850x550+0+0")
        self.wait(lab)
        lab.try_btn.invoke()
        self.assertIn("Type a task", lab.status["text"])
        query = "Archive last month's release notes for the team."
        lab.field.insert(0, query)
        lab.try_btn.invoke()
        self.wait(lab)
        self.assertEqual(lab.index(), 2)
        self.assertIn("archive", lab.text.get("1.0", "end").lower())
        self.assertEqual(lab.simple.get(), "")
        lab.field.insert(0, "   " + query.upper())
        lab.try_btn.invoke()
        self.assertEqual(len(lab.rows), 3)
        self.assertIn("already", lab.status["text"])
        self.assertIn(lab.key, app.dirty)
        lab.win.destroy()
        with patch("replay.desktop.messagebox.askyesno", return_value=False) as prompt:
            app.request_close()
            prompt.assert_called_once()
        self.assertTrue(app.win.winfo_exists())
        lab = app.lab()
        lab.win.attributes("-alpha", 0)
        self.wait(lab)
        self.assertEqual(len(lab.rows), 3)
        path = self.home / "Saved tasks.json"
        with patch("replay.lab.filedialog.asksaveasfilename", return_value=str(path)):
            lab.tools.winfo_children()[-1].invoke()
        self.assertTrue(path.exists())
        self.assertFalse(app.dirty)
        lab.win.destroy()

    def test_missing_example_can_exit(self):
        app = self.launch()
        with patch("replay.tour.sample", side_effect=OSError("Missing file")):
            app.tour.next.invoke()
        self.assertIn("Sample unavailable", app.tour.note["text"])
        app.tour.next.invoke()
        self.assertIsNone(app.tour)
        self.assertTrue(self.settings.exists())
