import { CheckCircle2, ExternalLink, XCircle } from 'lucide-react'
import { useState } from 'react'
import type { ActionLogEntry, Draft } from '../api'
import { Markdown, pieceLabel } from '../lib'
import { Card, CopyButton, Label } from '../ui'
import { actionIcon } from './DecisionCards'

const TOOL_OF: Record<string, string> = {
  email: 'email',
  'wiki-how-to': 'wiki_publish',
  'wiki-faq': 'wiki_publish',
  'calendar-training': 'calendar',
  'github-follow-up': 'github_write',
  'github-label': 'github_write',
}

export function LaunchKit({ drafts, actions }: { drafts: Record<string, Draft>; actions: ActionLogEntry[] }) {
  const pieces = Object.keys(drafts)
  const [active, setActive] = useState(pieces[0])
  const draft = drafts[active]

  return (
    <div className="space-y-5">
      <Card>
        <div className="flex items-center justify-between border-b border-line px-5 py-3">
          <div>
            <Label>Launch kit</Label>
            <p className="text-sm text-muted">{pieces.length} pieces, all checked by the Fact-Checker</p>
          </div>
        </div>
        <div className="flex gap-1 overflow-x-auto border-b border-line px-3">
          {pieces.map((p) => (
            <button
              key={p}
              onClick={() => setActive(p)}
              className={`-mb-px whitespace-nowrap border-b-2 px-3 py-2 text-sm transition ${
                active === p ? 'border-ink font-medium text-ink' : 'border-transparent text-muted hover:text-ink'
              }`}
            >
              {pieceLabel(p)}
            </button>
          ))}
        </div>
        {draft && (
          <article className="px-5 py-5">
            <div className="flex items-start justify-between gap-3">
              <div className="min-w-0">
                <p className="text-xs text-muted">To: {draft.audience}</p>
                <h3 className="mt-0.5 font-display text-xl font-semibold leading-snug">{draft.title}</h3>
              </div>
              <CopyButton text={`${draft.title}\n\n${draft.body}`} />
            </div>
            <Markdown text={draft.body} className="mt-4 max-w-prose text-sm leading-relaxed text-ink/90" />
          </article>
        )}
      </Card>

      <Card>
        <div className="border-b border-line px-5 py-3">
          <Label>What the Publisher did</Label>
        </div>
        <ul className="divide-y divide-line">
          {actions.map((entry) => {
            const tool = TOOL_OF[entry.action_id] ?? (entry.action_id.startsWith('teams') ? 'teams' : '')
            const link = entry.result?.location.startsWith('http') ? entry.result.location : null
            return (
              <li key={entry.action_id} className="flex items-start gap-3 px-5 py-3 text-sm">
                {entry.result ? (
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-ok" />
                ) : (
                  <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-write" />
                )}
                <span className="mt-0.5 text-muted">{actionIcon(tool)}</span>
                <span className="min-w-0 flex-1">
                  <span className="block first-letter:uppercase">{entry.result?.action ?? entry.action_id}</span>
                  {entry.error && <span className="block text-xs text-write">{entry.error}</span>}
                  {entry.result && !entry.result.created && <span className="block text-xs text-muted">Already done earlier; not repeated</span>}
                </span>
                {link && (
                  <a href={link} target="_blank" rel="noreferrer" className="text-muted hover:text-ink" title="Open on GitHub">
                    <ExternalLink className="h-4 w-4" />
                  </a>
                )}
              </li>
            )
          })}
        </ul>
      </Card>
    </div>
  )
}
