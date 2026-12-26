import {
  AlertTriangle,
  BadgeCheck,
  CalendarDays,
  CheckCircle2,
  Github,
  Hand,
  Mail,
  MessageSquare,
  Pencil,
  ShieldCheck,
  FileText,
  Undo2,
} from 'lucide-react'
import { useMemo, useState, type ReactNode } from 'react'
import type { CriticReport, Department, PlannedAction, RunState, WaitingFor } from '../api'
import { formatDate, GATE_LABELS, Markdown, pieceLabel, TIER_LABELS } from '../lib'
import { Button, Label, Pill } from '../ui'

type Submit = (answer: unknown) => Promise<void>

function DecisionShell({
  title,
  intro,
  children,
  footer,
}: {
  title: string
  intro: ReactNode
  children: ReactNode
  footer: ReactNode
}) {
  return (
    <section className="overflow-hidden rounded-lg border border-gate/40 bg-white shadow-[0_1px_0_rgba(178,106,0,0.15)]">
      <header className="flex items-center gap-2 border-b border-gate/20 bg-gate-wash px-5 py-3">
        <Hand className="h-4 w-4 text-gate" />
        <p className="text-sm font-semibold text-gate">Your decision · {title}</p>
      </header>
      <div className="space-y-5 px-5 py-5">
        <div className="text-sm text-muted">{intro}</div>
        {children}
      </div>
      <footer className="flex flex-wrap items-center gap-2 border-t border-line bg-wash/60 px-5 py-3">{footer}</footer>
    </section>
  )
}

function SendBack({ onSend, busy, label = 'Send back' }: { onSend: (note: string) => void; busy: boolean; label?: string }) {
  const [open, setOpen] = useState(false)
  const [note, setNote] = useState('')
  if (!open)
    return (
      <Button variant="ghost" icon={<Undo2 className="h-4 w-4" />} onClick={() => setOpen(true)}>
        {label}
      </Button>
    )
  return (
    <div className="flex w-full flex-col gap-2 sm:flex-row">
      <input
        id="send-back-note"
        autoFocus
        value={note}
        onChange={(e) => setNote(e.target.value)}
        placeholder="Note for the agents, e.g. 'Lead with the surcharge use case'"
        className="min-w-0 flex-1 rounded-md border border-line px-3 py-2 text-sm focus:border-agent focus:outline-none"
      />
      <Button variant="danger" busy={busy} disabled={!note.trim()} onClick={() => onSend(note.trim())}>
        {label}
      </Button>
      <Button variant="ghost" onClick={() => setOpen(false)}>
        Cancel
      </Button>
    </div>
  )
}

const TECH_TONE = { low: 'gate', medium: 'agent', high: 'muted' } as const

// ---------- Gate 1: audience ----------

