import { Archive, ArrowLeft, Github, Loader2, Radio } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { api, streamTrace, type Department, type Run, type TraceEvent } from '../api'
import { Gate1Card, Gate2Card, Gate3Card, QuestionsCard, TicketCard } from '../components/DecisionCards'
import { LaunchKit } from '../components/LaunchKit'
import { StageRail, Trace, waitKey } from '../components/Trace'
import { go, TIER_LABELS } from '../lib'
import { Card, ErrorBanner, Label, RunStatus } from '../ui'

export default function RunPage({ runId }: { runId: string }) {
  const [run, setRun] = useState<Run | null>(null)
  const [events, setEvents] = useState<TraceEvent[]>([])
  const [departments, setDepartments] = useState<Department[]>([])
  const [streaming, setStreaming] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const count = useRef(0)
  const stream = useRef<AbortController | null>(null)

  const refresh = useCallback(async () => {
    try {
      setRun(await api.run(runId))
    } catch (e) {
      setError((e as Error).message)
    }
  }, [runId])

  // Follow the live trace. Only one stream at a time; a new one cancels the old.
  const follow = useCallback(async () => {
    stream.current?.abort()
    const controller = new AbortController()
    stream.current = controller
    setStreaming(true)
    try {
      await streamTrace(
        runId,
        count.current,
        (event) => {
          count.current += 1
          setEvents((cur) => [...cur, event])
        },
        controller.signal,
      )
    } catch (e) {
      if ((e as Error).name !== 'AbortError') setError((e as Error).message)
    } finally {
      if (stream.current === controller) {
        setStreaming(false)
        await refresh()
      }
    }
  }, [runId, refresh])

  useEffect(() => {
    count.current = 0
    setEvents([])
    setRun(null)
    void refresh().then(follow)
    api.departments().then(setDepartments).catch(() => setDepartments([]))
    return () => stream.current?.abort()
  }, [runId, refresh, follow])

  // If the run is still working after the stream closed (e.g. a slow step), keep following.
  useEffect(() => {
    if (run?.busy && !streaming) {
      const t = setTimeout(() => void follow(), 1000)
      return () => clearTimeout(t)
    }
  }, [run, streaming, follow])

  const submit = async (answer: unknown) => {
    setError(null)
    try {
      await api.resume(runId, answer)
      setRun((cur) => (cur ? { ...cur, waiting_for: null, busy: true } : cur))
      await follow()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  if (!run) {
    return error ? <ErrorBanner message={error} /> : <Loader2 className="h-5 w-5 animate-spin text-muted" />
  }

  const { state, waiting_for: waiting } = run
  const fact = state.fact_sheet
  const failed = state.status === 'failed'
  const working = (streaming || run.busy) && !failed

  return (
    <div className="space-y-6">
      <div>
        <button onClick={() => go('launches')} className="flex items-center gap-1.5 text-sm text-muted hover:text-ink">
          <ArrowLeft className="h-4 w-4" /> All launches
        </button>
        <div className="mt-3 flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0">
            <Label>
              Ticket #{state.issue_number} · {run.run_id}
            </Label>
            <h2 className="mt-1 font-display text-3xl font-bold leading-tight">{fact?.launch_name ?? `Ticket #${state.issue_number}`}</h2>
            {fact && <p className="mt-1 max-w-2xl text-muted">{fact.summary}</p>}
          </div>
          <RunStatus done={run.done} busy={working} status={state.status} waiting={waitKey(waiting)} />
        </div>
      </div>

      <StageRail events={events} waiting={waiting} done={run.done} />
      <ErrorBanner message={error} />

      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,8fr)]">
        <Card className="lg:sticky lg:top-6">
          <div className="flex items-center justify-between border-b border-line px-5 py-3">
            <Label>Live trace</Label>
            {working && (
              <span className="flex items-center gap-1.5 text-xs text-agent">
                <Radio className="h-3.5 w-3.5 animate-pulse" /> live
              </span>
            )}
          </div>
          <div className="max-h-[70vh] overflow-y-auto px-5 py-4">
            <Trace events={events} live={working} />
          </div>
        </Card>

        <div className="min-w-0 space-y-6">
          {waiting?.type === 'gate' && waiting.gate === 'gate_1_audience' && (
            <Gate1Card key={`g1-${events.length}`} waiting={waiting} departments={departments} onSubmit={submit} />
          )}
          {waiting?.type === 'gate' && waiting.gate === 'gate_2_plan' && (
            <Gate2Card key={`g2-${events.length}`} waiting={waiting} onSubmit={submit} />
          )}
          {waiting?.type === 'gate' && waiting.gate === 'gate_3_publish' && (
            <Gate3Card key={`g3-${events.length}`} waiting={waiting} state={state} onSubmit={submit} />
          )}
          {waiting?.type === 'questions' && <QuestionsCard waiting={waiting} onSubmit={submit} />}
          {waiting?.type === 'ticket_unavailable' && <TicketCard waiting={waiting} onSubmit={submit} />}

          {failed && (
            <Card className="border-write/40 px-5 py-5 text-sm">
              <p className="font-semibold text-write">This run stopped</p>
              <p className="mt-1 text-ink/80">{state.errors?.[state.errors.length - 1]?.reason}</p>
              <p className="mt-2 text-muted">Nothing was published. Start the launch again once the problem is fixed.</p>
            </Card>
          )}

          {!waiting && !run.done && !failed && (
            <Card className="flex items-center gap-3 px-5 py-6 text-sm text-muted">
              <Loader2 className="h-5 w-5 animate-spin text-agent" />
              The newsroom is working. Your next decision will appear here.
            </Card>
          )}

          {run.done && !failed && state.drafts && <LaunchKit drafts={state.drafts} actions={state.actions_log ?? []} />}

          {!!state.memory_notes?.length && (
            <Card>
              <div className="flex items-center gap-2 border-b border-line px-5 py-3">
                <Archive className="h-4 w-4 text-agent" />
                <Label>From the archive</Label>
                <span className="ml-auto text-xs text-muted">What the Archivist recalled for this launch</span>
              </div>
              <ul className="space-y-2 px-5 py-4 text-sm">
                {state.memory_notes.map((note) => (
                  <li key={note} className="flex gap-2">
                    <span className="text-agent">—</span>
                    <span className="text-ink/85">{note}</span>
                  </li>
                ))}
              </ul>
            </Card>
          )}

          {fact && (
            <Card>
              <div className="border-b border-line px-5 py-3">
                <Label>Reporter's fact sheet</Label>
              </div>
              <dl className="grid gap-x-6 gap-y-3 px-5 py-4 text-sm sm:grid-cols-2">
                <Fact label="Owner" value={fact.owner} />
                <Fact label="Go-live" value={fact.go_live_date ?? 'Not stated'} />
                <Fact label="Access" value={fact.how_to_access ?? 'Not stated'} />
                <Fact label="Updates" value={fact.refresh_schedule ?? 'Not stated'} />
                {state.audience_plan && (
                  <Fact
                    label="Audience"
                    value={`Tier ${state.audience_plan.tier} (${TIER_LABELS[state.audience_plan.tier]}): ${state.audience_plan.audiences
                      .map((a) => a.department)
                      .join(', ')}`}
                  />
                )}
                <div className="sm:col-span-2">
                  <dt className="text-xs text-muted">Limits</dt>
                  <dd>
                    <ul className="mt-1 list-disc space-y-0.5 pl-5">
                      {fact.limitations.map((l) => (
                        <li key={l}>{l}</li>
                      ))}
                    </ul>
                  </dd>
                </div>
                <div className="sm:col-span-2">
                  <dt className="text-xs text-muted">Sources ({fact.sources.length})</dt>
                  <dd className="mt-1 flex flex-wrap gap-1.5">
                    {fact.sources.map((s) => (
                      <span key={s.kind + s.ref} title={s.title} className="inline-flex items-center gap-1 rounded-full bg-wash px-2.5 py-0.5 text-xs">
                        {s.kind === 'commit' || s.kind === 'issue' ? <Github className="h-3 w-3" /> : null}
                        {s.ref}
                      </span>
                    ))}
                  </dd>
                </div>
              </dl>
            </Card>
          )}
        </div>
      </div>
    </div>
  )
}

function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs text-muted">{label}</dt>
      <dd>{value}</dd>
    </div>
  )
}
