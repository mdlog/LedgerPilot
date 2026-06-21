import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api, { assetUrl } from '../lib/api'
import type { DemoItem } from '../lib/api'
import { Spinner } from './Feedback'
import { PlayIcon, SparkIcon, CheckIcon } from './Icons'

// Canonical order for the duplicate-detection narrative.
const STORY_ORDER = ['clean-en', 'multilingual-zh', 'hard-fraud']

interface Props {
  onChanged?: () => void
}

type RunState = 'idle' | 'running' | 'done'

function orderDemos(demos: DemoItem[]): DemoItem[] {
  return [...demos].sort((a, b) => {
    const ia = STORY_ORDER.indexOf(a.replay_key)
    const ib = STORY_ORDER.indexOf(b.replay_key)
    if (ia === -1 && ib === -1) return a.title.localeCompare(b.title)
    if (ia === -1) return 1
    if (ib === -1) return -1
    return ia - ib
  })
}

const DEMO_HINT: Record<string, string> = {
  'clean-en': 'Clean English invoice — auto-approves.',
  'multilingual-zh': 'Chinese invoice — one low-confidence field routes to review.',
  'hard-fraud': 'Fraud pattern — duplicate + changed bank details flagged critical.',
}

export default function DemoRunner({ onChanged }: Props) {
  const navigate = useNavigate()
  const [demos, setDemos] = useState<DemoItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [running, setRunning] = useState<string | null>(null)
  const [runAll, setRunAll] = useState<RunState>('idle')
  const [allProgress, setAllProgress] = useState<string[]>([])

  useEffect(() => {
    let mounted = true
    api
      .demos()
      .then((d) => mounted && setDemos(orderDemos(d)))
      .catch((e) => mounted && setError(e.message))
      .finally(() => mounted && setLoading(false))
    return () => {
      mounted = false
    }
  }, [])

  async function runOne(key: string) {
    setRunning(key)
    setError(null)
    try {
      const doc = await api.runDemo(key)
      onChanged?.()
      navigate(`/documents/${doc.id}`)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setRunning(null)
    }
  }

  async function runAllInOrder() {
    setRunAll('running')
    setError(null)
    setAllProgress([])
    const keys = STORY_ORDER.filter((k) =>
      demos.some((d) => d.replay_key === k),
    )
    let lastId: number | null = null
    try {
      for (const key of keys) {
        setRunning(key)
        const doc = await api.runDemo(key)
        lastId = doc.id
        setAllProgress((p) => [...p, key])
        onChanged?.()
      }
      setRunAll('done')
      if (lastId != null) navigate(`/documents/${lastId}`)
    } catch (e) {
      setError((e as Error).message)
      setRunAll('idle')
    } finally {
      setRunning(null)
    }
  }

  return (
    <div className="card overflow-hidden">
      <div className="flex items-center justify-between gap-3 border-b border-slate-100 bg-gradient-to-r from-navy-900 to-navy-800 px-5 py-4">
        <div className="flex items-center gap-2.5 text-white">
          <SparkIcon className="h-5 w-5 text-emerald-300" />
          <div>
            <h3 className="text-sm font-bold">Run the demo</h3>
            <p className="text-xs text-white/50">
              Three curated invoices that tell the autopilot story.
            </p>
          </div>
        </div>
        <button
          onClick={runAllInOrder}
          disabled={loading || runAll === 'running' || demos.length === 0}
          className="inline-flex items-center gap-2 rounded-lg bg-emerald-500 px-3.5 py-2 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-emerald-400 disabled:opacity-50"
        >
          {runAll === 'running' ? (
            <Spinner className="h-4 w-4" />
          ) : (
            <PlayIcon className="h-3.5 w-3.5" />
          )}
          Run all 3 in order
        </button>
      </div>

      <div className="p-4">
        {error && (
          <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        {loading ? (
          <div className="flex items-center justify-center gap-2 py-8 text-sm text-slate-400">
            <Spinner className="h-4 w-4 text-navy-400" /> Loading demos…
          </div>
        ) : (
          <div className="grid gap-3 sm:grid-cols-3">
            {orderDemos(demos).map((demo, i) => {
              const isRunning = running === demo.replay_key
              const isDone = allProgress.includes(demo.replay_key)
              return (
                <div
                  key={demo.replay_key}
                  className="flex flex-col overflow-hidden rounded-xl border border-slate-200 bg-white transition-shadow hover:shadow-card-hover"
                >
                  <div className="relative aspect-[4/3] overflow-hidden bg-slate-100">
                    <img
                      src={assetUrl(demo.image)}
                      alt={demo.title}
                      loading="lazy"
                      className="h-full w-full object-cover object-top"
                      onError={(e) => {
                        ;(e.target as HTMLImageElement).style.opacity = '0'
                      }}
                    />
                    <span className="absolute left-2 top-2 flex h-5 w-5 items-center justify-center rounded-full bg-navy-900/85 text-[11px] font-bold text-white">
                      {i + 1}
                    </span>
                    {isDone && (
                      <span className="absolute right-2 top-2 flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500 text-white">
                        <CheckIcon className="h-3 w-3" />
                      </span>
                    )}
                  </div>
                  <div className="flex flex-1 flex-col p-3">
                    <p className="text-sm font-semibold text-navy-900">
                      {demo.title}
                    </p>
                    <p className="mt-0.5 flex-1 text-xs leading-relaxed text-slate-500">
                      {DEMO_HINT[demo.replay_key] || 'Curated demo invoice.'}
                    </p>
                    <button
                      onClick={() => runOne(demo.replay_key)}
                      disabled={running !== null || runAll === 'running'}
                      className="btn-ghost mt-3 w-full !py-2 text-xs"
                    >
                      {isRunning ? (
                        <>
                          <Spinner className="h-3.5 w-3.5" /> Running…
                        </>
                      ) : (
                        <>
                          <PlayIcon className="h-3 w-3" /> Run this demo
                        </>
                      )}
                    </button>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
