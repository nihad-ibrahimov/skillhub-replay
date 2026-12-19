"""Guarded directory swaps with a sibling history and recoverable originals."""

import json
import os
import re
import shutil
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .engine import plan
from .inventory import Problem, fingerprint, inventory, linked, segment


def sidecar(root):
    root = Path(root).resolve()
    if root == root.parent:
        raise Problem("A filesystem root cannot be a target.")
    p = root.with_name("." + root.name + "-replay")
    if p.is_symlink() or p.is_junction() or (p.exists() and (linked(p) or not p.is_dir())):
        raise Problem("History path is not an ordinary directory.")
    if p.exists():
        marker = p / "REPLAY"
        if (
            not marker.is_file()
            or linked(marker)
            or marker.read_bytes() != b"skillhub-replay-v1"
        ):
            raise Problem("Unrecognized history directory. Refusing to write.")
    return p


@contextmanager
def lock(root):
    p = sidecar(root)
    if not p.exists():
        p.mkdir(mode=0o700)
        (p / "REPLAY").write_bytes(b"skillhub-replay-v1")
    guard = p / "LOCK"
    try:
        guard.mkdir()
    except FileExistsError:
        raise Problem("History is locked. Inspect any interrupted operation first.") from None
    try:
        if any(
            (d / "pending.json").exists() for d in p.iterdir() if d.is_dir() and not linked(d)
        ):
            raise Problem(
                "Interrupted transaction. Inspect pending.json and backups before proceeding."
            )
        yield p
    finally:
        guard.rmdir()


def manifest(root, sid):
    if not re.fullmatch("[a-f0-9]{64}", sid):
        raise Problem("Invalid snapshot ID.")
    d = sidecar(root) / sid
    f = d / "complete.json"
    if not d.is_dir() or linked(d) or not f.is_file() or linked(f):
        raise Problem("Snapshot is missing or incomplete.")
    data = json.loads(f.read_text(encoding="utf8"))
    if fingerprint(data) != sid or data["root"] != str(Path(root).resolve()):
        raise Problem("Snapshot does not match this directory or its ID.")
    return data


def history(root):
    p = sidecar(root)
    if not p.exists():
        return []
    result = []
    for d in p.iterdir():
        if not d.is_dir() or linked(d) or not re.fullmatch("[a-f0-9]{64}", d.name):
            continue
        if (d / "complete.json").exists():
            m = manifest(root, d.name)
            result.append(
                dict(
                    id=d.name,
                    time=m["time"],
                    action=m["action"],
                    folders=sorted(m["before"]),
                )
            )
        else:
            result.append(dict(id=d.name, time="", action="incomplete", folders=[]))
    return sorted(result, key=lambda x: x["time"], reverse=True)


def restore_plan(root, sid, ai=False):
    m = manifest(root, sid)
    backup = sidecar(root) / sid / "original"
    if not backup.is_dir() or linked(backup):
        raise Problem("Invalid backup directory.")
    for key in m["before"]:
        segment(key)
    snap = inventory(backup)
    if snap.skips or {k: v.hash for k, v in snap.items.items()} != {
        k: h for k, h in m["before"].items() if h
    }:
        raise Problem("Backup contents changed.")
    p = plan(
        root,
        backup if snap.items else None,
        remove=[k for k, h in m["before"].items() if not h],
        ai=ai,
    )
    for k, expected in m["after"].items():
        live = p.current.items.get(k)
        if (live.hash if live else None) != expected:
            raise Problem(f"Refusing to overwrite later edits in {k}.")
    return p


def check(path, expected):
    if not expected:
        if os.path.lexists(path):
            raise Problem("Unexpected existing directory: " + path.name)
        return
    c = inventory(path, source=True)
    if (
        c.skips
        or len(c.items) != 1
        or c.items.get(path.name) is None
        or c.items[path.name].hash != expected
    ):
        raise Problem("Files changed during operation: " + path.name)


def apply(preview, confirm, *, restore_id=None):
    from .discovery import protected

    root = preview.current.root
    if protected(root):
        raise Problem("This managed collection is read-only.")
    if confirm != preview.report["id"]:
        raise Problem("Confirmation must match the full preview ID.")
    if preview.report["blocked"] or not preview.report["changes"]:
        raise Problem("Plan is blocked or has no changes.")
    with lock(root) as store:
        fresh = (
            restore_plan(root, restore_id, ai=preview.options["ai"])
            if restore_id
            else plan(**preview.options)
        )
        r = fresh.report
        if r["id"] != confirm or r["blocked"]:
            raise Problem("Preview expired. Scan again.")
        before = {c["folder"]: c["before"] for c in r["changes"]}
        after = {c["folder"]: c["after"] for c in r["changes"]}
        m = dict(
            time=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            root=str(root),
            before=before,
            after=after,
            action="restore" if restore_id else "apply",
            nonce=uuid.uuid4().hex,
            preview=confirm,
        )
        sid = fingerprint(m)
        d = store / sid
        d.mkdir(mode=0o700)
        original, staging = d / "original", d / "staging"
        original.mkdir()
        staging.mkdir()
        journal = d / "pending.json"
        journal.write_text(json.dumps(m, indent=2), encoding="utf8")
        moved, added = [], []
        try:
            for k, h in after.items():
                if h:
                    pkg = fresh.after[k]
                    check(pkg.path, h)
                    shutil.copytree(pkg.path, staging / k, symlinks=True)
                    check(staging / k, h)
            for k, h in before.items():
                check(root / k, h)
                if h:
                    (root / k).rename(original / k)
                    moved.append(k)
                    check(original / k, h)
                if after[k]:
                    check(root / k, None)
                    (staging / k).rename(root / k)
                    added.append(k)
                    check(root / k, after[k])
            journal.rename(d / "complete.json")
        except BaseException:
            for k in reversed(added):
                (root / k).rename(staging / k)
            for k in reversed(moved):
                check(root / k, None)
                (original / k).rename(root / k)
            journal.rename(d / "rolled-back.json")
            raise
    return sid
