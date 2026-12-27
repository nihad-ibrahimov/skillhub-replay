"""Compare instruction text independently of routing metadata and package hashes."""

import re
from collections import Counter, defaultdict
from itertools import pairwise

from .inventory import digest

# Independent limits for approximate matching. Never truncate an exact comparison.
MAX_FEATURES = 500_000
MAX_HITS = 12_000_000
MAX_PAIRS = 100
FENCE = re.compile(r"^\s*(?:~~~|\x60\x60\x60)")
GUARD = re.compile(r"\b(?:never|not|always|must|forbid|allow|deny|without|only)\b", re.I)


def signals(body):
    """Use changes in examples or restriction words to explain similar templates."""
    code, inside = [], False
    for line in body.splitlines():
        if FENCE.match(line):
            inside = not inside
        elif inside and line.strip():
            code.append(" ".join(line.split()))
    return digest("\n".join(code).encode()), digest(
        " ".join(GUARD.findall(body.lower())).encode()
    )


def body_review(items, *, identities=None):
    groups = defaultdict(list)
    features = {}
    evidence = {}
    frequencies = Counter()
    limited = False
    remaining = MAX_FEATURES
    for key, p in sorted(items.items()):
        if p.issue:
            continue
        body = "\n".join(p.docs["SKILL.md"].splitlines()[p.start :])
        normalized = " ".join(body.split())
        if not normalized:
            continue
        identity = digest(normalized.encode())
        if identities is not None:
            identities[key] = identity
        group = groups[identity]
        group.append(key)
        if len(group) > 1:
            continue
        if len(normalized) > 65536:
            limited = True
            continue
        pairs = set(pairwise(normalized.lower().split()))
        if len(pairs) < 12:
            continue
        if len(pairs) > remaining:
            limited = True
            continue
        remaining -= len(pairs)
        features[key] = pairs
        frequencies.update(pairs)
        evidence[key] = signals(body)

    # Count intersections via an inverted index. Ubiquitous templates can
    # otherwise generate a quadratic number of pairs for every phrase.
    postings = defaultdict(list)
    hits_left = MAX_HITS
    similar = []
    total_pairs = 0

    def rank(row):
        return -row["percent"], row["a"], row["b"]

    common = {pair for pair, freq in frequencies.items() if freq >= 4}
    for b, pairs in features.items():
        hits_left -= sum(len(postings[pair]) for pair in pairs)
        if hits_left < 0:
            limited = True
            break
        counts = Counter()
        for pair in pairs:
            counts.update(postings[pair])
            postings[pair].append(b)
        for a, hits in counts.items():
            # Sørensen–Dice coefficient on distinct adjacent word pairs.
            size = len(features[a]) + len(pairs)
            if 8 * hits < 3 * size:
                continue
            if evidence[a][0] != evidence[b][0]:
                reason = "Code examples differ"
            elif evidence[a][1] != evidence[b][1]:
                reason = "Rule wording differs"
            elif common and len(features[a] & pairs & common) * 2 >= hits:
                reason = "Shared template"
            else:
                reason = "Similar wording"
            similar.append(
                dict(
                    a=a, b=b, percent=min(99, (400 * hits + size) // (2 * size)), reason=reason
                )
            )
            total_pairs += 1
        if len(similar) > MAX_PAIRS * 10:
            similar = sorted(similar, key=rank)[:MAX_PAIRS]
    similar.sort(key=rank)
    matches = sorted((g for g in groups.values() if len(g) > 1), key=lambda g: (-len(g), g[0]))
    total = sum(map(len, groups.values()))
    return dict(
        compared=total,
        skipped=len(items) - total,
        unique=len(groups),
        extra=total - len(groups),
        groups=matches,
        similar=similar[:MAX_PAIRS],
        similar_count=total_pairs,
        limited=limited,
    )
