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
            from replay.intelligence import inspect_plan
            from replay.studio import PAGES

            assert PAGES
            analysis = inspect_plan(
                app.job, "Prepare a release summary for internal review", True
            )
            assert analysis["engine"] == "MiniLM embeddings"
            assert analysis["multilingual"] and analysis["e5"]
            from replay.turkish import translate

            assert translate("Türkçe metni İngilizceye çevir")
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
            root.destroy()
        except Exception:
            sys.exit(1)
    else:
        launch()
