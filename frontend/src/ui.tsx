// Shared UI building blocks.

import { Check, Copy, Loader2 } from 'lucide-react'
import { useState, type ButtonHTMLAttributes, type ReactNode } from 'react'
import { GATE_LABELS } from './lib'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger'

const VARIANTS: Record<Variant, string> = {
  primary: 'bg-ink text-white hover:bg-ink/90',
  secondary: 'border border-line bg-white text-ink hover:border-ink/40',
  ghost: 'text-muted hover:text-ink hover:bg-wash',
  danger: 'border border-write/30 bg-white text-write hover:bg-write-wash',
}

export function Button({
  variant = 'secondary',
  busy = false,
  icon,
  children,
  className = '',
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; busy?: boolean; icon?: ReactNode }) {
  return (
    <button
      {...props}
      disabled={props.disabled || busy}
      className={`inline-flex items-center justify-center gap-2 rounded-md px-3.5 py-2 text-sm font-medium transition focus:outline-none focus-visible:ring-2 focus-visible:ring-agent/40 disabled:cursor-not-allowed disabled:opacity-50 ${VARIANTS[variant]} ${className}`}
    >
      {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : icon}
      {children}
    </button>
  )
}

export function Card({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-lg border border-line bg-white ${className}`}>{children}</div>
}

export function Label({ children }: { children: ReactNode }) {
  return <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-muted">{children}</p>
}

type Tone = 'agent' | 'gate' | 'write' | 'ok' | 'muted'

const TONES: Record<Tone, string> = {
  agent: 'bg-agent-wash text-agent',
  gate: 'bg-gate-wash text-gate',
  write: 'bg-write-wash text-write',
  ok: 'bg-ok-wash text-ok',
  muted: 'bg-wash text-muted',
}

export function Pill({ tone = 'muted', children, pulse = false }: { tone?: Tone; children: ReactNode; pulse?: boolean }) {
  return (
    <span className={`inline-flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-0.5 text-xs font-medium ${TONES[tone]}`}>
      <span className={`h-1.5 w-1.5 rounded-full bg-current ${pulse ? 'animate-pulse' : ''}`} />
      {children}
    </span>
  )
}

export function RunStatus({ done, busy, status, waiting }: { done: boolean; busy?: boolean; status?: string | null; waiting?: string | null }) {
  if (status === 'failed') return <Pill tone="write">Failed</Pill>
  if (done) return <Pill tone="ok">Published</Pill>
  if (busy || status === 'running') return <Pill tone="agent" pulse>Working</Pill>
  if (waiting) return <Pill tone="gate">Waiting · {GATE_LABELS[waiting] ?? waiting}</Pill>
  return <Pill tone="muted">Starting</Pill>
}

export function CopyButton({ text, label = 'Copy' }: { text: string; label?: string }) {
  const [copied, setCopied] = useState(false)
  return (
    <Button
      variant="ghost"
      className="px-2 py-1 text-xs"
      icon={copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
      onClick={() => {
        navigator.clipboard
          .writeText(text)
          .then(() => {
            setCopied(true)
            setTimeout(() => setCopied(false), 1500)
          })
          .catch(() => setCopied(false))
      }}
    >
      {copied ? 'Copied' : label}
    </Button>
  )
}

export function Empty({ icon, title, children }: { icon: ReactNode; title: string; children?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-lg border border-dashed border-line px-6 py-12 text-center">
      <div className="text-muted">{icon}</div>
      <p className="font-medium">{title}</p>
      {children && <div className="max-w-md text-sm text-muted">{children}</div>}
    </div>
  )
}

export function Toggle({ checked, onChange, label }: { checked: boolean; onChange: (v: boolean) => void; label: string }) {
  return (
    <button
      role="switch"
      aria-checked={checked}
      aria-label={label}
      onClick={() => onChange(!checked)}
      className={`relative h-6 w-11 shrink-0 rounded-full transition focus:outline-none focus-visible:ring-2 focus-visible:ring-agent/40 ${checked ? 'bg-write' : 'bg-line'}`}
    >
      <span className={`absolute top-0.5 h-5 w-5 rounded-full bg-white shadow transition ${checked ? 'left-[22px]' : 'left-0.5'}`} />
    </button>
  )
}

export function ErrorBanner({ message }: { message: string | null }) {
  if (!message) return null
  return <div className="rounded-md border border-write/30 bg-write-wash px-4 py-2.5 text-sm text-write">{message}</div>
}
