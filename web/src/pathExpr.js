// Mirror replay/path_expr.py. Inputs are data, never shell commands.
export const shells = new Set([
  'sh',
  'bash',
  'zsh',
  'shell',
  'pwsh',
  'powershell',
  'cmd',
  'bat',
  'console',
])
const root =
  /^(?:<this-skill>|<path-to-skill>|<skill-dir>|<skill-root>|\$(?:env:)?(?:CLAUDE_SKILL_DIR|SKILL_DIR|SKILL_ROOT)|\$\{(?:CLAUDE_SKILL_DIR|SKILL_DIR|SKILL_ROOT)\}|%(?:SKILL_DIR|SKILL_ROOT|CLAUDE_SKILL_DIR)%)(?=\/|$)/
const install =
  /^(?:\$(?:CODEX_HOME|\{CODEX_HOME\})|(?:~\/|\$HOME\/)?\.(?:codex|claude|agents))\/skills\/([\w.-]+)(?=\/|$)/
const variable =
  /\$\{([a-zA-Z_]\w{0,63})\}|\$([a-zA-Z_]\w{0,63})\b|%([a-zA-Z_]\w{0,63})%/g
export const slot =
  /\{\{\s*[\w-]+\s*\}\}|\$?\{[\w-]+\}|<[\w-]+>|\$[a-zA-Z_]\w*|%[a-zA-Z_]\w*%|\*/
const slots = new RegExp(slot.source, 'g')
const assignment = /^(?:export\s+|set\s+)?\$?([a-zA-Z_]\w{0,63})\s*=\s*(.*)$/
const command =
  /^(?:python(?:3(?:\.\d+)?)?|node|bash|sh|pwsh|cat|source|"\$(?:NODE_BIN|PYTHON_BIN)")\s+/
const word = /^(?:"([^"]+)"|'([^']+)'|([^\s"']+))(?=\s|$)/

export function resolve(raw, inline, bindings, skill, shell = false) {
  if (raw.length > 2048) return
  raw = raw.trim()
  if (shell) raw = raw.replace(/^\$ /, '').trim()
  const assign = inline && raw.match(assignment)
  if (assign) {
    raw = assign[2]
    bindings.set(assign[1], null)
    if (
      /(?:^|_)(?:out|output|dest|destination|token|secret|password|api_key)(?:_|$)/i.test(
        assign[1],
      )
    )
      return
  }
  const cmd = inline && raw.match(command)
  if (cmd) raw = raw.slice(cmd[0].length)
  if (inline) {
    raw = raw
      .replace(/^"(\$(?:[A-Za-z_]\w*|\{[A-Za-z_]\w*\}))"(?=\/)/, '$1')
      .replace(/\{\{\s*([\w-]+)\s*\}\}/g, '{{$1}}')
    const m = raw.match(word)
    if (!m) return
    const arg = m[1] || m[2] || m[3]
    if (
      !cmd &&
      !assign &&
      arg.length !== raw.length &&
      !/^(?:\.\/)?scripts\/|^['\x60"$%<]/.test(raw)
    )
      return
    raw = arg
  }
  if (raw.length > 1024 || raw.includes('$(') || raw.includes('\x60')) return
  let target
  try {
    target = decodeURIComponent(
      raw
        .split(/[?#]/, 1)[0]
        .replace(/%([a-zA-Z_]\w{0,63})%(?![a-fA-F0-9]{2})/g, '%25$1%25'),
    )
      .replaceAll('\\', '/')
      .replace(/^\.\//, '')
  } catch {
    return
  }
  if (shell && !assign && !/[$%<{*]|^\.?(?:codex|claude|agents)\//.test(target))
    return
  target = target
    .replace('${CODEX_HOME:-$HOME/.codex}/', '$CODEX_HOME/')
    .replace(variable, (m, a, b, c) => {
      const key = a || b || c
      return bindings.has(key) ? bindings.get(key) || '?' : m
    })
  if (target.length > 1024) return
  target = target.replace(root, '.').replace(/^\.\//, '')
  const base = target.match(install)
  if (base) {
    if (base[1] !== skill) return
    target = ('.' + target.slice(base[0].length)).replace(/^\.\//, '')
  }
  if (
    assign &&
    /^[a-zA-Z0-9._/-]{1,256}$/.test(target) &&
    !target.split('/').includes('..') &&
    !target.startsWith('/') &&
    !/token|secret|password|api_key/i.test(assign[1])
  )
    bindings.set(assign[1], target)
  const parts = target.split('/'),
    file = parts.at(-1)
  if (
    parts.length === 1
      ? inline || !/.+\.md$/i.test(file)
      : !/^(scripts|references|assets|templates)$/i.test(parts[0])
  )
    return
  if (
    /^skill\.md$/i.test(file) ||
    !file.replace(/^\.+|\.+$/g, '').includes('.')
  )
    return
  if (
    /[\x00-\x1f:*?"<>|{}$\[\]%();\x60\ufffd]/.test(target.replace(slots, 'x'))
  )
    return
  if (
    parts.some(
      (p) => !p || p === '.' || p === '..' || (p.match(slots)?.length || 0) > 1,
    )
  )
    return
  return target
}

// One nonempty placeholder per segment, never untrusted regular expressions.
export function matcher(target) {
  const checks = target.split('/').map((part) => {
    const m = part.match(slot)
    if (!m) return (value) => value === part
    const left = part.slice(0, m.index),
      right = part.slice(m.index + m[0].length)
    return (value, values) => {
      if (
        value.length <= left.length + right.length ||
        !value.startsWith(left) ||
        !value.endsWith(right)
      )
        return false
      if (m[0] === '*') return true
      const captured = value.slice(left.length, value.length - right.length)
      if (!values.has(m[0])) values.set(m[0], captured)
      return values.get(m[0]) === captured
    }
  })
  return (name) => {
    const parts = name.split('/')
    const values = new Map()
    return (
      parts.length === checks.length &&
      checks.every((check, i) => check(parts[i], values))
    )
  }
}
