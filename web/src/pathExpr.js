import {
  defaultExpr,
  wrapper,
  runner,
  flags,
  expression,
} from './shellPaths.js'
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
  /^(?:<this-skill>|<path-to-skill>|<skill-dir>|<skill-directory>|\{baseDir\}|<skill-root>|\$(?:env:)?(?:CLAUDE_SKILL_DIR|SKILL_DIR|SKILL_ROOT)|\$\{(?:CLAUDE_SKILL_DIR|SKILL_DIR|SKILL_ROOT)\}|%(?:SKILL_DIR|SKILL_ROOT|CLAUDE_SKILL_DIR)%)(?=\/|$)/
const install =
  /^(?:\$(?:CODEX_HOME|\{CODEX_HOME\})|(?:~\/|\$HOME\/)?\.(?:codex|claude|agents|gemini|github))\/skills\/([\w.-]+)(?=\/|$)/
const variable =
  /\$\{([a-zA-Z_]\w{0,63})\}|\$([a-zA-Z_]\w{0,63})\b|%([a-zA-Z_]\w{0,63})%/g
export const slot = new RegExp(
  defaultExpr.source +
    '|' +
    /\{\{\s*[\w-]+\s*\}\}|\$?\{[\w-]+\}|<[\w-]+>|\$(?:[a-zA-Z_]\w*|\d{1,2})|%[a-zA-Z_]\w*%|\*/
      .source,
)
const slots = new RegExp(slot.source, 'g')
const assignment = /^(?:export\s+|set\s+)?\$?([a-zA-Z_]\w{0,63})\s*=\s*(.*)$/
const word = /^(?:"([^"]+)"|'([^']+)'|([^\s"']+))(?=\s|$)/

export function resolve(raw, inline, bindings, skill, shell = false) {
  if (raw.length > 2048) return
  raw = raw.trim()
  if (shell) raw = raw.replace(/^\$ /, '').trim()
  if (inline && /^(?:cd|pushd|popd|Set-Location)\b/i.test(raw)) {
    bindings.set(
      '@external',
      !/^(?:cd|Set-Location)\s+["']?(?:\.|\$(?:SKILL_DIR|CLAUDE_SKILL_DIR|SKILL_ROOT))["']?$/i.test(
        raw,
      ),
    )
    return
  }
  const assign = inline && raw.match(assignment)
  const previous = assign && bindings.get(assign[1])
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
  const wrapped = inline && raw.match(wrapper)
  if (wrapped) raw = raw.slice(wrapped[0].length)
  const cmd = inline && raw.match(runner)
  if (cmd) raw = raw.slice(cmd[0].length).replace(flags, '')
  if (inline && raw.startsWith("'") && raw.includes('$')) return
  if (inline) raw = expression(raw)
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
      !install.test(arg.replace(/^\.\//, '')) &&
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
  if (
    shell &&
    !assign &&
    !cmd &&
    !wrapped &&
    !target.startsWith('scripts/') &&
    !install.test(target) &&
    !/[$%<{*]/.test(target)
  )
    return
  if (shell && /^scripts\/(?:example|sample|placeholder)\./i.test(target))
    return
  if (bindings.get('@external') && !root.test(target) && !install.test(target))
    return
  target = target
    .replace('${CODEX_HOME:-$HOME/.codex}/', '$CODEX_HOME/')
    .replace(
      defaultExpr,
      (m, name) =>
        (assign && name === assign[1] ? previous : bindings.get(name)) || m,
    )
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
    target.length <= 256 &&
    /^[a-zA-Z0-9._/-]{1,256}$/.test(target.replace(slots, 'x')) &&
    !target.split('/').includes('..') &&
    !target.startsWith('/') &&
    !/token|secret|password|api_key/i.test(assign[1])
  )
    bindings.set(assign[1], target)
  const local = target.replace(
    /^(?:\.\.\/)+(?:_?(?:common|shared)\/(?:[\w.-]+\/)?)?(?=(?:scripts|references|templates|assets)\/)/,
    '',
  )
  if (local !== target && slot.test(target)) return
  const parts = local.split('/'),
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
  for (const part of parts) {
    const found = [...part.matchAll(slots)]
    if (!part || part === '.' || part === '..' || found.length > 2) return
    if (
      found.length === 2 &&
      found[0].index + found[0][0].length === found[1].index
    )
      return
  }
  return target
}

// At most two separated placeholders per segment. No user-provided regex.
export function matcher(target) {
  const checks = target.split('/').map((part) => {
    const found = [...part.matchAll(slots)],
      m = found[0],
      last = found.at(-1)
    if (!m) return (value) => value === part
    const left = part.slice(0, m.index),
      right = part.slice(last.index + last[0].length)
    const separator = part.slice(m.index + m[0].length, last.index)
    return (value, values) => {
      if (
        value.length <= left.length + right.length ||
        !value.startsWith(left) ||
        !value.endsWith(right)
      )
        return false
      const captured = value.slice(left.length, value.length - right.length)
      let captures = [captured]
      if (separator) {
        const split = captured.indexOf(separator, 1)
        if (split < 0 || split + separator.length >= captured.length)
          return false
        captures = [
          captured.slice(0, split),
          captured.slice(split + separator.length),
        ]
      }
      return found.every(([key], i) => {
        if (key === '*') return true
        if (!values.has(key)) values.set(key, captures[i])
        return values.get(key) === captures[i]
      })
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
