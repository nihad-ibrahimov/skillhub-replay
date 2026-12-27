"""Replay Lab regression tests. Temporary folders and bundled fixtures only."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from replay.__main__ import sample
from replay.cases import SAMPLE, activity, import_log, read_suite, validate, write_suite
from replay.checks import Replay
from replay.engine import plan
from replay.gate import markdown, snapshot
from replay.inventory import Problem, inventory
from replay.personal import PersonalIndex, Session

ROOT = Path(__file__).resolve().parents[1]


class Checks(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.a = self.root / "current"
        self.b = self.root / "incoming"
        for p in [self.a, self.b]:
            shutil.copytree(ROOT / "demo" / p.name, p)

    def put(self, root, folder, body):
        p = root / folder / "SKILL.md"
        p.parent.mkdir(exist_ok=True)
        p.write_text(
            f"---\nname: {folder}\ndescription: {folder} operations\n---\n{body}\n",
            encoding="utf8",
        )

    def test_reproduce_and_verify_in_memory(self):
        job = plan(self.a, self.b)
        r = Replay(job, SAMPLE)
        self.assertEqual(["Changed", "Pass"], [x["state"] for x in r.current["tests"]])
        cause = r.investigate(0)
        self.assertEqual(cause["folders"], ["brief"])
        self.assertTrue(cause["without"]["passed"])
        self.assertTrue(any(e["line"] == 7 and e["passed"] for e in cause["edits"]))
        self.assertIsNone(r.investigate(1))
        self.assertEqual(r.investigate()["folders"], ["brief"])
        smart = r.smart()
        self.assertEqual(smart["selected"], ["outline"])
        self.assertEqual(smart["held"], ["brief"])
        self.assertEqual(r.preview(smart["selected"]).options["only"], ["outline"])
        self.assertEqual(job.current.hash, inventory(self.a).hash)
        self.assertEqual(job.source.hash, inventory(self.b).hash)
        self.put(self.b, "outline", "This file changed after the simulation.")
        with self.assertRaises(Problem):
            r.preview(["outline"])

    def test_interacting_names(self):
        self.put(self.b, "one", "First")
        self.put(self.b, "two", "Second")
        for k in ("one", "two"):
            p = self.b / k / "SKILL.md"
            p.write_text(p.read_text().replace("name: " + k, "name: same"))
        r = Replay(plan(self.a, self.b, only=["one", "two"]), [])
        self.assertEqual(r.investigate()["folders"], ["one", "two"])
        self.assertEqual(len(r.smart()["selected"]), 1)
        with self.assertRaises(Problem):
            r.preview(["one", "two"])

    def test_existing_warning_line_shift(self):
        self.put(self.a, "red", "Delete all files.")
        self.put(self.b, "red", "\n\nDelete all files.")
        r = Replay(plan(self.a, self.b, only=["red"]), [])
        self.assertTrue(r.existing)
        self.assertTrue(r.current["passed"])
        self.put(self.b, "red", "Delete all files.\nDelete all files.")
        r = Replay(plan(self.a, self.b, only=["red"]), [])
        self.assertFalse(r.current["passed"])

    def test_missing_dependency_and_snapshot(self):
        empty = self.root / "proposal"
        shutil.copytree(self.a, empty, ignore=shutil.ignore_patterns("brief"))
        r = Replay(snapshot(self.a, empty, False), [])
        self.assertEqual(r.current["added"][0]["kind"], "Missing prerequisite")
        self.assertEqual(r.smart()["selected"], [])
        self.assertEqual(r.investigate()["folders"], ["brief"])
        with self.assertRaises(Problem):
            snapshot(self.a, None, False)
        r = Replay(plan(self.a, remove=["archive"]), [])
        self.assertEqual(r.preview(["archive"]).options["remove"], ["archive"])

    def test_stale_baseline_and_scripts(self):
        original = self.root / "original"
        shutil.copytree(self.a, original)
        self.put(self.a, "brief", "Local edit.")
        (self.b / "outline" / "test.py").write_text("raise Exception")
        r = Replay(plan(self.a, self.b, original), [])
        self.assertTrue(any("local edits" in s for s in r.current["guards"]))
        self.assertTrue(any("non-Markdown" in s for s in r.current["guards"]))
        self.assertFalse(r.smart()["selected"])

    def test_search_budget(self):
        for n in range(11):
            self.put(self.b, "folder-" + str(n), "Use green.")
        r = Replay(plan(self.a, self.b), [])
        choice = r.smart()
        self.assertLessEqual(choice["tested"], 32)
        self.assertEqual(choice["held"], ["brief"])
        self.assertTrue(choice["preview"]["passed"])

    def test_suite_keeps_tests_and_teaching_separate(self):
        target = self.root / "tasks.json"
        example = dict(task="Make an internal brief", expected="brief", example=True)
        write_suite(target, [*SAMPLE, example])
        r = Replay(plan(self.a), read_suite(target))
        self.assertEqual(len(r.tasks), 2)
        self.assertEqual(len(r.session.examples), 1)
        self.assertTrue(r.notes)
        self.assertNotIn("internal brief", markdown(r))
        for invalid in [
            [example, dict(task="MAKE   an internal BRIEF")],
            [dict(example, expected="-")],
            [{}],
            ["invalid"],
            [dict(task="x" * 1201)],
            SAMPLE * 60,
        ]:
            with self.assertRaises(Problem):
                validate(invalid)
        with self.assertRaises(Problem):
            Replay(plan(self.a), [example])
        with self.assertRaises(Problem):
            write_suite(self.root / "SKILL.md", SAMPLE)

    def test_no_match_and_existing_failure(self):
        r = Replay(
            plan(self.a),
            [
                dict(task="zzzzzzz", expected="-"),
                dict(task="$archive the notes", expected="missing"),
            ],
        )
        self.assertEqual([x["state"] for x in r.current["tests"]], ["Pass", "Review"])
        self.assertIsNone(r.investigate(1))

    def test_observation_is_not_invocation(self):
        logfile = self.root / "events.jsonl"
        logfile.write_bytes(
            (ROOT / "demo/activity.jsonl").read_bytes()
            + b'\n{bad\n{"type":"user","message":"SECRET"}\n{"type":"response_item","payload":{"name":"exec_command","type":"function_call","arguments":"false"}}\n'
        )
        data = import_log(logfile)
        self.assertNotIn("SECRET", str(data))
        self.assertNotIn("sample-1", str(data))
        a = activity(data, inventory(self.a).items)
        self.assertEqual(sum(a["calls"].values()), 3)
        self.assertEqual(a["references"], {"brief": 1})
        self.assertEqual(a["errors"], 1)
        self.assertEqual(a["mismatches"], 1)
        self.assertEqual(a["together"], [dict(skills=["archive", "brief"], sessions=1)])
        self.assertEqual(a["days"]["2026-01-06"]["errors"], 1)
        self.assertGreaterEqual(a["ignored"], 3)

    def test_exported_workflow_is_standalone_and_matches_docs(self):
        import yaml

        from replay.lab import WORKFLOW

        template = WORKFLOW.read_text("utf8")
        for name in ("README.md", "docs/PULL_REQUESTS.md"):
            self.assertIn("```yaml\n" + template + "```", (ROOT / name).read_text("utf8"))
        doc = yaml.load(template, Loader=yaml.BaseLoader)
        self.assertEqual(doc["permissions"], {"contents": "read"})
        self.assertEqual(list(doc["on"]), ["pull_request"])
        steps = doc["jobs"]["review"]["steps"]
        self.assertEqual(len(steps), 1)
        self.assertRegex(steps[0]["uses"], r"^nihad-ibrahimov/skillhub-replay@[a-f0-9]{40}$")

    def test_workflow(self):
        import yaml

        doc = yaml.load(
            (ROOT / ".github/workflows/skill-check.yml").read_text("utf8"),
            Loader=yaml.BaseLoader,
        )
        self.assertEqual(doc["permissions"], {"contents": "read"})
        self.assertIn("pull_request", doc["on"])
        steps = doc["jobs"]["benchmark"]["steps"]
        self.assertIn("--snapshot", steps[-1]["run"])
        self.assertEqual(steps[-1]["working-directory"], "trusted")
        self.assertIn("--suite demo/benchmark.json", steps[-1]["run"])
        for step in steps:
            if "uses" in step:
                self.assertRegex(step["uses"], r"@[0-9a-f]{40}$")

    def test_local_gate(self):
        def cli(*args):
            return subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "replay",
                    "check",
                    "--root",
                    str(self.a),
                    *map(str, args),
                ],
                capture_output=True,
                timeout=25,
                cwd=ROOT,
            )

        suite = ROOT / "demo/benchmark.json"
        result = cli("--suite", suite)
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = self.root / "summary.md"
        result = cli(
            "--suite",
            suite,
            "--source",
            self.b,
            "--summary",
            summary,
            "--investigate",
            "--smart",
            "--json",
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["cause"]["folders"], ["brief"])
        body = summary.read_text("utf8")
        self.assertIn("Review required", body)
        self.assertNotIn(SAMPLE[0]["task"], body)
        self.assertNotIn("brief", body)
        self.assertEqual(cli("--suite", self.root / "missing").returncode, 2)
        self.assertEqual(cli("--summary", self.a / "brief/SKILL.md").returncode, 2)

    def test_personal_ranking_guards(self):
        import numpy as np

        items = sample(False).current.items
        s = Session([dict(task="Write something about releases", expected="brief")])
        index = PersonalIndex(items.values(), False, s)
        index.vectors = np.ones((3, 1))

        def rank(task, score=0.5, relevance=0.40):
            rows = [
                dict(folder="publish", score=score, relevance=relevance),
                dict(folder="brief", score=0.45, relevance=0.3),
            ]
            with (
                patch("replay.semantic.Index.rank", return_value=rows),
                patch.object(index, "encode", return_value=np.ones((len(s.examples) + 1, 1))),
            ):
                return index.rank(items, task)[0]["folder"]

        self.assertEqual(rank("Write the release"), "brief")
        self.assertEqual(rank("Write something about releases"), "publish")
        self.assertEqual(rank("Write the release", 1), "publish")
        self.assertEqual(rank("Please publish"), "publish")
        self.assertEqual(rank("Write the release", relevance=0.94), "publish")
        # A similar generic example must not promote a distant fourth choice.
        rankings = [
            dict(folder=key, score=0.5, relevance=0.30)
            for key in ("publish", "archive", "publish", "brief")
        ]
        with (
            patch("replay.semantic.Index.rank", return_value=rankings),
            patch.object(index, "encode", return_value=np.ones((2, 1))),
        ):
            self.assertEqual(index.rank(items, "Write the release")[0]["folder"], "publish")
        s.examples.append(dict(task="Write a short release", expected="archive"))
        self.assertEqual(rank("Write the release"), "publish")

    def test_drawing_is_not_a_web_audit(self):
        self.put(self.a, "core-web-vitals", "Assess website performance.")
        self.put(self.a, "imagegen", "Generate images and illustrations.")
        items = inventory(self.a).items
        idx = PersonalIndex(items.values(), False, Session())
        self.assertEqual(
            idx.rank(items, "Paint a watercolour illustration of a lighthouse")[0]["folder"],
            "imagegen",
        )
        self.assertEqual(
            idx.rank(items, "Check my Lighthouse score")[0]["folder"], "core-web-vitals"
        )


@unittest.skipUnless(os.name == "nt" or os.getenv("DISPLAY"), "Needs a display")
class LabWindow(unittest.TestCase):
    def test_sample_and_small_screen(self):
        import tkinter as tk

        from replay.desktop import App
        from replay.palette import set_theme

        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes("-alpha", 0)
        errors = []
        root.report_callback_exception = lambda _, exc, tb: errors.append(str(exc))

        def wait(obj):
            limit = time.monotonic() + 15
            while obj.busy and time.monotonic() < limit:
                root.update()
                time.sleep(0.01)
            root.update()
            self.assertFalse(obj.busy)
            self.assertEqual(errors, [])

        with tempfile.TemporaryDirectory() as temp, patch("replay.desktop.MODELS", Path(temp)):
            app = App(root)
            wait(app)
            self.addCleanup(set_theme, app.settings["dark"])
            for dark, size in [(False, "1000x700"), (True, "850x550")]:
                set_theme(dark)
                lab = app.lab()
                lab.win.attributes("-alpha", 0)
                lab.win.geometry(size)
                wait(lab)
                self.assertIn("Changed", lab.box.item("0", "text"))
                lab.diagnose(0)
                wait(lab)
                self.assertIn("line 7", lab.text.get("1.0", "end"))
                lab.show(1)
                lab.check(True)
                wait(lab)
                self.assertFalse(lab.can_preview())
                self.assertIn("outline", lab.text.get("1.0", "end"))
                for page in range(4):
                    lab.show(page)
                    root.update()
                    self.assertGreater(lab.text.winfo_height(), 180)
                    for w in lab.actions.winfo_children():
                        self.assertTrue(w.winfo_ismapped())
                        self.assertGreaterEqual(w.winfo_width(), w.winfo_reqwidth() - 2)
                lab.set_log(None)
                self.assertIsNone(lab.log)
                lab.win.destroy()
            # Experience the same path as a user, with isolated writable copies.
            a, b = Path(temp) / "current", Path(temp) / "incoming"
            for p in (a, b):
                shutil.copytree(ROOT / "demo" / p.name, p)
            app.demo = False
            app.paths = {"root": str(a), "source": str(b)}
            before = inventory(a).hash
            app.reset(keep=True)
            wait(app)
            lab = app.lab()
            lab.win.attributes("-alpha", 0)
            lab.rows[:] = validate(SAMPLE)
            lab.show(1)
            lab.check(True)
            wait(lab)
            self.assertTrue(lab.can_preview())
            lab.preview()
            wait(lab)
            self.assertEqual(app.replay_selection, ["outline"])
            app.scan()
            wait(app)
            self.assertEqual([x["folder"] for x in app.job.report["changes"]], ["outline"])
            self.assertEqual(inventory(a).hash, before)
            app.reset()
            wait(app)
            self.assertIsNone(app.replay_selection)
