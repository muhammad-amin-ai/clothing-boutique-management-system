import axios from 'axios'
import type { ApiErrorBody } from '@/types/api'

/** The one error type the UI deals with, whatever went wrong. */
export class ApiError extends Error {
  readonly status: number | null
  readonly code: string
  readonly details: unknown
  readonly requestId: string | null

  constructor(init: {
    message: string
    status: number | null
    code: string
    details?: unknown
    requestId?: string | null
  }) {
    super(init.message)
    this.name = 'ApiError'
    this.status = init.status
    this.code = init.code
    this.details = init.details
    this.requestId = init.requestId ?? null
  }

  /** True when no HTTP response was received (server down, blocked by CORS, timeout). */
  get isNetworkError(): boolean {
    return this.status === null
  }
}

function isErrorBody(data: unknown): data is ApiErrorBody {
  return (
    typeof data === 'object' &&
    data !== null &&
    'error' in data &&
    typeof (data as ApiErrorBody).error?.message === 'string'
  )
}

export function toApiError(error: unknown): ApiError {
  if (error instanceof ApiError) return error

  if (axios.isAxiosError(error)) {
    if (error.response) {
      const { status, data } = error.response
      if (isErrorBody(data)) {
        return new ApiError({
          message: data.error.message,
          status,
          code: data.error.code,
          details: data.error.details,
          requestId: data.request_id,
        })
      }
      return new ApiError({ message: `The server returned an error (HTTP ${status}).`, status, code: 'http_error' })
    }
    if (error.code === 'ECONNABORTED') {
      return new ApiError({ message: 'The server took too long to respond.', status: null, code: 'timeout' })
    }
    return new ApiError({
      message: 'Cannot reach the server. Check that the backend is running.',
      status: null,
      code: 'network_error',
    })
  }

  return new ApiError({
    message: error instanceof Error ? error.message : 'An unexpected error occurred.',
    status: null,
    code: 'unknown_error',
  })
}
