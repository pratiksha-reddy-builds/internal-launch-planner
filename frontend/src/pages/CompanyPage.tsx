import { BookOpen, CalendarDays, Github, Inbox, Mail, MessageSquare, Rocket, Ticket, Users } from 'lucide-react'
import { useEffect, useState, type ReactNode } from 'react'
import { api, type Department, type Issue, type Outbox, type WikiPage } from '../api'
import { go, Markdown, parseEmailDraft, parseIcs, parseWikiPage, timeAgo } from '../lib'
import { Button, Card, Empty, ErrorBanner, Label, Pill } from '../ui'

type Tab = 'tickets' | 'teams' | 'email' | 'wiki' | 'calendar' | 'directory'

const TABS: { id: Tab; label: string; icon: ReactNode }[] = [
  { id: 'tickets', label: 'Tickets', icon: <Ticket className="h-4 w-4" /> },
  { id: 'teams', label: 'Teams', icon: <MessageSquare className="h-4 w-4" /> },
  { id: 'email', label: 'Email drafts', icon: <Mail className="h-4 w-4" /> },
  { id: 'wiki', label: 'Wiki', icon: <BookOpen className="h-4 w-4" /> },
  { id: 'calendar', label: 'Calendar', icon: <CalendarDays className="h-4 w-4" /> },
  { id: 'directory', label: 'Directory', icon: <Users className="h-4 w-4" /> },
]

const LABEL_TONE: Record<string, 'agent' | 'gate' | 'ok' | 'muted'> = {
  released: 'gate',
  announced: 'ok',
  epic: 'agent',
}

export default function CompanyPage() {
  const [tab, setTab] = useState<Tab>('tickets')
  const [issues, setIssues] = useState<Issue[]>([])
  const [outbox, setOutbox] = useState<Outbox | null>(null)
  const [departments, setDepartments] = useState<Department[]>([])
  const [error, setError] = useState<string | null>(null)

  const load = () => {
    api.issues().then(setIssues).catch((e: Error) => setError(e.message))
    api.outbox().then(setOutbox).catch(() => setOutbox(null))
    api.departments().then(setDepartments).catch(() => setDepartments([]))
  }
  useEffect(load, [])

  const counts: Partial<Record<Tab, number>> = {
    teams: outbox ? Object.values(outbox.teams).reduce((n, posts) => n + posts.length, 0) : 0,
    email: outbox?.email_drafts.length ?? 0,
    calendar: outbox?.calendar.length ?? 0,
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="font-display text-2xl font-bold">Ridgeline Freight Co.</h2>
        <p className="mt-1 text-muted">
          The fictional company's systems. Tickets are what the Reporter reads; Teams, email, wiki and calendar show
          what the Publisher wrote after Gate 3.
        </p>
      </div>
      <ErrorBanner message={error} />

      <div className="flex gap-1 overflow-x-auto border-b border-line">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`-mb-px flex items-center gap-2 whitespace-nowrap border-b-2 px-3 py-2.5 text-sm transition ${
              tab === t.id ? 'border-ink font-medium text-ink' : 'border-transparent text-muted hover:text-ink'
            }`}
          >
            {t.icon}
            {t.label}
            {!!counts[t.id] && <span className="rounded-full bg-write-wash px-1.5 text-xs text-write">{counts[t.id]}</span>}
          </button>
        ))}
      </div>

      {tab === 'tickets' && <Tickets issues={issues} onReleased={load} />}
      {tab === 'teams' && <Teams outbox={outbox} />}
      {tab === 'email' && <Emails outbox={outbox} />}
      {tab === 'wiki' && <Wiki outbox={outbox} />}
      {tab === 'calendar' && <Calendar outbox={outbox} />}
      {tab === 'directory' && <Directory departments={departments} />}
    </div>
  )
}

