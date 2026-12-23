"""Compare immutable collections, isolate regressions and verify smaller update plans."""

from collections import Counter
from dataclasses import replace
from difflib import SequenceMatcher
from itertools import combinations

from .cases import validate
from .conflicts import analyze
from .engine import plan, refs
from .inspector import HIGH, permissions
from .intelligence import simulate
from .inventory import Problem, digest, fingerprint, header, portable
from .personal import PersonalIndex, Session

RISK = HIGH | {"External sharing", "File deletion", "Network", "Command execution"}
LIMIT = 600


def evidence(items, analysis, signals):
    """Ignore shifted line numbers but retain the identity and multiplicity of warnings."""
    rows = []

    def add(kind, key, locations):
        rows.append(dict(kind=kind, key=(kind, key), locations=locations))

    for pair in analysis["findings"]:
        sources = [pair["a"], pair["b"]]
        key = tuple(sorted((s["folder"], s["file"], s["text"]) for s in sources))
        add("Conflicting instructions", key, sources)
    for s in signals:
        if s["kind"] in RISK:
            add(s["kind"], (s["folder"], s["file"], s["excerpt"]), [dict(s, text=s["excerpt"])])
    for k, p in items.items():
        for file, n, _, target, kind in refs(p):
            if kind == "required" and (target not in items or items[target].issue):
                add(
                    "Missing prerequisite",
                    (k, file, target),
                    [dict(folder=k, file=file, line=n, text=target)],
                )
    return rows


def new_rows(before, after):
    counts = Counter(x["key"] for x in before)
    out = []
    for row in after:
        if counts[row["key"]]:
            counts[row["key"]] -= 1
        else:
            out.append(row)
    return out


def top(result):
    return result["matches"][0]["folder"] if result["matches"] else ""


def compact(task, items, index, ai):
    result = simulate(items, task, index, ai)
    selected = {
        k: items[k] for k in [m["folder"] for m in result["matches"]] + result["dependencies"]
    }
    warnings = evidence(selected, result["analysis"], result["permissions"])
    return dict(
        matches=result["matches"],
        dependencies=result["dependencies"],
        clarification=result.get("clarification", ""),
        close=result["close_choices"],
        signals=result["signals"],
        conflicts=result["conflicts"],
        warnings=warnings,
        limited=result["analysis"]["truncated"] or bool(result["analysis"]["warning"]),
    )


def expected_ok(state, expected, items):
    skill = top(state)
    if not expected:
        return bool(skill)
    if expected == "-":
        return not skill
    return bool(skill) and (skill == expected or items[skill].name == expected)


def compare(case, a, b, old, items):
    expected = case["expected"]
    ok = expected_ok(b, expected, items)
    was = expected_ok(a, expected, old)
    reasons = []
    added = new_rows(a["warnings"], b["warnings"])
    if b.get("clarification"):
        reasons.append(b["clarification"])
    elif not ok:
        reasons.append(
            ("Expected " + ("no match" if expected == "-" else expected))
            if expected
            else "No matching skill"
        )
    if not expected and top(a) and top(b) != top(a) and top(b):
        reasons.append("First choice changed")
    if b["close"] and b["close"] != a["close"]:
        reasons.append("New close match")
    if added:
        reasons.extend(dict.fromkeys(row["kind"] for row in added))
    if b["limited"]:
        reasons.append("Incomplete analysis")
    state = "Pass"
    if reasons:
        state = (
            "Changed"
            if added or (was and not ok) or (not expected and top(a) != top(b))
            else "Review"
        )
    elif not was:
        state = "Improved"
    return dict(
        task=case["task"],
        expected=expected,
        before=a,
        after=b,
        state=state,
        reasons=reasons,
        added=added,
        ok=ok,
        was=was,
    )


def risks(items, analysis):
    rows = permissions(items)
    warnings = evidence(items, analysis, rows)
    names = {}
    for key, p in sorted(items.items()):
        name = portable(p.name)
        if name in names:
            warnings.append(
                dict(
                    kind="Duplicate name",
                    key=("Duplicate", name, key, names[name]),
                    locations=[
                        dict(folder=f, file="SKILL.md", line=1, text=p.name)
                        for f in (names[name], key)
                    ],
                )
            )
        names[name] = key
        if p.issue:
            warnings.append(
                dict(
                    kind="Invalid skill",
                    key=("Invalid", key, p.issue),
                    locations=[dict(folder=key, file="SKILL.md", line=1, text=p.issue)],
                )
            )
    limited = (
        analysis["truncated"]
        or bool(analysis["warning"])
        or any(c >= 250 for c in Counter(x["folder"] for x in rows).values())
    )
    return warnings, limited


def skipped(job):
    return any(s["reason"] != "Hidden or tooling directory" for s in job.report["skipped"])


