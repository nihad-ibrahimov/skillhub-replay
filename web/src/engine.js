import { bodyReview } from './similarity.js'
import { resources } from './resources.js'
import { parseDocument } from 'yaml'
import guides from './guides.json' with { type: 'json' }

const required =
  /\b(prerequisites?|requires?|required|must (?:first )?(?:use|read|load)|depends on)\b/i
const optional =
  /\b(not required|optional|does not require|never requires?|not a prerequisite|no need to)\b/i
const leaf = (p) => p.split('/').at(-1)
const clean = (s) =>
  s.replace(/[_-]/g, ' ').replace(/^./, (x) => x.toUpperCase())
const norm = (s) => s.toLowerCase().trim()
const group = (map, key, id) =>
  map.has(key) ? map.get(key).push(id) : map.set(key, [id])

function resolve(path, link) {
  const stack = path.split('/').slice(0, -1)
  for (const part of link.replaceAll('\\', '/').split('/')) {
    if (part === '..') {
      if (!stack.length) return null
      stack.pop()
    } else if (part && part !== '.') stack.push(part)
  }
  return stack.join('/')
}
function metadata(lines, warn) {
  if (lines[0]?.trim() !== '---') {
    warn(
      'No YAML header',
      'Start the file with a YAML header containing name and description.',
      1,
    )
    return [{}, 0]
  }
  const end = lines.findIndex((s, i) => i > 0 && s.trim() === '---')
  if (end < 0) {
    warn(
      'Unclosed YAML header',
      'Add a closing --- line after the metadata.',
      1,
    )
    return [{}, 1]
  }
  const yaml = lines.slice(1, end).join('\n')
  try {
    if (yaml.length > 65536) throw Error('Header exceeds 64 KiB.')
    const doc = parseDocument(yaml, {
      schema: 'core',
      prettyErrors: false,
      logLevel: 'error',
    })
    if (doc.errors.length) throw doc.errors[0]
    const data = doc.toJS({ maxAliasCount: 0, mapAsMap: true })
    if (!(data instanceof Map))
      throw Error('Expected name and description fields.')
    const output = {}
    for (const key of ['name', 'description']) {
      if (typeof data.get(key) === 'string' && data.get(key).trim())
        output[key] = data.get(key).trim()
      else
        warn(
          'Missing ' + key,
          'Add a non-empty ' + key + ' field to the YAML header.',
          1,
        )
    }
    return [output, end + 1]
  } catch (e) {
    const line =
      typeof e.pos?.[0] === 'number'
        ? yaml.slice(0, e.pos[0]).split('\n').length + 1
        : 1
    warn('Invalid YAML', String(e.message).slice(0, 180), line)
    return [{}, end + 1]
  }
}
function links(lines, start, visit) {
  let fence = ''
  for (let i = start; i < lines.length; i++) {
    const s = lines[i]
    const startFence = s.match(/^\s*(\x60{3,}|~~~+)/)?.[1]
    if (startFence) {
      if (!fence) fence = startFence
      else if (startFence.startsWith(fence)) fence = ''
      continue
    }
    if (fence || /^\s*<!--/.test(s)) continue
    const seen = new Set()
    for (const match of s.matchAll(
      /(?:^|[\s('"<\x60\[])((?:\.{1,2}[\\/])?(?:[\p{L}\p{N}._@+-]+[\\/])+SKILL\.md)\b/giu,
    )) {
      const raw = match[1]
      if (!/^\.\.?[\\/]/.test(raw) && !match[0].startsWith('(')) continue
      if (seen.has(raw)) continue
      seen.add(raw)
      const clause = s
        .slice(0, match.index)
        .split(/[;!?]|\.\s+/)
        .at(-1)
      visit(raw, i + 1, required.test(clause) && !optional.test(clause))
    }
  }
}
function cycles(skills, issue) {
  const state = [],
    stack = []
  function walk(id) {
    state[id] = 1
    stack.push(id)
    for (const edge of skills[id].out) {
      if (!edge.required || edge.to == null) continue
      if (!state[edge.to]) walk(edge.to)
      else if (state[edge.to] === 1) {
        const chain = stack.slice(stack.indexOf(edge.to)).concat(edge.to)
        issue(
          id,
          'Circular requirement',
          chain
            .map((n) => skills[n].name)
            .join(' → ')
            .slice(0, 500),
          edge.line,
        )
      }
    }
    stack.pop()
    state[id] = 2
  }
  for (const s of skills) if (!state[s.id]) walk(s.id)
}
export function analyze(docs, notes = []) {
  const copies = [],
    issues = [],
    paths = new Map(),
    names = new Map()
  const issue = (id, title, message, line, related) => {
    if (issues.length < 5000) issues.push({ id, title, message, line, related })
  }
  let linkCount = 0,
    resourceCount = 0,
    patternCount = 0
  const budget = { left: 2000000 }
  const skills = docs.map((doc, id) => {
    const { text, path, single, samplePrompts, index } = doc
    const lines = text.split(/\r\n?|\n/)
    let valid = true
    const [data, offset] = metadata(lines, (...args) => {
      valid = false
      issue(id, ...args)
    })
    const folder = path.split('/').at(-2)
    const name = (
      data.name ||
      folder ||
      leaf(path).replace(/\.md$/i, '') ||
      'Untitled'
    ).slice(0, 160)
    const description =
      data.description ||
      lines
        .slice(offset, offset + 60)
        .find((l) => /^[\p{L}\p{N}]/u.test(l.trim()) && l.length > 15)
        ?.trim() ||
      ''
    const key = norm(name)
    const guide = Object.hasOwn(guides, key) && guides[key]
    const known =
      guide && new RegExp(guide[0], 'i').test(description.slice(0, 3000))
    const title = clean(name)
      .replace(/^Gws\b/, 'GWS')
      .replace(/\b(?:seo|pdf|ui|cli|api|css|sdk)\b/gi, (x) => x.toUpperCase())
    const examples = lines
      .slice(offset, offset + 200)
      .filter((l) => /^\s*[-*]\s+["“].{10,140}["”]\s*$/.test(l))
      .slice(0, 3)
      .map((s) => s.trim().slice(3, -1))
    const purpose = description
      .replace(
        /^(?:use this skill (?:when (?:the user (?:asks? (?:about|for)|wants to) )?|to )|use (?:when|for) )/i,
        '',
      )
      .split(/[.;\n]|, or /)[0]
      .trim()
    const topic =
      purpose.length > 112
        ? purpose.slice(0, 112).replace(/\s+\S*$/, '')
        : purpose
    const prompts =
      samplePrompts ||
      (known
        ? guide[2]
        : examples.length
          ? examples
          : [
              topic
                ? 'Help me plan this task using ' + name + ' — ' + topic + '.'
                : 'Explain what ' + name + ' can do and when to use it.',
              'What information do you need before starting with ' + name + '?',
            ])
    const out = []
    links(lines, offset, (raw, line, required) => {
      if (++linkCount + resourceCount + patternCount > 30000)
        throw Error('Too many skill links. Select a smaller folder.')
      out.push({ from: id, raw, line, required, to: null })
    })
    let missingFiles = 0
    const patterns = []
    const sharedFiles = []
    resources(
      lines,
      offset,
      path,
      index,
      (target, actual, line, shared, maybe) => {
        if (++resourceCount + linkCount + patternCount > 30000)
          throw Error('Too many links. Select a smaller folder.')
        if (target === actual) return
        if (shared) {
          sharedFiles.push({ target, path: shared, line })
          return
        }
        missingFiles++
        if (maybe) {
          issue(
            id,
            'Conditional path',
            target + ' — check whether this branch runs in your environment.',
            line,
          )
          return
        }
        issue(
          id,
          actual ? 'Resource path case differs' : 'Missing resource',
          actual
            ? target + ' — match the spelling on disk: ' + actual + '.'
            : target +
                ' — restore this file from the original package or correct the path in SKILL.md.',
          line,
        )
      },
      name,
      (target, matched, line, fallback, missingDefault) => {
        if (++patternCount + resourceCount + linkCount > 30000)
          throw Error('Too many links. Select a smaller folder.')
        patterns.push({ target, matched, line, fallback, missingDefault })
        if (missingDefault) {
          missingFiles++
          issue(
            id,
            'Missing default',
            fallback + ' — include the default file or change the fallback.',
            line,
          )
        } else if (!matched) {
          missingFiles++
          issue(
            id,
            'Unmatched pattern',
            target + ' — check the runtime value or include a matching file.',
            line,
          )
        }
      },
      budget,
    )
    const loc = single ? name + '/SKILL.md' : path
    group(names, key, id)
    group(paths, norm(loc), id)
    return {
      id,
      path,
      text,
      bodyStart: valid ? offset : null,
      name,
      title,
      description,
      summary: known && !samplePrompts ? guide[1] : description,
      prompts,
      missingFiles,
      patterns,
      sharedFiles,
      out,
      incoming: [],
      loc,
      single,
    }
  })
  for (const ids of names.values())
    if (ids.length > 1) {
      const first = skills[ids[0]]
      for (const id of ids) skills[id].duplicate = true
      if (ids.every((id) => skills[id].text === first.text)) {
        copies.push(ids)
        for (const id of ids.slice(1)) skills[id].sameAs = first.id
      } else {
        issue(
          first.id,
          'Duplicate skill name',
          ids.length +
            ' files use “' +
            first.name +
            '” with differing content. Compare their source files.',
          1,
          ids,
        )
      }
    }
  for (const s of skills) {
    for (const e of s.out) {
      const dest = resolve(s.loc, e.raw)
      const target = dest && paths.get(norm(dest))
      if (target?.length === 1) {
        e.to = target[0]
        skills[e.to].incoming.push(e)
        if (skills[e.to].loc !== dest)
          issue(
            s.id,
            'Path case differs',
            e.raw + ' may fail on case-sensitive systems.',
            e.line,
          )
      } else {
        issue(
          s.id,
          target
            ? 'Ambiguous link'
            : e.required
              ? 'Missing requirement'
              : 'Unresolved reference',
          e.raw +
            ' — ' +
            (target ? 'Multiple files match.' : 'Not found in this selection.'),
          e.line,
        )
      }
    }
  }
  cycles(skills, issue)
  for (const note of notes) issue(null, 'Skipped file', note)
  if (issues.length === 5000) issueLimit(issues)
  const sharedCount = skills.reduce((n, s) => n + s.sharedFiles.length, 0)
  return {
    skills,
    issues,
    linkCount,
    sharedCount,
    resourceCount: resourceCount - sharedCount,
    patternCount,
    notes,
    copies,
    bodyReview: bodyReview(skills),
  }
}
function issueLimit(issues) {
  issues.push({
    id: null,
    title: 'Display limit',
    message: 'Showing the first 5,000 findings. Try a smaller collection.',
  })
}
export function impact(skills, selected) {
  const seen = new Set([selected]),
    queue = [selected],
    result = []
  for (let i = 0; i < queue.length; i++) {
    for (const e of skills[queue[i]].incoming) {
      if (!e.required || seen.has(e.from)) continue
      seen.add(e.from)
      queue.push(e.from)
      result.push({ ...e, direct: i === 0 })
    }
  }
  return result
}
