"""Windowed bundle entry. Self-test opens no visible window."""

import sys

from replay.desktop import App, launch

if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        try:
            from tkinter import Tk

            root = Tk()
            root.withdraw()
            app = App(root)

            def finish():
                if app.busy:
                    root.after(75, finish)
                else:
                    root.quit()

            root.after(75, finish)
            root.after(30000, root.quit)
            root.mainloop()
            assert app.job and not app.busy
            r = app.job.report
            assert r["analysis"]["findings"][0]["contradiction_score"] > 0.9
            assert len(r["changes"]) == 2
            from replay.cases import SAMPLE, import_log
            from replay.checks import Replay
            from replay.lab import ROOT

            replay = Replay(app.job, SAMPLE)
            assert replay.investigate(0)["edits"][0]["passed"]
            assert replay.smart()["selected"] == ["outline"]
            assert len(import_log(ROOT / "demo/activity.jsonl")["events"]) == 4
            assert (ROOT / ".github/workflows/skill-check.yml").is_file()
            from replay.intelligence import inspect_plan
            from replay.studio import PAGES

            assert PAGES
            analysis = inspect_plan(
                app.job, "Prepare a release summary for internal review", True
            )
            assert analysis["engine"] == "MiniLM embeddings"
            assert analysis["reranked"] and not analysis["warning"]
            assert analysis["simulation"]["before"]["conflicts"] == 0
            assert analysis["simulation"]["after"]["conflicts"] == 1
            assert analysis["simulation"]["after"]["signals"]["sharing"] == 1
            for key in app.tabs:
                app.select(key)
                root.update()
            app.select("Review")
            app.query.set("Conflict")
            root.update()
            assert "NLI scores" in app.text.get("1.0", "end")
            window = app.graph()
            window.withdraw()
            view = window.map_view
            assert view.select.get() == "All skills"
            assert len(view.net.groups) == 1
            view.choose("brief")
            view.toggle_preview()
            assert view.affected == {"archive": 2, "publish": 1, "outline": 1}
            window.destroy()
            tour = app.quick_tour()
            assert tour.win.winfo_exists()
            for step in range(1, 5):
                tour.next.invoke()
                assert tour.step == step
            assert tour.plan["held"] == ["brief"]
            tour.close()
            # Exercise the packaged library with only the bundled sample.
            from replay.shelf import Shelf

            app.shelf = shelf = Shelf(app, [app.job.current.root])

            def wait_for_shelf():
                import time

                end = time.monotonic() + 20
                while shelf.busy and time.monotonic() < end:
                    root.update()
                    time.sleep(0.025)
                root.update()
                assert not shelf.busy

            wait_for_shelf()
            assert shelf.model.ai and len(shelf.keys) == 3
            assert len(shelf.choices) == 3
            shelf.discover_btn.invoke()
            assert shelf.suggestions
            shelf.suggestions[0].invoke()
            shelf.test_btn.invoke()
            wait_for_shelf()
            assert shelf.result is not None and shelf.key in shelf.tried
            shelf.close()
            root.destroy()
        except Exception:
            sys.exit(1)
    else:
        launch()
