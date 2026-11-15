import { StatusRow } from '@/components/StatusRow'
import { useSystemStatus } from '@/hooks/useSystemStatus'

/** Live API and database checks, backed by GET /health and GET /health/db. */
export function SystemChecks() {
  const { api, db, apiState, dbState, isFetching, refetch } = useSystemStatus()

  const apiDetail = api.isPending
    ? 'Contacting the API server.'
    : api.isError
      ? api.error.message
      : `Running version ${api.data.version} in ${api.data.environment} mode.`

  const dbDetail =
    dbState === 'loading'
      ? 'Testing the MySQL connection.'
      : dbState === 'unknown'
        ? 'Cannot be checked while the API server is unreachable.'
        : db.isError
          ? db.error.message
          : 'The MySQL connection is working.'

  return (
    <section aria-labelledby="system-checks-heading" className="rounded-lg border border-line bg-white">
      <div className="flex items-center justify-between gap-4 border-b border-line px-5 py-4">
        <h2 id="system-checks-heading" className="text-base font-semibold text-ink-950">
          System status
        </h2>
        <button
          type="button"
          onClick={() => void refetch()}
          disabled={isFetching}
          className="rounded-md border border-line px-3 py-1.5 text-sm font-medium text-ink-800 transition-colors hover:bg-paper disabled:opacity-60"
        >
          {isFetching ? 'Checking...' : 'Check again'}
        </button>
      </div>
      <ul className="divide-y divide-line px-5" aria-live="polite">
        <StatusRow name="API server" state={apiState} detail={apiDetail} />
        <StatusRow name="Database" state={dbState} detail={dbDetail} />
      </ul>
    </section>
  )
}
