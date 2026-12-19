"""Compare explicit scope on the same dimension, such as runtime or product version."""

import re
from functools import lru_cache

AXES = (
    {"staging", "production", "testing", "development"},
    {"windows", "macos", "linux", "android", "ios"},
    {"local", "remote"},
    {"client", "server"},
    {"online", "offline"},
    {"sql", "mongodb", "nosql"},
)
HEADING = re.compile(r"^\s*(#{1,6})\s+(.{1,200})$")
LABEL = re.compile(r"^\s*(?:[-+*]|\d+[.)])?\s*\*\*([^*:\n]{2,80}):\*\*\s+")
VERSION = re.compile(
    r"\b([a-z][a-z0-9_.-]{1,30})\s+(?:orm\s+|version\s+)?v?(\d{1,3})(?:\.\d+)*\b(?![.+-]\d|[+%])"
)
GENERIC = {
    "step",
    "phase",
    "task",
    "part",
    "section",
    "level",
    "option",
    "example",
    "chapter",
    "version",
    "stage",
    "the",
    "for",
    "to",
    "in",
    "at",
    "and",
    "of",
    "by",
    "with",
    "from",
    "on",
    "using",
}


@lru_cache(maxsize=1024)
def dimensions(section):
    result = {}
    for label in section.lower().split(" / "):
        words = set(re.findall(r"[a-z0-9]+", label))
        for i, axis in enumerate(AXES):
            if subset := words & axis:
                result[i] = frozenset(subset)
        versions = {}
        for product, major in VERSION.findall(label):
            if product not in GENERIC:
                versions.setdefault(product, set()).add(major)
        for product, v in versions.items():
            if len(v) == 1:
                result[product] = frozenset(v)
    return result


def disjoint(left, right):
    a, b = dimensions(left), dimensions(right)
    return any(a[key].isdisjoint(b[key]) for key in a.keys() & b.keys())
