import { useEffect, useState } from 'react'

type BackendStatus = 'checking' | 'up' | 'down'

export default function App() {
  const [status, setStatus] = useState<BackendStatus>('checking')

  useEffect(() => {
    fetch('/api/health')
      .then((res) => (res.ok ? res.json() : Promise.reject(res.status)))
      .then((body: { status: string }) => setStatus(body.status === 'ok' ? 'up' : 'down'))
      .catch(() => setStatus('down'))
  }, [])

  const badge = {
    checking: 'bg-wash text-muted',
    up: 'bg-agent-wash text-agent',
    down: 'bg-write-wash text-write',
  }[status]

  const label = {
    checking: 'Checking backend…',
    up: 'Backend connected',
    down: 'Backend not reachable. Start it with: cd backend && .venv/bin/uvicorn main:app --port 8000',
  }[status]

  return (
    <main className="mx-auto max-w-3xl px-4 py-16">
      <p className="font-mono text-xs uppercase tracking-widest text-agent">Gen Academy · Week 3</p>
      <h1 className="mt-3 font-display text-5xl font-bold">Newsroom</h1>
      <p className="mt-3 text-lg text-muted">The multi-agent launch desk for data teams.</p>
      <p className={`mt-8 inline-block rounded-full px-4 py-1.5 text-sm ${badge}`}>{label}</p>
    </main>
  )
}
