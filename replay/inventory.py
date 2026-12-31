"""Bounded, read-only discovery. Treat skill content as untrusted data."""

import json
import re
import stat
import unicodedata
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path

import yaml

MAX_FILES = 24000
MAX_BYTES = 256 * 1024**2
EXCLUDE = {".git", ".hg", ".svn", "node_modules", ".venv", "__pycache__"}
WORKSPACES = {".gemini", ".github", ".agents", ".claude", ".codex"}


class Problem(ValueError):
    pass


def path_key(value):
    return unicodedata.normalize("NFC", value).casefold()


def portable(name):
    return re.sub(r"[^\w.-]+", "-", path_key(name)).strip("-")


def segment(name):
    if (
        not name
        or name in {".", ".."}
        or name.rstrip(" .") != name
        or re.search(r'[\\/:*?"<>|\x00-\x1f]', name)
        or re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", name)
    ):
        raise Problem("Unsupported file or directory name")
    return name


def digest(data):
    return sha256(data).hexdigest()


def fingerprint(parts):
    return digest(json.dumps(parts, sort_keys=True, ensure_ascii=True).encode())


def linked(path):
    return (
        path.is_symlink()
        or path.is_junction()
        or bool(
            getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        )
    )


def header(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, 0, "Missing YAML header"
    end = next(
        (i for i, s in enumerate(lines[1:256], 1) if s.strip() == "---" and not s[0].isspace()),
        None,
    )
    if end is None:
        return {}, 0, "Unclosed YAML header"
    try:
        raw = "\n".join(lines[1:end])
        if len(raw) > 32000:
            raise ValueError
        for ev in yaml.parse(raw, Loader=yaml.SafeLoader):
            if isinstance(ev, yaml.events.AliasEvent):
                raise ValueError
        meta = yaml.safe_load(raw)
        if not isinstance(meta, dict):
            raise ValueError
        if not all(
            isinstance(meta.get(k), str) and meta[k].strip() for k in ("name", "description")
        ):
            return meta, end + 1, "Missing name or description"
        return meta, end + 1, ""
    except (ValueError, yaml.YAMLError, RecursionError, OverflowError):
        return {}, end + 1, "Invalid or unsupported YAML"


@dataclass
class Package:
    folder: str
    path: Path
    files: dict
    docs: dict
    name: str
    meta: dict
    start: int
    issue: str
    hash: str
    # PR scans index the names of supporting files without reading their contents.
    unread_files: frozenset[str] = frozenset()
    shared: dict = field(default_factory=dict, repr=False, compare=False)

    def info(self):
        return dict(
            folder=self.folder,
            name=self.name,
            sha256=self.hash,
            files=len(self.files),
            description=str(self.meta.get("description", ""))[:350],
        )


@dataclass
class Catalog:
    root: Path
    items: dict
    skips: list
    blocked: set

    @property
    def hash(self):
        return fingerprint({k: v.hash for k, v in self.items.items()})


def inventory(location, *, source=False, repository=False):
    """Repository scans include dot directories and root skills, reading Markdown only."""
    root = Path(location).expanduser().absolute()
    if not root.is_dir() or linked(root):
        raise Problem("Choose an existing, non-linked directory.")
    root = root.resolve()
    found, skips, blocked = {}, [], set()
    unowned = set()
    visited, size = 0, 0

    def skip(path, reason, owner=None):
        skips.append(dict(path=path.relative_to(root).as_posix(), reason=reason))
        if owner:
            blocked.add(owner)

    def walk(directory, depth=0, group=None):
        nonlocal visited, size
        if depth > 28:
            raise Problem("Directory nesting exceeds 28. Choose a narrower root.")
        entries = sorted(directory.iterdir(), key=lambda p: p.name)
        visited += len(entries)
        if visited > MAX_FILES:
            raise Problem("Too many entries. Select a smaller collection.")
        top = group is None
        if top and any(p.name == "SKILL.md" for p in entries):
            if directory == root and not source and not repository:
                raise Problem(
                    "Select the parent directory containing the installed skill folders."
                )
            key = segment(directory.name) if source else directory.relative_to(root).as_posix()
            if key in found:
                raise Problem(f"Two source directories would install as {key}. Select one.")
            group = (key, directory, {}, {}, set())
        for path in entries:
            if repository and path.name in EXCLUDE:
                continue
            # A project selection includes its skill folders, never the rest of
            # the hidden client configuration. Keep install-source discovery unchanged.
            if (
                top
                and not repository
                and not source
                and path.name in WORKSPACES
                and path.is_dir()
                and not linked(path)
            ):
                skills = path / "skills"
                if skills.is_dir() and not linked(skills):
                    walk(skills, depth + 2)
                    continue
            if (
                not repository
                and group is None
                and (
                    path.name in EXCLUDE
                    or (
                        path.name.startswith(".")
                        and path.name not in {".curated", ".experimental"}
                    )
                )
            ):
                if path.is_dir():
                    skip(path, "Hidden or tooling directory")
                continue
            owner = group[0] if group else None
            if linked(path):
                skip(path, "Link or junction excluded", owner)
                continue
            if path.name in EXCLUDE:
                skip(path, "Tooling directory excluded", owner)
                continue
            if path.is_dir():
                if group and not source and (path / "SKILL.md").is_file():
                    if not repository:
                        skip(path, "Nested skill indexed separately", owner)
                    walk(path, depth + 1)
                else:
                    walk(path, depth + 1, group)
            elif repository and path.name.casefold() == "skill.md" and path.name != "SKILL.md":
                skip(path, "Use exact spelling SKILL.md", owner)
            elif group is None:
                if path_key(path.name) == "skill.md":
                    skip(path, "Use exact spelling SKILL.md")
                elif not source and stat.S_ISREG(path.stat().st_mode):
                    unowned.add(path.relative_to(root).as_posix())
            elif repository and path.suffix.lower() != ".md":
                if stat.S_ISREG(path.stat().st_mode):
                    group[4].add(path.relative_to(group[1]).as_posix())
                continue
            elif not stat.S_ISREG(path.stat().st_mode):
                skip(path, "Non-regular file excluded", owner)
            else:
                segment(path.name)
                key, base, files, docs, _ = group
                rel = path.relative_to(base).as_posix()
                if rel.endswith("/SKILL.md"):
                    skip(path, "Nested skill inside package", owner)
                length = path.stat().st_size
                if size + length > MAX_BYTES or length > 32 * 1024**2:
                    raise Problem("Package exceeds scan budget. Select a smaller collection.")
                size += length
                data = path.read_bytes()
                files[rel] = digest(data)
                if path.suffix.lower() == ".md":
                    if len(data) > 1_000_000:
                        skip(path, "Markdown exceeds 1 MB", owner)
                        continue
                    try:
                        docs[rel] = data.decode("utf-8-sig")
                    except UnicodeDecodeError:
                        skip(path, "Markdown is not UTF-8", owner)
        if top and group:
            key, base, files, docs, unread = group
            meta, start, issue = header(docs.get("SKILL.md", ""))
            name = meta.get("name")
            if not isinstance(name, str) or not name.strip():
                name = base.name
            found[key] = Package(
                key,
                base,
                files,
                docs,
                name.strip(),
                meta,
                start,
                issue,
                fingerprint(files),
                frozenset(unread),
            )

    walk(root)
    if unowned:
        from .shared_files import shared_index

        index = shared_index(unowned)
        for package in found.values():
            package.shared = index
    return Catalog(root, found, skips, blocked)


def defaults():
    return [
        str(p)
        for name in [".codex", ".agents", ".claude", ".cursor"]
        if (p := Path.home() / name / "skills").is_dir()
    ]