export function Gate1Card({
  waiting,
  departments,
  onSubmit,
}: {
  waiting: Extract<WaitingFor, { gate: 'gate_1_audience' }>
  departments: Department[]
  onSubmit: Submit
}) {
  const plan = waiting.audience_plan
  const proposed = plan.audiences.map((a) => a.department)
  const [selected, setSelected] = useState<string[]>(proposed)
  const [tier, setTier] = useState(plan.tier)
  const [busy, setBusy] = useState(false)
  const reasons = Object.fromEntries(plan.audiences.map((a) => [a.department, a.reason]))
  const changed = tier !== plan.tier || selected.join() !== proposed.join()

  const submit = async (answer: unknown) => {
    setBusy(true)
    await onSubmit(answer).finally(() => setBusy(false))
  }
  const toggle = (name: string) =>
    setSelected((cur) => (cur.includes(name) ? cur.filter((n) => n !== name) : [...cur, name]))

  const others = departments.filter((d) => !proposed.includes(d.name))

  return (
    <DecisionShell
      title={GATE_LABELS.gate_1_audience}
      intro={
        <>
          The Desk Editor proposes who should hear about this launch. Untick anyone who doesn't need it, add anyone
          who was missed, then approve. Nothing is researched or written until you do.
        </>
      }
      footer={
        <>
          <Button
            variant="primary"
            busy={busy}
            disabled={!selected.length}
            icon={<CheckCircle2 className="h-4 w-4" />}
            onClick={() =>
              submit(changed ? { decision: 'edit', audiences: selected, tier } : { decision: 'approve' })
            }
          >
            {changed ? 'Approve with my changes' : 'Approve audience'}
          </Button>
          <SendBack busy={busy} onSend={(note) => submit({ decision: 'reject', note })} />
        </>
      }
    >
      <div className="rounded-md bg-wash px-4 py-3">
        <Label>What people can now do</Label>
        <p className="mt-1 text-sm">{waiting.capability.plain_summary}</p>
      </div>

      <div>
        <Label>How loudly to announce</Label>
        <div className="mt-2 grid gap-2 sm:grid-cols-3">
          {[1, 2, 3].map((t) => (
            <button
              key={t}
              onClick={() => setTier(t)}
              className={`rounded-md border px-3 py-2 text-left text-sm transition ${
                tier === t ? 'border-ink bg-ink text-white' : 'border-line hover:border-ink/40'
              }`}
            >
              <span className="font-semibold">Tier {t}</span>
              <span className={`block text-xs ${tier === t ? 'text-white/80' : 'text-muted'}`}>{TIER_LABELS[t]}</span>
            </button>
          ))}
        </div>
        <p className="mt-2 text-xs text-muted">Desk Editor: {plan.reason}</p>
      </div>

      <div>
        <Label>Audience</Label>
        <ul className="mt-2 divide-y divide-line rounded-md border border-line">
          {proposed.map((name) => {
            const dept = departments.find((d) => d.name === name)
            const on = selected.includes(name)
            return (
              <li key={name}>
                <label className="flex cursor-pointer items-start gap-3 px-4 py-3 hover:bg-wash/60">
                  <input
                    id={`aud-${name}`}
                    type="checkbox"
                    checked={on}
                    onChange={() => toggle(name)}
                    className="mt-1 h-4 w-4 accent-ink"
                  />
                  <span className="min-w-0 flex-1">
                    <span className={`flex flex-wrap items-center gap-2 text-sm font-medium ${on ? '' : 'text-muted line-through'}`}>
                      {name}
                      {dept && <Pill tone={TECH_TONE[dept.tech_level]}>{dept.tech_level} tech</Pill>}
                    </span>
                    <span className="block text-xs text-muted">{reasons[name]}</span>
                  </span>
                  {dept && <span className="hidden text-xs text-muted sm:block">{dept.headcount} people</span>}
                </label>
              </li>
            )
          })}
        </ul>
        {others.length > 0 && (
          <div className="mt-3">
            <p className="text-xs text-muted">Add a department</p>
            <div className="mt-1.5 flex flex-wrap gap-1.5">
              {others.map((d) => {
                const on = selected.includes(d.name)
                return (
                  <button
                    key={d.name}
                    onClick={() => toggle(d.name)}
                    className={`rounded-full border px-3 py-1 text-xs transition ${
                      on ? 'border-agent bg-agent-wash text-agent' : 'border-line text-muted hover:border-ink/40 hover:text-ink'
                    }`}
                  >
                    {on ? '✓ ' : '+ '}
                    {d.name}
                  </button>
                )
              })}
            </div>
          </div>
        )}
      </div>
    </DecisionShell>
  )
}

// ---------- Gate 2: plan ----------

