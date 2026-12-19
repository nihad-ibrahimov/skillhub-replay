"""Regression coverage for the local health dashboard and context-aware comparison."""

import io
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from replay.catalog import REV
from replay.conflicts import MODELS
from replay.discovery import scan_all
from replay.engine import plan
from replay.inventory import Problem, inventory
from replay.repair import repair_plan, unpack
from replay.storage import apply, restore_plan
from tests.test_replay import write

CONFLICTS = [
    ("Always upload the report to the cloud.", "Never upload the report to the cloud."),
    ("Always encrypt the archive.", "The archive must never be encrypted."),
    ("Always send the summary by email.", "Do not send the summary by email."),
    ("Run integration tests.", "Never execute integration tests."),
    ("Persisted files must be deleted.", "Never delete persisted files."),
    ("Always disable remote logging.", "Always enable remote logging."),
    ("Use pnpm only.", "Only use npm."),
    ("You must use JSON.", "Always use YAML."),
    ("Always include the debug log.", "Always exclude the debug log."),
    ("During staging, always publish the build.", "During staging, do not publish the build."),
    ("Only use yarn.", "Only use bun."),
    ("Use the private registry.", "Never use the private registry."),
    ("Always keep temporary logs.", "Always delete temporary logs."),
    ("Always mix stable and beta versions.", "Never mix stable and beta versions."),
    ("The session cookie must be stored.", "Never save the session cookie."),
    (
        "Always upload screenshots after deployment.",
        "Never upload screenshots after deployment.",
    ),
]
COMPATIBLE = [
    ("## Setup required tooling", "Never open the setup tool."),
    ("| Required reference | File |", "Avoid creating duplicate reference files."),
    ("Always store the signed PDF.", "Never store the signed receipt."),
    ("Always send the build to staging.", "Never send the build to production."),
    ("Only use JSON.", "Always use pnpm."),
    ("If approved, always email the report.", "If rejected, never email the report."),
    ("Always use npm when building the website.", "Never use npm when building the server."),
    ("## Production\nNever upload logs.", "## Development\nAlways upload logs."),
    (
        "## Windows\nAlways enable native integration.",
        "## Linux\nNever enable native integration.",
    ),
    ("Always upload the report after approval.", "Never upload the report before approval."),
    ("Never delete the original archive.", "Always keep the original archive."),
    ("Always include the signed receipt.", "Do not exclude the signed receipt."),
    ("Never mix stable and beta versions.", "Both versions must be the same release."),
    ("Always read the source files before editing.", "Never delete source files."),
    (
        "Only use the download link when a sprite is needed.",
        "Only use the download link when a sprite is needed. Do not save its URL.",
    ),
    ("Install the package only if approved.", "Never uninstall the package without approval."),
    ("Use the supplied template if available.", "Only use the removal tool if requested."),
    ("Always use the browser console.", "Never use the terminal console."),
    ("The original must be saved.", "Always store the original."),
    ("~~~\nNever save credentials.\n~~~", "Always save credentials."),
    ("- Always use JSON for the service.", "- Always use YAML for deployment."),
    (
        "Always save output files in the local cache.",
        "Never save input files in the local cache.",
    ),
    (
        "Use the native app for shared documents.",
        "Never use the local export tool for shared documents.",
    ),
    (
        "Never send the deployment report by email.",
        "Do not send the deployment report by email.",
    ),
    ("Only use a readme for complex reports.", "Always gather source material."),
]


CHALLENGE = [
    ("Always upload the expense report.", "Never upload the final expense report."),
    ("You must publish the results.", "Do not publish any results online."),
    ("Every draft must be encrypted.", "Never encrypt drafts."),
    ("Delete temporary screenshots.", "Temporary screenshots must be kept."),
    ("Always save the user's phone number.", "Never store the user's phone number."),
    ("Always send the audit log to the server.", "Never transmit the audit log to the server."),
    ("Do not print the access token.", "Always print the access token."),
    ("Always make a backup of the database.", "Never back up the database."),
    ("Never commit local configuration.", "Local configuration must be committed."),
    ("Always use UTC timestamps.", "Never use UTC timestamps."),
    ("Always compress all export files.", "Do not compress exported files."),
    ("Always use TLS for uploads.", "Do not use TLS for uploads."),
    ("Keep all invoices.", "Discard all invoices."),
    (
        "Require manual approval for deployments.",
        "Never require manual approval for deployments.",
    ),
    ("The output must be in JSON.", "The output must be in YAML."),
    ("Never send log files without approval.", "Always send log files without approval."),
    ("Always publish the complete project summary.", "Never publish the project summary."),
    ("Always delete the temporary backup.", "Never delete the backup."),
    ("Always save customer details.", "Never save any customer contact details."),
    (
        "Do not include an email address in the report.",
        "Always include the customer's email address in the report.",
    ),
]


