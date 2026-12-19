import asyncio
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from replay.inventory import inventory

DEMO = Path(__file__).resolve().parents[1] / "demo"


class InterfaceTests(unittest.TestCase):
    def test_mcp_stdio(self):
        from mcp import ClientSession
        from mcp.client.stdio import StdioServerParameters, stdio_client

        async def run():
            params = StdioServerParameters(
                command=sys.executable,
                args=[
                    "-m",
                    "replay",
                    "mcp",
                    "--root",
                    str(DEMO / "current"),
                    "--source",
                    str(DEMO / "incoming"),
                ],
            )
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as client:
                    await client.initialize()
                    result = await client.list_tools()
                    self.assertEqual(
                        {t.name for t in result.tools},
                        {"scan", "preview_install", "preview_remove"},
                    )
                    for tool, opts, token in [
                        ("scan", {"section": "skills"}, "publish"),
                        (
                            "preview_install",
                            {"section": "conflicts"},
                            "contradiction_score",
                        ),
                        ("preview_remove", {"folders": ["brief"]}, "archive"),
                        ("preview_remove", {"folders": ["../../"]}, "error"),
                    ]:
                        res = await client.call_tool(tool, opts)
                        body = str(res.content)
                        self.assertIn(token, body)
                        self.assertNotIn("uploaded to the cloud", body)
                        self.assertNotIn("Prepare a release summary", body)
                        self.assertNotIn(str(DEMO), body)

        asyncio.run(asyncio.wait_for(run(), timeout=50))

    @unittest.skipUnless(os.name == "nt" or os.getenv("DISPLAY"), "Needs a display")
    def test_desktop_workflow(self):
        from tkinter import messagebox

        from replay.desktop import App, tk

        with (
            tempfile.TemporaryDirectory() as d,
            patch.object(messagebox, "showinfo"),
            patch.object(messagebox, "askyesno", return_value=True),
            patch.object(messagebox, "showerror") as errors,
        ):
            root = tk.Tk()
            self.addCleanup(root.destroy)
            root.withdraw()

            def settle():
                start = time.monotonic()
                while a.busy and time.monotonic() - start < 15:
                    root.update()
                    time.sleep(0.02)
                root.update()
                self.assertFalse(a.busy)
                errors.assert_not_called()

            a = App(root)
            settle()
            self.assertEqual(str(a.apply_btn["state"]), "disabled")
            self.assertIn("changed", a.text.get("1.0", "end"))
            graph = a.graph()
            graph.withdraw()
            root.update()
            graph.destroy()
            for t in a.tabs:
                a.select(t)
                root.update()
            local = Path(d) / "skills"
            shutil.copytree(DEMO / "current", local)
            orig = inventory(local).hash
            a.local = [str(local)]
            a.quick()
            settle()
            a.select("Skills")
            a.query.set("brief")
            self.assertEqual(len(a.visible), 1)
            a.action()
            settle()
            self.assertEqual(len(a.visible), 2)
            self.assertEqual(inventory(local).hash, orig)
            a.commit()
            settle()
            self.assertFalse((local / "brief").exists())
            a.select("History")
            a.action()
            settle()
            a.commit()
            settle()
            self.assertEqual(orig, inventory(local).hash)
