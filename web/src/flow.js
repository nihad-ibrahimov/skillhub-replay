// Static paths only. Never execute expressions or look up host variables.
import { resolve } from './pathExpr.js'
import { commands, templateArguments } from './shellPaths.js'

function literal(token, env) {
  if (token.length > 256) return null
  if (/^["']/.test(token) && token.at(-1) === token[0])
    token = token.slice(1, -1)
  token = token.replace(
    /\$(?:\{(\w+)\}|(\w+))/g,
    (_, a, b) => env.get(a || b) || '?',
  )
  return /^[\w./-]*$/.test(token) ? token : null
}
function condition(expr, env) {
  function atom(part) {
    part = part.trim()
    let negative = part.startsWith('! ')
    if (negative) part = part.slice(2).trim()
    part = part.replace(/^(?:\[\[? |test )| \]\]?$/g, '').trim()
    if (part.startsWith('! ')) {
      negative = !negative
      part = part.slice(2).trim()
    }
    let ok
    if (part === 'true' || part === 'false') ok = part === 'true'
    else if (/^-[zn] /.test(part)) {
      const value = literal(part.slice(3).trim(), env)
      if (value === null) return null
      ok = !!value === part.startsWith('-n ')
    } else {
      const m = part.match(/^(\S+)\s+(==?|!=|-eq|-ne)\s+(\S+)$/)
      if (!m) return null
      let a = literal(m[1], env),
        b = literal(m[3], env)
      if (a == null || b == null) return null
      if (['-eq', '-ne'].includes(m[2])) {
        if (!/^\d{1,12}$/.test(a) || !/^\d{1,12}$/.test(b)) return null
        a = Number(a)
        b = Number(b)
      }
      ok = (a === b) !== ['!=', '-ne'].includes(m[2])
    }
    return negative ? !ok : ok
  }
  if (expr.length > 1024 || expr.includes('$(')) return null
  const branches = expr.split('||').map((clause) => {
    const group = clause.split('&&').map(atom)
    return group.includes(false) ? false : group.includes(null) ? null : true
  })
  return branches.includes(true) ? true : branches.includes(null) ? null : false
}
function* tokens(line) {
  const control = line.match(/^(if|elif|while|until)\s/)
  if (line.length > 4096 || (control && line.includes('$('))) {
    if (control) yield control[1] + ' unknown'
    return
  }
  if (control) {
    const i = line.indexOf(';')
    yield i < 0 ? line : line.slice(0, i)
    line = i < 0 ? '' : line.slice(i + 1)
  }
  for (const chunk of commands(line)) {
    const m = chunk.match(/^(then|do|else)\s+(.+)$/)
    if (m) {
      yield m[1]
      yield m[2]
    } else yield chunk
  }
}

export class Flow {
  cases = [];
  *statements(line) {
    const header = line.match(/^case\s+(\S{1,128})\s+in$/)
    if (header) {
      if (this.cases.length >= 12)
        throw Error('Too many nested case statements.')
      this.cases.push([header[1], 0])
      return
    }
    if (this.cases.length && line === 'esac') {
      if (this.cases.pop()[1]) yield 'fi'
      return
    }
    const arm =
      this.cases.length && line.match(/^([\w.-]+(?:\|[\w.-]+)*|\*)\)\s*(.*)$/)
    if (arm) {
      const cur = this.cases.at(-1)
      const test =
        arm[1] === '*'
          ? 'true'
          : arm[1]
              .split('|')
              .map((v) => cur[0] + ' = ' + v)
              .join(' || ')
      yield (cur[1]++ ? 'elif ' : 'if ') + test
      line = arm[2]
    }
    yield* tokens(line)
  }
  states = [[new Map(), false]]
  frames = []
  steps = 0;
  *feed(line, skill, shell = true) {
    for (let chunk of this.statements(line)) {
      this.steps += Math.max(1, this.states.length)
      if (
        this.steps > 16000 ||
        this.frames.length > 12 ||
        this.states.some(([e]) => e.size > 128)
      )
        throw Error('Shell analysis limit reached. Select a smaller skill.')
      if (['then', 'do'].includes(chunk)) continue
      if (['fi', 'done'].includes(chunk)) {
        if (this.frames.length) {
          const [parent, remaining, finished, known] = this.frames.pop()
          const choices = [...finished, ...this.states, ...remaining]
          if (chunk === 'fi' && known) this.states = choices
          else if (chunk === 'fi' && parent.length === 1 && choices.length) {
            const [env, maybe] = parent[0],
              merged = new Map(env)
            const keys = new Set(choices.flatMap(([v]) => [...v.keys()]))
            for (const key of keys) {
              const values = new Set(choices.map(([v]) => v.get(key) ?? null))
              merged.set(
                key,
                values.size === 1
                  ? [...values][0]
                  : key === '@external'
                    ? true
                    : '<' + key + '>',
              )
            }
            this.states = [[merged, maybe]]
          } else this.states = parent
        }
        continue
      }
      const elifArm = chunk.startsWith('elif '),
        frame = this.frames.at(-1)
      if (chunk === 'else' || elifArm) {
        if (!frame) continue
        frame[2].push(...this.states)
        if (frame[2].length > 128)
          throw Error('Too many conditional alternatives.')
        this.states = frame[1]
        frame[1] = []
        if (chunk === 'else') continue
        chunk = chunk.slice(2)
      }
      if (chunk.startsWith('if ')) {
        const yes = [],
          no = []
        let known = true
        for (const [env, maybe] of this.states) {
          const test = condition(chunk.slice(3), env)
          if (test === null) known = false
          if (test !== false) yes.push([new Map(env), maybe || test === null])
          if (test !== true) no.push([new Map(env), maybe || test === null])
        }
        if (elifArm) {
          frame[1] = no
          frame[3] = frame[3] && known
        } else this.frames.push([this.states, no, [], known])
        this.states = yes
        continue
      }
      const loop = chunk.match(/^for\s+([A-Za-z_]\w*)\s+in\s+(.+)$/)
      if (loop || /^(?:while|until|for) /.test(chunk)) {
        this.frames.push([this.states, [], [], false])
        const expanded = []
        for (const [env, maybe] of this.states) {
          if (!loop) {
            if (/^(while|until) /.test(chunk)) {
              const test = condition(chunk.slice(chunk.indexOf(' ') + 1), env)
              if (test !== null && test === chunk.startsWith('until ')) continue
            }
            expanded.push([new Map(env), true])
            continue
          }
          let vals = loop[2]
            .trim()
            .split(/\s+/)
            .map((v) => literal(v, env))
          const span = loop[2].match(
            /^\{(0|[1-9]\d{0,4})\.\.(0|[1-9]\d{0,4})\}$/,
          )
          if (span) {
            const a = Number(span[1]),
              b = Number(span[2])
            if (Math.abs(a - b) >= 64)
              throw Error('Too many loop combinations. Select a smaller skill.')
            vals = Array.from({ length: Math.abs(a - b) + 1 }, (_, i) =>
              String(a + (a <= b ? i : -i)),
            )
          }
          const unknown = !vals.length || !vals.every(Boolean)
          if (unknown) {
            let pattern
            if (loop[2].includes('*') && !/[\s'\x60]/.test(loop[2]))
              pattern = resolve(
                loop[2].replaceAll('"', ''),
                true,
                new Map(env),
                skill,
              )
            vals = [pattern || '<' + loop[1] + '>']
          }
          if (expanded.length + vals.length > 64)
            throw Error('Too many loop combinations. Select a smaller skill.')
          for (const v of vals)
            expanded.push([new Map(env).set(loop[1], v), maybe || unknown])
        }
        this.states = expanded
        continue
      }
      const templates = [...templateArguments(chunk)]
      for (const [env, maybe] of this.states) {
        const target = resolve(chunk, true, env, skill, shell)
        if (!target) continue
        yield [target, maybe]
        if (target.startsWith('scripts/')) {
          for (const value of templates) {
            const path = resolve(value, false, env, skill)
            if (path) yield [path, maybe]
          }
        }
      }
    }
  }
}
