import { apiClient } from '@/api/client'
import type { Sale, SaleInput, SaleListResponse } from '@/types/api'

export async function getSales(params: { customer_id?: number; search?: string; limit?: number; offset?: number } = {}): Promise<SaleListResponse> {
  const { data } = await apiClient.get<SaleListResponse>('/sales', { params })
  return data
}

export async function getSale(id: number): Promise<Sale> {
  const { data } = await apiClient.get<Sale>(`/sales/${id}`)
  return data
}

export async function createSale(payload: SaleInput): Promise<Sale> {
  const { data } = await apiClient.post<Sale>('/sales', payload)
  return data
}
