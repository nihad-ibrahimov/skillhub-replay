// The worker keeps a name index per selection or archive. Only findings leave it.
const fold = (path) => path.normalize('NFC').toLowerCase()
export function fileIndex() {
  const names = new Set(),
    folded = new Map()
  return {
    add(path) {
      if (
        path.endsWith('/') ||
        /(^|\/)(?:\.git|__MACOSX|node_modules|\.venv)\//.test(path)
      )
        return
      names.add(path)
      const key = fold(path)
      folded.set(key, folded.has(key) && folded.get(key) !== path ? null : path)
    },
    match(path) {
      return names.has(path) ? path : folded.get(fold(path))
    },
  }
}

const token =
  /\]\(\s*(?:<([^>\n]+)>|([^\s()<>]+))(?=[\s)])|\x60([^\x60\n]+)\x60/g
const command = /^(?:python(?:3(?:\.\d+)?)?|node|bash|sh|pwsh)\s+([^\s]+)/
const illustration =
  /\b(?:for example[, :]|examples?\b\**:|e\.g\.,|would be (?:helpful|useful)|(?:may|might|could) (?:need|justify|benefit from) an? |generated (?:directory|folder|package)\b)/i
const output =
  /\b(?:(?:create|generate|write|save|output|export)\s+(?:(?:it|as|to|into)\s+)*|(?:copy|move|save|write|export)\b.{1,100}\s(?:to|into|as)\s+|(?:skill|plugin),?\s+its\s+)\**$/i

const otherOwner = /(?:\x60[\w.-]+\x60|\bskill|\bplugin)[,;:]?\s+its\s+$/i

function localPath(raw, inline) {
  if (inline) {
    const cmd = raw.match(command)
    if (cmd) raw = cmd[1]
    else if (/^(?:\.\/)?scripts\//.test(raw)) raw = raw.split(' ', 1)[0]
    else if (/\s/.test(raw)) return
  }
  if (raw.length > 1024) return
  let target
  try {
    target = decodeURIComponent(raw.split(/[?#]/, 1)[0])
      .replaceAll('\\', '/')
      .replace(/^\.\//, '')
      .replace(/^(?:<this-skill>|\$\{CLAUDE_SKILL_DIR\})\//, '')
  } catch {
    return
  }
  const parts = target.split('/'),
    file = parts.at(-1)
  if (
    parts.length === 1
      ? inline || !/\.md$/i.test(file)
      : !/^(scripts|references|assets|templates)$/i.test(parts[0])
  )
    return
  if (
    /^skill\.md$/i.test(file) ||
    !file.replace(/^\.+|\.+$/g, '').includes('.')
  )
    return
  if (
    parts.some((p) => !p || p === '.' || p === '..') ||
    /[\x00-\x1f:*?"<>|{}$\[\]\ufffd]/.test(target)
  )
    return
  return target
}

export function resources(lines, start, path, index, visit) {
  if (!index) return
  const root = path.slice(0, path.lastIndexOf('/') + 1)
  const seen = new Set()
  let fence = '',
    comment = false,
    example = false,
    next = false
  for (let i = start; i < lines.length; i++) {
    let line = lines[i]
    const marker = line.match(/^\s*(`{3,}|~{3,})/)
    if (fence) {
      if (
        marker?.[1].startsWith(fence) &&
        !line.slice(marker[0].length).trim()
      ) {
        fence = ''
        next = example
      }
      continue
    }
    if (comment) {
      if (!line.includes('-->')) continue
      line = line.slice(line.indexOf('-->') + 3)
      comment = false
    }
    if (marker) {
      fence = marker[1]
      continue
    }
    if (!line.trim()) continue
    const afterExample = next
    next = false
    example = illustration.test(line)
    const at = line.indexOf('<!--')
    if (at >= 0) {
      comment = !line.includes('-->', at + 4)
      line = line.slice(0, at)
    }
    for (const m of line.matchAll(token)) {
      if (m[3]) {
        const prefix = line.slice(Math.max(0, m.index - 140), m.index)
        const prior = i > start ? lines[i - 1].slice(-140) : ''
        if (
          example ||
          afterExample ||
          output.test(prefix) ||
          otherOwner.test(prior + ' ' + prefix)
        )
          continue
      }
      const target = localPath(m[1] || m[2] || m[3], !!m[3])
      if (!target || seen.has(target)) continue
      seen.add(target)
      const actual = index.match(root + target)
      visit(
        target,
        actual?.startsWith(root) ? actual.slice(root.length) : undefined,
        i + 1,
      )
    }
  }
}
