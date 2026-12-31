"""Recognize a small, non-executing subset of skill-local path expressions."""

import re
from urllib.parse import unquote

from .shell_paths import DEFAULT, FLAGS, RUNNER, WRAPPER, expression

DIRS = {"scripts", "references", "assets", "templates"}
SHELL = {"sh", "bash", "zsh", "shell", "pwsh", "powershell", "cmd", "bat", "console"}
ROOT = re.compile(
    r"^(?:<this-skill>|<path-to-skill>|<skill-dir>|<skill-directory>|<skill-root>|\{baseDir\}|"
    r"\$(?:env:)?(?:CLAUDE_SKILL_DIR|SKILL_DIR|SKILL_ROOT)|"
    r"\$\{(?:CLAUDE_SKILL_DIR|SKILL_DIR|SKILL_ROOT)\}|%(?:SKILL_DIR|SKILL_ROOT|CLAUDE_SKILL_DIR)%)"
    r"(?=/|$)"
)
INSTALL = re.compile(
    r"^(?:\$(?:CODEX_HOME|\{CODEX_HOME\})|(?:~/|\$HOME/)?\.(?:codex|claude|agents|gemini|github))/skills/"
    r"([\w.-]+)(?=/|$)"
)
IDENT = r"[a-zA-Z_][a-zA-Z_0-9]{0,63}"
VAR = re.compile(rf"\$\{{({IDENT})\}}|\$({IDENT})\b|%({IDENT})%")
SLOT = re.compile(
    DEFAULT.pattern
    + r"|\{\{\s*[\w-]+\s*\}\}|\$?\{[\w-]+\}|<[\w-]+>|\$(?:[a-zA-Z_]\w*|\d{1,2})|%[a-zA-Z_]\w*%|\*",
    re.ASCII,
)
ASSIGN = re.compile(rf"^(?:export\s+|set\s+)?\$?({IDENT})\s*=\s*(.*)$")
WORD = re.compile(r"""^(?:"([^"]+)"|'([^']+)'|([^\s"']+))(?=\s|$)""")
SAFE = re.compile(r"[a-zA-Z0-9._/-]{1,256}")


def resolve(raw, inline, bindings, skill, shell=False):
    """Bindings are literal assignments from this code block only."""
    if len(raw) > 2048:
        return
    raw = raw.strip()
    if shell:
        raw = raw.removeprefix("$ ").strip()
    if inline and re.match(r"^(?:cd|pushd|popd|Set-Location)\b", raw, re.I):
        bindings["@external"] = not re.fullmatch(
            r"""(?:cd|Set-Location)\s+["']?(?:\.|\$(?:SKILL_DIR|CLAUDE_SKILL_DIR|SKILL_ROOT))["']?""",
            raw,
            re.I,
        )
        return
    assign = ASSIGN.match(raw) if inline else None
    if assign:
        key, raw = assign.groups()
        previous = bindings.get(key)
        bindings[key] = None
        if re.search(
            r"(?:^|_)(?:out|output|dest|destination|token|secret|password|api_key)(?:_|$)",
            key,
            re.I,
        ):
            return
    wrapper = WRAPPER.match(raw) if inline else None
    if wrapper:
        raw = raw[wrapper.end() :]
    cmd = RUNNER.match(raw) if inline else None
    if cmd:
        raw = FLAGS.sub("", raw[cmd.end() :])
    if inline:
        if raw.startswith("'") and "$" in raw:
            return
        raw = expression(raw)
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
            and not INSTALL.match(arg.removeprefix("./"))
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
    if (
        shell
        and not assign
        and not (cmd or wrapper or target.startswith("scripts/"))
        and not INSTALL.match(target)
        and not re.search(r"[$%<{*]", target)
    ):
        return
    if shell and re.match(r"scripts/(?:example|sample|placeholder)\.", target, re.I):
        return
    if bindings.get("@external") and not (ROOT.match(target) or INSTALL.match(target)):
        return

    def expand(m):
        name = next(s for s in m.groups() if s)
        return bindings.get(name, m[0]) or "?"

    target = target.replace("${CODEX_HOME:-$HOME/.codex}/", "$CODEX_HOME/")
    target = DEFAULT.sub(
        lambda m: (previous if assign and m[1] == key else bindings.get(m[1])) or m[0], target
    )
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
        len(target) <= 256
        and SAFE.fullmatch(SLOT.sub("x", target))
        and ".." not in target.split("/")
        and not target.startswith("/")
        and not re.search("token|secret|password|api_key", key, re.I)
    ):
        bindings[key] = target
    local = re.sub(
        r"^(?:\.\./)+(?:_?(?:common|shared)/(?:[\w.-]+/)?)?(?=(?:scripts|references|templates|assets)/)",
        "",
        target,
    )
    if local != target and (
        SLOT.search(target)
        or any(p in {".", ".."} for p in target.split("/")[target.count("../") :])
    ):
        return
    parts = local.split("/")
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
    for part in parts:
        slots = list(SLOT.finditer(part))
        if not part or part in {".", ".."} or len(slots) > 2:
            return
        if len(slots) == 2 and slots[0].end() == slots[1].start():
            return
    return target


def candidates(target, names):
    """Match bounded, nonempty placeholders against package names only."""
    segments = []
    for part in target.split("/"):
        slots = list(SLOT.finditer(part))
        if not slots:
            segments.append(part)
            continue
        separator = part[slots[0].end() : slots[-1].start()] if len(slots) > 1 else ""
        segments.append(
            (
                part[: slots[0].start()],
                part[slots[-1].end() :],
                separator,
                [s[0] for s in slots],
            )
        )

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
                left, right, separator, keys = spec
                if (
                    len(part) <= len(left) + len(right)
                    or not part.startswith(left)
                    or not part.endswith(right)
                ):
                    return False
                value = part[len(left) : len(part) - len(right)]
                captures = [value]
                if separator:
                    split = value.find(separator, 1)
                    if split < 0 or split + len(separator) >= len(value):
                        return False
                    captures = [value[:split], value[split + len(separator) :]]
                for key, capture in zip(keys, captures, strict=True):
                    if key != "*" and values.setdefault(key, capture) != capture:
                        return False
        return True

    return sum(match(name) for name in names)
