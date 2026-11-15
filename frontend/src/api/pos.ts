import { apiClient } from '@/api/client'
import type { POSCheckoutInput, POSCheckoutResponse } from '@/types/api'

export async function posCheckout(payload: POSCheckoutInput): Promise<POSCheckoutResponse> {
  const { data } = await apiClient.post<POSCheckoutResponse>('/pos/checkout', payload)
  return data
}
