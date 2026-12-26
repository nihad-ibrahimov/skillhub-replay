import React, { useEffect, useState } from 'react'
import {
  ArrowLeft,
  ArrowRight,
  Check,
  CodeXml,
  FileText,
  FlaskConical,
  GitPullRequest,
  Keyboard,
  Layers,
  Pause,
  PersonStanding,
  Play,
  RotateCcw,
  TriangleAlert,
} from 'lucide-react'
import { Modal } from './common'
import './tour.css'

function Node({ x, y, name, Icon, tone = 'purple', delay = 0, width = 184 }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <g className={'tour-node ' + tone} style={{ '--delay': delay + 'ms' }}>
        <rect width={width} height="48" rx="12" fill="white" stroke="#d9d3ec" />
        <rect x="9" y="8" width="32" height="32" rx="9" fill="var(--tile)" />
        <Icon x="14" y="13" color="var(--tone)" />
        <text x="50" y="30">
          {name}
        </text>
      </g>
    </g>
  )
}
function Wire({ path, delay = 0 }) {
  return (
    <g style={{ '--delay': delay + 'ms' }} className="tour-wire">
      <path d={path} fill="none" stroke="#c4afea" strokeWidth="2" />
      <path
        d={path}
        fill="none"
        stroke="#7934ea"
        strokeWidth="3"
        strokeLinecap="round"
        strokeDasharray="4 10"
      />
    </g>
  )
}
function Files() {
  return (
    <>
      <Wire
        path="M222 117H269Q285 117 285 101V66Q285 50 301 50H340"
        delay={800}
      />
      <Wire path="M220 116H340" delay={1300} />
      <Wire
        path="M222 117H269Q285 117 285 133V166Q285 182 301 182H340"
        delay={1800}
      />
      <g className="tour-folder">
        <path
          fill="#8d5afa"
          d="M52 169V75q0-14 14-14h44q9 0 15 8l9 11h79q14 0 14 14v75Z"
        />
        <g className="tour-paper">
          <rect
            x="69"
            y="39"
            width="142"
            height="120"
            rx="10"
            fill="white"
            stroke="#c1afe7"
          />
          <FileText x="81" y="55" color="#7543d7" />
          <text x="110" y="72">
            SKILL.md
          </text>
          <path
            d="M86 88H190M86 99H158"
            stroke="#d0bef8"
            strokeWidth="5"
            strokeLinecap="round"
          />
        </g>
        <path
          fill="url(#folder-front)"
          d="M43 116q-2-11 12-11h168q14 0 12 11l-9 62q-2 14-16 14H69q-14 0-16-14Z"
        />
        <Layers className="big-icon" x="122" y="130" color="#fff" />
      </g>
      <Node
        x={319}
        y={26}
        name="Accessibility"
        Icon={PersonStanding}
        delay={1080}
        width={196}
      />
      <Node
        x={319}
        y={92}
        name="Frontend design"
        Icon={CodeXml}
        tone="green"
        delay={1580}
        width={196}
      />
      <Node
        x={319}
        y={158}
        name="Web testing"
        Icon={FlaskConical}
        tone="blue"
        delay={2080}
        width={196}
      />
    </>
  )
}
function Match() {
  return (
    <>
      <g className="tour-node">
        <rect
          x="51"
          y="22"
          width="458"
          height="94"
          rx="15"
          fill="white"
          stroke="#d4c4f6"
        />
        <Keyboard x="71" y="42" color="#7130d5" />
        <clipPath id="tour-typing">
          <rect className="typed-1" x="106" y="32" width="390" height="36" />
          <rect className="typed-2" x="106" y="69" width="390" height="35" />
        </clipPath>
        <g clipPath="url(#tour-typing)" className="request">
          <text x="109" y="59">
            Check if someone can complete
          </text>
          <text x="109" y="87">
            checkout using only a keyboard.
          </text>
        </g>
      </g>
      <Wire path="M280 116V152" delay={1970} />
      <Node
        x={130}
        y={150}
        name="Accessibility"
        Icon={PersonStanding}
        width={300}
        delay={2250}
      />
      <g className="tour-node" style={{ '--delay': '2570ms' }}>
        <circle cx="405" cy="174" r="13" fill="#cff9e7" />
        <Check x="394" y="163" color="#08784d" />
      </g>
    </>
  )
}
function Dependencies() {
  return (
    <>
      <Wire
        path="M208 116H244Q263 116 263 97V61Q263 41 283 41H328"
        delay={550}
      />
      <Wire path="M208 116H328" delay={1040} />
      <Wire path="M420 138V169" delay={1810} />
      <Node x={27} y={92} name="Accessibility" Icon={PersonStanding} />
      <Node
        x={315}
        y={17}
        name="Frontend design"
        Icon={CodeXml}
        tone="green"
        width={205}
        delay={850}
      />
      <Node
        x={315}
        y={92}
        name="Web testing"
        Icon={FlaskConical}
        tone="blue"
        width={205}
        delay={1340}
      />
      <Node
        x={315}
        y={167}
        name="Code review"
        Icon={GitPullRequest}
        width={205}
        delay={2070}
      />
      <g className="tour-node" style={{ '--delay': '2460ms' }}>
        <text x="37" y="174" style={{ fill: '#611dc8', fontSize: '16px' }}>
          2 direct · 1 indirect
        </text>
      </g>
    </>
  )
}
function Issues() {
  return (
    <g className="tour-node">
      <rect
        x="48"
        y="22"
        width="464"
        height="187"
        rx="16"
        fill="white"
        stroke="#d8d0e9"
      />
      <FileText x="69" y="39" color="#723acf" />
      <text x="102" y="56">
        release-notes / SKILL.md
      </text>
      <path d="M48 74H512" stroke="#e3deef" />
      <path
        d="M107 94H270M107 108H390"
        stroke="#e3def0"
        strokeWidth="6"
        strokeLinecap="round"
      />
      <rect
        className="tour-highlight"
        x="61"
        y="121"
        width="438"
        height="37"
        rx="6"
        fill="#fff0cf"
      />
      <text x="78" y="146" style={{ font: '17px Consolas,monospace' }}>
        6 ../release-checklist/SKILL.md
      </text>
      <path
        className="tour-scan"
        d="M63 77H497"
        stroke="#8b51f3"
        strokeWidth="2"
      />
      <g className="tour-node" style={{ '--delay': '1750ms' }}>
        <TriangleAlert x="76" y="171" color="#a55001" />
        <text x="110" y="188" style={{ fill: '#934409' }}>
          Missing requirement
        </text>
      </g>
    </g>
  )
}
const steps = [
  {
    title: 'Choose your files',
    Scene: Files,
    body: 'Open a folder or ZIP to keep skill links intact. You can also select individual Markdown files. Analysis stays on your device.',
  },
  {
    title: 'Test a prompt',
    Scene: Match,
    body: 'Pick an example in the Library or type an English task. Replay compares keywords across your skills without running them.',
  },
  {
    title: 'Preview removal',
    Scene: Dependencies,
    body: 'In Dependencies, choose a skill and preview its removal. In this example, two skills need Accessibility directly and one depends on it indirectly. No files change.',
  },
  {
    title: 'Trace an issue',
    Scene: Issues,
    body: 'Open Issues and select a line number. Here, Release notes needs a checklist that’s missing from the selection. Check the source before making a change.',
  },
]
export default function Tour({ close, finish, personal }) {
  const [step, jump] = useState(0)
  const [reduced, reduce] = useState(
    () => matchMedia('(prefers-reduced-motion: reduce)').matches,
  )
  const [playing, play] = useState(!reduced)
  const [ended, end] = useState(false)
  const [hidden, hide] = useState(document.hidden)
  const [manual, setManual] = useState(false)
  const last = step === steps.length - 1
  const { title, body, Scene } = steps[step]
  useEffect(() => {
    const media = matchMedia('(prefers-reduced-motion: reduce)')
    const motion = () => {
      reduce(media.matches)
      setManual(true)
      play(false)
    }
    const visibility = () => hide(document.hidden)
    const keys = (e) => {
      if (e.altKey || e.ctrlKey || e.metaKey) return
      if (['ArrowLeft', 'ArrowRight'].includes(e.key)) {
        e.preventDefault()
        end(false)
        setManual(!playing)
        jump((n) =>
          Math.max(
            0,
            Math.min(steps.length - 1, n + (e.key === 'ArrowLeft' ? -1 : 1)),
          ),
        )
      }
    }
    document.addEventListener('visibilitychange', visibility)
    document.addEventListener('keydown', keys)
    media.addEventListener('change', motion)
    return () => {
      document.removeEventListener('visibilitychange', visibility)
      document.removeEventListener('keydown', keys)
      media.removeEventListener('change', motion)
    }
  }, [playing])
  function move(n) {
    if (n === step) return
    end(false)
    setManual(!playing)
    jump(n)
  }
  function toggle() {
    if (ended) {
      jump(0)
      end(false)
      play(true)
      setManual(false)
    } else {
      setManual(false)
      play(!playing)
    }
  }
  function advance() {
    setManual(false)
    if (last) {
      end(true)
      play(false)
    } else jump(step + 1)
  }
  return (
    <Modal title="How it works" close={close}>
      <div
        className={
          'tour' +
          (manual ? ' still' : '') +
          (!playing || hidden ? ' paused' : '') +
          (ended ? ' ended' : '') +
          (reduced ? ' reduced' : '')
        }
      >
        <div className="tour-screen" key={step} aria-hidden="true">
          <svg viewBox="0 0 560 232">
            <defs>
              <linearGradient id="folder-front" x2="0" y2="1">
                <stop stopColor="#9a5dfd" />
                <stop offset="1" stopColor="#6517df" />
              </linearGradient>
            </defs>
            <Scene />
          </svg>
        </div>
        <div className="tour-track">
          {steps.map((s, i) => (
            <button
              key={i}
              className={i < step ? 'passed' : ''}
              aria-current={step === i ? 'step' : undefined}
              aria-label={'Step ' + (i + 1) + '. ' + s.title}
              onClick={() => move(i)}
            >
              <span>{i === step && <i onAnimationEnd={advance} />}</span>
            </button>
          ))}
        </div>
        <div
          className="tour-copy"
          aria-live={playing ? 'off' : 'polite'}
          aria-atomic="true"
        >
          <h3>
            {step + 1}. {title}
          </h3>
          <p>{body}</p>
        </div>
        <div className="tour-controls">
          <button disabled={!step} onClick={() => move(step - 1)}>
            <ArrowLeft />
            Back
          </button>
          {!reduced && (
            <button className="tour-play" onClick={toggle}>
              {ended ? (
                <>
                  <RotateCcw />
                  Replay
                </>
              ) : playing ? (
                <>
                  <Pause />
                  Pause
                </>
              ) : (
                <>
                  <Play />
                  Play
                </>
              )}
            </button>
          )}
          <button
            className="primary"
            onClick={() => (last ? finish() : move(step + 1))}
          >
            {last ? (personal ? 'My library' : 'Try sample') : 'Next'}
            <ArrowRight />
          </button>
        </div>
      </div>
    </Modal>
  )
}
