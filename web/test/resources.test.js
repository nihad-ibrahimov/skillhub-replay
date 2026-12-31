import test from 'node:test'
import assert from 'node:assert/strict'
import { zipSync, strToU8 } from 'fflate'
import { picked, dropped } from '../src/imports.js'
import { readFiles } from '../src/read.js'
import { analyze } from '../src/engine.js'

const md = (body) =>
  '---\nname: export\ndescription: Export files\n---\n' + body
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
