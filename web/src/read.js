import { unzipSync } from 'fflate'
import { fileIndex } from './resources.js'

const MiB = 1024 * 1024,
  maxFiles = 1500,
  totalLimit = 32 * MiB
const isSkill = (p) =>
  /(^|\/)skill\.md$/i.test(p) &&
  !/(^|\/)(?:\.git|__MACOSX|node_modules|\.venv)\//.test(p)
const loose = (p) => /\.md$/i.test(p)
export async function readFiles(input) {
  if (input.length > 50000) throw Error('Try a smaller folder.')
  const folder = fileIndex()
  const docs = [],
    notes = []
  let total = 0,
    archive = 0,
    skipped = 0,
    scanned = 0
  function check(path, bytes) {
    if (++scanned > maxFiles || (total += bytes) > totalLimit)
      throw Error(
        'Select a smaller collection. The limit is 1,500 skills or 32 MiB of Markdown.',
      )
    if (bytes > MiB) {
      notes.push(path + ' exceeds the 1 MiB file limit.')
      return false
    }
    return true
  }
  function add(path, buf, single = false, index = null) {
    try {
      const text = new TextDecoder('utf-8', { fatal: true }).decode(buf)
      if (text.includes('\0')) throw Error()
      docs.push({ path, text, single, index })
    } catch {
      notes.push(path + ' is not UTF-8 Markdown.')
    }
  }
  for (const entry of input) {
    const { file, path } = entry
    if (!entry.single) folder.add(path)
    if (entry.single && /\.zip$/i.test(path)) {
      if ((archive += file.size) > 64 * MiB)
        throw Error(
          'ZIP files must total 64 MiB or less. Try opening the extracted folder.',
        )
      const index = fileIndex()
      let files
      try {
        let entries = 0
        files = unzipSync(new Uint8Array(await file.arrayBuffer()), {
          filter(f) {
            if (++entries > 40000) throw Error('Too many entries')
            if (
              f.name.startsWith('/') ||
              f.name.includes('\\') ||
              f.name.split('/').includes('..') ||
              f.name.length > 1024
            ) {
              skipped++
              return false
            }
            index.add(path + '/' + f.name)
            return isSkill(f.name) && check(f.name, f.originalSize)
          },
        })
      } catch (e) {
        throw Error(
          'Could not read ' +
            path +
            '. Use a valid, unencrypted ZIP within the file limits or select a smaller folder.',
        )
      }
      for (const [p, b] of Object.entries(files))
        add(path + '/' + p, b, false, index)
    } else if (isSkill(path) || (entry.single && loose(path))) {
      if (!check(path, file.size)) continue
      try {
        add(
          path,
          await file.arrayBuffer(),
          entry.single,
          entry.single ? null : folder,
        )
      } catch {
        notes.push('Could not read ' + path)
      }
    }
  }
  if (skipped)
    notes.push(skipped + ' unsafe or unsupported archive paths were skipped.')
  if (!docs.length)
    throw Error(
      notes[0] ||
        'No SKILL.md files found. Select a skill folder, a Markdown file or a ZIP containing SKILL.md files.',
    )
  docs.sort((a, b) => a.path.localeCompare(b.path, 'en', { numeric: true }))
  return { docs, notes }
}
