import test from 'node:test'
import { readFileSync } from 'node:fs'
import { resources, fileIndex } from '../src/resources.js'
import assert from 'node:assert/strict'
import { zipSync, strToU8 } from 'fflate'
import { picked, dropped } from '../src/imports.js'
import { readFiles } from '../src/read.js'
import { analyze } from '../src/engine.js'

const md = (body) =>
  '---\nname: export\ndescription: Export files\n---\n' + body
for (const c of JSON.parse(
  readFileSync(
    new URL('../../tests/dynamic_paths.json', import.meta.url),
    'utf8',
  ),
)) {
  test('dynamic paths: ' + c.label, () => {
    const index = fileIndex(),
      exact = [],
      patterns = {}
    for (const file of c.files) index.add('demo/' + file)
    index.add('other/assets/red/logo.svg')
    resources(
      c.lines,
      0,
      'demo/SKILL.md',
      index,
      (t) => exact.push(t),
      'demo',
      (t, n) => (patterns[t] = n),
    )
    assert.deepEqual(exact, c.exact)
    assert.deepEqual(patterns, c.patterns)
  })
}
test('shared names stay inside one archive and never select a sibling skill', async () => {
  const core = {
    'review/legacy/export/SKILL.md': md('Read `references/help.md`.'),
    'review/other/SKILL.md': md('Other skill.'),
    'review/other/references/help.md': '',
  }
  const shared = { 'review/_common/docs/references/help.md': '' }
  const r = await scan(picked([zip({ ...core, ...shared })], false))
  assert.ok(
    r.skills[0].sharedFiles[0].path.endsWith(
      '/_common/docs/references/help.md',
    ),
  )
  assert.equal(r.skills[0].missingFiles, 0)
  for (const input of [
    [zip(core), zip(shared)],
    [
      zip({
        ...core,
        ...shared,
        'review/_common/extra/references/help.md': '',
      }),
    ],
  ]) {
    const result = await scan(picked(input, false))
    assert.equal(result.skills[0].missingFiles, 1)
  }
})
test('explicit parent links, conditional paths and missing loop members', async () => {
  const src = md(
    '[tool](../../scripts/report.py)\n```bash\nif [ "$MODE" = prod ]; then cat references/extra.md; fi\nfor lang in en de; do cat "templates/$lang.csv"; done\n```',
  )
  const result = await scan(
    picked(
      [
        zip({
          'plugins/pkg/skills/export/SKILL.md': src,
          'plugins/pkg/scripts/report.py': '',
          'plugins/pkg/skills/export/templates/en.csv': '',
        }),
      ],
      false,
    ),
  )
  assert.equal(result.skills[0].sharedFiles.length, 1)
  assert.deepEqual(
    result.issues.map((f) => [f.title, f.line]),
    [
      ['Conditional path', 7],
      ['Missing resource', 8],
    ],
  )
})
test('bound loop combinations', () => {
  const values = '1 2 3 4 5 6 7 8 9'
  assert.throws(
    () =>
      resources(
        [
          '```sh',
          'for i in ' + values + '; do',
          'for j in ' + values + '; do',
          'done',
          'done',
          '```',
        ],
        0,
        'demo/SKILL.md',
        fileIndex(),
        () => {},
      ),
    /loop combinations/,
  )
})
test('Gemini workspace resources stay local to the skill in a ZIP', async () => {
  const path = '.gemini/skills/export/'
  const body = md(
    'Run `node .gemini/skills/export/scripts/ci.mjs [branch]`.\nRead `.gemini/skills/export/references/preview.md`.',
  )
  const files = {
    [path + 'SKILL.md']: body,
    '.gemini/skills/other/scripts/ci.mjs': '',
    '.gemini/skills/other/references/preview.md': '',
  }
  const broken = await scan(picked([zip(files)], false))
  assert.deepEqual(
    broken.issues.map((i) => [i.title, i.line]),
    [
      ['Missing resource', 5],
      ['Missing resource', 6],
    ],
  )
  files[path + 'scripts/ci.mjs'] = ''
  files[path + 'references/preview.md'] = ''
  assert.deepEqual((await scan(picked([zip(files)], false))).issues, [])
})
test('README command checks both the script and the template on the same line', async () => {
  const files = {
    'export/SKILL.md': md(
      '```bash\npython "$SKILL_DIR/scripts/export.py" --template "templates/${LANG:-en}.csv"\n```',
    ),
    'export/templates/fr.csv': '',
  }
  const check = async () =>
    (await scan(picked([zip(files)], false))).issues.map((i) => [
      i.title,
      i.line,
    ])
  assert.deepEqual(await check(), [
    ['Missing resource', 6],
    ['Missing default', 6],
  ])
  files['export/scripts/export.py'] = ''
  assert.deepEqual(await check(), [['Missing default', 6]])
  files['export/templates/en.csv'] = ''
  assert.deepEqual(await check(), [])
})
test('an alternative does not satisfy a missing default', async () => {
  const body = md('```bash\nL=${1:-en}; cat "$SKILL_DIR/templates/$L.csv"\n```')
  for (const missing of [true, false]) {
    const files = {
      'export/SKILL.md': body,
      'export/templates/fr.csv': '',
      'other/templates/en.csv': '',
    }
    if (!missing) files['export/templates/en.csv'] = ''
    const r = await scan(picked([zip(files)], false))
    const p = r.skills[0].patterns[0]
    assert.equal(p.fallback, 'templates/en.csv')
    assert.equal(p.missingDefault, missing)
    assert.equal(r.issues.length, missing ? 1 : 0)
    if (missing) assert.equal(r.issues[0].title, 'Missing default')
  }
})
test('ZIP patterns stay scoped and identify the source line', async () => {
  const text = md('Read `templates/{lang}.csv`.\nUse `assets/*.svg`.')
  const r = await scan(
    picked(
      [
        zip({
          'export/SKILL.md': text,
          'other/templates/en.csv': '',
          'export/assets/logo.svg': '',
        }),
      ],
      false,
    ),
  )
  assert.deepEqual(
    r.skills[0].patterns.map((p) => p.matched),
    [0, 1],
  )
  assert.equal(r.patternCount, 2)
  assert.equal(r.issues.length, 1)
  assert.equal(r.issues[0].line, 5)
  assert.equal(r.issues[0].title, 'Unmatched pattern')
})
const text = md(
  [
    'Use [guide](references/Quick%20start.md#content).',
    'Run `python3 scripts/run.py --help`. See `scripts/run.py`.',
    'Open ![icon](assets/icon.png).',
  ].join('\n'),
)
const zip = (files) =>
  new File(
    [
      zipSync(
        Object.fromEntries(
          Object.entries(files).map(([k, v]) => [k, strToU8(v)]),
        ),
      ),
    ],
    'export.zip',
  )