function Tickets({ issues, onReleased }: { issues: Issue[]; onReleased: () => void }) {
  const [busy, setBusy] = useState<number | null>(null)
  const [message, setMessage] = useState<{ text: string; run?: string } | null>(null)
  const epics = issues.filter((i) => i.labels.includes('epic'))
  const stories = (n: number) => issues.filter((i) => i.part_of === n)

  const release = async (issue: Issue) => {
    setBusy(issue.number)
    setMessage(null)
    try {
      const { started } = await api.release(issue.number)
      setMessage(started.length
        ? { text: `Marked #${issue.number} as released. The newsroom picked it up.`, run: started[0] }
        : { text: `Marked #${issue.number} as released.` })
      onReleased()
    } catch (e) {
      setMessage({ text: (e as Error).message })
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="space-y-4">
      {message && (
        <div className="flex flex-wrap items-center gap-3 rounded-md border border-agent/30 bg-agent-wash px-4 py-3 text-sm text-agent">
          {message.text}
          {message.run && (
            <Button variant="secondary" className="py-1" onClick={() => go(`runs/${message.run}`)}>
              Watch the run
            </Button>
          )}
        </div>
      )}
      <div className="grid gap-4 md:grid-cols-3">
        {epics.map((epic) => {
          const releasable =
            epic.state === 'open' && !epic.labels.includes('released') && !epic.labels.includes('announced')
          return (
            <Card key={epic.number} className="flex flex-col p-5">
              <div className="flex items-center gap-2 font-mono text-xs text-muted">
                <Github className="h-3.5 w-3.5" />#{epic.number}
                <span className="ml-auto">{epic.state === 'closed' ? 'Closed' : 'Open'}</span>
              </div>
              <h3 className="mt-2 font-semibold leading-snug">{epic.title}</h3>
              <div className="mt-2 flex flex-wrap gap-1">
                {epic.labels.filter((l) => l !== 'ridgeline').map((l) => (
                  <Pill key={l} tone={LABEL_TONE[l] ?? 'muted'}>{l}</Pill>
                ))}
              </div>
              {stories(epic.number).length > 0 && (
                <ul className="mt-3 space-y-1 border-t border-line pt-3 text-xs text-muted">
                  {stories(epic.number).map((s) => (
                    <li key={s.number}>#{s.number} {s.title.replace(/^.*?: /, '')}</li>
                  ))}
                </ul>
              )}
              <div className="mt-auto pt-4">
                {releasable ? (
                  <Button
                    variant="primary"
                    className="w-full"
                    busy={busy === epic.number}
                    icon={<Rocket className="h-4 w-4" />}
                    onClick={() => release(epic)}
                  >
                    Mark as released
                  </Button>
                ) : (
                  <p className="text-xs text-muted">
                    {epic.labels.includes('announced') ? 'Announced by Newsroom.' : epic.labels.includes('released') ? 'Released; the newsroom is on it.' : ''}
                  </p>
                )}
              </div>
            </Card>
          )
        })}
      </div>
    </div>
  )
}

function Teams({ outbox }: { outbox: Outbox | null }) {
  const channels = Object.keys(outbox?.teams ?? {})
  const [active, setActive] = useState<string | null>(null)
  const current = active ?? channels[0]
  if (!channels.length) return <Empty icon={<Inbox className="h-8 w-8" />} title="No Teams posts yet">Posts appear here after you approve them at Gate 3.</Empty>
  return (
    <Card className="grid min-h-[320px] md:grid-cols-[200px_1fr]">
      <ul className="border-b border-line p-2 md:border-b-0 md:border-r">
        {channels.map((c) => (
          <li key={c}>
            <button
              onClick={() => setActive(c)}
              className={`w-full rounded px-3 py-1.5 text-left text-sm ${current === c ? 'bg-wash font-medium' : 'text-muted hover:text-ink'}`}
            >
              # {c}
            </button>
          </li>
        ))}
      </ul>
      <div className="space-y-4 p-5">
        {outbox!.teams[current].map((post) => (
          <div key={post.key} className="flex gap-3">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md bg-agent text-xs font-bold text-white">DA</span>
            <div className="min-w-0">
              <p className="text-sm">
                <span className="font-semibold">{post.author}</span>
                <span className="ml-2 text-xs text-muted">{timeAgo(post.posted_at)}</span>
              </p>
              <Markdown text={post.text} className="mt-0.5 text-sm text-ink/90" />
            </div>
          </div>
        ))}
      </div>
    </Card>
  )
}

function Emails({ outbox }: { outbox: Outbox | null }) {
  if (!outbox?.email_drafts.length) return <Empty icon={<Mail className="h-8 w-8" />} title="No email drafts yet">Newsroom only ever saves email as a draft for a person to send.</Empty>
  return (
    <div className="space-y-4">
      {outbox.email_drafts.map((file) => {
        const email = parseEmailDraft(file.content)
        return (
          <Card key={file.name}>
            <div className="space-y-1 border-b border-line px-5 py-3 text-sm">
              <Pill tone="gate">Draft · not sent</Pill>
              <p className="pt-1"><span className="text-muted">To:</span> {email.to}</p>
              <p className="font-semibold">{email.subject}</p>
            </div>
            <Markdown text={email.body} className="max-w-prose px-5 py-4 text-sm leading-relaxed" />
          </Card>
        )
      })}
    </div>
  )
}

function Wiki({ outbox }: { outbox: Outbox | null }) {
  const [pages, setPages] = useState<WikiPage[]>([])
  const [open, setOpen] = useState<{ title: string; body: string } | null>(null)
  useEffect(() => {
    api.wiki().then(setPages).catch(() => setPages([]))
  }, [])
  const show = async (path: string) => {
    const page = await api.wikiPage(path)
    setOpen({ title: page.title, body: page.sections.map((s) => `### ${s.heading}\n${s.text}`).join('\n\n') })
  }
  const groups = pages.reduce<Record<string, WikiPage[]>>((acc, p) => {
    const group = p.path.includes('/') ? p.path.split('/')[0] : 'general'
    ;(acc[group] ??= []).push(p)
    return acc
  }, {})

  return (
    <div className="grid gap-6 md:grid-cols-[260px_1fr]">
      <div className="space-y-5">
        {!!outbox?.wiki.length && (
          <div>
            <Label>Published by Newsroom</Label>
            <ul className="mt-2 space-y-1">
              {outbox.wiki.map((f) => {
                const page = parseWikiPage(f.content)
                return (
                  <li key={f.name}>
                    <button onClick={() => setOpen(page)} className="text-left text-sm text-write hover:underline">
                      {page.title}
                    </button>
                  </li>
                )
              })}
            </ul>
          </div>
        )}
        {Object.entries(groups).map(([group, list]) => (
          <div key={group}>
            <Label>{group.replace('-', ' ')}</Label>
            <ul className="mt-2 space-y-1">
              {list.map((p) => (
                <li key={p.path}>
                  <button onClick={() => show(p.path)} className="text-left text-sm hover:underline">
                    {p.title}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      {open ? (
        <Card className="p-6">
          <h3 className="font-display text-xl font-semibold">{open.title}</h3>
          <Markdown text={open.body} className="mt-4 max-w-prose text-sm leading-relaxed" />
        </Card>
      ) : (
        <Empty icon={<BookOpen className="h-8 w-8" />} title="Pick a page">Design docs, policies, the glossary and past announcements: what the agents read.</Empty>
      )}
    </div>
  )
}

function Calendar({ outbox }: { outbox: Outbox | null }) {
  if (!outbox?.calendar.length) return <Empty icon={<CalendarDays className="h-8 w-8" />} title="Nothing booked yet">Training sessions appear here after Gate 3.</Empty>
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {outbox.calendar.map((file) => {
        const event = parseIcs(file.content)
        return (
          <Card key={file.name} className="flex gap-4 p-5">
            <div className="flex h-16 w-16 shrink-0 flex-col items-center justify-center rounded-md bg-write-wash text-write">
              <span className="text-xs uppercase">{event.start?.toLocaleDateString(undefined, { month: 'short' })}</span>
              <span className="font-display text-2xl font-bold leading-none">{event.start?.getDate()}</span>
            </div>
            <div className="min-w-0 text-sm">
              <p className="font-semibold">{event.summary}</p>
              <p className="text-muted">
                {event.start?.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}–
                {event.end?.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </p>
              <p className="mt-2 text-ink/80">{event.description}</p>
              <p className="mt-2 text-xs text-muted">{event.attendees.join(', ')}</p>
            </div>
          </Card>
        )
      })}
    </div>
  )
}

function Directory({ departments }: { departments: Department[] }) {
  return (
    <Card className="overflow-x-auto">
      <table className="w-full min-w-[640px] text-sm">
        <thead>
          <tr className="border-b border-line text-left">
            {['Department', 'Head', 'People', 'Tech level', 'Mailing list', 'Uses'].map((h) => (
              <th key={h} className="px-4 py-2.5 font-mono text-[11px] font-normal uppercase tracking-wider text-muted">{h}</th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-line">
          {departments.map((d) => (
            <tr key={d.name}>
              <td className="px-4 py-2.5 font-medium">{d.name}</td>
              <td className="px-4 py-2.5">{d.head}</td>
              <td className="px-4 py-2.5 tabular-nums">{d.headcount}</td>
              <td className="px-4 py-2.5">
                <Pill tone={d.tech_level === 'low' ? 'gate' : d.tech_level === 'medium' ? 'agent' : 'muted'}>{d.tech_level}</Pill>
              </td>
              <td className="px-4 py-2.5 font-mono text-xs">{d.mailing_list}</td>
              <td className="px-4 py-2.5 text-xs text-muted">{d.uses.join(', ')}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  )
}
