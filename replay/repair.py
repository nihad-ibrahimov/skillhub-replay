"""Opt-in fetch of pinned files or repair from a user-selected local collection."""

import tempfile
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from .catalog import INDEX, REPO, REV
from .engine import plan, refs
from .inventory import Problem, digest, inventory, linked, path_key


def unpack(data, dest):
    # Only manifest paths are ever used for writing. ZIP filenames never become destinations.
    with ZipFile(BytesIO(data)) as z:
        for folder, files in INDEX.items():
            for rel, expected in files.items():
                info = z.getinfo(f"{REPO.split('/')[-1]}-{REV}/skills/{folder}/{rel}")
                if info.file_size > 2_000_000:
                    raise Problem("Archive member too large.")
                raw = z.read(info)
                if digest(raw) != expected:
                    raise Problem("Catalog checksum mismatch.")
                p = dest / folder / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                with p.open("xb") as out:
                    out.write(raw)


def checked(c):
    if c.skips or c.blocked or {k: v.files for k, v in c.items.items()} != INDEX:
        raise Problem("The catalog copy differs from its pinned files. Choose a clean copy.")
    return c.root


def catalog(cache=None):
    base = Path(cache) if cache else Path.home() / ".cache" / "skillhub-replay"
    if base.is_symlink() or base.is_junction():
        raise Problem("Invalid catalog directory.")
    base.mkdir(parents=True, exist_ok=True)
    if linked(base):
        raise Problem("Linked catalog directory.")
    dest = base / REV
    if not dest.exists():
        with urlopen(f"https://codeload.github.com/{REPO}/zip/{REV}", timeout=30) as response:
            data = response.read(5_000_001)
        if len(data) > 5_000_000:
            raise Problem("Catalog download too large.")
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            stage = Path(tmp) / "verified"
            try:
                unpack(data, stage)
            except (BadZipFile, KeyError) as exc:
                raise Problem("Incomplete catalog archive.") from exc
            checked(inventory(stage))
            stage.rename(dest)
    return checked(inventory(dest))


def repair_plan(root, source=None, *, fetch=False, targets=(), ai=False, cache=None):
    if bool(source) == bool(fetch):
        raise Problem("Choose a local collection or explicitly request the pinned download.")
    start = plan(root)
    eligible = {
        r["target"] for r in start.report["repairs"] if not fetch or r["source"] == REPO
    }
    if not eligible or set(targets) - eligible:
        raise Problem("No eligible missing target for this source.")
    if fetch:
        source = catalog(cache)
    src = inventory(source, source=True)
    if fetch:
        checked(src)
    pending = set(targets or eligible)
    selected = set()
    present = start.current.items
    missing = set()
    while pending:
        k = pending.pop()
        if k in present or k in selected:
            continue
        pkg = src.items.get(k)
        if not pkg:
            missing.add(k)
            continue
        if pkg.issue or path_key(pkg.name) != path_key(k) or k in src.blocked:
            raise Problem("Check incoming name, header and skipped files in " + k)
        selected.add(k)
        for _, _, _, target, _ in refs(pkg):
            if (
                target
                and not target.startswith(".")
                and "/" not in target
                and target not in present
            ):
                pending.add(target)
    if not selected:
        raise Problem("No matching missing skills in this collection.")
    job = plan(root, source, only=sorted(selected), ai=ai)
    if (
        start.current.hash != job.current.hash
        or job.source.hash != src.hash
        or any(c["action"] != "install" for c in job.report["changes"])
    ):
        raise Problem("Files changed during repair. Scan again.")
    job.report["repair_summary"] = dict(
        added=sorted(selected),
        additional=sorted(selected - set(targets or eligible)),
        unavailable=sorted(missing),
        source=REPO + "@" + REV if fetch else "Selected local folder",
        before=start.report["health"]["score"],
        after=job.report["health"]["score"],
    )
    return job
