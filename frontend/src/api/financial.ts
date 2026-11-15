import { apiClient } from '@/api/client'
import type { GrossProfitGroupBy, GrossProfitReport } from '@/types/api'

export async function getGrossProfitReport(params: { start_date?: string; end_date?: string; group_by: GrossProfitGroupBy }): Promise<GrossProfitReport> {
  const { data } = await apiClient.get<GrossProfitReport>('/financial-reports/gross-profit', { params })
  return data
}
