import { analyze } from './engine'
import { readFiles } from './read'
import { sample } from './sample'
self.onmessage = async ({ data }) => {
  try {
    const { docs, notes } = data ? await readFiles(data) : { docs: sample }
    self.postMessage({ report: analyze(docs, notes) })
  } catch (e) {
    self.postMessage({ error: e.message || 'Check your files and try again.' })
  }
}
