import { apiClient } from '@/api/client'
import type {
  Expense,
  ExpenseCategory,
  ExpenseInput,
  ExpenseListResponse,
  NetProfitReport,
} from '@/types/api'

export async function getExpenses(params: {
  category?: ExpenseCategory
  start_date?: string
  end_date?: string
  search?: string
  limit?: number
  offset?: number
} = {}): Promise<ExpenseListResponse> {
  const { data } = await apiClient.get<ExpenseListResponse>('/expenses', { params })
  return data
}

export async function createExpense(payload: ExpenseInput): Promise<Expense> {
  const { data } = await apiClient.post<Expense>('/expenses', payload)
  return data
}

export async function deleteExpense(id: number): Promise<void> {
  await apiClient.delete(`/expenses/${id}`)
}

export async function getNetProfitReport(params: {
  start_date?: string
  end_date?: string
} = {}): Promise<NetProfitReport> {
  const { data } = await apiClient.get<NetProfitReport>('/expenses/net-profit-report', { params })
  return data
}