export function Gate2Card({ waiting, onSubmit }: { waiting: Extract<WaitingFor, { gate: 'gate_2_plan' }>; onSubmit: Submit }) {
  const { plan, policy } = waiting
  const [headline, setHeadline] = useState(plan.headline)
  const [core, setCore] = useState(plan.core_message)
  const [busy, setBusy] = useState(false)
  const changed = headline !== plan.headline || core !== plan.core_message

  const submit = async (answer: unknown) => {
    setBusy(true)
    await onSubmit(answer).finally(() => setBusy(false))
  }

  return (
    <DecisionShell
      title={GATE_LABELS.gate_2_plan}
      intro="The Assignment Editor's plan: the message, what gets written and when. Edit the headline or message if you like. Writing starts when you approve."
      footer={
        <>
          <Button
            variant="primary"
            busy={busy}
            icon={<CheckCircle2 className="h-4 w-4" />}
            onClick={() =>
              submit(changed ? { decision: 'edit', edits: { headline, core_message: core } } : { decision: 'approve' })
            }
          >
            {changed ? 'Approve with my edits' : 'Approve plan'}
          </Button>
          <SendBack busy={busy} onSend={(note) => submit({ decision: 'reject', note })} />
        </>
      }
    >
      {(policy.removed_departments.length > 0 || !policy.policy_confirmed) && (
        <div className="flex gap-3 rounded-md border border-gate/30 bg-gate-wash px-4 py-3 text-sm">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-gate" />
          <div>
            <p className="font-medium text-gate">
              {policy.policy_confirmed
                ? `Policy Researcher removed ${policy.removed_departments.join(', ')}`
                : 'Policy could not be confirmed'}
            </p>
            {policy.restricted_items.map((item) => (
              <p key={item} className="text-ink/80">{item}</p>
            ))}
            {!policy.policy_confirmed && <p className="text-ink/80">The audience was narrowed to the Data & Analytics team.</p>}
          </div>
        </div>
      )}

      <div className="space-y-3">
        <label className="block">
          <Label>Headline</Label>
          <input
            id="plan-headline"
            value={headline}
            onChange={(e) => setHeadline(e.target.value)}
            className="mt-1.5 w-full rounded-md border border-line px-3 py-2 font-display text-lg font-semibold focus:border-agent focus:outline-none"
          />
        </label>
        <label className="block">
          <Label>Core message</Label>
          <textarea
            id="plan-core"
            value={core}
            onChange={(e) => setCore(e.target.value)}
            rows={2}
            className="mt-1.5 w-full rounded-md border border-line px-3 py-2 text-sm focus:border-agent focus:outline-none"
          />
        </label>
        <ul className="space-y-1 text-sm">
          {plan.supporting_points.map((p) => (
            <li key={p} className="flex gap-2">
              <span className="text-agent">—</span>
              {p}
            </li>
          ))}
        </ul>
      </div>

      <div>
        <Label>What's in it for each audience</Label>
        <dl className="mt-2 divide-y divide-line rounded-md border border-line text-sm">
          {Object.entries(plan.audience_lines).map(([dept, line]) => (
            <div key={dept} className="grid gap-1 px-4 py-2.5 sm:grid-cols-[150px_1fr]">
              <dt className="font-medium">{dept}</dt>
              <dd className="text-ink/80">{line}</dd>
            </div>
          ))}
        </dl>
      </div>

      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <Label>Pieces to write</Label>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {plan.pieces.map((p) => (
              <span key={p} className="rounded-full border border-line px-2.5 py-1 text-xs">
                {pieceLabel(p)}
              </span>
            ))}
          </div>
          {policy.required_caveats.length > 0 && (
            <>
              <p className="mt-4 text-xs text-muted">Must include</p>
              <ul className="mt-1 space-y-1 text-xs">
                {policy.required_caveats.map((c) => (
                  <li key={c} className="flex gap-1.5">
                    <ShieldCheck className="mt-0.5 h-3 w-3 shrink-0 text-agent" />
                    {c}
                  </li>
                ))}
              </ul>
            </>
          )}
        </div>
        <div>
          <Label>Timeline</Label>
          <ol className="mt-2 space-y-2">
            {plan.timeline.map((m) => (
              <li key={m.on + m.what} className="flex gap-3 text-sm">
                <span
                  className={`w-12 shrink-0 font-mono text-xs ${m.offset_days === 0 ? 'font-semibold text-write' : 'text-muted'}`}
                >
                  {m.offset_days === 0 ? 'Launch' : `T${m.offset_days > 0 ? '+' : ''}${m.offset_days}`}
                </span>
                <span>
                  <span className="block">{m.what}</span>
                  <span className="text-xs text-muted">{formatDate(m.on)}</span>
                </span>
              </li>
            ))}
          </ol>
        </div>
      </div>
    </DecisionShell>
  )
}

// ---------- Gate 3: publish ----------

const ACTION_ICONS: Record<string, ReactNode> = {
  email: <Mail className="h-4 w-4" />,
  teams: <MessageSquare className="h-4 w-4" />,
  wiki_publish: <FileText className="h-4 w-4" />,
  calendar: <CalendarDays className="h-4 w-4" />,
  github_write: <Github className="h-4 w-4" />,
}

export function actionIcon(tool: string) {
  return ACTION_ICONS[tool] ?? <FileText className="h-4 w-4" />
}

