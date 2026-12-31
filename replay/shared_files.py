"""References outside a package are hints, never files to install or execute."""

from collections import defaultdict

from .path_expr import DIRS

SHARED = {"_common", "common", "shared", "_shared"}


def inside(folder, target):
    parts = folder.split("/") if folder != "." else []
    while target.startswith("../"):
        if not parts:
            return False
        parts.pop()
        if parts and parts[-1] in {"plugins", "packages", "node_modules"}:
            return False
        target = target[3:]
    return True


def shared_index(names):
    """Index only unowned names, using full subpaths instead of basenames."""
    index = defaultdict(set)
    for name in names:
        parts = name.split("/")
        for i, part in enumerate(parts[:-1]):
            if part not in DIRS:
                continue
            target = "/".join(parts[i:])
            # Adjacent resource directory, or a shared directory with one optional namespace.
            index[("/".join(parts[:i]), target)].add(name)
            for j in (i - 1, i - 2):
                if j >= 0 and parts[j] in SHARED:
                    index[("/".join(parts[:j]), target)].add(name)
    return dict(index)


def shared_match(folder, target, index):
    """Accept only a unique candidate at the closest ancestor within this plugin."""
    if not index:
        return None
    parts = folder.split("/") if folder != "." else []
    if target.startswith("../"):
        up = 0
        while target.startswith("../"):
            up += 1
            target = target[3:]
        if not inside(folder, "../" * up + target):
            return None
        path = "/".join(parts[:-up] + [target])
        pieces = path.split("/")
        for i, part in enumerate(pieces[:-1]):
            if part in DIRS and path in index.get(
                ("/".join(pieces[:i]), "/".join(pieces[i:])), ()
            ):
                return path
        return None
    for depth in range(len(parts) - 1, -1, -1):
        if depth and parts[depth - 1] in {"plugins", "packages", "node_modules"}:
            break
        hits = index.get(("/".join(parts[:depth]), target))
        if hits:
            return next(iter(hits)) if len(hits) == 1 else None
    return None
