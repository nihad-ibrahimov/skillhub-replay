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