function CriticPanel({ report, earlier }: { report: CriticReport; earlier: CriticReport[] }) {
  const caught = earlier.flatMap((r) => r.problems.filter((p) => p.severity === 'blocker'))
  return (
    <div className="space-y-3">
      {report.passed ? (
        <p className="flex items-center gap-2 text-sm font-medium text-ok">
          <BadgeCheck className="h-4 w-4" /> Fact-Checker passed this draft
          {report.revision > 0 && <span className="font-normal text-muted">after {report.revision} rewrite{report.revision > 1 ? 's' : ''}</span>}
        </p>
      ) : (
        <p className="flex items-center gap-2 text-sm font-medium text-write">
          <AlertTriangle className="h-4 w-4" /> Still flagged after {report.revision} rewrites. Fix it below or untick its action.
        </p>
      )}
      {report.problems.length > 0 && (
        <ul className="space-y-1.5">
          {report.problems.map((p, i) => (
            <li key={i} className={`rounded-md px-3 py-2 text-xs ${p.severity === 'blocker' ? 'bg-write-wash text-write' : 'bg-gate-wash text-gate'}`}>
              <span className="font-semibold">{p.kind}:</span> {p.explanation}
            </li>
          ))}
        </ul>
      )}
      {caught.length > 0 && (
        <div>
          <p className="text-xs text-muted">Caught and fixed in earlier drafts</p>
          <ul className="mt-1.5 flex flex-wrap gap-1.5">
            {caught.map((p, i) => (
              <li key={i} title={p.explanation} className="rounded-full bg-wash px-2.5 py-1 text-xs">
                <span className="text-muted line-through">{p.quote.length > 40 ? 'missing safe-use reminder' : p.quote}</span>
                <span className="ml-1 text-muted">· {p.kind}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

export function Gate3Card({
  waiting,
  state,
  onSubmit,
}: {
  waiting: Extract<WaitingFor, { gate: 'gate_3_publish' }>
  state: RunState
  onSubmit: Submit
}) {
  const pieces = Object.keys(waiting.drafts)
  const [active, setActive] = useState(pieces[0])
  const [editing, setEditing] = useState(false)
  const [edits, setEdits] = useState<Record<string, string>>({})
  const [approved, setApproved] = useState<string[]>(() => waiting.planned_actions.map((a) => a.id))
  const [busy, setBusy] = useState(false)

  const draft = waiting.drafts[active]
  const report = waiting.critic_reports[active]
  const earlier = useMemo(
    () => (state.critic_history ?? []).filter((r) => r.piece === active && r.revision < (report?.revision ?? 0)),
    [state.critic_history, active, report],
  )
  const body = edits[active] ?? draft.body
  const flagged = pieces.filter((p) => !waiting.critic_reports[p]?.passed)

  const submit = async (answer: unknown) => {
    setBusy(true)
    await onSubmit(answer).finally(() => setBusy(false))
  }
  const toggle = (id: string) => setApproved((cur) => (cur.includes(id) ? cur.filter((x) => x !== id) : [...cur, id]))

  return (
    <DecisionShell
      title={GATE_LABELS.gate_3_publish}
      intro={
        <>
          Every piece has been through the Fact-Checker. Read them, edit anything, and choose which actions the
          Publisher may take. <span className="font-medium text-ink">Nothing is posted, booked or filed until you publish.</span>
        </>
      }
      footer={
        <>
          <Button
            variant="primary"
            busy={busy}
            disabled={!approved.length}
            icon={<CheckCircle2 className="h-4 w-4" />}
            onClick={() => submit({ decision: 'approve', approved_action_ids: approved, edits })}
          >
            Publish {approved.length} action{approved.length === 1 ? '' : 's'}
          </Button>
          <SendBack busy={busy} label="Send all back to the writers" onSend={(note) => submit({ decision: 'reject', note })} />
          {flagged.length > 0 && (
            <span className="text-xs text-write">{flagged.length} piece(s) still flagged</span>
          )}
        </>
      }
    >
      <div className="flex gap-1 overflow-x-auto border-b border-line">
        {pieces.map((p) => {
          const ok = waiting.critic_reports[p]?.passed
          return (
            <button
              key={p}
              onClick={() => {
                setActive(p)
                setEditing(false)
              }}
              className={`-mb-px flex items-center gap-1.5 whitespace-nowrap border-b-2 px-3 py-2 text-sm transition ${
                active === p ? 'border-ink font-medium text-ink' : 'border-transparent text-muted hover:text-ink'
              }`}
            >
              <span className={`h-1.5 w-1.5 rounded-full ${ok ? 'bg-ok' : 'bg-write'}`} />
              {pieceLabel(p)}
              {edits[p] !== undefined && <Pencil className="h-3 w-3 text-agent" />}
            </button>
          )
        })}
      </div>

      <div className="grid gap-5 lg:grid-cols-[1fr_240px]">
        <article className="min-w-0">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <p className="text-xs text-muted">To: {draft.audience}</p>
              <h3 className="mt-0.5 font-display text-lg font-semibold leading-snug">{draft.title}</h3>
            </div>
            <Button
              variant="ghost"
              className="px-2 py-1 text-xs"
              icon={<Pencil className="h-3.5 w-3.5" />}
              onClick={() => setEditing(!editing)}
            >
              {editing ? 'Done' : 'Edit'}
            </Button>
          </div>
          {editing ? (
            <textarea
              id={`edit-${active}`}
              value={body}
              onChange={(e) => setEdits({ ...edits, [active]: e.target.value })}
              rows={12}
              className="mt-3 w-full rounded-md border border-agent px-3 py-2 font-mono text-xs leading-relaxed focus:outline-none"
            />
          ) : (
            <Markdown text={body} className="mt-3 text-sm leading-relaxed text-ink/90" />
          )}
          {draft.citations.length > 0 && (
            <p className="mt-3 text-xs text-muted">Sources: {draft.citations.join(' · ')}</p>
          )}
        </article>
        <aside className="rounded-md bg-wash/70 p-4">
          {report && <CriticPanel report={report} earlier={earlier} />}
        </aside>
      </div>

      <div>
        <Label>Actions for the Publisher</Label>
        <ul className="mt-2 divide-y divide-line rounded-md border border-line">
          {waiting.planned_actions.map((a: PlannedAction) => (
            <li key={a.id}>
              <label className="flex cursor-pointer items-start gap-3 px-4 py-2.5 hover:bg-wash/60">
                <input
                  id={`action-${a.id}`}
                  type="checkbox"
                  checked={approved.includes(a.id)}
                  onChange={() => toggle(a.id)}
                  className="mt-1 h-4 w-4 accent-ink"
                />
                <span className="mt-0.5 text-write">{actionIcon(a.tool)}</span>
                <span className="min-w-0 flex-1 text-sm">
                  {a.description}
                  {a.tool === 'email' && <span className="ml-2 text-xs text-muted">(saved as a draft, never sent)</span>}
                  {a.tool === 'github_write' && <span className="ml-2 text-xs text-muted">(GitHub)</span>}
                </span>
              </label>
            </li>
          ))}
        </ul>
      </div>
    </DecisionShell>
  )
}

// ---------- Questions and pasted ticket ----------

export function QuestionsCard({ waiting, onSubmit }: { waiting: Extract<WaitingFor, { type: 'questions' }>; onSubmit: Submit }) {
  const [answers, setAnswers] = useState<Record<string, string>>({})
  const [busy, setBusy] = useState(false)
  const complete = waiting.questions.every((q) => answers[q.field]?.trim())
  return (
    <DecisionShell
      title={GATE_LABELS.questions}
      intro="The Reporter couldn't find these facts in the ticket or design doc, so it's asking instead of guessing."
      footer={
        <Button
          variant="primary"
          busy={busy}
          disabled={!complete}
          onClick={async () => {
            setBusy(true)
            await onSubmit(answers).finally(() => setBusy(false))
          }}
        >
          Send answers
        </Button>
      }
    >
      <div className="space-y-4">
        {waiting.questions.map((q) => (
          <label key={q.field} className="block">
            <span className="text-sm font-medium">{q.question}</span>
            <span className="block text-xs text-muted">Usually answered by {q.ask}</span>
            <input
              id={`q-${q.field}`}
              type={q.field === 'go_live_date' ? 'date' : 'text'}
              value={answers[q.field] ?? ''}
              onChange={(e) => setAnswers({ ...answers, [q.field]: e.target.value })}
              className="mt-1.5 w-full rounded-md border border-line px-3 py-2 text-sm focus:border-agent focus:outline-none"
            />
          </label>
        ))}
      </div>
    </DecisionShell>
  )
}

export function TicketCard({ waiting, onSubmit }: { waiting: Extract<WaitingFor, { type: 'ticket_unavailable' }>; onSubmit: Submit }) {
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  return (
    <DecisionShell
      title={GATE_LABELS.ticket_unavailable}
      intro={`${waiting.question} The Reporter tried three times before asking.`}
      footer={
        <Button
          variant="primary"
          busy={busy}
          disabled={!text.trim()}
          onClick={async () => {
            setBusy(true)
            await onSubmit(text).finally(() => setBusy(false))
          }}
        >
          Continue with this text
        </Button>
      }
    >
      <textarea
        id="pasted-ticket"
        value={text}
        onChange={(e) => setText(e.target.value)}
        rows={6}
        placeholder={'Epic: Ask FuelPulse\nDesign doc: demo-company/wiki/design-docs/ask-fuelpulse.md'}
        className="w-full rounded-md border border-line px-3 py-2 font-mono text-xs focus:border-agent focus:outline-none"
      />
    </DecisionShell>
  )
}
