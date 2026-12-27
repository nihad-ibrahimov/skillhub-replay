import test from 'node:test'
import assert from 'node:assert/strict'
import { analyze } from '../src/engine.js'

const skill = (name, body) => ({
  path: name + '/SKILL.md',
  text: [
    '---',
    'name: ' + name,
    'description: Example ' + name,
    '---',
    body,
  ].join('\r\n'),
})
const template =
  'Read the message and check its original thread before drafting the next response. Confirm all recipients before sending the updated message.'
const reply = template + '\n```bash\nmail reply --draft\n```'

test('YAML and whitespace do not create capabilities or merge routing IDs', () => {
  const r = analyze([
    skill('beta', 'Plan   the\nrelease.'),
    skill('alpha', 'Plan the release.'),
    skill('gamma', 'Plan the Release.'),
    skill('empty', ' '),
    { path: 'invalid/SKILL.md', text: 'Plan the release.' },
  ])
  assert.deepEqual(r.bodyReview.groups, [[1, 0]])
  assert.equal(r.bodyReview.extra, 1)
  assert.equal(r.bodyReview.unique, 2)
  assert.equal(r.bodyReview.skipped, 2)
  assert.equal(r.skills[0].sameAs, undefined)
  assert.deepEqual(r.copies, [])
  assert.equal(JSON.stringify(r.bodyReview).includes('release'), false)
})

test('Changed commands stay advisory and only one representative is compared', () => {
  const r = analyze([
    skill('reply', reply),
    skill('reply-all', reply.replace('mail reply', 'mail reply-all')),
    skill('second', reply),
  ])
  assert.deepEqual(r.bodyReview.groups, [[0, 2]])
  assert.deepEqual(r.bodyReview.similar, [
    { a: 0, b: 1, percent: 92, reason: 'Code examples differ' },
  ])
  assert.equal(r.issues.length, 0)
})

test('A shared prerequisite alone is not evidence of a copy', () => {
  const { bodyReview: r } = analyze(
    ['docs', 'slides', 'mail'].map((n) =>
      skill(n, 'Read ../shared/SKILL.md first. Then use ' + n + '.'),
    ),
  )
  assert.deepEqual(r.groups, [])
  assert.equal(r.similarCount, 0)
})

test('Recognize common templates, highlight rule changes and bound large lists', () => {
  const docs = Array.from({ length: 20 }, (_, i) =>
    skill('s' + i, template + ' Always check item ' + i + '.'),
  )
  docs.push(skill('last', template + ' Never check item 1.'))
  const r = analyze(docs).bodyReview
  assert.equal(r.similarCount, 210)
  assert.equal(r.similar.length, 100)
  assert.equal(r.similar[0].reason, 'Shared template')
  assert.equal(
    analyze(docs.slice(-2)).bodyReview.similar[0].reason,
    'Rule wording differs',
  )
})

test('Very long text still participates in exact comparison', () => {
  const long = 'a'.repeat(66000)
  const r = analyze([skill('first', long), skill('other', long)]).bodyReview
  assert.equal(r.limited, true)
  assert.deepEqual(r.groups, [[0, 1]])
})
