import { resolve, matcher, shells, slot } from './pathExpr.js'
import { defaultExpr } from './shellPaths.js'
import { Flow } from './flow.js'

function sharedIndex(names) {
  const paths = new Map()
  for (const name of names) {
    const parts = name.split('/')
    if (parts.some((p) => !p || p === '..' || p === '.') || parts.length > 64)
      continue
    let prefix = ''
    for (let i = 0; i < parts.length - 1; i++) {
      prefix += parts[i] + '/'
      if (names.has(prefix + 'SKILL.md')) break
      if (!['scripts', 'references', 'assets', 'templates'].includes(parts[i]))
        continue
      // Exclude names below a nested skill too.
      if (
        parts.some(
          (_, j) =>
            j > i && names.has(parts.slice(0, j + 1).join('/') + '/SKILL.md'),
        )
      )
        break
      const target = parts.slice(i).join('/')
      for (const j of [i, i - 1, i - 2]) {
        if (
          j < 0 ||
          (j !== i &&
            !['_common', 'common', 'shared', '_shared'].includes(parts[j]))
        )
          continue
        const key = parts.slice(0, j).join('/') + '\0' + target
        paths.set(key, paths.has(key) && paths.get(key) !== name ? null : name)
      }
    }
  }
  return paths
}
// The worker keeps a name index per selection or archive. Only findings leave it.
const fold = (path) => path.normalize('NFC').toLowerCase()
export function fileIndex() {
  let shared = null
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
      shared = null
      const key = fold(path)
      folded.set(key, folded.has(key) && folded.get(key) !== path ? null : path)
    },
    shared(root, target) {
      if (!root) return
      shared ??= sharedIndex(names)
      const parts = root.slice(0, -1).split('/')
      if (target.startsWith('../')) {
        while (target.startsWith('../')) {
          if (!parts.length) return
          parts.pop()
          if (['plugins', 'packages', 'node_modules'].includes(parts.at(-1)))
            return
          target = target.slice(3)
        }
        const full = [...parts, target].join('/')
        if (!names.has(full)) return
        const dirs = full.split('/')
        for (let i = 1; i < dirs.length; i++) {
          if (names.has(dirs.slice(0, i).join('/') + '/SKILL.md')) return
        }
        return full
      }
      while (parts.length) {
        parts.pop()
        if (['plugins', 'packages', 'node_modules'].includes(parts.at(-1)))
          break
        const key = parts.join('/') + '\0' + target
        if (shared.has(key)) return shared.get(key)
      }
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
const exampleItem =
  /^\s*[-*+]\s+(?:\**examples?\**:|(?:adds?|creates?|generates?) example files\b)/i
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
  const seen = new Map()
  const outputs = new Set()
  let flow = new Flow()
  let shell = false,
    pending = '',
    first = 0,
    section = 0,
    exampleTable = false,
    layout = false
  function record(target, line, alternatives = false, maybe = false) {
    if (!target || (seen.has(target) && (!seen.get(target).maybe || maybe)))
      return
    if (
      slot.test(target) &&
      (alternatives ||
        outputs.has(target.slice(0, target.lastIndexOf('/') + 1)))
    )
      return
    seen.set(target, { line, maybe })
  }
  function report(target, { line, maybe }) {
    if (slot.test(target)) {
      const path = target.replace(defaultExpr, '$2')
      const fallback = path !== target && !slot.test(path) ? path : null
      pattern(
        target,
        index.count(root, target, budget),
        line,
        fallback,
        !!fallback && index.match(root + fallback) !== root + fallback,
      )
      return
    }
    const actual = index.match(root + target)
    const shared = actual === undefined ? index.shared(root, target) : undefined
    if (target.startsWith('../') && !shared) {
      const dirs = root.split('/').filter(Boolean)
      for (let t = target; t.startsWith('../'); t = t.slice(3)) {
        if (dirs.length <= 1) return
        dirs.pop()
        if (['plugins', 'packages', 'node_modules'].includes(dirs.at(-1)))
          return
      }
    }
    visit(
      target,
      actual?.startsWith(root) ? actual.slice(root.length) : undefined,
      line,
      shared,
      maybe,
    )
  }
  let fence = '',
    comment = false,
    exampleIndent = null,
    example = false,
    next = false
  for (let i = start; i < lines.length; i++) {
    let line = lines[i]
    const indent = line.length - line.trimStart().length
    if (
      exampleIndent !== null &&
      (!line.trim() || indent < exampleIndent || /^\s*[-*+]\s/.test(line))
    )
      exampleIndent = null
    const marker = line.match(/^\s*(`{3,}|~{3,})/)
    if (fence) {
      if (
        marker?.[1].startsWith(fence) &&
        !line.slice(marker[0].length).trim()
      ) {
        fence = ''
        next = example
      } else if (shell) {
        if (!pending) first = i + 1
        line = pending + line.trim()
        if (line.endsWith('\\') && line.length < 4096) {
          pending = line.slice(0, -1) + ' '
          continue
        }
        pending = ''
        for (const [target, maybe] of flow.feed(line, skill))
          record(target, first, false, maybe)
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
      flow = new Flow()
      pending = ''
      shell =
        !section &&
        !example &&
        shells.has(line.slice(marker[0].length).trim().toLowerCase())
      continue
    }
    const heading = line.match(/^(#{1,6})\s/)
    if (heading) {
      const depth = heading[1].length
      if (depth <= section) section = 0
      if (
        !section &&
        /^#{1,6}\s+(?:output structure|example effective skills)\b/i.test(line)
      )
        section = depth
    }
    if (!line.trimStart().startsWith('|')) exampleTable = false
    else if (/^\s*\|\s*Example (?:task|input|output)\s*\|/i.test(line))
      exampleTable = true
    if (!/^\s+[-*]\s/.test(line))
      layout =
        /\bstructure \x60(?:references|scripts|assets|templates)\/\x60 as:/i.test(
          line,
        )
    if (section || exampleTable || layout || !line.trim()) continue
    const afterExample = next
    next = false
    example = illustration.test(line)
    if (exampleItem.test(line)) exampleIndent = indent + 2
    const at = line.indexOf('<!--')
    if (at >= 0) {
      comment = !line.includes('-->', at + 4)
      line = line.slice(0, at)
    }
    for (const m of line.matchAll(generated)) outputs.add(m[1])
    const alternatives = line.includes(' or ') && line.split('\x60').length >= 5
    const described =
      /^\s*[-*]\s+\[[ x]\]\s+For [\w -]{1,50} skills,\s|\b(?:generated script|generated file|create new skill|(?:re)?generated .{0,48}skill has|\w*plugin_root)\b/i.test(
        line,
      )
    for (const m of line.matchAll(token)) {
      if (m[3]) {
        const tail = line.slice(
          m.index + m[0].length,
          m.index + m[0].length + 115,
        )
        const peer = tail.match(
          /^\s+in (?:the )?\x60([\w-]+)\x60(?: skill|\b|[.,])/i,
        )
        if (described || (peer && peer[1] !== skill) || tail.startsWith(']('))
          continue
        const prefix = line.slice(Math.max(0, m.index - 140), m.index)
        const owner =
          tail.match(/^\s+(?:of (?:the )?|\()([\w-]+) skill\b/i) ||
          prefix.match(/\b([\w-]+) skill['’]s\s+$/i)
        if (
          owner &&
          ![String(skill).toLowerCase(), 'this', 'the', 'current'].includes(
            owner[1].toLowerCase(),
          )
        )
          continue
        const prior = i > start ? lines[i - 1].slice(-140) : ''
        if (
          exampleIndent !== null ||
          example ||
          afterExample ||
          output.test(prefix) ||
          otherOwner.test(prior + ' ' + prefix)
        )
          continue
      }
      const raw = m[1] || m[2] || m[3]
      if (m[3]) {
        for (const [target, maybe] of new Flow().feed(raw, skill, false))
          record(target, i + 1, alternatives, maybe)
      } else record(resolve(raw, false, new Map(), skill), i + 1, alternatives)
    }
  }
  for (const [target, data] of seen) report(target, data)
}
