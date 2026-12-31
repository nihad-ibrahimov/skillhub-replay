// A small, non-executing grammar shared with replay/shell_paths.py.
export const defaultExpr =
  /\$\{([a-zA-Z_]\w{0,63}|\d{1,2}):-([\w-][\w.-]{0,79})\}/g
export const wrapper =
  /^(?:uv\s+run(?:\s+--no-project)?|poetry\s+run|pipenv\s+run|env|exec|command)\s+/
export const runner =
  /^(?:python(?:3(?:\.\d+)?)?|node|bash|sh|pwsh|cat|source|Get-Content|&|"\$(?:NODE|PYTHON|NODE_BIN|PYTHON_BIN)")\s+/i
export const flags =
  /^(?:(?:-u|-B|-I|-E|-S|--|--strip-types|-File|-Path)\s+){1,6}/i
const join =
  /^\(?Join-Path\s+(?:-Path\s+)?["']?(\$[\w:]+)["']?\s+(?:-ChildPath\s+)?["']?([\w.\\/$-]+)["']?\)?$/i

export function* commands(line) {
  if (line.length > 4096 || line.includes('\x60')) return
  let quote = '',
    depth = 0,
    start = 0,
    escaped = false
  for (let i = 0; i < line.length; i++) {
    const ch = line[i]
    if (escaped) escaped = false
    else if (ch === '\\' && quote !== "'") escaped = true
    else if (quote) {
      if (ch === quote) quote = ''
    } else if (ch === '"' || ch === "'") quote = ch
    else if (ch === '(') depth++
    else if (ch === ')') {
      if (--depth < 0) return
    } else if (!depth) {
      if (ch === '#' && (!i || /\s/.test(line[i - 1]))) {
        line = line.slice(0, i)
        break
      }
      if (
        ';|&'.includes(ch) &&
        !(
          ch === '&' &&
          !start &&
          !line.slice(0, i).trim() &&
          line[i + 1] === ' '
        )
      ) {
        const chunk = line.slice(start, i).trim()
        if (chunk) yield chunk
        start = i + 1
      }
    }
  }
  const tail = line.slice(start).trim()
  if (!quote && !depth && tail) yield tail
}
export function expression(raw) {
  return raw
    .replaceAll('$(uname -m)', '<arch>')
    .replaceAll('$(uname -s)', '<os>')
    .replaceAll('$(uname)', '<os>')
    .replace(join, '$1/$2')
}
