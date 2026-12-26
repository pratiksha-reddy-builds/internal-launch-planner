// Small shared helpers: hash routing, labels, Markdown-lite rendering, ICS parsing.

import { Fragment, useEffect, useState, type ReactNode } from 'react'

export function useHashRoute(): string[] {
  const read = () => window.location.hash.replace(/^#\/?/, '').split('/').filter(Boolean)
  const [parts, setParts] = useState(read)
  useEffect(() => {
    const onChange = () => setParts(read())
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return parts
}

export const go = (path: string) => {
  window.location.hash = `#/${path}`
}

export const PIECE_LABELS: Record<string, string> = {
  all_staff_email: 'Email',
  teams_post: 'Teams post',
  intranet_story: 'Intranet story',
  exec_summary: 'Exec summary',
  how_to_guide: 'How-to guide',
  faq: 'FAQ',
  helpdesk_brief: 'Helpdesk brief',
  training_invite: 'Training invite',
}

export const pieceLabel = (piece: string) => PIECE_LABELS[piece] ?? piece.replace(/_/g, ' ')

export const GATE_LABELS: Record<string, string> = {
  gate_1_audience: 'Gate 1 · Audience',
  gate_2_plan: 'Gate 2 · Plan',
  gate_3_publish: 'Gate 3 · Publish',
  questions: 'Questions for the data team',
  ticket_unavailable: 'Ticket needed',
}

export const TIER_LABELS: Record<number, string> = {
  1: 'Whole company',
  2: 'Specific departments',
  3: 'Technical teams only',
}

export function timeAgo(iso: string): string {
  const seconds = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000)
  if (seconds < 60) return 'just now'
  if (seconds < 3600) return `${Math.floor(seconds / 60)} min ago`
  if (seconds < 86400) return `${Math.floor(seconds / 3600)} h ago`
  return new Date(iso).toLocaleDateString()
}

export function formatDate(iso: string): string {
  return new Date(`${iso}T12:00:00`).toLocaleDateString(undefined, { weekday: 'short', day: 'numeric', month: 'short' })
}

function inline(text: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g).map((part, i) => {
    if (part.startsWith('**') && part.endsWith('**')) return <strong key={i}>{part.slice(2, -2)}</strong>
    if (part.startsWith('`') && part.endsWith('`'))
      return (
        <code key={i} className="rounded bg-wash px-1 font-mono text-[0.85em]">
          {part.slice(1, -1)}
        </code>
      )
    return <Fragment key={i}>{part}</Fragment>
  })
}

/** Render the small Markdown subset the agents write: paragraphs, bold, code, bullets, numbered lists, headings. */
export function Markdown({ text, className = '' }: { text: string; className?: string }) {
  const blocks: ReactNode[] = []
  const lines = text.replace(/\r/g, '').split('\n')
  let i = 0
  while (i < lines.length) {
    const line = lines[i]
    if (!line.trim() || line.trim() === '---') {
      i++
      continue
    }
    if (/^#{1,3} /.test(line)) {
      blocks.push(
        <p key={i} className="font-semibold text-ink">
          {inline(line.replace(/^#+ /, ''))}
        </p>,
      )
      i++
      continue
    }
    if (/^\s*[-*] /.test(line) || /^\s*\d+\. /.test(line)) {
      const ordered = /^\s*\d+\. /.test(line)
      const items: string[] = []
      while (i < lines.length && (ordered ? /^\s*\d+\. /.test(lines[i]) : /^\s*[-*] /.test(lines[i]))) {
        items.push(lines[i].replace(ordered ? /^\s*\d+\. / : /^\s*[-*] (\[[ xX]\] )?/, ''))
        i++
      }
      const List = ordered ? 'ol' : 'ul'
      blocks.push(
        <List key={i} className={`${ordered ? 'list-decimal' : 'list-disc'} space-y-1 pl-5`}>
          {items.map((item, j) => (
            <li key={j}>{inline(item)}</li>
          ))}
        </List>,
      )
      continue
    }
    const para: string[] = []
    while (i < lines.length && lines[i].trim() && !/^\s*([-*]|\d+\.) /.test(lines[i]) && !/^#{1,3} /.test(lines[i])) {
      para.push(lines[i])
      i++
    }
    blocks.push(<p key={i}>{inline(para.join(' '))}</p>)
  }
  return <div className={`space-y-3 ${className}`}>{blocks}</div>
}

export interface CalendarEvent {
  summary: string
  start: Date | null
  end: Date | null
  attendees: string[]
  description: string
}

export function parseIcs(content: string): CalendarEvent {
  const field = (name: string) => content.match(new RegExp(`^${name}:(.*)$`, 'm'))?.[1]?.trim() ?? ''
  const toDate = (v: string) =>
    v ? new Date(`${v.slice(0, 4)}-${v.slice(4, 6)}-${v.slice(6, 8)}T${v.slice(9, 11)}:${v.slice(11, 13)}:00`) : null
  return {
    summary: field('SUMMARY'),
    start: toDate(field('DTSTART')),
    end: toDate(field('DTEND')),
    attendees: [...content.matchAll(/^ATTENDEE:mailto:(.*)$/gm)].map((m) => m[1].trim()),
    description: field('DESCRIPTION'),
  }
}

export function parseEmailDraft(content: string) {
  const [head, ...rest] = content.split('\n\n')
  const header = (name: string) => head.match(new RegExp(`^${name}: (.*)$`, 'm'))?.[1] ?? ''
  return { status: header('Status'), to: header('To'), subject: header('Subject'), body: rest.join('\n\n') }
}

export function parseWikiPage(content: string) {
  const match = content.match(/^---\n([\s\S]*?)\n---\n\n?([\s\S]*)$/)
  if (!match) return { title: '', body: content }
  const title = match[1].match(/^title: (.*)$/m)?.[1] ?? ''
  return { title, body: match[2] }
}
