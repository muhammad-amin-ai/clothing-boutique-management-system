import { useQuery } from '@tanstack/react-query'
import { getDatabaseHealth, getHealth } from '@/api/health'
import type { ApiError } from '@/api/errors'
import type { DatabaseHealthResponse, HealthResponse } from '@/types/api'

export type CheckState = 'loading' | 'ok' | 'error' | 'unknown'

const POLL_INTERVAL_MS = 30_000

/** Live status of the API server and its database, from the real /health endpoints. */
export function useSystemStatus() {
  const api = useQuery<HealthResponse, ApiError>({
    queryKey: ['health', 'api'],
    queryFn: getHealth,
    refetchInterval: POLL_INTERVAL_MS,
    retry: false,
  })
  const db = useQuery<DatabaseHealthResponse, ApiError>({
    queryKey: ['health', 'db'],
    queryFn: getDatabaseHealth,
    refetchInterval: POLL_INTERVAL_MS,
    retry: false,
  })

  const apiState: CheckState = api.isPending ? 'loading' : api.isError ? 'error' : 'ok'

  // If the API itself cannot be reached, the database state cannot be known.
  const apiUnreachable = api.isError && api.error.isNetworkError
  const dbState: CheckState = db.isPending ? 'loading' : db.isError ? (apiUnreachable ? 'unknown' : 'error') : 'ok'

  return {
    api,
    db,
    apiState,
    dbState,
    isFetching: api.isFetching || db.isFetching,
    refetch: () => Promise.all([api.refetch(), db.refetch()]),
  }
}
