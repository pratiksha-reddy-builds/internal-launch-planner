import { RotateCcw, Zap } from 'lucide-react'
import { useEffect, useState } from 'react'
import { api } from '../api'
import { Button, Card, ErrorBanner, Label, Toggle } from '../ui'

const TOOLS: { id: string; name: string; group: 'read' | 'write'; effect: string }[] = [
  { id: 'github', name: 'Tickets (GitHub)', group: 'read', effect: 'The Reporter retries three times, then asks you to paste the ticket.' },
  { id: 'wiki', name: 'Wiki', group: 'read', effect: 'Design docs and policies can’t be read: the audience is narrowed to the data team and marked “policy not confirmed”.' },
  { id: 'wiki_search', name: 'Wiki search (Pinecone)', group: 'read', effect: 'The Docs Researcher falls back to keyword search over the wiki.' },
  { id: 'directory', name: 'Staff directory', group: 'read', effect: 'The Desk Editor works from the model’s proposal without directory details.' },
  { id: 'email', name: 'Email drafts', group: 'write', effect: 'The email action fails at publish time; everything else still publishes.' },
  { id: 'teams', name: 'Teams', group: 'write', effect: 'Teams posts fail at publish time and are logged.' },
  { id: 'wiki_publish', name: 'Wiki publishing', group: 'write', effect: 'How-to and FAQ pages fail at publish time.' },
  { id: 'calendar', name: 'Calendar', group: 'write', effect: 'The training invite can’t be booked.' },
  { id: 'github_write', name: 'GitHub writes', group: 'write', effect: 'The follow-up ticket and “announced” label fail.' },
]

export default function ControlsPage() {
  const [switches, setSwitches] = useState<Record<string, boolean>>({})
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.switches().then(setSwitches).catch((e: Error) => setError(e.message))
  }, [])

  const set = async (tool: string, broken: boolean) => {
    try {
      setSwitches(await api.setSwitch(tool, broken))
    } catch (e) {
      setError((e as Error).message)
    }
  }
  const broken = Object.values(switches).filter(Boolean).length

  return (
    <div className="max-w-3xl space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="font-display text-2xl font-bold">Demo controls</h2>
          <p className="mt-1 text-muted">Break a tool on purpose and watch how the newsroom recovers.</p>
        </div>
        <Button
          variant="secondary"
          icon={<RotateCcw className="h-4 w-4" />}
          disabled={!broken}
          onClick={() => Promise.all(TOOLS.filter((t) => switches[t.id]).map((t) => set(t.id, false)))}
        >
          Fix everything
        </Button>
      </div>
      <ErrorBanner message={error} />

      {(['read', 'write'] as const).map((group) => (
        <Card key={group}>
          <div className="border-b border-line px-5 py-3">
            <Label>{group === 'read' ? 'Tools the agents read from' : 'Tools the Publisher writes to'}</Label>
          </div>
          <ul className="divide-y divide-line">
            {TOOLS.filter((t) => t.group === group).map((tool) => (
              <li key={tool.id} className="flex items-start gap-4 px-5 py-4">
                <div className="min-w-0 flex-1">
                  <p className="flex items-center gap-2 font-medium">
                    {tool.name}
                    {switches[tool.id] && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-write-wash px-2 py-0.5 text-xs text-write">
                        <Zap className="h-3 w-3" /> broken
                      </span>
                    )}
                  </p>
                  <p className="mt-0.5 text-sm text-muted">{tool.effect}</p>
                </div>
                <Toggle checked={!!switches[tool.id]} onChange={(v) => set(tool.id, v)} label={`Break ${tool.name}`} />
              </li>
            ))}
          </ul>
        </Card>
      ))}
      <p className="text-xs text-muted">
        Switches live in the backend's memory and reset when it restarts. Offline mode: GitHub is simulated from the
        demo company's ticket drafts.
      </p>
    </div>
  )
}
