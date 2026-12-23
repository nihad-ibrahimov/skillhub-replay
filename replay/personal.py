"""Per-check inference cache and opt-in, example-assisted reranking."""

from .semantic import Index, embed, normalized, rerank


class Session:
    def __init__(self, examples=()):
        self.examples = examples
        self.vectors = {}
        self.pairs = {}

    def encode(self, texts):
        import numpy as np

        missing = list(dict.fromkeys(t for t in texts if t not in self.vectors))
        if missing:
            self.vectors.update(zip(missing, embed(missing), strict=True))
        return np.stack([self.vectors[t] for t in texts])

    def score(self, task, texts):
        missing = [t for t in texts if (task, t) not in self.pairs]
        if missing:
            self.pairs.update(
                zip(((task, t) for t in missing), rerank(task, missing), strict=True)
            )
        return [self.pairs[task, t] for t in texts]


class PersonalIndex(Index):
    def __init__(self, packages, ai, session):
        self.session = session
        super().__init__(packages, ai)

    def encode(self, texts):
        return self.session.encode(texts)

    def score_pairs(self, task, texts):
        return self.session.score(task, texts)

    def rank(self, items, task):
        ranked = super().rank(items, task)
        return self.personalize(items, task, ranked)

    def personalize(self, items, task, ranked):
        """Apply small preference adjustments to the three leading candidates."""
        if (
            not self.session.examples
            or self.vectors is None
            or not ranked
            or ranked[0]["score"] == 1
        ):
            return ranked
        # Never use the expected answer of a test as training data. Reject ties between
        # different examples, exact duplicates, stale labels and ambiguous skill names.
        examples = [
            e for e in self.session.examples if normalized(e["task"]) != normalized(task)
        ]
        if not examples:
            return ranked
        v = self.encode([task] + [e["task"] for e in examples])
        votes = {}
        for e, sim in zip(examples, v[1:] @ v[0], strict=True):
            target = e["expected"]
            votes[target] = max(votes.get(target, -1), float(sim))
        order = sorted(votes, key=votes.get, reverse=True)
        best = order[0]
        strength = votes[best]
        if strength < 0.50 or (len(order) > 1 and strength - votes[order[1]] < 0.10):
            return ranked
        candidates = [k for k, p in items.items() if k == best or p.name == best]
        if len(candidates) != 1:
            return ranked
        for row in ranked[:3]:
            if row["folder"] == candidates[0]:
                leader = ranked[0]
                if leader is not row:
                    # A shared product name can dominate a prompt embedding. Protect precise
                    # title matches and strong evidence from the independent cross-encoder.
                    title = set(normalized(items[leader["folder"]].name).split())
                    if title and title <= set(normalized(task).split()):
                        return ranked
                    if (leader["relevance"] or 0) - (row["relevance"] or 0) > 0.25:
                        return ranked
                    if leader["score"] - row["score"] > 0.16:
                        return ranked
                row["example_similarity"] = round(strength, 3)
                row["original_score"] = row["score"]
                row["score"] = round(
                    min(0.99, row["score"] + min(0.16, (strength - 0.39) * 0.57)), 3
                )
                ranked.sort(key=lambda x: -x["score"])
                break
        return ranked
