import { apiClient } from '@/api/client'
import type { ReportName, ReportPage, ReportPreset, ReportsOverview } from '@/types/reports'

export interface ReportParams { preset: ReportPreset; start_date?: string; end_date?: string }

function paramsFor(request: ReportParams) {
  return { preset: request.preset, ...(request.preset === 'custom' ? { start_date: request.start_date, end_date: request.end_date } : {}) }
}

export async function getReportsOverview(request: ReportParams): Promise<ReportsOverview> {
  const response = await apiClient.get<ReportsOverview>('/reports/overview', { params: paramsFor(request) })
  return response.data
}

export async function getReportPage(report: ReportName, request: ReportParams & { limit: number; offset: number }): Promise<ReportPage> {
  const response = await apiClient.get<ReportPage>(`/reports/${report}`, { params: { ...paramsFor(request), limit: request.limit, offset: request.offset } })
  return response.data
}
