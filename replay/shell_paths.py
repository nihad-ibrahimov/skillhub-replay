"""Split short command examples as data. No shell, expansion APIs or host state."""

import re

DEFAULT = re.compile(r"\$\{([a-zA-Z_]\w{0,63}|\d{1,2}):-([\w-][\w.-]{0,79})\}", re.ASCII)
JOIN = re.compile(
    r"""^\(?Join-Path\s+(?:-Path\s+)?["']?(\$[\w:]+)["']?\s+(?:-ChildPath\s+)?["']?([\w.\\/$-]+)["']?\)?$""",
    re.I,
)
WRAPPER = re.compile(
    r"^(?:(?:uv\s+run(?:\s+--no-project)?|poetry\s+run|pipenv\s+run|env|exec|command)\s+)"
)
RUNNER = re.compile(
    r'^(?:python(?:3(?:\.\d+)?)?|node|bash|sh|pwsh|cat|source|Get-Content|&|"\$(?:NODE|PYTHON|NODE_BIN|PYTHON_BIN)")\s+',
    re.I,
)
FLAGS = re.compile(r"^(?:(?:-u|-B|-I|-E|-S|--|--strip-types|-File|-Path)\s+){1,6}", re.I)
ARGUMENT = re.compile(r"""(--template=)?(?:"([^"]*)"|'([^']*)'|([^\s"']+))(?=\s|$)\s*""")


def template_arguments(chunk):
    """Read only explicit template inputs, never scan text inside another argument."""
    if len(chunk) > 2048 or "--template" not in chunk or "$(" in chunk:
        return
    pos = 0
    pending = False
    while pos < len(chunk):
        word = ARGUMENT.match(chunk, pos)
        if not word or word[0].rstrip().endswith("\\"):
            return
        pos = word.end()
        if word[4] == "--":
            return
        if word[1] or pending:
            value = next(v for v in word.groups()[1:] if v is not None)
            if value and not (word[3] is not None and "$" in value):
                yield value
        pending = word[4] == "--template"


def commands(line):
    """Only split top-level separators. Never reinterpret a nested command."""
    if len(line) > 4096 or "`" in line:
        return
    quote = ""
    depth = start = 0
    escaped = False
    for i, ch in enumerate(line):
        if escaped:
            escaped = False
        elif ch == "\\" and quote != "'":
            escaped = True
        elif quote:
            if ch == quote:
                quote = ""
        elif ch in "'\"":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return
        elif not depth:
            if ch == "#" and (not i or line[i - 1].isspace()):
                line = line[:i]
                break
            if ch in ";|&" and not (
                ch == "&" and not start and not line[:i].strip() and line[i + 1 : i + 2] == " "
            ):
                if chunk := line[start:i].strip():
                    yield chunk
                start = i + 1
    if not quote and not depth and (chunk := line[start:].strip()):
        yield chunk


def expression(raw):
    raw = (
        raw.replace("$(uname -m)", "<arch>")
        .replace("$(uname -s)", "<os>")
        .replace("$(uname)", "<os>")
    )
    if join := JOIN.fullmatch(raw):
        raw = join[1] + "/" + join[2]
    return raw


def fallback(target):
    path = DEFAULT.sub(r"\2", target)
    return path if path != target else None
