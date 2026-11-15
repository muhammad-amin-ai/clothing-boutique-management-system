export type ReportPreset = 'today' | 'this_week' | 'this_month' | 'custom'
export type ReportName = 'sales' | 'purchases' | 'inventory' | 'stock-movements' | 'women-inventory' | 'men-inventory' | 'customers' | 'suppliers' | 'invoices' | 'payments'

export interface ReportRange { preset: ReportPreset; start_date: string; end_date: string }
export interface ReportSummary {
  sales_count: number; sales_revenue: string; purchases_count: number; purchases_total: string
  payments_count: number; payments_total: string; invoice_count: number; outstanding_invoices: number
  customers_count: number; suppliers_count: number; inventory_variants: number; inventory_units: number
  low_stock_variants: number; out_of_stock_variants: number; cogs: string; gross_profit: string; gross_margin_percent: string
}
export interface ReportTrend { period: string; sales_revenue: string; cogs: string; gross_profit: string; purchases_total: string; payments_total: string }
export interface DepartmentInventorySummary { department: string; variants: number; units: number; low_stock_variants: number; out_of_stock_variants: number }
export interface ReportsOverview { date_range: ReportRange; summary: ReportSummary; trends: ReportTrend[]; inventory_by_department: DepartmentInventorySummary[] }
export interface ReportPage { report: ReportName; date_range: ReportRange; items: Record<string, unknown>[]; total: number; limit: number; offset: number }
