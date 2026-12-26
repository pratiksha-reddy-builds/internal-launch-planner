import {
  AlertTriangle,
  Archive,
  BadgeCheck,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  Hand,
  Lightbulb,
  PenLine,
  Play,
  Search,
  Send,
  ShieldCheck,
  Sparkles,
  UserCheck,
  Users,
  XCircle,
} from 'lucide-react'
import type { ReactNode } from 'react'
import type { TraceEvent, WaitingFor } from '../api'
import { GATE_LABELS } from '../lib'

const ROLE_ICONS: Record<string, ReactNode> = {
  Reporter: <Search className="h-3.5 w-3.5" />,
  Archivist: <Archive className="h-3.5 w-3.5" />,
  'Beat Analyst': <Lightbulb className="h-3.5 w-3.5" />,
  'Desk Editor': <Users className="h-3.5 w-3.5" />,
  'Docs Researcher': <BookOpen className="h-3.5 w-3.5" />,
  'Policy Researcher': <ShieldCheck className="h-3.5 w-3.5" />,
  'Use-Case Researcher': <Sparkles className="h-3.5 w-3.5" />,
  'Assignment Editor': <ClipboardList className="h-3.5 w-3.5" />,
  Writer: <PenLine className="h-3.5 w-3.5" />,
  'Fact-Checker': <BadgeCheck className="h-3.5 w-3.5" />,
  Publisher: <Send className="h-3.5 w-3.5" />,
  'Editor-in-Chief': <UserCheck className="h-3.5 w-3.5" />,
}

// The stage rail: where the run is in the newsroom.
const STAGES = [
  'Reporter', 'Beat Analyst', 'Desk Editor', 'Gate 1', 'Researchers', 'Assignment Editor',
  'Gate 2', 'Writers', 'Fact-Checker', 'Gate 3', 'Publisher', 'Archivist',
]
const NODE_STAGE: Record<string, number> = {
  intake: 0, ask_data_team: 0, recall: 0, capability: 1, audience: 2, gate_1: 3,
  docs_research: 4, policy_research: 4, use_case_research: 4, planner: 5, gate_2: 6,
  write_piece: 7, fact_check: 8, prepare_publish: 8, gate_3: 9, publish: 10, archive: 11,
}
const WAIT_STAGE: Record<string, number> = { gate_1_audience: 3, gate_2_plan: 6, gate_3_publish: 9, questions: 0, ticket_unavailable: 0 }

export function waitKey(w: WaitingFor | null): string | null {
  if (!w) return null
  return w.type === 'gate' ? w.gate : w.type
}

export function StageRail({ events, waiting, done }: { events: TraceEvent[]; waiting: WaitingFor | null; done: boolean }) {
  const reached = Math.max(-1, ...events.filter((e) => e.node).map((e) => NODE_STAGE[e.node!] ?? -1))
  const key = waitKey(waiting)
  const current = done ? STAGES.length : key ? WAIT_STAGE[key] : reached + 1
  return (
    <ol className="flex gap-1 overflow-x-auto pb-1">
      {STAGES.map((stage, i) => {
        const isGate = stage.startsWith('Gate')
        const state = i < current ? 'done' : i === current ? 'now' : 'todo'
        const tone =
          state === 'done'
            ? 'bg-ink text-white'
            : state === 'now'
              ? isGate
                ? 'bg-gate text-white ring-4 ring-gate-wash'
                : 'bg-agent text-white ring-4 ring-agent-wash'
              : 'bg-wash text-muted'
        return (
          <li key={stage} className="flex min-w-[78px] flex-1 flex-col gap-1.5">
            <span className={`h-1.5 rounded-full transition-all ${tone}`} />
            <span className={`text-[11px] leading-tight ${state === 'todo' ? 'text-muted' : 'text-ink'} ${isGate ? 'font-semibold' : ''}`}>
              {stage}
            </span>
          </li>
        )
      })}
    </ol>
  )
}

function clock(iso: string) {
  return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

export function Trace({ events, live }: { events: TraceEvent[]; live: boolean }) {
  if (!events.length) {
    return (
      <p className="text-sm text-muted">
        {live ? 'Waiting for the first step…' : 'The live trace for this run is not available (the server was restarted). Its state is saved.'}
      </p>
    )
  }
  return (
    <ol className="relative space-y-0">
      {events.map((event, i) => {
        if (event.type === 'started' || event.type === 'resumed') {
          return (
            <li key={i} className="flex items-center gap-2 py-2 text-xs text-muted">
              <Play className="h-3 w-3" />
              {event.type === 'started' ? 'Run started' : 'Decision sent, run resumed'}
              <span className="ml-auto font-mono">{clock(event.at)}</span>
            </li>
          )
        }
        if (event.type === 'waiting') {
          const key = waitKey(event.waiting_for ?? null)
          return (
            <li key={i} className="my-2 flex items-center gap-2 rounded-md bg-gate-wash px-3 py-2 text-sm font-medium text-gate">
              <Hand className="h-4 w-4" />
              Waiting for you: {key ? GATE_LABELS[key] : 'a decision'}
            </li>
          )
        }
        if (event.type === 'done') {
          return (
            <li key={i} className="my-2 flex items-center gap-2 rounded-md bg-ok-wash px-3 py-2 text-sm font-medium text-ok">
              <CheckCircle2 className="h-4 w-4" /> Published and archived
            </li>
          )
        }
        if (event.type === 'failed') {
          return (
            <li key={i} className="my-2 flex items-start gap-2 rounded-md bg-write-wash px-3 py-2 text-sm text-write">
              <XCircle className="mt-0.5 h-4 w-4 shrink-0" /> {event.reason}
            </li>
          )
        }
        const gate = event.role === 'Editor-in-Chief'
        return (
          <li key={i} className="group relative flex gap-3 pb-3 pl-1">
            <span className="absolute bottom-0 left-[14px] top-7 w-px bg-line group-last:hidden" />
            <span
              className={`relative z-10 mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${
                gate ? 'bg-gate-wash text-gate' : event.role === 'Publisher' ? 'bg-write-wash text-write' : 'bg-agent-wash text-agent'
              }`}
            >
              {ROLE_ICONS[event.role ?? ''] ?? <Sparkles className="h-3.5 w-3.5" />}
            </span>
            <div className="min-w-0 flex-1">
              <div className="flex items-baseline gap-2">
                <span className="text-sm font-semibold">{event.role}</span>
                <span className="ml-auto font-mono text-[11px] text-muted">{clock(event.at)}</span>
              </div>
              <p className="text-sm text-ink/80">{event.summary}</p>
              {event.notes?.map((note, j) => (
                <p key={j} className="mt-1 flex items-start gap-1.5 text-xs text-gate">
                  <AlertTriangle className="mt-0.5 h-3 w-3 shrink-0" />
                  {note}
                </p>
              ))}
            </div>
          </li>
        )
      })}
    </ol>
  )
}
