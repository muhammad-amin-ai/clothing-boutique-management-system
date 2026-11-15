import { apiClient } from '@/api/client'
import type { Customer, CustomerDetail, CustomerInput, CustomerListResponse } from '@/types/api'

export async function getCustomers(params: { search?: string; include_inactive?: boolean; limit?: number; offset?: number } = {}): Promise<CustomerListResponse> {
  const { data } = await apiClient.get<CustomerListResponse>('/customers', { params })
  return data
}

export async function getCustomer(id: number): Promise<CustomerDetail> {
  const { data } = await apiClient.get<CustomerDetail>(`/customers/${id}`)
  return data
}

export async function getWalkInCustomer(): Promise<CustomerDetail> {
  const { data } = await apiClient.get<CustomerDetail>('/customers/walk-in')
  return data
}

export async function createCustomer(payload: CustomerInput): Promise<Customer> {
  const { data } = await apiClient.post<Customer>('/customers', payload)
  return data
}

export async function updateCustomer(id: number, payload: CustomerInput): Promise<Customer> {
  const { data } = await apiClient.put<Customer>(`/customers/${id}`, payload)
  return data
}
