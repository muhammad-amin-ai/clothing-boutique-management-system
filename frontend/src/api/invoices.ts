import { apiClient } from '@/api/client'
import type { Invoice, InvoiceInput, InvoiceListResponse, Payment, PaymentInput, PaymentReversalInput } from '@/types/api'

export async function getInvoices(params: { customer_id?: number; search?: string; limit?: number; offset?: number } = {}): Promise<InvoiceListResponse> {
  const { data } = await apiClient.get<InvoiceListResponse>('/invoices', { params })
  return data
}

export async function getInvoice(id: number): Promise<Invoice> {
  const { data } = await apiClient.get<Invoice>(`/invoices/${id}`)
  return data
}

export async function createInvoice(payload: InvoiceInput): Promise<Invoice> {
  const { data } = await apiClient.post<Invoice>('/invoices', payload)
  return data
}

export async function getInvoicePayments(id: number): Promise<Payment[]> {
  const { data } = await apiClient.get<Payment[]>(`/invoices/${id}/payments`)
  return data
}

export async function createInvoicePayment(id: number, payload: PaymentInput): Promise<Invoice> {
  const { data } = await apiClient.post<Invoice>(`/invoices/${id}/payments`, payload)
  return data
}

export async function reverseInvoicePayment(id: number, paymentId: number, payload: PaymentReversalInput): Promise<Invoice> {
  const { data } = await apiClient.post<Invoice>(`/invoices/${id}/payments/${paymentId}/reverse`, payload)
  return data
}

export async function downloadInvoicePdf(id: number): Promise<Blob> {
  const { data } = await apiClient.get<Blob>(`/invoices/${id}/pdf`, { responseType: 'blob' })
  return data
}
