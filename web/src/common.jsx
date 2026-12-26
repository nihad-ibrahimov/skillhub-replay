import React, { useRef, useEffect } from 'react'
import {
  PersonStanding,
  CodeXml,
  FlaskConical,
  Gauge,
  GitPullRequest,
  FileText,
  Box,
  Braces,
  Globe2,
  BookOpen,
  X,
  FilePlus2,
  Folder,
  ShieldCheck,
} from 'lucide-react'
export const repo = 'https://github.com/nihad-ibrahimov/skillhub-replay'
export function Logo() {
  return (
    <svg aria-hidden="true" width="38" height="38" viewBox="0 0 32 32">
      <path fill="#c8a7ff" d="M0 24l16-8 16 8-16 8z" />
      <path
        fill="#9853fa"
        stroke="white"
        strokeWidth="1"
        d="M0 16l16-8 16 8-16 8z"
      />
      <path
        fill="#721be6"
        stroke="white"
        strokeWidth="1"
        d="M0 8l16-8 16 8-16 8z"
      />
    </svg>
  )
}
export function Icon({ skill, large }) {
  const n = skill.name.toLowerCase()
  const icons = [
    PersonStanding,
    CodeXml,
    FlaskConical,
    Gauge,
    GitPullRequest,
    FileText,
    Box,
    Braces,
    Globe2,
    BookOpen,
  ]
  const i = [
    /accessibility|a11y/,
    /frontend|code|react/,
    /testing|test/,
    /performance|vitals/,
    /review|git/,
    /notes|doc|pdf/,
  ].findIndex((r) => r.test(n))
  const key = i < 0 ? 6 + (skill.id % 4) : i,
    Shape = icons[key]
  return (
    <span className={'tile color' + (key % 5) + (large ? ' large' : '')}>
      <Shape aria-hidden="true" strokeWidth={key === 0 ? 3 : 2} />
    </span>
  )
}
export function Pick({ choose }) {
  return (
    <div className="pick">
      <button className="primary" onClick={() => choose(true)}>
        <Folder />
        Open folder
      </button>
      <button className="secondary" onClick={() => choose(false)}>
        <FilePlus2 />
        Select files
      </button>
    </div>
  )
}
export function Privacy() {
  return (
    <p className="privacy">
      <ShieldCheck /> Local analysis only. Your files never leave your device.
    </p>
  )
}
export function Modal({ title, close, children, wide }) {
  const ref = useRef(null)
  useEffect(() => {
    const node = ref.current
    node.showModal()
    return () => node.close()
  }, [])
  return (
    <dialog
      className={wide ? 'wide' : ''}
      ref={ref}
      onCancel={close}
      onClick={(e) => {
        if (e.target === ref.current) close()
      }}
      aria-labelledby="dialog-title"
    >
      <div className="modalInner">
        <div className="between">
          <h2 id="dialog-title">{title}</h2>
          <button className="close" onClick={close} aria-label="Close">
            <X />
          </button>
        </div>
        {children}
      </div>
    </dialog>
  )
}
export function Source({ skill, line, close }) {
  const lines = skill.text.split(/\r\n?|\n/)
  const first = Math.max(1, (line || 1) - 8),
    last = Math.min(lines.length, first + 149)
  return (
    <Modal title={skill.title} close={close} wide>
      <p className="path">{skill.path}</p>
      <pre tabIndex={0} aria-label="Source text">
        {lines.length > 4000 && !line
          ? skill.text
          : lines
              .slice(line ? first - 1 : 0, line ? last : undefined)
              .map((s, i) => {
                const n = (line ? first : 1) + i
                return (
                  <span className={n === line ? 'highlight' : ''} key={n}>
                    <i>{n}</i>
                    {s || ' '}
                  </span>
                )
              })}
      </pre>
      <p className="small">
        {line
          ? 'Showing lines ' +
            first +
            '–' +
            last +
            ' of ' +
            lines.length +
            '. Open the Library for the complete file.'
          : 'Read-only source · ' + lines.length + ' lines'}
      </p>
    </Modal>
  )
}
