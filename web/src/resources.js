import { resolve, matcher, shells, slot } from './pathExpr.js'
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
    count(root, target, budget) {
      budget.left -= names.size
      if (budget.left < 0)
        throw Error('Too many dynamic paths. Select a smaller collection.')
      const matches = matcher(target)
      let count = 0
      for (const name of names)
        if (name.startsWith(root) && matches(name.slice(root.length))) count++
      return count
    },
    match(path) {
      return names.has(path) ? path : folded.get(fold(path))
    },
  }
}

const token = /\]\(\s*(?:<([^>\n]+)>|([^\s()]+))(?=[\s)])|\x60([^\x60\n]+)\x60/g
const illustration =
  /\b(?:for example[, :]|examples?\b\**:|e\.g\.,|would be (?:helpful|useful)|(?:may|might|could) (?:need|justify|benefit from) an? |generated (?:directory|folder|package)\b)/i
const output =
  /\b(?:(?:create|generate|write|save|output|export)\s+(?:(?:it|as|to|into)\s+)*|(?:copy|move|save|write|export)\b.{1,100}\s(?:to|into|as)\s+|(?:skill|plugin),?\s+its\s+)\**$/i

const otherOwner = /(?:\x60[\w.-]+\x60|\bskill|\bplugin)[,;:]?\s+its\s+$/i

const generated =
  /\b(?:creates|generates|writes|saves)\b.{0,120}\b(?:under|in|to|into)\s+\x60((?:references|assets|templates|scripts)\/[\w./-]*\/)\x60/gi
export function resources(
  lines,
  start,
  path,
  index,
  visit,
  skill = path.split('/').at(-2),
  pattern = () => {},
  budget = { left: 2000000 },
) {
  if (!index) return
  const root = path.slice(0, path.lastIndexOf('/') + 1)
  const seen = new Set()
  const outputs = new Set(),
    bindings = new Map()
  let shell = false
  function record(target, line, alternatives = false) {
    if (!target || seen.has(target)) return
    if (slot.test(target)) {
      if (
        alternatives ||
        outputs.has(target.slice(0, target.lastIndexOf('/') + 1))
      )
        return
      seen.add(target)
      pattern(target, index.count(root, target, budget), line)
      return
    }
    seen.add(target)
    const actual = index.match(root + target)
    visit(
      target,
      actual?.startsWith(root) ? actual.slice(root.length) : undefined,
      line,
    )
  }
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
      } else if (shell)
        record(resolve(line, true, bindings, skill, true), i + 1)
      continue
    }
    if (comment) {
      if (!line.includes('-->')) continue
      line = line.slice(line.indexOf('-->') + 3)
      comment = false
    }
    if (marker) {
      fence = marker[1]
      bindings.clear()
      shell =
        !example &&
        shells.has(line.slice(marker[0].length).trim().toLowerCase())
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
    for (const m of line.matchAll(generated)) outputs.add(m[1])
    const alternatives = line.includes(' or ') && line.split('\x60').length >= 5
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
      record(
        resolve(m[1] || m[2] || m[3], !!m[3], new Map(), skill),
        i + 1,
        alternatives,
      )
    }
  }
}
