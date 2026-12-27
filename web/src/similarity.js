// Keep this in sync with replay/similarity.py. Only IDs and scores leave the worker.
function signals(body) {
  const code = []
  let inside = false
  for (const line of body) {
    if (/^\s*(?:~~~|\x60\x60\x60)/.test(line)) inside = !inside
    else if (inside && line.trim()) code.push(line.trim().replace(/\s+/g, ' '))
  }
  const rules = body
    .join('\n')
    .toLowerCase()
    .match(/\b(?:never|not|always|must|forbid|allow|deny|without|only)\b/g)
  return { code: code.join('\n'), rules: (rules || []).join(' ') }
}

export function bodyReview(skills) {
  const texts = new Map(),
    features = new Map(),
    freq = new Map()
  let compared = 0,
    budget = 500000,
    limited = false
  const folders = skills.map((s) => s.path.replace(/\/SKILL\.md$/i, ''))
  const ordered = [...skills].sort((a, b) => {
    const x = folders[a.id],
      y = folders[b.id]
    return x < y ? -1 : x > y ? 1 : a.id - b.id
  })
  for (const { id, text, bodyStart } of ordered) {
    if (bodyStart == null) continue
    const lines = text.split(/\r\n?|\n/).slice(bodyStart)
    const normalized = lines.join(' ').trim().replace(/\s+/g, ' ')
    if (!normalized) continue
    compared++
    if (texts.has(normalized)) {
      texts.get(normalized).push(id)
      continue
    }
    texts.set(normalized, [id])
    if (
      normalized.length > 131072 ||
      (normalized.length > 65536 && [...normalized].length > 65536)
    ) {
      limited = true
      continue
    }
    const words = normalized.toLowerCase().split(' ')
    const pairs = new Set()
    for (let i = 1; i < words.length; i++)
      pairs.add(words[i - 1] + ' ' + words[i])
    if (pairs.size < 12) continue
    if (pairs.size > budget) {
      limited = true
      continue
    }
    budget -= pairs.size
    for (const p of pairs) freq.set(p, (freq.get(p) || 0) + 1)
    features.set(id, { pairs, ...signals(lines) })
  }
  const groups = [...texts.values()]
    .filter((g) => g.length > 1)
    .sort((a, b) => b.length - a.length)
  const postings = new Map(),
    similar = []
  const order = new Map(ordered.map((s, i) => [s.id, i]))
  const rank = (x, y) =>
    y.percent - x.percent ||
    order.get(x.a) - order.get(y.a) ||
    order.get(x.b) - order.get(y.b)
  let hitsLeft = 12000000,
    similarCount = 0
  for (const [b, right] of features) {
    for (const p of right.pairs) hitsLeft -= postings.get(p)?.length || 0
    if (hitsLeft < 0) {
      limited = true
      break
    }
    const counts = new Map()
    for (const p of right.pairs) {
      if (!postings.has(p)) postings.set(p, [])
      const ids = postings.get(p)
      for (const a of ids) {
        if (!counts.has(a)) counts.set(a, { hits: 0, common: 0 })
        const row = counts.get(a)
        row.hits++
        if (freq.get(p) >= 4) row.common++
      }
      ids.push(b)
    }
    for (const [a, { hits, common }] of counts) {
      const left = features.get(a)
      const size = left.pairs.size + right.pairs.size
      if (8 * hits < 3 * size) continue
      const percent = Math.min(99, Math.round((200 * hits) / size))
      const reason =
        left.code !== right.code
          ? 'Code examples differ'
          : left.rules !== right.rules
            ? 'Rule wording differs'
            : common * 2 >= hits
              ? 'Shared template'
              : 'Similar wording'
      similar.push({ a, b, percent, reason })
      similarCount++
    }
    if (similar.length > 1000) similar.sort(rank).length = 100
  }
  return {
    compared,
    skipped: skills.length - compared,
    unique: texts.size,
    extra: compared - texts.size,
    groups,
    similar: similar.sort(rank).slice(0, 100),
    similarCount,
    limited,
  }
}
