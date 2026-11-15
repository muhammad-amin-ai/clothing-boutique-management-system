import { apiClient } from '@/api/client'
import type { BusinessProfile, BusinessProfileUpdate } from '@/types/api'

export async function getBusinessProfile(): Promise<BusinessProfile> {
  const { data } = await apiClient.get<BusinessProfile>('/business-profile')
  return data
}

export async function updateBusinessProfile(payload: BusinessProfileUpdate): Promise<BusinessProfile> {
  const { data } = await apiClient.put<BusinessProfile>('/business-profile', payload)
  return data
}
