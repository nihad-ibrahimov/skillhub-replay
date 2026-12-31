import React, { useState, useRef, useEffect } from 'react'
import { createRoot } from 'react-dom/client'
import {
  ArrowUpRight,
  MonitorDown,
  Folder,
  ShieldCheck,
  CircleAlert,
  LoaderCircle,
  X,
} from 'lucide-react'
import Analyzer from './worker.js?worker&inline'
import { Logo, Pick, Privacy, Modal, repo } from './common'
import { picked, dropped } from './imports'
import { Workspace } from './Panels'
import stack from './stack.png'
import './style.css'
import Tour from './Tour'
import notices from './notices.txt?raw'

function Header({ help }) {
  return (
    <header>
      <div className="frame between">
        <a className="brand" href="#home">
          <Logo />
          SkillHub Replay
        </a>
        <nav>
          <button onClick={help}>How it works</button>
          <a href={repo} aria-label="GitHub" target="_blank" rel="noreferrer">
            <svg
              className="git"
              viewBox="0 0 24 24"
              fill="currentColor"
              aria-hidden="true"
            >
              <path d="M12 0a12 12 0 0 0-3.8 23.39c.6.11.82-.26.82-.58v-2.23c-3.34.73-4.04-1.42-4.04-1.42-.55-1.39-1.34-1.76-1.34-1.76-1.09-.75.08-.74.08-.74 1.21.08 1.84 1.24 1.84 1.24 1.07 1.84 2.81 1.31 3.5 1 .11-.78.42-1.31.76-1.61-2.67-.3-5.47-1.33-5.47-5.93 0-1.31.47-2.38 1.24-3.22-.12-.3-.54-1.52.12-3.18 0 0 1-.32 3.3 1.23a11.47 11.47 0 0 1 6 0c2.29-1.55 3.3-1.23 3.3-1.23.66 1.66.24 2.88.12 3.18.77.84 1.23 1.91 1.23 3.22 0 4.61-2.81 5.62-5.49 5.92.43.37.82 1.1.82 2.22v3.31c0 .32.22.7.82.58A12 12 0 0 0 12 0Z" />
            </svg>
            <span>
              GitHub <ArrowUpRight />
            </span>
          </a>
          <a
            className="desktop"
            href={repo + '/releases/latest'}
            target="_blank"
            rel="noreferrer"
          >
            <MonitorDown />
            Desktop app
          </a>
        </nav>
      </div>
    </header>
  )
}
function App() {
  const [data, setData] = useState(null),
    [original, setOriginal] = useState(null)
  const [busy, wait] = useState(true),
    [error, fail] = useState(''),
    [dialog, modal] = useState(''),
    [drag, hover] = useState(false)
  const files = useRef(),
    folder = useRef(),
    task = useRef(),
    sequence = useRef(0)
  function stop() {
    sequence.current++
    task.current?.terminate()
    task.current = null
    wait(false)
  }
  function problem(text) {
    stop()
    fail(text)
    requestAnimationFrame(() =>
      document
        .querySelector('[role=alert]')
        ?.scrollIntoView({ block: 'center' }),
    )
  }
  async function load(entries) {
    stop()
    const token = sequence.current
    wait(true)
    fail('')
    modal('')
    try {
      const input = await entries
      if (token !== sequence.current) return
      const worker = new Analyzer()
      task.current = worker
      worker.onerror = () =>
        problem(
          'Analysis stopped. Try opening a smaller folder in an up-to-date browser.',
        )
      worker.onmessage = ({ data: { report, error } }) => {
        if (token !== sequence.current) return
        if (error) {
          problem(error)
          return
        }
        stop()
        if (input) {
          setData({ ...report, key: token })
          window.scrollTo(0, 0)
        } else setOriginal(report)
      }
      worker.postMessage(input)
    } catch (e) {
      if (token === sequence.current)
        problem(e.message || 'Could not open your selection.')
    }
  }
  useEffect(() => {
    load(null)
    return stop
  }, [])
  function clear() {
    stop()
    fail('')
    setData(null)
    window.scrollTo(0, 0)
    if (!original) load(null)
  }
  function select(e, isFolder) {
    const chosen = picked(e.target.files, isFolder)
    e.target.value = ''
    load(chosen)
  }
  const choose = (isFolder) => (isFolder ? folder : files).current.click()
  const report = data || original
  return (
    <div
      id="home"
      onDragOver={(e) => {
        if (e.dataTransfer.types.includes('Files')) {
          e.preventDefault()
          hover(true)
        }
      }}
      onDragLeave={(e) => {
        if (!e.relatedTarget) hover(false)
      }}
      onDrop={(e) => {
        e.preventDefault()
        hover(false)
        if (e.dataTransfer.types.includes('Files'))
          load(dropped(e.dataTransfer))
      }}
    >
      <Header help={() => modal('help')} />
      <main className="frame">
        <input
          type="file"
          hidden
          ref={files}
          multiple
          accept=".md,.zip"
          aria-label="Select Markdown or ZIP files"
          onChange={(e) => select(e, false)}
        />
        <input
          type="file"
          hidden
          ref={folder}
          multiple
          webkitdirectory=""
          aria-label="Select skills folder"
          onChange={(e) => select(e, true)}
        />
        {!data ? (
          <div className="hero">
            <div className="intro">
              <h1>
                Know your skills.
                <br />
                <span>Before you run them.</span>
              </h1>
              <p className="lead">
                Explore your AI skills, check dependencies, and catch issues
                right in your browser.
              </p>
              <Pick choose={choose} />
              <Privacy />
            </div>
            <img
              src={stack}
              alt=""
              fetchPriority="high"
              width="1463"
              height="1075"
            />
          </div>
        ) : (
          <div className="localInfo">
            <Privacy />
            <span>
              {data.linkCount} skill {data.linkCount === 1 ? 'link' : 'links'} ·{' '}
              {data.resourceCount > 0 && (
                <>
                  {data.resourceCount} supporting{' '}
                  {data.resourceCount === 1 ? 'file' : 'files'} ·{' '}
                </>
              )}
              {data.sharedCount > 0 && <>{data.sharedCount} shared · </>}
              {data.patternCount > 0 && (
                <>
                  {data.patternCount}{' '}
                  {data.patternCount === 1 ? 'pattern' : 'patterns'} ·{' '}
                </>
              )}
              {data.issues.length}{' '}
              {data.issues.length === 1 ? 'issue' : 'issues'}
            </span>
          </div>
        )}
        {error && (
          <div role="alert">
            <CircleAlert />
            {error}
            <button aria-label="Dismiss error" onClick={() => fail('')}>
              <X />
            </button>
          </div>
        )}
        {report && (
          <Workspace
            key={data?.key || 'sample'}
            personal={!!data}
            report={report}
            replace={() => modal('choose')}
            reset={clear}
          />
        )}
      </main>
      <footer className="frame between">
        <span className="demoLinks">
          <a
            href="https://nihad-ibrahimov.github.io/skillhub-replay/library/"
            target="_blank"
            rel="noreferrer"
          >
            Library demo · 15s
          </a>
          <a
            href="https://nihad-ibrahimov.github.io/skillhub-replay/map.html"
            target="_blank"
            rel="noreferrer"
          >
            Map demo · 20s
          </a>
        </span>
        <button onClick={() => modal('privacy')}>
          <ShieldCheck />
          Privacy &amp; limits
        </button>
      </footer>
      {drag && (
        <div className="overlay">
          <Folder />
          Drop a skill folder, Markdown files or a ZIP
        </div>
      )}
      {busy && (
        <div className="overlay" role="status">
          <LoaderCircle className="spin" />
          Analyzing locally…
          <button className="secondary" onClick={stop}>
            Cancel
          </button>
        </div>
      )}
      {dialog === 'help' ? (
        <Tour
          personal={!!data}
          close={() => modal('')}
          finish={() => {
            modal('')
            requestAnimationFrame(() => {
              const library = document.getElementById('library')
              library?.scrollIntoView({ block: 'start' })
              const first = library?.querySelector('#tab0')
              first?.click()
              first?.focus({ preventScroll: true })
            })
          }}
        />
      ) : (
        dialog && (
          <Modal
            title={
              dialog === 'privacy'
                ? 'Privacy & limits'
                : data
                  ? 'Change collection'
                  : 'Analyze your skills'
            }
            close={() => modal('')}
          >
            {dialog === 'privacy' ? (
              <>
                <h4>What the browser reads</h4>
                <p>
                  Open the folder containing your skill directories, or drop it
                  onto the page. You can also select Markdown files or a ZIP.
                  Replay reads SKILL.md contents and checks supporting files by
                  name only. No scripts are run.
                </p>
                <h4>Prompt matching</h4>
                <p>
                  Inspect descriptions and try an example. The English prompt
                  test uses words from names, descriptions and examples. It
                  estimates a match without running a model or executing skills.
                </p>
                <h4>Link checks</h4>
                <p>
                  Preview removal to see who needs a skill. Nearby wording like
                  “required” marks a dependency. Choose a folder to preserve
                  paths. A folder or ZIP also lets Replay check links to guides,
                  scripts, templates and assets. Loose Markdown files use their
                  name field as a folder and skip this extra check.
                </p>
                <h4>Storage and exports</h4>
                <p>
                  Dynamic paths are checked against the file names you selected.
                  Replay can flag a missing default even when other files match.
                  Shell commands never run and environment values stay private.
                </p>
                <p>
                  This page works in memory. Clear or reload to forget your
                  selection. An exported report includes paths, names, links and
                  issues. Check it before sharing. Source text is displayed as
                  plain text. Checks cannot guarantee safety.
                </p>
                <p className="small">
                  Up to 1,500 skills · 1 MiB per file · 32 MiB of Markdown · 64
                  MiB of ZIPs. English results work best. For offline AI ranking
                  and version comparison, use the desktop app.
                </p>
                <details className="duplicates">
                  <summary>Open-source licenses</summary>
                  <pre>{notices}</pre>
                </details>
              </>
            ) : (
              <>
                <p>
                  Choose a folder containing SKILL.md files, or select Markdown
                  files or a ZIP. A folder or ZIP preserves dependency paths.
                </p>
                {data && <p>This replaces the current library in memory.</p>}
                <Pick choose={choose} />
                <Privacy />
              </>
            )}
          </Modal>
        )
      )}
    </div>
  )
}
createRoot(document.getElementById('root')).render(<App />)
