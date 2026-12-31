import React, { useState, useMemo, useRef } from 'react'
import {
  CopyCheck,
  ArrowRight,
  ArrowLeft,
  Search,
  CodeXml,
  Play,
  TriangleAlert,
  Link2,
  CheckCircle2,
  CircleHelp,
  ChevronRight,
  X,
  BookOpen,
  Network,
  Download,
  Layers,
  ArrowUpRight,
  RotateCcw,
} from 'lucide-react'
import { Icon, Source } from './common'
import { indexSkills, rank } from './rank'
import { impact } from './engine'
import { download } from './imports'

export function Workspace({ report, personal, replace, reset }) {
  const { skills, issues } = report
  const [tab, setTab] = useState(0),
    [selected, select] = useState(0),
    [search, filter] = useState('')
  const [source, view] = useState(null),
    [prompt, edit] = useState(''),
    [submitted, submit] = useState(''),
    [detail, show] = useState(false)
  const current = skills[selected]
  const head = useRef(),
    tabs = useRef([])
  const q = search.toLowerCase().trim()
  const priority = (s) =>
    [s.name, s.title].some((t) => t.toLowerCase() === q)
      ? 0
      : s.title.toLowerCase().startsWith(q)
        ? 1
        : 2
  const results = skills
    .filter((s) =>
      [s.title, s.name, s.description, s.path].some((t) =>
        t.toLowerCase().includes(q),
      ),
    )
    .sort((a, b) => priority(a) - priority(b))
  function go(next, id, focus = false) {
    if (id != null) {
      select(id)
      filter('')
    }
    setTab(next)
    show((next === 0 || next === 1) && id != null)
    if (focus)
      requestAnimationFrame(() => {
        tabs.current[next]?.focus({ preventScroll: true })
        head.current.scrollIntoView({ block: 'start' })
      })
  }
  function open(s, line) {
    view({ skill: s, line })
  }
  function tryExample(p) {
    edit(p)
    submit(p)
    go(3, null, true)
  }
  function selectList(id) {
    select(id)
    show(true)
    if (matchMedia('(max-width:720px)').matches)
      head.current.scrollIntoView({ block: 'start' })
  }
  const items = [
    ['Library', BookOpen, skills.length],
    ['Dependencies', Link2],
    ['Issues', TriangleAlert, issues.length],
    ['Test prompt', Play],
    ['Compare', CopyCheck],
  ]
  return (
    <section
      ref={head}
      id="library"
      aria-label="Skill library"
      className="workspace"
    >
      <div className="bar between">
        <div className="barTitle">
          <Layers strokeWidth={2.6} />
          <h2>Skill library</h2>
          <span className={'badge' + (personal ? ' loaded' : '')}>
            {personal ? 'Local' : 'Sample'}
          </span>
        </div>
        {personal ? (
          <div className="tools">
            <button
              title="Download paths, links and findings as JSON"
              onClick={() => download(report)}
            >
              <Download />
              Export
            </button>
            <button onClick={replace}>Change files</button>
            <button onClick={reset}>
              <RotateCcw />
              Clear
            </button>
          </div>
        ) : (
          <button className="violet own" onClick={replace}>
            Try your own skills <ArrowUpRight />
          </button>
        )}
      </div>
      <div
        className="tabs"
        role="tablist"
        aria-label="Analysis views"
        onKeyDown={(e) => {
          if (['ArrowRight', 'ArrowLeft', 'Home', 'End'].includes(e.key)) {
            e.preventDefault()
            const next =
              e.key === 'Home'
                ? 0
                : e.key === 'End'
                  ? items.length - 1
                  : (tab + (e.key === 'ArrowRight' ? 1 : items.length - 1)) %
                    items.length
            go(next)
            tabs.current[next].focus()
          }
        }}
      >
        {items.map(([name, I, count], i) => (
          <button
            ref={(node) => {
              tabs.current[i] = node
            }}
            key={i}
            role="tab"
            aria-controls="analysis"
            aria-selected={tab === i}
            tabIndex={tab === i ? 0 : -1}
            id={'tab' + i}
            onClick={() => go(i)}
          >
            <I />
            {name}
            {count != null && <span className="count">{count}</span>}
          </button>
        ))}
      </div>
      <div id="analysis" role="tabpanel" aria-labelledby={'tab' + tab}>
        {tab < 2 ? (
          <div className={'split' + (detail ? ' mobileDetail' : '')}>
            <aside>
              <div className="search">
                <Search />
                <input
                  type="search"
                  placeholder="Search skills..."
                  aria-label="Search skills"
                  value={search}
                  onChange={(e) => filter(e.target.value)}
                />
              </div>
              {report.copies.length > 0 && (
                <details className="duplicates">
                  <summary>
                    {report.copies.length} groups of identical copies
                  </summary>
                  Paths stay separate for link checks. Prompt tests count each
                  identical group once.
                </details>
              )}
              <div className="list">
                {results.map((s) => (
                  <button
                    key={s.id}
                    className={s === current ? 'active' : ''}
                    aria-current={s === current ? 'true' : undefined}
                    onClick={() => selectList(s.id)}
                  >
                    <Icon skill={s} />
                    <span>
                      {s.title}
                      {s.duplicate && (
                        <small>
                          #{s.id + 1} · {s.path}
                        </small>
                      )}
                    </span>
                    {tab === 1 && (
                      <span className="count" title="Incoming links">
                        {s.incoming.length}
                      </span>
                    )}
                  </button>
                ))}
                {!results.length && (
                  <p>
                    No skills match this search.{' '}
                    <button className="violet" onClick={() => filter('')}>
                      Clear search
                    </button>
                  </p>
                )}
              </div>
            </aside>
            <div className="details" key={selected}>
              <button className="back violet" onClick={() => show(false)}>
                <ArrowLeft />
                All skills
              </button>
              <div className="between detailTitle">
                <div className="identity">
                  <Icon skill={current} large />
                  <h3>{current.title}</h3>
                </div>
                <button className="violet" onClick={() => open(current)}>
                  <CodeXml />
                  View source
                </button>
              </div>
              {tab === 0 ? (
                <>
                  <p className="summary">
                    {current.summary ||
                      'No description available. Check the source file for instructions.'}
                  </p>
                  {personal && <p className="path">{current.path}</p>}
                  {current.missingFiles > 0 && (
                    <button
                      className="violet related"
                      onClick={() => go(2, current.id, true)}
                    >
                      <TriangleAlert />
                      Check supporting files ({current.missingFiles}){' '}
                      <ChevronRight />
                    </button>
                  )}
                  {current.sharedFiles?.length > 0 && (
                    <details>
                      <summary>
                        Shared files ({current.sharedFiles.length})
                      </summary>
                      <p>
                        Found outside this skill. Check the packaged copy before
                        moving it.
                      </p>
                      {current.sharedFiles.slice(0, 10).map((f) => (
                        <p className="path" key={f.target}>
                          {f.path} · line {f.line}
                        </p>
                      ))}
                    </details>
                  )}
                  {current.patterns?.length > 0 && (
                    <details>
                      <summary>
                        Dynamic paths ({current.patterns.length})
                      </summary>
                      {current.patterns.slice(0, 10).map((p) => (
                        <p className="path" key={p.target}>
                          {p.target} · {p.matched} possible{' '}
                          {p.matched === 1 ? 'match' : 'matches'} (line {p.line}
                          )
                          {p.fallback && (
                            <>
                              <br />
                              Default · {p.fallback} (
                              {p.missingDefault ? 'missing' : 'found'})
                            </>
                          )}
                        </p>
                      ))}
                      {current.patterns.length > 10 && (
                        <p>Showing the first 10 patterns.</p>
                      )}
                    </details>
                  )}
                  <h4>Example prompts</h4>
                  {current.prompts.map((p, i) => (
                    <button
                      className="example"
                      key={i}
                      onClick={() => tryExample(p)}
                    >
                      {p}
                      <ArrowRight />
                    </button>
                  ))}
                  <button
                    className="violet related"
                    onClick={() => go(1, selected, true)}
                  >
                    <Network />
                    Explore dependencies <ChevronRight />
                  </button>
                </>
              ) : (
                <Dependencies
                  skill={current}
                  skills={skills}
                  go={go}
                  open={open}
                />
              )}
            </div>
          </div>
        ) : tab === 2 ? (
          <Issues report={report} open={open} selected={selected} />
        ) : tab === 4 ? (
          <Compare report={report} open={open} />
        ) : (
          <Prompt
            skills={skills}
            prompt={prompt}
            submitted={submitted}
            edit={edit}
            submit={submit}
            go={go}
          />
        )}
      </div>
      {source && <Source {...source} close={() => view(null)} />}
    </section>
  )
}
function Dependencies({ skill, skills, go, open }) {
  const [preview, toggle] = useState(false)
  const affected = impact(skills, skill.id)
  const direct = affected.filter((a) => a.direct).length
  const links = (edges, incoming = false) =>
    edges.map((e, i) => {
      const other = skills[incoming ? e.from : e.to]
      return (
        <div key={i} className="record">
          <div>
            {other ? (
              <button className="link" onClick={() => go(1, other.id, true)}>
                {other.title}
                <ChevronRight />
              </button>
            ) : (
              <strong>{e.raw}</strong>
            )}
            <small>
              {!other ? 'Unresolved · ' : ''}
              {e.direct === false
                ? 'Indirect via ' + skills[e.to].title
                : e.required
                  ? 'Required'
                  : 'Reference'}
              {other?.duplicate ? ' · ' + other.path : ''}
            </small>
          </div>
          <button
            className="violet"
            onClick={() => open(skills[e.from], e.line)}
          >
            Line {e.line}
            <CodeXml />
          </button>
        </div>
      )
    })
  return (
    <>
      <p className="path">{skill.path}</p>
      <button
        className="soft"
        onClick={() => toggle(!preview)}
        aria-expanded={preview}
      >
        {preview ? 'Back to links' : 'Preview removal'}
        <ArrowRight />
      </button>
      {preview ? (
        <>
          <h4>
            {direct} direct · {affected.length - direct} indirect
          </h4>
          <p>
            These skills depend on {skill.name} through required links in this
            selection. No files were changed.
          </p>
          {links(affected, true)}
          {!affected.length && (
            <p>No required links to this skill were found.</p>
          )}
        </>
      ) : (
        <>
          <h4>Links from this skill ({skill.out.length})</h4>
          {links(skill.out)}
          {!skill.out.length && <p>No outgoing SKILL.md links found.</p>}
          <h4>Links to this skill ({skill.incoming.length})</h4>
          {links(skill.incoming, true)}
          {!skill.incoming.length && (
            <p>No incoming links in this selection.</p>
          )}
          <p className="small">
            Counts refer to links. A file can mention the same skill more than
            once.
          </p>
        </>
      )}
    </>
  )
}
function Compare({ report: { skills, bodyReview: review }, open }) {
  const {
    compared,
    unique,
    extra,
    groups,
    similar,
    similarCount,
    skipped,
    limited,
  } = review
  const share = compared ? ((100 * extra) / compared).toFixed(1) : '0.0'
  function fileLink(id) {
    const skill = skills[id]
    return (
      <button className="copyPath" key={id} onClick={() => open(skill)}>
        <CodeXml /> {skill.path}
      </button>
    )
  }
  return (
    <div className="panel compare">
      <h3>Compare instructions</h3>
      <p>
        Names and descriptions can hide repeated instructions. This check skips
        YAML and normalizes whitespace. Files and routing stay unchanged.
      </p>
      <div className="compareStats">
        <div>
          <strong>
            {unique} / {compared}
          </strong>
          Distinct texts
        </div>
        <div>
          <strong>
            {extra} · {share}%
          </strong>
          Extra copies
        </div>
        <div>
          <strong>{similarCount}</strong>Similar pairs
        </div>
      </div>
      {skipped > 0 && (
        <p>
          Excluded {skipped} files with invalid headers or empty instructions.
        </p>
      )}
      {limited && (
        <p>
          Partial similarity scan. Try a smaller folder. Exact groups are
          complete.
        </p>
      )}
      <h4>Matching instruction text</h4>
      {!groups.length ? (
        <p>No repeated text found in the files compared.</p>
      ) : (
        <>
          <p>
            Check relative paths, scripts and metadata before combining any
            files.
          </p>
          {groups.map((ids) => (
            <details className="duplicates" key={ids[0]}>
              <summary>
                {ids.length} files · {skills[ids[0]].title} and {ids.length - 1}{' '}
                more
              </summary>
              {ids.map(fileLink)}
            </details>
          ))}
        </>
      )}
      <h4>Similar text · review only</h4>
      <p>
        At least 75% overlap in adjacent word pairs. Shared templates can look
        alike even when commands do different things. Open either source to
        check.
      </p>
      {!similar.length && (
        <p>No close matches found among the texts compared.</p>
      )}
      {similarCount > similar.length && (
        <p>Showing the top {similar.length} matches.</p>
      )}
      {similar.map(({ a, b, reason, percent }) => (
        <div className="record" key={a + ':' + b}>
          <strong className="matchScore">{percent}%</strong>
          <div>
            <strong>{reason}</strong>
            {fileLink(a)}
            {fileLink(b)}
          </div>
        </div>
      ))}
    </div>
  )
}
function Issues({ report: { issues, skills, copies }, open, selected }) {
  const [term, filter] = useState('')
  const list = issues
    .filter((i) =>
      [i.title, i.message, skills[i.id]?.name]
        .join(' ')
        .toLowerCase()
        .includes(term.toLowerCase()),
    )
    .sort((a, b) => Number(b.id === selected) - Number(a.id === selected))
  return (
    <div className="panel">
      <h3>Issues to review</h3>
      <p>
        Check headers, skill links, supporting files and circular requirements.
        Missing files may be outside this selection.
      </p>
      {issues.length > 0 && (
        <div className="search">
          <Search />
          <input
            aria-label="Filter issues"
            type="search"
            value={term}
            onChange={(e) => filter(e.target.value)}
            placeholder="Filter issues..."
          />
        </div>
      )}
      {list.map(({ id, title, message, line, related }, i) => (
        <div className="record warning" key={i}>
          <TriangleAlert />
          <div>
            <strong>{title}</strong>
            <small>{skills[id]?.path}</small>
            <p>{message}</p>
            {related?.map((k) => (
              <button
                key={k}
                className="copyPath"
                onClick={() => open(skills[k])}
              >
                {skills[k].path}
                <CodeXml />
              </button>
            ))}
          </div>
          {id != null && (
            <button className="violet" onClick={() => open(skills[id], line)}>
              Line {line}
              <CodeXml />
            </button>
          )}
        </div>
      ))}
      {!list.length && (
        <div className="notice">
          <CheckCircle2 />
          {issues.length
            ? 'No matching issues.'
            : 'No issues found by these checks. Always review instructions before using a skill.'}
        </div>
      )}
      {copies.length > 0 && (
        <>
          <h4>Identical copies</h4>
          <p>
            These copies have the same name and content. They may belong to
            separate platforms.
          </p>
          {copies.map((ids) => (
            <details className="duplicates" key={ids[0]}>
              <summary>
                {skills[ids[0]].title} · {ids.length} files
              </summary>
              {ids.map((k) => (
                <button
                  className="copyPath"
                  key={k}
                  onClick={() => open(skills[k])}
                >
                  {skills[k].path}
                  <CodeXml />
                </button>
              ))}
            </details>
          ))}
        </>
      )}
    </div>
  )
}
function Prompt({ skills, prompt, submitted, edit, submit, go }) {
  const index = useMemo(() => indexSkills(skills), [skills])
  const matches = submitted ? rank(index, submitted) : []
  return (
    <form
      className="panel"
      onSubmit={(e) => {
        e.preventDefault()
        submit(prompt.trim())
      }}
    >
      <h3>Test a prompt</h3>
      <p>
        Compare an English request with {skills.length}{' '}
        {skills.length === 1 ? 'skill' : 'skills'} using local keyword matching.
        No agent runs. Your agent may choose differently.
      </p>
      <textarea
        value={prompt}
        aria-label="Prompt"
        placeholder="Describe a task in English..."
        maxLength="1500"
        onChange={(e) => {
          edit(e.target.value)
          submit('')
        }}
      />
      <button type="submit" className="primary" disabled={!prompt.trim()}>
        <Play />
        Test prompt
      </button>
      {submitted && (
        <div aria-live="polite">
          {matches.length ? (
            <>
              <h4>
                {matches[1]?.score === matches[0].score
                  ? 'Several matches · add more detail'
                  : 'Closest matches'}
              </h4>
              {matches.map(({ id, exact }, i) => (
                <button
                  type="button"
                  key={id}
                  className="record result"
                  onClick={() => go(0, id, true)}
                >
                  <Icon skill={skills[id]} />
                  <span>
                    <strong>
                      {i + 1}. {skills[id].title}
                    </strong>
                    <small>
                      {exact ? 'Matches a suggested example · ' : ''}
                      {skills[id].summary.slice(0, 180) || skills[id].path}
                    </small>
                  </span>
                  <ArrowRight />
                </button>
              ))}
            </>
          ) : (
            <p className="notice">
              <CircleHelp />
              No clear match. Try adding the task, tool or file type.
            </p>
          )}
        </div>
      )}
    </form>
  )
}
