// Drain all batches. Chromium's directory reader caps each batch at 100 entries.
export async function dropped(transfer) {
  const entries = Array.from(transfer.items || [], (i) =>
    i.webkitGetAsEntry?.(),
  ).filter(Boolean)
  if (!entries.length) return picked(transfer.files, false)
  const result = []
  let n = 0
  async function walk(entry, prefix) {
    if (++n > 50000 || prefix.length > 1500)
      throw Error('Try a smaller folder.')
    if (entry.isDirectory) {
      if (['.git', 'node_modules', '.venv', '__MACOSX'].includes(entry.name))
        return
      const reader = entry.createReader()
      for (;;) {
        const list = await new Promise((ok, fail) =>
          reader.readEntries(ok, fail),
        )
        if (!list.length) break
        for (const sub of list) await walk(sub, prefix + entry.name + '/')
      }
    } else {
      const file =
        !prefix || /^skill[.]md$/i.test(entry.name)
          ? await new Promise((ok, fail) => entry.file(ok, fail))
          : null
      result.push({ file, path: prefix + entry.name, single: !prefix })
    }
  }
  for (const e of entries) await walk(e, '')
  return result
}
export function picked(files, folder) {
  return Array.from(files).map((file) => ({
    file: !folder || /^skill[.]md$/i.test(file.name) ? file : null,
    path: file.webkitRelativePath || file.name,
    single: !folder,
  }))
}
export function download(report) {
  const { skills, issues } = report
  const data = {
    version: 1,
    skills: skills.map(({ id, path, name, out }) => ({
      id,
      path,
      name,
      links: out,
    })),
    issues,
    resourceCount: report.resourceCount,
    bodyReview: report.bodyReview,
  }
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
  )
  const a = document.createElement('a')
  a.href = url
  a.download = 'skillhub-report.json'
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 5000)
}
