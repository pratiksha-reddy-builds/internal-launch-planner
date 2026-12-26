import { ChevronRight, Newspaper, Rocket, Ticket } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api, type Issue, type RunSummary } from '../api'
import { go, timeAgo } from '../lib'
import { Button, Card, Empty, ErrorBanner, Label, Pill, RunStatus } from '../ui'

export default function LaunchesPage() {
  const [runs, setRuns] = useState<RunSummary[] | null>(null)
  const [epics, setEpics] = useState<Issue[]>([])
  const [starting, setStarting] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let alive = true
    const load = () =>
      api
        .runs()
        .then((r) => alive && setRuns(r))
        .catch((e: Error) => alive && setError(e.message))
    load()
    const timer = setInterval(load, 3000)
    api
      .issues()
      .then((issues) => alive && setEpics(issues.filter((i) => i.labels.includes('epic') && i.state === 'open')))
      .catch(() => undefined)
    return () => {
      alive = false
      clearInterval(timer)
    }
  }, [])

  const start = async (issue: number) => {
    setStarting(issue)
    try {
      const { run_id } = await api.startRun(issue)
      go(`runs/${run_id}`)
    } catch (e) {
      setError((e as Error).message)
      setStarting(null)
    }
  }

  const waiting = runs?.filter((r) => !r.done && r.waiting_for) ?? []

  return (
    <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_320px]">
      <section className="min-w-0 space-y-5">
        <div>
          <h2 className="font-display text-2xl font-bold">Launch desk</h2>
          <p className="mt-1 text-muted">
            Every launch the newsroom is working on. When a run needs you, it waits here as editor-in-chief.
          </p>
        </div>
        <ErrorBanner message={error} />
        {waiting.length > 0 && (
          <div className="rounded-md border border-gate/30 bg-gate-wash px-4 py-3 text-sm text-gate">
            {waiting.length} launch{waiting.length > 1 ? 'es are' : ' is'} waiting for your decision.
          </div>
        )}

        {runs === null ? null : runs.length === 0 ? (
          <Empty icon={<Newspaper className="h-8 w-8" />} title="No launches yet">
            Start one from the panel on the right, or mark a ticket as released on the Company page and the newsroom
            picks it up by itself.
          </Empty>
        ) : (
          <Card>
            <ul className="divide-y divide-line">
              {runs.map((run) => (
                <li key={run.run_id}>
                  <button
                    onClick={() => go(`runs/${run.run_id}`)}
                    className="flex w-full items-center gap-4 px-5 py-4 text-left transition hover:bg-wash/60"
                  >
                    <div className="min-w-0 flex-1">
                      <p className="font-medium">{run.launch_name ?? `Ticket #${run.issue_number}`}</p>
                      <p className="mt-0.5 font-mono text-xs text-muted">
                        #{run.issue_number} · {run.run_id} · started {timeAgo(run.started_at)}
                      </p>
                    </div>
                    <RunStatus done={run.done} status={run.status} waiting={run.waiting_for} />
                    <ChevronRight className="h-4 w-4 text-muted" />
                  </button>
                </li>
              ))}
            </ul>
          </Card>
        )}
      </section>

      <aside className="space-y-4">
        <Card className="p-5">
          <Label>Start a launch</Label>
          <p className="mt-1 text-sm text-muted">Open launch tickets from Ridgeline's data team.</p>
          <ul className="mt-4 space-y-3">
            {epics.map((epic) => (
              <li key={epic.number} className="rounded-md border border-line p-3">
                <div className="flex items-start gap-2">
                  <Ticket className="mt-0.5 h-4 w-4 shrink-0 text-muted" />
                  <div className="min-w-0 flex-1">
                    <p className="text-sm font-medium">{epic.title.replace(/^Epic: /, '')}</p>
                    <p className="font-mono text-xs text-muted">#{epic.number}</p>
                  </div>
                  {epic.labels.includes('released') && <Pill tone="gate">released</Pill>}
                </div>
                <Button
                  className="mt-3 w-full"
                  variant="primary"
                  busy={starting === epic.number}
                  icon={<Rocket className="h-4 w-4" />}
                  onClick={() => start(epic.number)}
                >
                  Start launch
                </Button>
              </li>
            ))}
            {!epics.length && <li className="text-sm text-muted">No open launch tickets.</li>}
          </ul>
        </Card>
        <Card className="p-5 text-sm">
          <Label>How it works</Label>
          <ol className="mt-3 space-y-2 text-ink/80">
            <li><span className="font-semibold text-ink">1.</span> The Reporter, Beat Analyst and Desk Editor size up the launch.</li>
            <li><span className="font-semibold text-gate">Gate 1.</span> You approve the audience.</li>
            <li><span className="font-semibold text-ink">2.</span> Researchers and the Assignment Editor plan it.</li>
            <li><span className="font-semibold text-gate">Gate 2.</span> You approve the plan.</li>
            <li><span className="font-semibold text-ink">3.</span> Writers draft; the Fact-Checker sends back anything wrong.</li>
            <li><span className="font-semibold text-gate">Gate 3.</span> You approve what gets published.</li>
          </ol>
        </Card>
      </aside>
    </div>
  )
}