async function scan(entries) {
  const { docs, notes } = await readFiles(entries)
  return analyze(docs, notes)
}
test('ZIP checks supporting paths, not contents, and suggests exact casing', async () => {
  const result = await scan(
    picked(
      [
        zip({
          'export/SKILL.md': text,
          'export/references/Quick start.md': 'unread content',
          'export/assets/Icon.png': 'other content',
          'export/secrets.txt': 'hidden',
          'other/scripts/run.py': 'script',
        }),
      ],
      false,
    ),
  )
  assert.equal(result.resourceCount, 3)
  assert.deepEqual(
    result.issues.map((i) => i.line),
    [6, 7],
  )
  assert.match(result.issues[0].message, /scripts\/run.py/)
  assert.match(result.issues[1].message, /assets\/Icon.png/)
  assert.doesNotMatch(
    JSON.stringify(result),
    /secrets.txt|unread content|other content/,
  )
})
test('loose files have no package inventory, same-name ZIPs are independent', async () => {
  const loose = await scan(picked([new File([text], 'SKILL.md')], false))
  assert.equal(loose.issues.length, 0)
  assert.equal(loose.resourceCount, 0)
  const result = await scan(
    picked([zip({ 'SKILL.md': text }), zip({ 'scripts/run.py': '' })], false),
  )
  assert.equal(result.skills[0].missingFiles, 3)
})
test('wrapped references to another skill are not local and case stays scoped', async () => {
  const content = md(
    'Route to `mobile-store`; its\n  `references/ios.md` covers iOS.\nRead our own `references/guide.md`.',
  )
  const result = await scan(
    picked(
      [
        zip({
          'export/SKILL.md': content,
          'Export/references/guide.md': '',
        }),
      ],
      false,
    ),
  )
  assert.equal(result.resourceCount, 1)
  assert.equal(result.issues[0].title, 'Missing resource')
  assert.equal(result.issues[0].line, 7)
})
test('directory picker and drop only read skill bodies', async () => {
  const names = [
    'SKILL.md',
    'scripts/run.py',
    'references/Quick start.md',
    'assets/icon.png',
  ]
  const files = names.map((name, i) => ({
    name: name.split('/').at(-1),
    webkitRelativePath: 'export/' + name,
    size: text.length,
    arrayBuffer: async () => {
      assert.equal(i, 0)
      return strToU8(text)
    },
  }))
  const children = files.map((file, i) => ({
    isDirectory: false,
    name: names[i],
    file(resolve) {
      assert.equal(i, 0)
      resolve(file)
    },
  }))
  const dir = {
    name: 'export',
    isDirectory: true,
    createReader: () => ({
      readEntries: (resolve) => resolve(children.splice(0, 2)),
    }),
  }
  const drag = await dropped({ items: [{ webkitGetAsEntry: () => dir }] })
  for (const input of [picked(files, true), drag]) {
    const result = await scan(input)
    assert.equal(result.resourceCount, 3)
    assert.deepEqual(result.issues, [])
  }
})
test('ignore generated outputs, comments, examples and paths outside the package', async () => {
  const content = md(
    [
      '<!--',
      '[old](assets/old.svg)',
      '-->',
      '~~~',
      'Run `scripts/example.sh`',
      '~~~',
      'Create `assets/generated.png`.',
      'Example: `scripts/mock.py`',
      '[bad](references/%2E%2E/private.md)',
      '[remote](https://example.org/assets/icon.png)',
      'Run `<this-skill>/scripts/tool.py`',
      'Read `${CLAUDE_SKILL_DIR}/references/modes.md`',
    ].join('\n'),
  )
  const result = await scan(picked([zip({ 'SKILL.md': content })], false))
  assert.deepEqual(
    result.issues.map((i) => i.line),
    [15, 16],
  )
})
