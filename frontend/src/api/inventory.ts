import { apiClient } from '@/api/client'
import type { InventoryDashboard, InventoryDetail, InventoryListResponse, StockMovement, StockMovementInput } from '@/types/api'

export async function getInventoryDashboard(): Promise<InventoryDashboard> {
  const { data } = await apiClient.get<InventoryDashboard>('/inventory/dashboard')
  return data
}

export async function getInventory(params: {
  search?: string
  department?: string
  category_id?: number
  low_stock?: boolean
  out_of_stock?: boolean
  is_active?: boolean
  limit?: number
  offset?: number
}): Promise<InventoryListResponse> {
  const { data } = await apiClient.get<InventoryListResponse>('/inventory', { params })
  return data
}

export async function getInventoryDetail(variantId: number): Promise<InventoryDetail> {
  const { data } = await apiClient.get<InventoryDetail>(`/inventory/${variantId}`)
  return data
}

export async function postStockMovement(variantId: number, payload: StockMovementInput): Promise<StockMovement> {
  const { data } = await apiClient.post<StockMovement>(`/inventory/${variantId}/movements`, payload)
  return data
}
