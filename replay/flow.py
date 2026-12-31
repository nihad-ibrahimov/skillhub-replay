"""Bounded path analysis. Conditions depend only on literals in the skill."""

import re

from .inventory import Problem
from .path_expr import resolve
from .shell_paths import commands, template_arguments

VAR = re.compile(r"\$(?:\{(\w+)\}|(\w+))", re.ASCII)
LOOP = re.compile(r"^for\s+([A-Za-z_]\w*)\s+in\s+(.+)$", re.ASCII)
TEST = re.compile(r"^(\S+)\s+(==?|!=|-eq|-ne)\s+(\S+)$")


def literal(token, env):
    if len(token) > 256:
        return None
    if token[:1] in ('"', "'") and token[-1:] == token[:1]:
        token = token[1:-1]
    token = VAR.sub(lambda m: env.get(m[1] or m[2]) or "?", token)
    return token if re.fullmatch(r"[\w./-]*", token, re.ASCII) else None


def condition(expr, env):
    """True, false or unknown. AND binds more tightly inside [[ ... ]]."""

    def atom(part):
        part = part.strip()
        negative = part.startswith("! ")
        if negative:
            part = part[2:].strip()
        part = re.sub(r"^(?:\[\[? |test )| \]\]?$", "", part).strip()
        if part.startswith("! "):
            negative = not negative
            part = part[2:].strip()
        if part in {"true", "false"}:
            ok = part == "true"
        elif part.startswith(("-z ", "-n ")):
            value = literal(part[3:].strip(), env)
            if value is None:
                return None
            ok = bool(value) == part.startswith("-n ")
        elif m := TEST.fullmatch(part):
            a, b = literal(m[1], env), literal(m[3], env)
            if a is None or b is None:
                return None
            if m[2] in ("-eq", "-ne"):
                if not (a.isdigit() and b.isdigit() and max(len(a), len(b)) <= 12):
                    return None
                a, b = int(a), int(b)
            ok = (a == b) != (m[2] in ("!=", "-ne"))
        else:
            return None
        return not ok if negative else ok

    if len(expr) > 1024 or "$(" in expr:
        return None
    alternatives = []
    for clause in expr.split("||"):
        group = [atom(test) for test in clause.split("&&")]
        alternatives.append(False if False in group else None if None in group else True)
    return True if True in alternatives else None if None in alternatives else False


def tokens(line):
    if (
        len(line) > 4096
        or "$(" in line
        and line.startswith(("if ", "elif ", "while ", "until "))
    ):
        if line.startswith(("if ", "elif ", "while ", "until ")):
            yield line.split(" ", 1)[0] + " unknown"
        return
    # Keep a compound test together until its terminator.
    if re.match(r"^(?:if|elif|while|until)\s", line):
        head, _, line = line.partition(";")
        yield head
    for chunk in commands(line):
        m = re.match(r"^(then|do|else)\s+(.+)$", chunk)
        if m:
            yield m[1]
            yield m[2]
        else:
            yield chunk


