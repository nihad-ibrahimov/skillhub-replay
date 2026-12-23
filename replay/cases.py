"""Local benchmark files and explicit, read-only imports of agent events."""

import json
import re
from collections import Counter
from pathlib import Path

from .inventory import Problem, linked

MAX_TASKS = 100
MAX_LOG = 16 * 1024 * 1024
MAX_LINE = 256 * 1024
SAMPLE = [
    {"task": "Prepare a release summary for internal review.", "expected": "publish"},
    {"task": "$archive the final release notes.", "expected": "archive"},
]


def text(value, limit=1200):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or "\0" in value:
        raise Problem(f"Enter non-empty text of at most {limit} characters.")
    try:
        value.encode("utf-8")
    except UnicodeError as exc:
        raise Problem("Use valid Unicode text.") from exc
    return value.strip()


def validate(rows):
    if not isinstance(rows, list) or len(rows) > MAX_TASKS:
        raise Problem(f"Use a list of up to {MAX_TASKS} tasks and examples.")
    result, seen = [], set()
    for n, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() - {"task", "expected", "example"}:
            raise Problem(
                f"Row {n} must contain a task and optional expected / example fields."
            )
        task = text(row.get("task"))
        expected = row.get("expected", "")
        if expected != "":
            expected = text(expected, 512)
        example = row.get("example", False)
        if not isinstance(example, bool) or (example and expected in ("", "-")):
            raise Problem("Teaching examples need an expected skill.")
        key = " ".join(task.casefold().split())
        if key in seen:
            raise Problem("Use each prompt only once. Keep examples separate from tests.")
        seen.add(key)
        result.append(dict(task=task, expected=expected, example=example))
    return result


def read_suite(path):
    path = Path(path)
    if linked(path) or not path.is_file() or path.stat().st_size > 512_000:
        raise Problem("Choose an ordinary benchmark JSON file under 500 KB.")
    try:
        data = json.loads(path.read_text("utf-8-sig"))
    except (ValueError, RecursionError) as exc:
        raise Problem("Cannot read benchmark JSON.") from exc
    if not isinstance(data, dict) or data.get("version") != 1:
        raise Problem("Expected benchmark version 1.")
    return validate(data.get("tasks"))


def write_suite(path, rows):
    from .preferences import save_json

    path = Path(path)
    if path.suffix.lower() != ".json" or path.is_symlink() or (path.exists() and linked(path)):
        raise Problem("Choose an ordinary .json file.")
    data = {"version": 1, "tasks": validate(rows)}
    if len(json.dumps(data, ensure_ascii=False, indent=2).encode("utf8")) > 510000:
        raise Problem("Split this benchmark into smaller files.")
    save_json(path, data)


def event_rows(row):
    # Only a deliberately exported replay event may supply a prompt. Ignore raw chat text,
    # tool arguments, results, paths, user names and session identifiers.
    if not isinstance(row, dict):
        return
    stamp = row.get("timestamp", "")
    day = stamp[:10] if isinstance(stamp, str) and re.match(r"^\d{4}-\d\d-\d\d", stamp) else ""
    if row.get("type") == "skill":
        skill = text(row.get("skill"), 260)
        status = row.get("status", "called")
        if status not in ("called", "success", "error"):
            raise Problem("Unsupported skill status.")
        task = text(row["task"]) if row.get("task") else ""
        expected = text(row["expected"], 260) if row.get("expected") else ""
        yield dict(
            skill=skill, status=status, day=day, task=task, expected=expected, source="Export"
        )
    elif row.get("type") == "assistant" and isinstance(row.get("message"), dict):
        parts = row["message"].get("content")
        if not isinstance(parts, list):
            return
        for part in parts:
            if (
                isinstance(part, dict)
                and part.get("type") == "tool_use"
                and part.get("name") == "Skill"
            ):
                name = text(part["input"]["skill"], 260)
                yield dict(
                    skill=name, status="called", day=day, task="", expected="", source="Claude"
                )
    elif row.get("type") == "response_item" and isinstance(row.get("payload"), dict):
        payload = row["payload"]
        if payload.get("type") == "function_call" and payload.get("name") == "exec_command":
            args = json.loads(payload["arguments"])
            # A read command is evidence of a reference, never evidence of execution.
            cmd = args.get("cmd")
            if isinstance(cmd, str) and re.match(r"(?i)^\s*(?:get-content|cat|type)\s", cmd):
                for name in re.findall(r"(?i)[\\/]([\w.-]+)[\\/]SKILL\.md\b", cmd):
                    yield dict(
                        skill=name,
                        status="reference",
                        day=day,
                        task="",
                        expected="",
                        source="Codex",
                    )


def import_log(path):
    path = Path(path)
    if linked(path) or not path.is_file() or path.stat().st_size > MAX_LOG:
        raise Problem("Select a local JSONL file up to 16 MB.")
    events, ignored, sessions = [], 0, {}
    with path.open("rb") as stream:
        for n, raw in enumerate(stream, 1):
            if n > 50000 or stream.tell() > MAX_LOG:
                raise Problem("Split this log into smaller files.")
            if len(raw) > MAX_LINE:
                ignored += 1
                continue
            try:
                row = json.loads(raw)
                batch = list(event_rows(row))
                if batch and row.get("type") == "skill":
                    group = row.get("session")
                    if isinstance(group, str) and group.strip():
                        batch[0]["session"] = sessions.setdefault(group, len(sessions) + 1)
                if not batch:
                    ignored += 1
                if len(events) + len(batch) > 5000:
                    raise OverflowError
                events.extend(batch)
            except OverflowError as exc:
                raise Problem("Import at most 5,000 events at a time.") from exc
            except (TypeError, AttributeError, KeyError, ValueError, RecursionError):
                ignored += 1
    return dict(events=events, ignored=ignored)


def activity(log, items):
    """Aggregate by observed name. A skill absent from the file is not necessarily unused."""
    calls, failures, wrong, reads = Counter(), Counter(), Counter(), Counter()
    sessions, days = {}, {}
    for e in log["events"]:
        name = e["skill"]
        if e["status"] == "reference":
            reads[name] += 1
            continue
        if e.get("session"):
            sessions.setdefault(e["session"], set()).add(name)
        if e.get("day"):
            day = days.setdefault(e["day"], dict(calls=0, errors=0))
            day["calls"] += 1
            day["errors"] += int(e["status"] == "error")
        calls[name] += 1
        failures[name] += int(e["status"] == "error")
        wrong[name] += int(bool(e["expected"]) and name != e["expected"])
    groups = Counter(tuple(sorted(names)) for names in sessions.values() if len(names) > 1)
    return dict(
        days=days,
        together=[dict(skills=list(group), sessions=n) for group, n in groups.most_common()],
        calls=dict(calls),
        errors=sum(failures.values()),
        mismatches=sum(wrong.values()),
        references=dict(reads),
        unseen=sorted({v.name for v in items.values()} - calls.keys()),
        ignored=log["ignored"],
    )
