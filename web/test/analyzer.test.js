import test from 'node:test'
import assert from 'node:assert/strict'
import { zipSync, strToU8 } from 'fflate'
import { analyze, impact } from '../src/engine.js'
import { readFiles } from '../src/read.js'
import { sample } from '../src/sample.js'
import { indexSkills, rank } from '../src/rank.js'
const skill = (name, body = '', description = 'Do ' + name) => ({
  path: name + '/SKILL.md',
  text: [
    '---',
    'name: ' + name,
    'description: ' + description,
    '---',
    body,
  ].join('\n'),
})
const entry = (name, content) => ({
  path: name,
  file: new File([content], name),
  single: true,
})
test('Sample reports real missing links and indirect callers', () => {
  const { skills, issues } = analyze(sample)
  assert.equal(issues.length, 2)
  assert.equal(issues[1].line, 6)
  assert.deepEqual(
    impact(skills, 0).map((e) => e.direct),
    [true, true, false],
  )
})
test('Repeated links count once for removal, never mix a reference into the chain', () => {
  const r = analyze([
    skill('a', 'Prerequisite: ../b/SKILL.md\nSee [B](../b/SKILL.md)'),
    skill('b'),
    skill('c', 'Optional: ../b/SKILL.md'),
  ])
  assert.equal(r.linkCount, 3)
  assert.equal(impact(r.skills, 1).length, 1)
})
test('Cycle terminates and does not count the starting node', () => {
  const r = analyze([
    skill('one', 'Required: ../two/SKILL.md'),
    skill('two', 'Must read ../one/SKILL.md'),
  ])
  assert.equal(r.issues[0].title, 'Circular requirement')
  assert.equal(impact(r.skills, 1).length, 1)
})
test('Nested paths, anchors, CRLF and two independent roots', () => {
  const docs = ['first', 'second'].flatMap((prefix) =>
    [skill('one', 'Read [two](../two/SKILL.md#start)'), skill('two')].map(
      (d) => ({
        ...d,
        path: prefix + '/' + d.path,
        text: d.text.replaceAll('\n', '\r\n'),
      }),
    ),
  )
  const r = analyze(docs)
  assert.equal(r.issues.length, 0)
  assert.equal(r.copies.length, 2)
  assert.equal(r.skills[2].out[0].to, 3)
  assert.equal(r.skills[2].out[0].line, 5)
})
test('Code blocks, filenames in prose, remote links, negation', () => {
  const r = analyze([
    skill(
      'one',
      '~~~\nRequired: ../silent/SKILL.md\n~~~\n[ext](https://example.org/a/SKILL.md)\nsee skills/folder/SKILL.md\nNot required: ../two/SKILL.md',
    ),
    skill('two'),
  ])
  assert.equal(r.linkCount, 1)
  assert.equal(impact(r.skills, 1).length, 0)
})
test('Missing description, missing YAML, unclosed YAML and broken syntax', () => {
  const docs = [
    '---\nname: x\n---',
    'nothing here',
    '---\nignored',
    '---\nname: [\n---',
  ].map((text, i) => ({ path: i + '/SKILL.md', text }))
  assert.deepEqual(
    analyze(docs).issues.map((i) => i.title),
    [
      'Missing description',
      'No YAML header',
      'Unclosed YAML header',
      'Invalid YAML',
    ],
  )
})
test('Folded header and case mismatch', () => {
  const r = analyze([
    skill('one', 'See ../Two/SKILL.md', '>-\n  folded\n  header'),
    skill('two'),
  ])
  assert.equal(r.skills[0].description, 'folded header')
  assert.equal(r.issues[0].title, 'Path case differs')
})
test('Different same-name skills are flagged, identical ones collapse only in prompt ranking', () => {
  const a = skill('same'),
    b = { ...a, path: 'extra/same/SKILL.md' }
  assert.equal(analyze([a, b]).issues.length, 0)
  assert.equal(indexSkills(analyze([a, b]).skills).all.length, 1)
  assert.equal(
    analyze([a, { ...b, text: b.text + 'edit' }]).issues[0].title,
    'Duplicate skill name',
  )
})
test('ZIP and loose Markdown links', async () => {
  const archive = zipSync({
    'a/SKILL.md': strToU8(skill('a', 'Requires ../b/SKILL.md').text),
    'b/SKILL.md': strToU8(skill('b').text),
    'other.txt': strToU8('ignore'),
  })
  for (const files of [
    [entry('example.zip', archive)],
    [
      entry('SKILL.md', skill('a', 'Requires ../b/SKILL.md').text),
      entry('SKILL.md', skill('b').text),
    ],
  ]) {
    const input = await readFiles(files)
    const r = analyze(input.docs)
    assert.equal(r.skills.length, 2)
    assert.equal(r.issues.length, 0)
    assert.equal(r.linkCount, 1)
  }
})
test('Incomplete selection is explicit', async () => {
  await assert.rejects(
    readFiles([entry('bad.zip', 'invalid')]),
    /Could not read/,
  )
  await assert.rejects(readFiles([entry('readme.txt', '')]), /No SKILL/)
  await assert.rejects(
    readFiles([entry('bad.md', new Uint8Array([255]))]),
    /UTF-8/,
  )
  const r = await readFiles([
    entry('big.md', 'a'.repeat(1048577)),
    entry('other.md', skill('a').text),
  ])
  assert.equal(r.docs.length, 1)
  assert.equal(r.notes.length, 1)
})
test('Prompt tests prefer evidence and abstain for unrelated text', () => {
  const i = indexSkills(analyze(sample).skills)
  assert.equal(
    rank(i, 'Check keyboard accessibility on a checkout form')[0].id,
    0,
  )
  assert.equal(rank(i, 'Test a web browser login with Playwright')[0].id, 2)
  assert.deepEqual(rank(i, 'Can you find a dinner recipe?'), [])
  assert.deepEqual(rank(i, '   '), [])
})
