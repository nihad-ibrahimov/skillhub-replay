import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from replay.__main__ import sample
from replay.conflicts import MODELS
from replay.engine import diff_text, plan
from replay.inventory import Problem, header, inventory
from replay.storage import apply, history, restore_plan, sidecar


def write(root, key, text="", name=None):
    f = root / key / "SKILL.md"
    f.parent.mkdir(exist_ok=True, parents=True)
    f.write_text(
        f"---\nname: {name or key}\ndescription: Example skill\n---\n{text}\n",
        encoding="utf8",
    )
    return f


class ReplayTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name).resolve()
        self.root, self.src, self.base = [self.tmp / k for k in ("local", "new", "base")]
        for p in (self.root, self.base):
            write(p, "publish", "PREREQUISITE: Read ../brief/SKILL.md")
            write(p, "brief", "local")
            write(p, "archive", "See ../publish/SKILL.md")
        write(self.src, "brief", "changed")
        write(self.src, "extra", "optional")
        self.orig = inventory(self.root).hash

    def job(self, **kw):
        return plan(self.root, self.src, self.base, **kw)

    def commit(self, p=None):
        p = p or self.job()
        return apply(p, p.report["id"])

    def test_preview_does_not_write(self):
        p = self.job()
        self.assertEqual([c["action"] for c in p.report["changes"]], ["update", "install"])
        self.assertEqual(p.report["impacted"][-1]["chain"], ["archive", "publish", "brief"])
        self.assertEqual(self.orig, inventory(self.root).hash)
        self.assertFalse(sidecar(self.root).exists())

    def test_selective_install_checks_sibling(self):
        write(self.src, "caller", "Read ../brief/SKILL.md")
        p = plan(self.root, self.src, only=["caller"])
        link = next(e for e in p.report["edges"] if e["caller"] == "caller")
        self.assertEqual("source sibling", link["expected_from"])
        self.assertEqual("different", link["verification"])
        write(self.src, "brief", "different incoming version")
        with self.assertRaises(Problem):
            self.commit(p)

    def test_same_skill_referenced_twice(self):
        write(self.root, "publish", "See ../brief/SKILL.md and ../brief/SKILL.md")
        r = self.job().report
        self.assertEqual(2, len([e for e in r["edges"] if e["target"] == "brief"]))
        self.assertEqual(2, len(r["impacted"]))

    def test_corrupt_installed_blocked(self):
        (self.root / "brief" / "SKILL.md").write_text("missing header")
        with self.assertRaises(Problem):
            self.commit()

    def test_bad_history_marker(self):
        history_path = sidecar(self.root)
        history_path.mkdir()
        (history_path / "important").write_text("keep")
        with self.assertRaises(Problem):
            self.commit()
        self.assertEqual(self.orig, inventory(self.root).hash)

    def test_packaged_assets_change(self):
        write(self.src, "brief", "local")
        (self.src / "brief" / "script.py").write_text("print(123)")
        e = self.job().report["edges"][-1]
        self.assertEqual(e["status"], "resources changed")
        self.assertEqual(e["verification"], "match")

    def test_short_opposite_commands(self):
        write(self.root, "brief", "Always use npm.")
        write(self.root, "archive", "Never use npm.")
        self.assertEqual(1, len(plan(self.root).report["analysis"]["findings"]))

    def test_exclusive_tools_and_unrelated_choices(self):
        write(self.root, "brief", "Always use pnpm.")
        write(self.root, "archive", "Always use npm.")
        write(self.root, "publish", "Always use JSON.")
        found = plan(self.root).report["analysis"]["findings"]
        self.assertEqual(1, len(found))
        self.assertIn("choices", found[0]["reason"])

    def test_code_examples_excluded(self):
        write(self.root, "brief", "~~~\nAlways use pnpm.\n~~~")
        write(self.root, "archive", "Never use pnpm.")
        self.assertFalse(plan(self.root).report["analysis"]["findings"])

    def test_model_unavailable_degrades_to_rules(self):
        with patch("replay.conflicts.predict", side_effect=Problem("Offline")):
            a = sample(True).report["analysis"]
            self.assertEqual("Offline", a["warning"])
            self.assertEqual("rules", a["engine"])
            self.assertEqual(1, len(a["findings"]))

    def test_redirect_evidence(self):
        e = self.job().report["edges"][-1]
        self.assertEqual(
            (e["line"], e["verification"], e["status"], e["kind"]),
            (5, "different", "changed", "required"),
        )
        self.assertEqual(e["before"], e["expected"])
        self.assertNotEqual(e["after"], e["before"])
        self.assertEqual(plan(self.root).report["edges"][0]["verification"], "unknown")

    def test_accepted_alternative_is_content_bound(self):
        token = self.job().report["edges"][-1]["id"]
        self.assertFalse(self.job(accepted=[token]).report["issues"])
        write(self.src, "brief", "another")
        self.assertTrue(self.job(accepted=[token]).report["issues"])

    def test_renamed_only(self):
        write(self.root, "alt", "local")
        write(self.root, "publish", "PREREQUISITE: Read ../alt/SKILL.md")
        self.assertEqual(
            plan(self.root, baseline=self.base).report["edges"][-1]["verification"],
            "renamed copy",
        )
        write(self.root, "alt", "not local")
        self.assertEqual(
            plan(self.root, baseline=self.base).report["edges"][-1]["verification"],
            "different",
        )

    def test_remove_detects_required_break(self):
        p = plan(self.root, remove=["brief"])
        self.assertEqual(p.report["edges"][-1]["status"], "broken")
        self.assertEqual(p.report["issues"][0]["level"], "high")
        self.assertEqual(len(p.report["impacted"]), 2)

    def test_cyclic_refs_and_file_relative_paths(self):
        write(self.root, "brief", "See ../publish/SKILL.md")
        f = self.root / "publish" / "docs"
        f.mkdir()
        (f / "guide.md").write_text("See ../../archive/SKILL.md and ../../../escape/SKILL.md")
        r = self.job().report
        self.assertEqual(len(r["impacted"]), 2)
        self.assertIn("outside", [e["status"] for e in r["edges"]])
        self.assertIn("archive", [e["target"] for e in r["edges"]])

    def test_optional_not_high(self):
        write(self.root, "brief", "See [docs](../missing/SKILL.md)")
        self.assertEqual(plan(self.root).report["issues"][0]["level"], "review")

    def test_local_drift_and_markdown_patch(self):
        write(self.root, "brief", "custom edits")
        p = self.job()
        self.assertTrue(p.report["changes"][0]["local_drift"])
        self.assertIn("-custom edits", diff_text(p, "brief", "SKILL.md"))
        self.assertIn("+changed", diff_text(p, "brief", "SKILL.md"))

    def test_demo_file_actions(self):
        r = sample(False).report
        self.assertEqual(
            {x["action"] for x in r["changes"][0]["files"]}, {"add", "modify", "delete"}
        )
        self.assertIsNone(r["analysis"]["findings"][0]["contradiction_score"])

    def test_invalid_header(self):
        for v in (
            "bad",
            "---\nname: bad",
            "---\nname: [##\n---",
            "---\nname: &x x\ndescription: *x\n---",
        ):
            self.assertTrue(header(v)[2])
        (self.src / "brief" / "SKILL.md").write_text("broken")
        self.assertTrue(self.job().report["blocked"])

    def test_collision_and_filter(self):
        write(self.src, "extra", "test", "publish")
        self.assertTrue(any("Similar" in i["message"] for i in self.job().report["issues"]))
        self.assertEqual(len(self.job(only=["brief"]).report["changes"]), 1)
        with self.assertRaises(Problem):
            self.job(only=["../escape"])
        with self.assertRaises(Problem):
            self.job(remove=["brief"])

    def test_unmanaged_path(self):
        (self.root / "extra").mkdir()
        (self.root / "extra" / "valuable").write_text("keep")
        with self.assertRaises(Problem):
            self.commit()
        self.assertTrue((self.root / "extra" / "valuable").exists())

    def test_nested_package_read_only(self):
        write(self.root, "brief/sub", "child")
        p = self.job()
        self.assertIn("brief/sub", p.current.items)
        self.assertTrue(p.report["blocked"])

    def test_excluded_content_blocks_write(self):
        (self.root / "brief" / ".git").mkdir()
        with self.assertRaises(Problem):
            self.commit()

    def test_links_not_followed(self):
        target = self.tmp / "outside"
        target.mkdir()
        j = self.src / "brief" / "junction"
        if os.name == "nt":
            import _winapi

            _winapi.CreateJunction(str(target), str(j))
        else:
            j.symlink_to(target, target_is_directory=True)
        self.assertTrue(self.job().report["blocked"])
        with self.assertRaises(Problem):
            self.commit()

    def test_wrong_confirmation(self):
        with self.assertRaises(Problem):
            apply(self.job(), "no")
        self.assertFalse(sidecar(self.root).exists())

    def test_expired_source(self):
        p = self.job()
        write(self.src, "extra", "new edit")
        with self.assertRaises(Problem):
            self.commit(p)
        self.assertEqual(self.orig, inventory(self.root).hash)

    def test_expired_installed(self):
        p = self.job()
        write(self.root, "archive", "external edit")
        with self.assertRaises(Problem):
            self.commit(p)

    def test_full_restore_and_redo(self):
        sid = self.commit()
        self.assertEqual(history(self.root)[0]["id"], sid)
        updated = inventory(self.root).hash
        self.assertNotEqual(self.orig, updated)
        back = restore_plan(self.root, sid)
        redo = apply(back, back.report["id"], restore_id=sid)
        self.assertEqual(inventory(self.root).hash, self.orig)
        p = restore_plan(self.root, redo)
        apply(p, p.report["id"], restore_id=redo)
        self.assertEqual(inventory(self.root).hash, updated)

    def test_remove_restore(self):
        sid = self.commit(plan(self.root, remove=["publish"]))
        self.assertFalse((self.root / "publish").exists())
        p = restore_plan(self.root, sid)
        apply(p, p.report["id"], restore_id=sid)
        self.assertEqual(inventory(self.root).hash, self.orig)

    def test_pure_install_restore(self):
        sid = self.commit(self.job(only=["extra"]))
        p = restore_plan(self.root, sid)
        apply(p, p.report["id"], restore_id=sid)
        self.assertEqual(inventory(self.root).hash, self.orig)

    def test_edited_after_apply(self):
        sid = self.commit()
        write(self.root, "extra", "precious edits")
        with self.assertRaises(Problem):
            restore_plan(self.root, sid)

    def test_tampered_history(self):
        sid = self.commit()
        write(sidecar(self.root) / sid / "original", "brief", "tampered")
        with self.assertRaises(Problem):
            restore_plan(self.root, sid)
        with self.assertRaises(Problem):
            restore_plan(self.root, "../escape")
        (sidecar(self.root) / sid / "complete.json").write_text("{}")
        with self.assertRaises(Problem):
            restore_plan(self.root, sid)

    def test_failure_rollback(self):
        rename = Path.rename

        def fail(path, dest):
            if path.parent.name == "staging" and path.name == "extra":
                raise OSError("Simulated locked file")
            return rename(path, dest)

        with patch.object(Path, "rename", fail), self.assertRaises(OSError):
            self.commit()
        self.assertEqual(inventory(self.root).hash, self.orig)
        self.assertFalse((self.root / "extra").exists())

    def test_interrupted_job_block(self):
        sid = self.commit()
        d = sidecar(self.root) / sid
        (d / "complete.json").rename(d / "pending.json")
        with self.assertRaises(Problem):
            self.commit(plan(self.root, remove=["extra"]))

    def test_does_not_execute(self):
        (self.src / "brief" / "run.py").write_text(
            f"open({str(self.tmp / 'ran')!r},'w').close()"
        )
        self.commit()
        self.assertFalse((self.tmp / "ran").exists())

    def test_cli_end_to_end(self):
        def cli(cmd, *args, ok=True):
            p = subprocess.run(
                [sys.executable, "-m", "replay", cmd, "--root", str(self.root), *args],
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertEqual(p.returncode == 0, ok, p.stderr)
            if ok:
                return json.loads(p.stdout)

        args = ["--source", str(self.src)]
        pid = cli("plan", *args, "--diff")["id"]
        cli("apply", *args, "--confirm", pid, ok=False)
        sid = cli("apply", *args, "--confirm", pid, "--ack")["snapshot"]
        key = cli("restore", sid)["id"]
        cli("restore", sid, "--ack", "--confirm", key)
        self.assertEqual(inventory(self.root).hash, self.orig)

    @unittest.skipUnless((MODELS / "tokenizer.json").exists(), "Optional model unavailable")
    def test_real_model(self):
        a = sample(True).report["analysis"]
        self.assertFalse(a["warning"])
        self.assertGreater(a["findings"][0]["contradiction_score"], 0.9)
        write(self.root, "brief", "Always send the monthly report to the cloud.")
        write(self.root, "archive", "Always send the monthly report to the cloud.")
        self.assertFalse(plan(self.root, ai=True).report["analysis"]["findings"])