class Replay:
    """Bound the number of alternative simulations. Never execute or install a package."""

    def __init__(self, job, rows, progress=None):
        rows = validate(rows)
        self.tasks = [x for x in rows if not x["example"]]
        self.session = Session([x for x in rows if x["example"]])
        if rows and not self.tasks:
            raise Problem("Add at least one test alongside your teaching examples.")
        self.job = job
        self.ai = job.options["ai"]
        self.old = job.current.items
        if len(self.old.keys() | job.after.keys()) > LIMIT:
            raise Problem("Select a collection of at most 600 skills.")
        self.changes = {c["folder"]: c for c in job.report["changes"]}
        self.names = tuple(sorted(self.changes))
        self.progress = progress or (lambda _: None)
        self.cache = {}
        self.trials = 0
        self.notes = set()
        if self.session.examples and not self.ai:
            self.notes.add("Teaching examples require local AI.")
        self.progress("Checking the installed collection")
        self.base, self.existing, self.partial = self.measure(
            self.old, job.report["analysis"] if not self.names else None
        )
        self.current = self.try_set(self.names)

    def measure(self, items, analysis=None):
        if analysis is None:
            analysis = analyze(items, self.ai)
        warnings, limited = risks(items, analysis)
        if analysis.get("unchecked"):
            self.notes.add("Some possible conflicts require local AI.")
        if analysis["warning"]:
            self.notes.add(analysis["warning"])
        if not self.tasks:
            return [], warnings, limited
        index = PersonalIndex(items.values(), self.ai, self.session)
        results = []
        for n, case in enumerate(self.tasks, 1):
            self.progress(f"Checking task {n} of {len(self.tasks)}")
            results.append(compact(case["task"], items, index, self.ai))
        if index.warning:
            self.notes.add(index.warning)
            limited = True
        return results, warnings, limited

    def try_set(self, names, override=None):
        ids = tuple(sorted(names))
        if override is None and ids in self.cache:
            return self.cache[ids]
        self.trials += 1
        items = self.old.copy()
        guards = []
        for name in ids:
            change = self.changes[name]
            if name in self.job.after:
                items[name] = self.job.after[name]
            else:
                items.pop(name, None)
            if change["local_drift"]:
                guards.append(f"{name} has local edits")
            if any(not f["file"].lower().endswith(".md") for f in change["files"]):
                guards.append(f"{name} changes non-Markdown files")
        if override:
            items[override.folder] = override
        if not ids:
            results, warnings, limited = self.base, self.existing, self.partial
        else:
            full = ids == self.names and override is None
            results, warnings, limited = self.measure(
                items, self.job.report["analysis"] if full else None
            )
        added = new_rows(self.existing, warnings)
        checks = [
            compare(case, a, b, self.old, items)
            for case, a, b in zip(self.tasks, self.base, results, strict=True)
        ]
        if self.job.report["blocked"]:
            guards.extend(self.job.report["blocked"])
        if skipped(self.job):
            kinds = Counter(
                s["reason"]
                for s in self.job.report["skipped"]
                if s["reason"] != "Hidden or tooling directory"
            )
            guards.append(
                "Partial scan. " + ", ".join(f"{reason} × {n}" for reason, n in kinds.items())
            )
        if limited or self.partial:
            guards.append("Analysis incomplete. Check model availability and scan limits.")
        outcome = dict(
            tests=checks,
            added=added,
            guards=guards,
            passed=not (guards or added or any(x["reasons"] for x in checks)),
        )
        if override is None:
            self.cache[ids] = outcome
        return outcome

    def investigate(self, index=None):
        """Find changes reproducing at least one original failure, not unrelated failures."""

        def symptoms(out):
            if index is None:
                return {r["key"] for r in out["added"]} | {("guard", s) for s in out["guards"]}
            result = out["tests"][index]
            return {r["key"] for r in result["added"]} | {
                ("route", top(result["after"]), r)
                for r in result["reasons"]
                if r not in {w["kind"] for w in result["added"]}
            }

        original = symptoms(self.current) - symptoms(self.try_set(()))
        if not original or not self.names:
            return None

        def reproduces(names):
            return bool(original & symptoms(self.try_set(names)))

        names = list(self.names)
        # Prefer a single cause. Then minimize interaction sets without assuming monotonicity.
        start = self.trials
        suspects = {s["folder"] for row in self.current["added"] for s in row["locations"]}
        for k in sorted(names, key=lambda k: k not in suspects):
            if self.trials - start >= 12:
                break
            if reproduces([k]):
                names = [k]
                break
        if len(names) > 1:
            chunk = max(1, len(names) // 2)
            while chunk and self.trials - start < 24:
                for i in range(0, len(names), chunk):
                    rest = names[:i] + names[i + chunk :]
                    if rest and reproduces(rest):
                        names = rest
                        break
                    if self.trials - start >= 24:
                        break
                else:
                    chunk //= 2
        rest = [k for k in self.names if k not in names]
        result = dict(
            folders=names,
            without=self.try_set(rest),
            edits=[],
            bounded=self.trials - start >= 24,
        )
        start = self.trials
        for k in names:
            if k not in self.old or k not in self.job.after:
                continue
            for file in self.changes[k]["files"]:
                for replacement, edit in reversions(
                    self.old[k], self.job.after[k], file["file"]
                ):
                    if self.trials - start >= 12:
                        result["bounded"] = True
                        return result
                    trial = self.try_set(self.names, replacement)
                    if not (symptoms(trial) & original):
                        result["edits"].append(dict(edit, passed=trial["passed"]))
        return result

    def smart(self):
        """Search by descending subset size for small plans and use bounded trials otherwise."""
        if not self.names:
            return dict(selected=[], held=[], mode="No pending changes", tested=0, preview=None)
        if self.job.report["blocked"] or skipped(self.job) or self.partial:
            return dict(
                selected=[],
                held=list(self.names),
                mode="Resolve scan limits first",
                tested=0,
                preview=None,
            )
        budget = 32
        n = len(self.names)

        def options():
            yield self.names
            if n <= 5:
                for count in range(n - 1, 0, -1):
                    yield from combinations(self.names, count)
                return
            suspects = {s["folder"] for row in self.current["added"] for s in row["locations"]}
            suspects.update(
                k
                for k, ch in self.changes.items()
                if ch["local_drift"]
                or any(not f["file"].lower().endswith(".md") for f in ch["files"])
            )
            order = sorted(self.names, key=lambda k: k not in suspects)
            yield tuple(k for k in self.names if k not in suspects)
            for k in order[:12]:
                yield tuple(x for x in self.names if x != k)
            for split in (2, 4, 8):
                for j in range(split):
                    yield tuple(order[n * j // split : n * (j + 1) // split])
            for k in reversed(order):
                yield (k,)

        best = ()
        tried = set()

        def test(ids):
            nonlocal best
            ids = tuple(sorted(ids))
            if not ids or ids in tried or len(tried) >= budget or len(ids) <= len(best):
                return
            tried.add(ids)
            self.progress(f"Checking update option {len(tried)}")
            if self.try_set(ids)["passed"]:
                best = ids

        for ids in options():
            test(ids)
            if len(best) == n or (n <= 5 and best) or len(tried) >= budget:
                break
        if n > 5 and best:
            for k in self.names:
                if k not in best:
                    test((*best, k))
        mode = (
            "Largest passing selection" if n <= 5 or len(best) == n else "Best tested selection"
        )
        return dict(
            selected=list(best),
            held=sorted(set(self.names) - set(best)),
            mode=mode,
            tested=len(tried),
            preview=self.try_set(best) if best else None,
        )

    def preview(self, selection):
        """Rebuild from disk and verify identities before handing back to the normal review UI."""
        ids = tuple(sorted(selection))
        if not ids or not set(ids) <= set(self.names) or not self.try_set(ids)["passed"]:
            raise Problem("Select a non-empty passing plan first.")
        only = [k for k in ids if k in self.job.after]
        options = dict(
            self.job.options, only=only, remove=[k for k in ids if k not in self.job.after]
        )
        if not only:
            options["source"] = None
        new = plan(**options)
        if (
            new.current.hash != self.job.current.hash
            or new.report["blocked"]
            or skipped(new)
            or new.report["changes"] != [self.changes[k] for k in ids]
            or (new.baseline and new.baseline.hash != self.job.baseline.hash)
        ):
            raise Problem("Files changed. Rescan before using this selection.")
        return new


def reversions(old, new, file):
    """Yield isolated in-memory diff hunks. Ignore invalid header edits."""
    if file not in old.docs or file not in new.docs:
        return
    a, b = [p.docs[file].splitlines(keepends=True) for p in (old, new)]
    if len(a) + len(b) > 3000:
        return
    for kind, i, j, u, v in SequenceMatcher(None, a, b).get_opcodes():
        if kind == "equal":
            continue
        body = "".join(b[:u] + a[i:j] + b[v:])
        meta, start, issue = (
            header(body) if file == "SKILL.md" else (new.meta, new.start, new.issue)
        )
        if issue:
            continue
        files = {**new.files, file: digest(body.encode())}
        yield (
            replace(
                new,
                files=files,
                docs={**new.docs, file: body},
                meta=meta,
                start=start,
                name=meta.get("name", new.name).strip() if file == "SKILL.md" else new.name,
                hash=fingerprint(files),
            ),
            dict(
                folder=new.folder,
                file=file,
                line=u + 1,
                end=max(u + 1, v),
                old="".join(a[i:j]).strip()[:360],
                new="".join(b[u:v]).strip()[:360],
            ),
        )
