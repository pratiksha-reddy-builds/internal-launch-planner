// Typed client for the Newsroom API (backend/newsroom/api.py).

export type TechLevel = 'low' | 'medium' | 'high'

export interface Audience {
  department: string
  reason: string
  tech_level: TechLevel
  mailing_list: string
  teams_channel: string
}

export interface AudiencePlan {
  tier: number
  reason: string
  audiences: Audience[]
}

export interface Capability {
  plain_summary: string
  before: string
  after: string
  prerequisites: string[]
  limits: string[]
  technical_facts: string[]
}

export interface Source {
  kind: 'issue' | 'commit' | 'wiki' | 'directory'
  ref: string
  title: string
  location: string
}

export interface FactSheet {
  launch_name: string
  launch_type: string
  summary: string
  owner: string
  go_live_date: string | null
  how_to_access: string | null
  refresh_schedule: string | null
  limitations: string[]
  who_uses_this: string[]
  sources: Source[]
}

export interface Milestone {
  offset_days: number
  on: string
  what: string
}

export interface CommsPlan {
  headline: string
  core_message: string
  supporting_points: string[]
  audience_lines: Record<string, string>
  pieces: string[]
  timeline: Milestone[]
  success_metrics: string[]
}

export interface PolicyFinding {
  policy_confirmed: boolean
  allowed_departments: string[] | 'all'
  restricted_items: string[]
  required_caveats: string[]
  access_route: string | null
  removed_departments: string[]
}

export interface Draft {
  piece: string
  audience: string
  title: string
  body: string
  citations: string[]
  revision: number
}

export interface Problem {
  kind: 'fact' | 'jargon' | 'policy' | 'consistency' | 'style'
  severity: 'blocker' | 'warning'
  quote: string
  explanation: string
  fix: string
}

export interface CriticReport {
  piece: string
  revision: number
  passed: boolean
  problems: Problem[]
}

export interface PlannedAction {
  id: string
  tool: string
  description: string
  params: Record<string, unknown>
}

export interface ActionLogEntry {
  action_id: string
  result: { tool: string; action: string; location: string; created: boolean } | null
  error: string | null
}

export interface ErrorNote {
  step: string
  tool: string | null
  reason: string
  handled_by: string
}

export interface OpenQuestion {
  field: string
  question: string
  ask: string
  answer: string | null
}

export type WaitingFor =
  | { type: 'gate'; gate: 'gate_1_audience'; capability: Capability; audience_plan: AudiencePlan }
  | { type: 'gate'; gate: 'gate_2_plan'; plan: CommsPlan; audience_plan: AudiencePlan; policy: PolicyFinding }
  | {
      type: 'gate'
      gate: 'gate_3_publish'
      drafts: Record<string, Draft>
      critic_reports: Record<string, CriticReport>
      planned_actions: PlannedAction[]
    }
  | { type: 'questions'; questions: OpenQuestion[] }
  | { type: 'ticket_unavailable'; issue_number: number; question: string }

export interface RunState {
  run_id: string
  issue_number: number
  launch_key?: string
  status?: string
  fact_sheet?: FactSheet
  capability?: Capability
  audience_plan?: AudiencePlan
  policy_research?: PolicyFinding
  plan?: CommsPlan
  drafts?: Record<string, Draft>
  critic_reports?: Record<string, CriticReport>
  critic_history?: CriticReport[]
  actions_log?: ActionLogEntry[]
  errors?: ErrorNote[]
  memory_notes?: string[]
}

export interface Run {
  run_id: string
  done: boolean
  busy: boolean
  waiting_for: WaitingFor | null
  state: RunState
}

export interface RunSummary {
  run_id: string
  issue_number: number
  started_at: string
  launch_name: string | null
  status: string | null
  waiting_for: string | null
  done: boolean
}

export interface TraceEvent {
  type: 'started' | 'resumed' | 'step' | 'waiting' | 'done' | 'failed'
  at: string
  node?: string
  role?: string
  summary?: string
  notes?: string[]
  reason?: string
  waiting_for?: WaitingFor
}

export interface Issue {
  number: number
  title: string
  state: string
  labels: string[]
  body: string
  url: string
  part_of: number | null
  linked_issues: number[]
}

export interface Department {
  name: string
  head: string
  headcount: number
  mailing_list: string
  teams_channel: string
  tech_level: TechLevel
  uses: string[]
}

export interface WikiPage {
  path: string
  title: string
  sections: { heading: string; text: string }[]
}

export interface TeamsPost {
  key: string
  channel: string
  posted_at: string
  author: string
  text: string
}

export interface Outbox {
  teams: Record<string, TeamsPost[]>
  email_drafts: { name: string; content: string }[]
  wiki: { name: string; content: string }[]
  calendar: { name: string; content: string }[]
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.detail ?? `Request failed (${res.status})`)
  }
  return res.json() as Promise<T>
}

export const api = {
  runs: () => request<RunSummary[]>('/runs'),
  run: (id: string) => request<Run>(`/runs/${id}`),
  startRun: (issue_number: number) =>
    request<{ run_id: string }>('/runs', { method: 'POST', body: JSON.stringify({ issue_number }) }),
  resume: (id: string, answer: unknown) =>
    request<{ run_id: string }>(`/runs/${id}/resume`, { method: 'POST', body: JSON.stringify({ answer }) }),
  switches: () => request<Record<string, boolean>>('/switches'),
  setSwitch: (tool: string, broken: boolean) =>
    request<Record<string, boolean>>(`/switches/${tool}`, { method: 'PUT', body: JSON.stringify({ broken }) }),
  issues: () => request<Issue[]>('/company/issues'),
  release: (n: number) => request<{ started: string[] }>(`/company/issues/${n}/release`, { method: 'POST' }),
  departments: () => request<Department[]>('/company/departments'),
  wiki: () => request<WikiPage[]>('/company/wiki'),
  wikiPage: (path: string) => request<WikiPage>(`/company/wiki/page?path=${encodeURIComponent(path)}`),
  outbox: () => request<Outbox>('/outbox'),
}

/** Read the live trace (server-sent events) from `since` until the run pauses or ends. */
export async function streamTrace(
  runId: string,
  since: number,
  onEvent: (event: TraceEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`/api/runs/${runId}/stream?since=${since}`, { signal })
  if (!res.ok || !res.body) return
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  for (;;) {
    const { value, done } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const blocks = buffer.split('\n\n')
    buffer = blocks.pop() ?? ''
    for (const block of blocks) {
      const data = block.split('\n').find((line) => line.startsWith('data: '))
      if (data) onEvent(JSON.parse(data.slice(6)) as TraceEvent)
    }
  }
}
