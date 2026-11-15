import { apiClient } from '@/api/client'
import type { DatabaseHealthResponse, HealthResponse } from '@/types/api'

export async function getHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/health')
  return data
}

export async function getDatabaseHealth(): Promise<DatabaseHealthResponse> {
  const { data } = await apiClient.get<DatabaseHealthResponse>('/health/db')
  return data
}
