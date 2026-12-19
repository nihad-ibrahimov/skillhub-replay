"""Read-only dependency map for the projected collection. No skill code is run."""

import re
from collections import Counter, defaultdict, deque
from dataclasses import dataclass

TOPICS = {
    "Web & UI": "web website seo accessibility frontend css html react vue vitals wcag ui",
    "Documents": "pdf document documents docx word powerpoint slides presentations",
    "Data & analytics": "data analytics charts excel spreadsheet spreadsheets sql database pandas",
    "Development": "python coding code github git debugging testing developer",
    "Design & media": "image images design figma video audio media graphics",
    "Cloud & deployment": "azure aws cloud deployment deploy docker cloudflare workers",
    "Writing & review": "publish brief writing editing editorial outline report summary",
}
BROKEN = {"outside", "missing", "broken"}


def title(key):
    return key.rsplit("/", 1)[-1] or key or "Outside collection"


def group_title(keys, items, hub):
    scores = Counter()
    for key in keys:
        pkg = items[key]
        name = set(re.findall("[a-z]+", title(key).lower()))
        desc = set(re.findall("[a-z]+", str(pkg.meta.get("description", ""))[:240].lower()))
        for topic, words in TOPICS.items():
            topics = set(words.split())
            scores[topic] += 3 * len(name & topics) + len(desc & topics)
    topic, score = scores.most_common(1)[0]
    if score >= 3:
        return topic
    name = title(hub).replace("-", " ").replace("_", " ")
    return name[:1].upper() + name[1:]


@dataclass
class Group:
    label: str
    members: tuple
    hub: str


class Network:
    def __init__(self, job):
        self.names = sorted(job.after)
        self.reads = {k: set() for k in self.names}
        self.users = {k: set() for k in self.names}
        self.links = defaultdict(list)
        self.missing = defaultdict(set)
        self.review = set()
        self.conflicts = Counter()
        for edge in job.report["edges"]:
            a, b = edge["caller"], edge["target"]
            if a not in self.reads:
                continue
            if b not in self.reads or edge["status"] in BROKEN or not edge["after"]:
                self.missing[a].add(b)
                continue
            self.reads[a].add(b)
            self.users[b].add(a)
            self.links[a, b].append(edge)
            if not edge["accepted"] and (
                edge["verification"] == "different"
                or edge["status"] in ("changed", "resources changed")
            ):
                self.review.add((a, b))
        for row in job.report["analysis"]["findings"]:
            a, b = sorted(row[x]["folder"] for x in ("a", "b"))
            if a in self.reads and b in self.reads:
                self.conflicts[a, b] += 1
        self.near = {k: self.reads[k] | self.users[k] for k in self.names}
        self.isolated = [k for k in self.names if not self.near[k]]
        self.groups = []
        seen = set(self.isolated)
        for name in self.names:
            if name in seen:
                continue
            connected = self.walk(name, self.near)
            seen.update(connected)
            members = tuple(sorted(connected))
            hub = max(members, key=lambda k: len(self.near[k]))
            self.groups.append(Group(group_title(members, job.after, hub), members, hub))
        self.groups.sort(key=lambda g: (-len(g.members), g.members))

    @staticmethod
    def walk(start, adjacency):
        """Shortest hop counts, including the start even in a cycle."""
        distance = {start: 0}
        queue = deque([start])
        while queue:
            key = queue.popleft()
            for nxt in adjacency[key]:
                if nxt not in distance:
                    distance[nxt] = distance[key] + 1
                    queue.append(nxt)
        return distance

    def impact(self, key):
        distances = self.walk(key, self.users)
        del distances[key]
        return distances

    def suggestions(self, items):
        """Only show model-backed similarities. Keep the overlay sparse."""
        from .intelligence import opposite, overlap
        from .semantic import Index

        if len(items) > 600:
            return {}, "AI links support up to 600 skills."
        if len(items) < 2:
            return {}, "At least two skills are needed."
        index = Index(items.values(), True)
        if index.vectors is None:
            return {}, "Local AI model unavailable."
        # Two tools may be related without being duplicates. Supplement the stricter
        # overlap detector only when the summaries are each other's closest match.
        candidates = {
            tuple(sorted((r["a"], r["b"]))): r["similarity"] for r in overlap(items, index)
        }
        names = sorted(items)
        ids = [index.id(items[k]) for k in names]
        vectors = index.vectors[ids]
        scores = vectors @ vectors.T
        for i in range(len(names)):
            scores[i, i] = -1
        best = scores.argmax(axis=1)
        for i, j in enumerate(best):
            if j <= i or best[j] != i or scores[i, j] < 0.75:
                continue
            a, b = index.words[ids[i]], index.words[ids[j]]
            if not opposite(a, b) and len(a & b) >= 2:
                candidates[names[i], names[j]] = min(1.0, round(float(scores[i, j]), 3))
        pairs = {}
        degree = Counter()
        for (a, b), score in sorted(candidates.items(), key=lambda kv: (-kv[1], kv[0])):
            if b in self.near[a] or max(degree[a], degree[b]) >= 2:
                continue
            pairs[a, b] = score
            degree.update([a, b])
        return pairs, ""


# Logical canvas units. Layout remains stable while zooming or selecting a node.
W, H, DX, DY = 174, 40, 242, 64


def columns(group, graph):
    """Expand from the hub, placing callers left and targets right when possible."""
    levels = {group.hub: 0}
    queue = deque([group.hub])
    buckets = defaultdict(list)
    counts = Counter()
    while queue:
        key = queue.popleft()
        level = levels[key]
        buckets[level].append(key)
        for other in sorted(graph.near[key], key=lambda k: (-len(graph.near[k]), k)):
            if other in levels:
                continue
            if level:
                side = 1 if level > 0 else -1
            elif other in graph.reads[key] and other in graph.users[key]:
                side = 1 if counts[1] <= counts[-1] else -1
            else:
                side = 1 if other in graph.reads[key] else -1
            levels[other] = level + side
            counts[levels[other]] += 1
            queue.append(other)
    return [buckets[i] for i in sorted(buckets) if buckets[i]]


def layout(graph, width):
    """Each weak component gets its own card. Isolates share a compact grid."""
    groups = [(g, columns(g, graph)) for g in graph.groups]
    widest = max((len(cols) for _, cols in groups), default=1)
    # Align the cards for small collections without expanding a grid of isolates
    # to the width of an unusually long chain.
    width = max(460, width, (min(widest, 5) - 1) * (W + 40) + W + 80)
    cards, points = [], {}
    top = 0
    for i, (group, cols) in enumerate(groups, 1):
        count = len(cols)
        rows = max(map(len, cols))
        step = min(DX, max(W + 40, (width - W - 80) / max(1, count - 1)))
        span = (count - 1) * step
        size = max(width, span + W + 80)
        height = 110 + (rows - 1) * DY
        cards.append((top, size, height, f"{i:02}   {group.label}", len(group.members)))
        for col, names in enumerate(cols):
            x = (size - span) / 2 + col * step
            for row, name in enumerate(names):
                points[name] = (x, top + 66 + (row + (rows - len(names)) / 2) * DY)
        top += height + 14
    if graph.isolated:
        count = max(1, (width - 54) // (W + 24))
        rows = (len(graph.isolated) + count - 1) // count
        height = 110 + (rows - 1) * DY
        cards.append((top, width, height, "Isolated skills", len(graph.isolated)))
        for i, key in enumerate(graph.isolated):
            row, col = divmod(i, count)
            points[key] = (width / 2 + (col - (count - 1) / 2) * (W + 24), top + 66 + row * DY)
    return cards, points
