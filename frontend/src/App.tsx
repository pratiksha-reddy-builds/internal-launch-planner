import { Building2, Newspaper, SlidersHorizontal } from 'lucide-react'
import type { ReactNode } from 'react'
import { go, useHashRoute } from './lib'
import CompanyPage from './pages/CompanyPage'
import ControlsPage from './pages/ControlsPage'
import LaunchesPage from './pages/LaunchesPage'
import RunPage from './pages/RunPage'

const NAV: { path: string; label: string; icon: ReactNode }[] = [
  { path: 'launches', label: 'Launches', icon: <Newspaper className="h-4 w-4" /> },
  { path: 'company', label: 'Company', icon: <Building2 className="h-4 w-4" /> },
  { path: 'controls', label: 'Demo controls', icon: <SlidersHorizontal className="h-4 w-4" /> },
]

export default function App() {
  const [section = 'launches', id] = useHashRoute()
  const today = new Date().toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
  const active = section === 'runs' ? 'launches' : section

  return (
    <div className="min-h-screen bg-white">
      <header className="border-b border-ink/90">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="flex flex-wrap items-end justify-between gap-x-6 gap-y-2 pb-3 pt-6">
            <button onClick={() => go('launches')} className="text-left">
              <h1 className="font-display text-4xl font-bold leading-none tracking-tight">Newsroom</h1>
              <p className="mt-1.5 text-sm text-muted">The multi-agent launch desk for data teams</p>
            </button>
            <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-muted">
              Ridgeline Freight Co. · Data &amp; Analytics desk · {today}
            </p>
          </div>
          <nav className="-mb-px flex gap-1 overflow-x-auto">
            {NAV.map((item) => (
              <button
                key={item.path}
                onClick={() => go(item.path)}
                className={`flex items-center gap-2 border-b-2 px-3 py-2.5 text-sm font-medium transition ${
                  active === item.path ? 'border-ink text-ink' : 'border-transparent text-muted hover:text-ink'
                }`}
              >
                {item.icon}
                {item.label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        {section === 'runs' && id ? (
          <RunPage runId={id} />
        ) : section === 'company' ? (
          <CompanyPage />
        ) : section === 'controls' ? (
          <ControlsPage />
        ) : (
          <LaunchesPage />
        )}
      </main>
    </div>
  )
}