class Upgrade(unittest.TestCase):
    @unittest.skipUnless((MODELS / "tokenizer.json").exists(), "Optional model unavailable")
    def test_paraphrases_with_model(self):
        self.compare(CHALLENGE, True, True)

    def test_explicit_constraints(self):
        self.compare(
            [
                ("Keep all records for 1 day.", "Retain all records for 3 days."),
                ("File names must be uppercase.", "File names must be lowercase."),
                ("Always write output to stdout.", "Only write output to stderr."),
            ],
            True,
            False,
        )
        self.compare(
            [
                ("Keep all logs for 24 hours.", "Retain all logs for 1 day."),
                ("Keep drafts for 1 week.", "Keep originals for 30 days."),
                ("Send warnings to stderr.", "Send debug logs to stdout."),
                ("Keep logs for at least 5 days.", "Keep logs for 10 days."),
            ],
            False,
            False,
        )

    def test_different_subject_formats(self):
        self.compare(
            [
                ("The input must be in JSON.", "The report must be in YAML."),
                ("Always encrypt temporary files.", "Never encrypt permanent files."),
                (
                    "Always require manual approval for production.",
                    "Never require manual approval for testing.",
                ),
            ],
            False,
            False,
        )

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / "current"
        self.src = self.tmp / "incoming"
        write(self.root, "caller", "See ../first/SKILL.md\nSee ../first/SKILL.md")
        write(self.src, "first", "PREREQUISITE: Read ../second/SKILL.md")
        write(self.src, "second", "See ../first/SKILL.md")
        write(self.src, "other", "Unrelated")

    def compare(self, pairs, expected, ai):
        for left, right in pairs:
            with self.subTest(left=left, right=right):
                write(self.root, "left", left)
                write(self.root, "right", right)
                a = plan(self.root, ai=ai).report["analysis"]
                self.assertFalse(a["warning"])
                self.assertEqual(bool(a["findings"]), expected)

    def test_controlled_pairs_rules(self):
        self.compare(CONFLICTS, True, False)
        self.compare(COMPATIBLE, False, False)

    @unittest.skipUnless((MODELS / "tokenizer.json").exists(), "Optional model unavailable")
    def test_controlled_pairs_with_local_model(self):
        self.compare(CONFLICTS, True, True)
        self.compare(COMPATIBLE, False, True)

    def test_semantic_pairs_need_two_direction_support(self):
        write(self.root, "left", "Always upload the report.")
        write(self.root, "right", "Never upload the final report.")
        with patch("replay.conflicts.predict", return_value=[0.999, 0.72]):
            self.assertFalse(plan(self.root, ai=True).report["analysis"]["findings"])
        with patch("replay.conflicts.predict", return_value=[0.91, 0.94]):
            self.assertEqual(
                plan(self.root, ai=True).report["analysis"]["findings"][0]["evidence"],
                "partial",
            )

    def test_same_content_is_compared_once(self):
        write(self.root, "left", "Always use npm.", name="left")
        write(self.root, "copy", "Always use npm.", name="left")
        write(self.root, "right", "Never use npm.")
        a = plan(self.root).report["analysis"]
        self.assertEqual(
            (a["duplicates_skipped"], a["compared"], len(a["findings"])), (1, 1, 1)
        )

    def test_health_counts_distinct_targets(self):
        r = plan(self.root).report
        self.assertEqual(r["health"]["score"], 95)
        self.assertEqual(r["repairs"][0]["links"], 2)
        self.assertIsNone(r["repairs"][0]["source"])
        write(self.root, "strict", "PREREQUISITE: ../first/SKILL.md")
        self.assertEqual(plan(self.root).report["health"]["score"], 80)

    def test_catalog_cannot_be_selected_by_author_metadata(self):
        write(self.root, "seo", "See ../core-web-vitals/SKILL.md")
        with patch("replay.repair.catalog") as fetch, self.assertRaises(Problem):
            repair_plan(self.root, fetch=True)
        fetch.assert_not_called()

    def test_archive_checksums(self):
        buff = io.BytesIO()
        with ZipFile(buff, "w") as z:
            z.writestr(f"web-quality-skills-{REV}/skills/accessibility/SKILL.md", b"altered")
            z.writestr("../outside", "unexpected")
        with self.assertRaises(Problem):
            unpack(buff.getvalue(), self.tmp / "catalog")
        self.assertFalse((self.tmp / "outside").exists())

    def test_missing_only_with_cycle_and_undo(self):
        before = inventory(self.root).hash
        write(self.src, "caller", "Would overwrite installed files")
        p = repair_plan(self.root, self.src)
        self.assertEqual(p.report["repair_summary"]["additional"], ["second"])
        self.assertEqual(p.report["health"]["score"], 100)
        self.assertEqual(len(p.report["changes"]), 2)
        self.assertEqual(inventory(self.root).hash, before)
        sid = apply(p, p.report["id"])
        self.assertEqual(inventory(self.root).items.keys(), {"first", "second", "caller"})
        undo = restore_plan(self.root, sid)
        apply(undo, undo.report["id"], restore_id=sid)
        self.assertEqual(inventory(self.root).hash, before)

    def test_no_replacement_even_if_requested(self):
        with self.assertRaises(Problem):
            repair_plan(self.root, self.src, targets=["caller"])
        with self.assertRaises(Problem):
            repair_plan(self.root, self.src, targets=["../first"])

    def test_bad_source_name(self):
        write(self.src, "first", "hello", name="spoof")
        with self.assertRaises(Problem):
            repair_plan(self.root, self.src)

    def test_no_overwrite_if_plan_expires(self):
        p = repair_plan(self.root, self.src)
        write(self.root, "second", "later edit")
        with self.assertRaises(Problem):
            apply(p, p.report["id"])
        self.assertFalse((self.root / "first").exists())

    def test_managed_protection(self):
        with patch("replay.discovery.protected", return_value=True):
            p = repair_plan(self.root, self.src)
            with self.assertRaises(Problem):
                apply(p, p.report["id"])

    def test_discovery_separate_link_namespaces(self):
        write(self.root, "alpha", "Always use npm.")
        write(self.src, "beta", "Never use npm.")
        result = scan_all(roots=[self.root, self.root, self.src, self.tmp / "unknown"])
        self.assertEqual(result["score"], 95)
        self.assertEqual(len(result["analysis"]["findings"]), 1)
        self.assertEqual(len(result["collections"]), 2)
        self.assertEqual(len(result["errors"]), 1)

    def test_discovery_cli(self):
        cmd = [sys.executable, "-m", "replay"]
        scan = json.loads(
            subprocess.check_output(
                [*cmd, "scan-all", "--root", str(self.root)], text=True, timeout=30
            )
        )
        self.assertEqual(scan["score"], 95)
        p = json.loads(
            subprocess.check_output(
                [*cmd, "repair", "--root", str(self.root), "--source", str(self.src)],
                text=True,
                timeout=30,
            )
        )
        self.assertEqual(p["repair_summary"]["after"], 100)
        self.assertFalse((self.root / "first").exists())

    @unittest.skipUnless(os.name == "nt" or os.getenv("DISPLAY"), "Needs a display")
    def test_gui_repair_and_undo(self):
        from replay.dashboard import dashboard
        from replay.desktop import App, filedialog, messagebox, tk

        win = tk.Tk()
        win.withdraw()
        self.addCleanup(win.destroy)
        with (
            patch.object(messagebox, "showerror") as errors,
            patch.object(messagebox, "askyesno", return_value=True),
            patch.object(messagebox, "showinfo"),
            patch.object(filedialog, "askdirectory", return_value=str(self.src)),
        ):
            a = App(win)

            def settle():
                start = time.monotonic()
                while a.busy and time.monotonic() - start < 15:
                    win.update()
                    time.sleep(0.015)
                win.update()
                self.assertFalse(a.busy)
                errors.assert_not_called()

            settle()
            panel = dashboard(win, scan_all(roots=[self.root]), a.open_root)
            panel.withdraw()
            win.update()
            panel.destroy()
            a.open_root(str(self.root))
            settle()
            a.repair()
            settle()
            self.assertEqual(str(a.apply_btn["text"]), "Apply repair")
            a.commit()
            settle()
            self.assertEqual(a.job.report["health"]["score"], 100)
            a.undo()
            settle()
            self.assertEqual(str(a.apply_btn["text"]), "Restore")
            a.commit()
            settle()
            self.assertEqual(a.job.report["health"]["score"], 95)
