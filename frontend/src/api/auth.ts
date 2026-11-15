import { apiClient } from '@/api/client'
import type { LoginRequest, TokenResponse, User, UserRole } from '@/types/api'

export async function setupOwner(payload: LoginRequest & { full_name: string }): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>('/auth/setup', payload)
  return data
}

export async function login(payload: LoginRequest): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>('/auth/login', payload)
  return data
}

export async function getCurrentUser(): Promise<User> {
  const { data } = await apiClient.get<User>('/auth/me')
  return data
}

export async function logout(): Promise<void> {
  await apiClient.post('/auth/logout')
}

export interface PermissionMap {
  canManageUsers: boolean
}

export function permissionsForRole(role: UserRole): PermissionMap {
  return { canManageUsers: role === 'owner' || role === 'admin' }
}
