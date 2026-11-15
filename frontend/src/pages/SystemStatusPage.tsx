import { API_BASE_URL } from '@/api/client'
import { PageHeader } from '@/components/PageHeader'
import { SystemChecks } from '@/components/SystemChecks'
import { usePageTitle } from '@/hooks/usePageTitle'
import { useSystemStatus } from '@/hooks/useSystemStatus'

function formatTimestamp(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'medium' })
}

export function SystemStatusPage() {
  usePageTitle('System status')
  const { api, apiState, dbState } = useSystemStatus()

  const rows: Array<[string, string]> = [
    ['API address', API_BASE_URL],
    ['Application', api.data?.app ?? 'Not available'],
    ['Version', api.data?.version ?? 'Not available'],
    ['Environment', api.data?.environment ?? 'Not available'],
    ['Server time', api.data ? formatTimestamp(api.data.timestamp) : 'Not available'],
  ]

  return (
    <>
      <PageHeader
        title="System status"
        description="Connection details for the API server and database. Use this page when something is not loading."
      />

      <div className="space-y-6">
        <SystemChecks />

        {apiState === 'error' && (
          <p role="alert" className="rounded-lg border border-line bg-bad-bg px-5 py-4 text-sm leading-6 text-bad">
            The API server did not respond. Start the backend and make sure this site&apos;s address is listed in
            CORS_ORIGINS in the .env file.
          </p>
        )}
        {apiState === 'ok' && dbState === 'error' && (
          <p role="alert" className="rounded-lg border border-line bg-bad-bg px-5 py-4 text-sm leading-6 text-bad">
            The API is running but cannot reach MySQL. Check that MySQL is started and that the DB_ values in the .env
            file are correct.
          </p>
        )}

        <section aria-labelledby="connection-details-heading" className="rounded-lg border border-line bg-white">
          <h2 id="connection-details-heading" className="border-b border-line px-5 py-4 text-base font-semibold text-ink-950">
            Connection details
          </h2>
          <dl className="divide-y divide-line px-5">
            {rows.map(([label, value]) => (
              <div key={label} className="grid gap-1 py-3 sm:grid-cols-[10rem_1fr] sm:gap-4">
                <dt className="text-sm text-muted">{label}</dt>
                <dd className="break-all text-sm font-medium text-ink-950">{value}</dd>
              </div>
            ))}
          </dl>
        </section>
      </div>
    </>
  )
}
