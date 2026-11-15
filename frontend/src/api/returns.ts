import { apiClient } from '@/api/client'
import type { SaleReturn, SaleReturnInput, SaleReturnListResponse } from '@/types/api'

export async function getSaleReturns(params: {
  sale_id?: number
  customer_id?: number
  search?: string
  limit?: number
  offset?: number
} = {}): Promise<SaleReturnListResponse> {
  const { data } = await apiClient.get<SaleReturnListResponse>('/returns', { params })
  return data
}

export async function getSaleReturn(id: number): Promise<SaleReturn> {
  const { data } = await apiClient.get<SaleReturn>(`/returns/${id}`)
  return data
}

export async function createSaleReturn(payload: SaleReturnInput): Promise<SaleReturn> {
  const { data } = await apiClient.post<SaleReturn>('/returns', payload)
  return data
}
