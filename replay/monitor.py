"""Opt-in background monitoring of an installed collection. No automatic writes."""

from queue import Empty, Queue
from threading import Thread

from .engine import plan
from .inspector import updates
from .inventory import inventory
from .palette import colors as c


def changed(previous, ai):
    if inventory(previous.root).hash == previous.hash:
        return None
    job = plan(previous.root, ai=ai)
    return job, updates(previous.items, job.current.items)


class Monitor:
    def __init__(self, app):
        self.app = app
        self.active = False
        self.pending = None
        self.last = []
        self.generation = 0

    def toggle(self):
        self.active = not self.active
        self.generation += 1
        if self.pending is not None:
            self.app.win.after_cancel(self.pending)
            self.pending = None
        self.app.render()
        if self.active:
            self.schedule()

    def eligible(self):
        a = self.app
        return bool(
            a.job
            and not a.demo
            and not (
                a.repair_mode
                or a.restore_id
                or a.paths.get("source")
                or a.removed
                or a.accepted
                or a.paths.get("baseline")
            )
        )

    def schedule(self):
        if self.active:
            self.pending = self.app.win.after(15000, self.check)

    def check(self):
        if not self.active:
            return
        self.pending = None
        app = self.app
        if app.busy or not self.eligible():
            self.schedule()
            return
        job = app.job
        generation = self.generation
        ai = app.ai.get()
        queue = Queue()

        def run():
            try:
                queue.put(changed(job.current, ai))
            except Exception as e:
                queue.put(e)

        def finish():
            if generation != self.generation:
                return
            try:
                result = queue.get_nowait()
            except Empty:
                self.pending = app.win.after(150, finish)
                return
            self.pending = None
            if app.job is job and not app.busy and self.eligible():
                if isinstance(result, Exception):
                    self.toggle()
                    app.footnote.config(text="Watch stopped · Rescan the folder", fg=c.RED)
                    return
                if result:
                    current, self.last = result
                    app.loaded((current, app.snapshots))
            self.schedule()

        Thread(target=run, daemon=True).start()
        finish()
