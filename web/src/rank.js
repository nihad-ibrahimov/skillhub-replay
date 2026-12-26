// A deterministic lexical ranking, independent of the active Library card.
const stop = new Set(
  'used using for the and this that you are help from does not with your use how can who what where when why which them need using only into have our all please someone want before make task through more first than about some find compare build show great please write give like look assist tell would could something trying work project plan when want task example simple common best way today new small one need help getting should files start request explain team'.split(
    ' ',
  ),
)
const stem = (s) => s.replace(/ies$/, 'y').replace(/(ers?|ing|ed|(?<!s)s)$/, '')
const weak = new Set(
  'skill skills recipe create design review improve test run convert analyze data check generate report summarize list build tool page'
    .split(' ')
    .map(stem),
)
const words = (text) => [
  ...new Set(
    text
      .toLowerCase()
      .match(/[a-z0-9]+/g)
      ?.filter(
        (s) =>
          (s.length > 2 || ['ui', 'ux', 'ai', 'db', 'pr', 'ci'].includes(s)) &&
          !stop.has(s),
      )
      .map((s) =>
        /^(?:pdf|doc|ppt|xls|api)s$/.test(s)
          ? s.slice(0, -1)
          : s.length > 4
            ? stem(s)
            : s,
      ) || [],
  ),
]
// Narrow, supported vocabulary for installed editorial guides. A bare verb is
// insufficient, and skills absent from a collection can never be suggested.
const vocabulary = new Map(
  Object.entries({
    accessibility: 'wcag a11y keyboard aria tabbing',
    documents: 'docx doc',
    spreadsheets: 'spreadsheet xlsx csv workbook',
    presentations: 'powerpoint pptx slides',
    'review-agent': 'patch regression defect diff',
    'serena-local': 'symbol reference',
    'frontend-testing-debugging': 'browser playwright',
    'ast-grep-local': 'ast syntax structural',
    'core-web-vitals': 'lcp cls inp',
    imagegen: 'illustration picture photo',
    pdf: 'pdf',
  }).map(([name, text]) => [name, new Set(words(text))]),
)
const topics = [
  ['wcag keyboard aria accessibility contrast screenreader a11y'],
  ['speed slow latency performance lighthouse'],
  ['spreadsheet workbook xlsx excel'],
  ['slides powerpoint presentation pptx deck'],
  ['image generate illustration photo bitmap picture'],
  ['screenshot playwright browser e2e'],
  ['docx word document'],
  ['revision recall flashcard quiz'],
  ['search seo indexing'],
  ['pdf ocr'],
  ['skill creator create authoring'],
  ['frontend ui landing website interface'],
  ['calendar insert event schedule invite'],
].map(([s]) => new Set(words(s)))
export function indexSkills(skills) {
  const counts = new Map()
  const all = skills
    .filter((s) => s.sameAs == null)
    .map((s) => {
      const terms = new Map()
      for (const [text, weight] of [
        [s.name, 4],
        [
          s.description
            .slice(0, 2500)
            .split(/\b(?:do not use|not for|avoid using)\b/i)[0],
          2,
        ],
        [s.summary.slice(0, 400), 1.4],
        [s.prompts.join(' '), 1.2],
      ]) {
        for (const w of words(text))
          terms.set(w, Math.max(terms.get(w) || 0, weight))
      }
      for (const w of terms.keys()) counts.set(w, (counts.get(w) || 0) + 1)
      return { skill: s, terms }
    })
  return { all, counts }
}
export function rank({ all, counts }, request) {
  const tokens = words(request),
    results = []
  if (!tokens.length) return []
  for (const { skill, terms } of all) {
    let score = 0
    const matches = []
    for (const t of tokens) {
      if (terms.has(t)) {
        const idf = Math.log(1 + (all.length + 1) / ((counts.get(t) || 0) + 1))
        score += terms.get(t) * idf
        matches.push(t)
      } else if (
        topics.some((g) => g.has(t) && [...g].some((w) => terms.has(w)))
      )
        score += 0.65
    }
    const exact = skill.prompts.some(
      (p) => p.toLowerCase() === request.trim().toLowerCase(),
    )
    if (exact) score += 10
    const title = words(skill.name)
    const domain = vocabulary.get(skill.name.toLowerCase())
    const anchors =
      domain && tokens.filter((t) => domain.has(t) && terms.has(t)).length
    if (anchors) score += anchors * 6
    const titleMatch = matches.some((t) => terms.get(t) === 4 && !weak.has(t))
    const typedName = request
      .toLowerCase()
      .split(/[\s`$]+/)
      .includes(skill.name.toLowerCase())
    if (typedName && skill.name.includes('-')) score += 20
    if (
      tokens.includes('skill') &&
      title.includes('skill') &&
      /\b(create|make|author|design|update|write)\b/i.test(request) &&
      title.includes('creator')
    )
      score += 14
    if (
      tokens.includes('skill') &&
      title.includes('skill') &&
      /\b(install|add|download)\b/i.test(request) &&
      title.includes('install')
    )
      score += 14
    if (
      /^persona-/.test(skill.name) &&
      !typedName &&
      !tokens.includes('persona')
    )
      score *= 0.42
    if (skill.name.startsWith('recipe-') && !tokens.includes('recipe'))
      score *= 0.6
    if (
      /\b(landing page|website|interface)\b/i.test(request) &&
      /\b(create|design|make|build)\b/i.test(request) &&
      title.includes('frontend') &&
      !title.includes('test')
    )
      score += 9
    if (
      title.includes('live') &&
      title.includes('control') &&
      !typedName &&
      !/\b(open|live|active|connected|session|add-in)\b/i.test(request)
    )
      score *= 0.48
    const id = skill.name.toLowerCase()
    const intent =
      (id === 'seo' &&
        /\b(search results|search rankings?|search engines?)\b/i.test(
          request,
        )) ||
      (id === 'skill-installer' &&
        tokens.includes('skill') &&
        /\b(set up|existing)\b/i.test(request)) ||
      (id === 'gws-calendar-agenda' &&
        tokens.includes('calendar') &&
        /\b(agenda|today|tomorrow|upcoming|this week)\b/i.test(request))
    if (intent) score += 12
    const enough =
      intent ||
      anchors > 0 ||
      matches.length >= 2 ||
      (matches.length === 1 &&
        (titleMatch ||
          (tokens.length <= 2 && !weak.has(matches[0])) ||
          score > 12))
    if (exact || (enough && score >= 1.35))
      results.push({ id: skill.id, score, matches, exact })
  }
  return results.sort((a, b) => b.score - a.score).slice(0, 3)
}