class Flow:
    def __init__(self):
        self.states = [({}, False)]
        self.frames = []
        self.steps = 0
        self.cases = []

    def statements(self, line):
        if header := re.fullmatch(r"case\s+(\S{1,128})\s+in", line):
            if len(self.cases) >= 12:
                raise Problem("Too many nested case statements.")
            self.cases.append([header[1], 0])
            return
        if self.cases and line == "esac":
            if self.cases.pop()[1]:
                yield "fi"
            return
        if self.cases and (
            arm := re.fullmatch(r"([\w.-]+(?:\|[\w.-]+)*|\*)\)\s*(.*)", line, re.ASCII)
        ):
            var, n = self.cases[-1]
            self.cases[-1][1] += 1
            test = (
                "true"
                if arm[1] == "*"
                else " || ".join(f"{var} = {v}" for v in arm[1].split("|"))
            )
            yield ("elif " if n else "if ") + test
            line = arm[2]
        yield from tokens(line)

    def feed(self, line, skill, shell=True):
        for chunk in self.statements(line):
            self.steps += max(1, len(self.states))
            if (
                self.steps > 16000
                or len(self.frames) > 12
                or any(len(e) > 128 for e, _ in self.states)
            ):
                raise Problem("Shell analysis limit reached. Select a smaller skill.")
            if chunk in {"then", "do"}:
                continue
            if chunk in {"fi", "done"}:
                if self.frames:
                    parent, remaining, finished, known = self.frames.pop()
                    if chunk == "fi" and known:
                        self.states = finished + self.states + remaining
                    else:
                        # Discard branch-only values. Never reuse a stale literal after an unknown write.
                        choices = finished + self.states + remaining
                        if chunk == "fi" and len(parent) == 1 and choices:
                            env, maybe = parent[0]
                            merged = env.copy()
                            for key in set().union(*(v.keys() for v, _ in choices)):
                                values = {v.get(key) for v, _ in choices}
                                merged[key] = (
                                    next(iter(values))
                                    if len(values) == 1
                                    else (True if key == "@external" else "<" + key + ">")
                                )
                            self.states = [(merged, maybe)]
                        else:
                            self.states = parent
                continue
            elif_arm = chunk.startswith("elif ")
            if chunk == "else" or elif_arm:
                if not self.frames:
                    continue
                frame = self.frames[-1]
                frame[2].extend(self.states)
                if len(frame[2]) > 128:
                    raise Problem("Too many conditional alternatives.")
                self.states = frame[1]
                frame[1] = []
                if chunk == "else":
                    continue
                chunk = chunk[2:]
            if chunk.startswith("if "):
                yes, no = [], []
                known = True
                for env, maybe in self.states:
                    result = condition(chunk[3:], env)
                    known = known and result is not None
                    if result is not False:
                        yes.append((env.copy(), maybe or result is None))
                    if result is not True:
                        no.append((env.copy(), maybe or result is None))
                if elif_arm:
                    frame[1] = no
                    frame[3] = frame[3] and known
                else:
                    self.frames.append([self.states, no, [], known])
                self.states = yes
                continue
            loop = LOOP.match(chunk)
            if loop or chunk.startswith(("while ", "until ", "for ")):
                self.frames.append([self.states, [], [], False])
                expanded = []
                for env, maybe in self.states:
                    if not loop:
                        if chunk.startswith(("while ", "until ")):
                            test = condition(chunk.split(" ", 1)[1], env)
                            if test is not None and test == chunk.startswith("until "):
                                continue
                        expanded.append((env.copy(), True))
                        continue
                    vals = [literal(v, env) for v in loop[2].split()]
                    if span := re.fullmatch(
                        r"\{(0|[1-9]\d{0,4})\.\.(0|[1-9]\d{0,4})\}", loop[2]
                    ):
                        a, b = int(span[1]), int(span[2])
                        if abs(a - b) >= 64:
                            raise Problem("Too many loop combinations. Select a smaller skill.")
                        step = 1 if a <= b else -1
                        vals = [str(x) for x in range(a, b + step, step)]
                    unknown = not vals or not all(vals)
                    if unknown:
                        pattern = None
                        if "*" in loop[2] and not re.search(r"[\s'`]", loop[2]):
                            pattern = resolve(loop[2].replace('"', ""), True, env.copy(), skill)
                        vals = [pattern or "<" + loop[1] + ">"]
                    if len(expanded) + len(vals) > 64:
                        raise Problem("Too many loop combinations. Select a smaller skill.")
                    for v in vals:
                        expanded.append(({**env, loop[1]: v}, maybe or unknown))
                self.states = expanded
                continue
            templates = tuple(template_arguments(chunk))
            for env, maybe in self.states:
                target = resolve(chunk, True, env, skill, shell)
                if target:
                    yield target, maybe
                    if target.startswith("scripts/"):
                        for value in templates:
                            if path := resolve(value, False, env, skill):
                                yield path, maybe
