"""Recognize a small, non-executing subset of skill-local path expressions."""

import re
from urllib.parse import unquote

DIRS = {"scripts", "references", "assets", "templates"}
SHELL = {"sh", "bash", "zsh", "shell", "pwsh", "powershell", "cmd", "bat", "console"}
ROOT = re.compile(
    r"^(?:<this-skill>|<path-to-skill>|<skill-dir>|<skill-root>|"
    r"\$(?:env:)?(?:CLAUDE_SKILL_DIR|SKILL_DIR|SKILL_ROOT)|"
    r"\$\{(?:CLAUDE_SKILL_DIR|SKILL_DIR|SKILL_ROOT)\}|%(?:SKILL_DIR|SKILL_ROOT|CLAUDE_SKILL_DIR)%)"
    r"(?=/|$)"
)
INSTALL = re.compile(
    r"^(?:(?:\$(?:CODEX_HOME|\{CODEX_HOME\})|(?:~/|\$HOME/)?\.(?:codex|claude|agents))/skills/)"
    r"([\w.-]+)(?=/|$)"
)
IDENT = r"[a-zA-Z_][a-zA-Z_0-9]{0,63}"
VAR = re.compile(rf"\$\{{({IDENT})\}}|\$({IDENT})\b|%({IDENT})%")
SLOT = re.compile(
    r"\{\{\s*[\w-]+\s*\}\}|\$?\{[\w-]+\}|<[\w-]+>|\$[a-zA-Z_]\w*|%[a-zA-Z_]\w*%|\*", re.ASCII
)
ASSIGN = re.compile(rf"^(?:export\s+|set\s+)?\$?({IDENT})\s*=\s*(.*)$")
COMMAND = re.compile(
    r'^(?:python(?:3(?:\.\d+)?)?|node|bash|sh|pwsh|cat|source|"\$(?:NODE_BIN|PYTHON_BIN)")\s+'
)
WORD = re.compile(r"""^(?:"([^"]+)"|'([^']+)'|([^\s"']+))(?=\s|$)""")
SAFE = re.compile(r"[a-zA-Z0-9._/-]{1,256}")


def resolve(raw, inline, bindings, skill, shell=False):
    """Bindings are literal assignments from this code block only."""
    if len(raw) > 2048:
        return
    raw = raw.strip()
    if shell:
        raw = raw.removeprefix("$ ").strip()
    assign = ASSIGN.match(raw) if inline else None
    if assign:
        key, raw = assign.groups()
        bindings[key] = None
        if re.search(
            r"(?:^|_)(?:out|output|dest|destination|token|secret|password|api_key)(?:_|$)",
            key,
            re.I,
        ):
            return
    cmd = COMMAND.match(raw) if inline else None
    if cmd:
        raw = raw[cmd.end() :]
    if inline:
        raw = re.sub(r'^"(\$(?:[A-Za-z_]\w*|\{[A-Za-z_]\w*\}))"(?=/)', r"\1", raw)
        raw = re.sub(r"\{\{\s*([\w-]+)\s*\}\}", r"{{\1}}", raw)
        word = WORD.match(raw)
        if not word:
            return
        arg = next(s for s in word.groups() if s)
        if (
            not cmd
            and not assign
            and len(arg) != len(raw)
            and not re.match(r"^(?:\./)?scripts/|^['`\"$%<]", raw)
        ):
            return
        raw = arg
    if len(raw) > 1024 or "$(" in raw or "`" in raw:
        return
    encoded = re.sub(
        r"%([a-zA-Z_]\w{0,63})%(?![a-fA-F0-9]{2})",
        r"%25\1%25",
        raw.split("#", 1)[0].split("?", 1)[0],
    )
    target = unquote(encoded).replace("\\", "/").removeprefix("./")
    if shell and not assign and not re.search(r"[$%<{*]|^\.?(?:codex|claude|agents)/", target):
        return

    def expand(m):
        name = next(s for s in m.groups() if s)
        return bindings.get(name, m[0]) or "?"

    target = target.replace("${CODEX_HOME:-$HOME/.codex}/", "$CODEX_HOME/")
    target = VAR.sub(expand, target)
    if len(target) > 1024:
        return
    target = ROOT.sub(".", target).removeprefix("./")
    install = INSTALL.match(target)
    if install:
        if install[1] != skill:
            return
        target = ("." + target[install.end() :]).removeprefix("./")
    if assign and (
        SAFE.fullmatch(target)
        and ".." not in target.split("/")
        and not target.startswith("/")
        and not re.search("token|secret|password|api_key", key, re.I)
    ):
        bindings[key] = target
    parts = target.split("/")
    if len(parts) == 1:
        if inline or not target.lower().endswith(".md"):
            return
    elif parts[0].lower() not in DIRS:
        return
    if parts[-1].lower() == "skill.md" or "." not in parts[-1].strip("."):
        return
    clean = SLOT.sub("x", target)
    if re.search(r'[\x00-\x1f:*?"<>|{}$\[\]%();`\ufffd]', clean):
        return
    if any(not p or p in {".", ".."} or len(SLOT.findall(p)) > 1 for p in parts):
        return
    return target


def candidates(target, names):
    """One non-empty placeholder per segment. No globbing on the filesystem."""
    segments = []
    for part in target.split("/"):
        slot = SLOT.search(part)
        segments.append((part[: slot.start()], part[slot.end() :], slot[0]) if slot else part)

    def match(name):
        parts = name.split("/")
        if len(parts) != len(segments):
            return False
        values = {}
        for part, spec in zip(parts, segments, strict=True):
            if isinstance(spec, str):
                if spec != part:
                    return False
            else:
                left, right, key = spec
                if (
                    len(part) <= len(left) + len(right)
                    or not part.startswith(left)
                    or not part.endswith(right)
                ):
                    return False
                value = part[len(left) : len(part) - len(right)]
                if key != "*" and values.setdefault(key, value) != value:
                    return False
        return True

    return sum(match(name) for name in names)
