import type { CheckState } from '@/hooks/useSystemStatus'

const STYLES: Record<CheckState, { label: string; badge: string; dot: string }> = {
  loading: { label: 'Checking', badge: 'bg-wait-bg text-wait', dot: 'bg-wait motion-safe:animate-pulse' },
  ok: { label: 'Healthy', badge: 'bg-ok-bg text-ok', dot: 'bg-ok' },
  error: { label: 'Unavailable', badge: 'bg-bad-bg text-bad', dot: 'bg-bad' },
  unknown: { label: 'Unknown', badge: 'bg-wait-bg text-wait', dot: 'bg-wait' },
}

interface StatusRowProps {
  name: string
  state: CheckState
  detail: string
}

/** One line in the status list. State is shown as text as well as colour. */
export function StatusRow({ name, state, detail }: StatusRowProps) {
  const style = STYLES[state]
  return (
    <li className="flex items-start gap-3 py-4">
      <span className={`mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full ${style.dot}`} aria-hidden="true" />
      <div className="min-w-0 flex-1">
        <p className="font-medium text-ink-950">{name}</p>
        <p className="mt-0.5 text-sm text-muted">{detail}</p>
      </div>
      <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-medium ${style.badge}`}>{style.label}</span>
    </li>
  )
}
