import { apiClient } from '@/api/client'
import type { Purchase, PurchaseInput, PurchaseListResponse, Supplier, SupplierInput } from '@/types/api'

export async function getSuppliers(includeInactive = false): Promise<Supplier[]> {
  const { data } = await apiClient.get<Supplier[]>('/suppliers', { params: { include_inactive: includeInactive } })
  return data
}

export async function createSupplier(payload: SupplierInput): Promise<Supplier> {
  const { data } = await apiClient.post<Supplier>('/suppliers', payload)
  return data
}

export async function updateSupplier(id: number, payload: SupplierInput): Promise<Supplier> {
  const { data } = await apiClient.put<Supplier>(`/suppliers/${id}`, payload)
  return data
}

export async function getPurchases(params: { supplier_id?: number; search?: string; limit?: number; offset?: number } = {}): Promise<PurchaseListResponse> {
  const { data } = await apiClient.get<PurchaseListResponse>('/purchases', { params })
  return data
}

export async function createPurchase(payload: PurchaseInput): Promise<Purchase> {
  const { data } = await apiClient.post<Purchase>('/purchases', payload)
  return data
}
