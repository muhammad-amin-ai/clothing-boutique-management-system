import { useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { getReportPage, getReportsOverview } from '@/api/reports'
import { ApiError } from '@/api/errors'
import { PageHeader } from '@/components/PageHeader'
import { usePageTitle } from '@/hooks/usePageTitle'
import type { ReportName, ReportPreset } from '@/types/reports'

const inputClass = 'mt-1.5 w-full rounded-md border border-line bg-white px-3 py-2 text-sm text-ink-950 outline-none focus:border-accent-600'
const reportLabels: Record<ReportName, string> = {
  sales: 'Sales', purchases: 'Purchases', inventory: 'Inventory', 'stock-movements': 'Stock movements', 'women-inventory': "Women's inventory", 'men-inventory': "Men's inventory", customers: 'Customers', suppliers: 'Suppliers', invoices: 'Invoices', payments: 'Payments',
}
const reportColumns: Record<ReportName, { key: string; label: string }[]> = {
  sales: [{ key: 'sale_date', label: 'Date' }, { key: 'sale_number', label: 'Sale' }, { key: 'customer_name', label: 'Customer' }, { key: 'total_amount', label: 'Revenue' }, { key: 'status', label: 'Status' }],
  purchases: [{ key: 'purchase_date', label: 'Date' }, { key: 'purchase_number', label: 'Purchase' }, { key: 'supplier_name', label: 'Supplier' }, { key: 'total_amount', label: 'Total' }, { key: 'status', label: 'Status' }],
  inventory: [{ key: 'product_name', label: 'Product' }, { key: 'department_name', label: 'Department' }, { key: 'sku', label: 'SKU' }, { key: 'current_stock', label: 'Units' }, { key: 'average_cost', label: 'WAC' }, { key: 'inventory_value', label: 'Value' }],
  'women-inventory': [{ key: 'product_name', label: 'Product' }, { key: 'category_name', label: 'Category' }, { key: 'sku', label: 'SKU' }, { key: 'current_stock', label: 'Units' }, { key: 'average_cost', label: 'WAC' }, { key: 'inventory_value', label: 'Value' }],
  'men-inventory': [{ key: 'product_name', label: 'Product' }, { key: 'category_name', label: 'Category' }, { key: 'sku', label: 'SKU' }, { key: 'current_stock', label: 'Units' }, { key: 'average_cost', label: 'WAC' }, { key: 'inventory_value', label: 'Value' }],
  'stock-movements': [{ key: 'created_at', label: 'Date' }, { key: 'movement_type', label: 'Movement' }, { key: 'product_name', label: 'Product' }, { key: 'sku', label: 'SKU' }, { key: 'quantity', label: 'Units' }, { key: 'unit_cost', label: 'Cost' }],
  customers: [{ key: 'created_at', label: 'Created' }, { key: 'name', label: 'Customer' }, { key: 'phone', label: 'Phone' }, { key: 'email', label: 'Email' }, { key: 'is_active', label: 'Active' }],
  suppliers: [{ key: 'created_at', label: 'Created' }, { key: 'name', label: 'Supplier' }, { key: 'contact_person', label: 'Contact' }, { key: 'phone', label: 'Phone' }, { key: 'is_active', label: 'Active' }],
  invoices: [{ key: 'invoice_date', label: 'Date' }, { key: 'invoice_number', label: 'Invoice' }, { key: 'customer_name', label: 'Customer' }, { key: 'total_amount', label: 'Total' }, { key: 'amount_paid', label: 'Paid' }, { key: 'remaining_amount', label: 'Remaining' }, { key: 'payment_status', label: 'Payment' }],
  payments: [{ key: 'payment_date', label: 'Date' }, { key: 'invoice_number', label: 'Invoice' }, { key: 'payment_method', label: 'Method' }, { key: 'amount', label: 'Amount' }, { key: 'is_reversal', label: 'Reversal' }],
}

export function ReportsPage() {
  usePageTitle('Reports & analytics')
  const today = new Date().toISOString().slice(0, 10)
  const [preset, setPreset] = useState<ReportPreset>('this_month')
  const [startDate, setStartDate] = useState(today)
  const [endDate, setEndDate] = useState(today)
  const [report, setReport] = useState<ReportName>('sales')
  const [offset, setOffset] = useState(0)
  const params = { preset, start_date: startDate, end_date: endDate }
  const overviewQuery = useQuery({ queryKey: ['reports-overview', params], queryFn: () => getReportsOverview(params), enabled: preset !== 'custom' || Boolean(startDate && endDate) })
  const pageQuery = useQuery({ queryKey: ['report-page', report, params, offset], queryFn: () => getReportPage(report, { ...params, limit: 10, offset }), enabled: preset !== 'custom' || Boolean(startDate && endDate) })
  const summary = overviewQuery.data?.summary
  const columns = reportColumns[report]
  const maxTrend = Math.max(...(overviewQuery.data?.trends ?? []).map((item) => Number(item.sales_revenue) + Number(item.cogs)), 1)
  const setPresetAndReset = (next: ReportPreset) => { setPreset(next); setOffset(0) }
  const errorMessage = (error: unknown) => error instanceof ApiError ? error.message : 'Report data could not be loaded.'

  return (
    <>
      <PageHeader title="Reports & analytics" description="A decision-ready view of sales, purchasing, inventory, customers, suppliers, invoices, payments, revenue, COGS, and gross profit." />
      <div className="space-y-6">
        <section className="flex flex-wrap items-end gap-3 rounded-lg border border-line bg-white p-4">
          <div className="flex flex-wrap gap-2" role="group" aria-label="Date range presets">{(['today', 'this_week', 'this_month', 'custom'] as ReportPreset[]).map((item) => <button key={item} onClick={() => setPresetAndReset(item)} className={`rounded-md px-3 py-2 text-sm font-semibold ${preset === item ? 'bg-accent-600 text-white' : 'border border-line text-muted hover:bg-paper'}`}>{item === 'today' ? 'Today' : item === 'this_week' ? 'This week' : item === 'this_month' ? 'This month' : 'Custom range'}</button>)}</div>
          {preset === 'custom' && <><label className="text-sm font-medium">From<input aria-label="Report start date" type="date" className={inputClass} value={startDate} onChange={(event) => { setStartDate(event.target.value); setOffset(0) }} /></label><label className="text-sm font-medium">To<input aria-label="Report end date" type="date" className={inputClass} value={endDate} onChange={(event) => { setEndDate(event.target.value); setOffset(0) }} /></label></>}
          {overviewQuery.data && <p className="ml-auto text-xs text-muted">Showing {overviewQuery.data.date_range.start_date} to {overviewQuery.data.date_range.end_date}</p>}
        </section>
        {(overviewQuery.error || pageQuery.error) && <p role="alert" className="rounded-lg border border-bad bg-bad-bg px-4 py-3 text-sm text-bad">{errorMessage(overviewQuery.error ?? pageQuery.error)}</p>}
        {overviewQuery.isLoading && <p className="text-sm text-muted">Loading report summary…</p>}
        {summary && <>
          <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><Metric label="Sales revenue" value={summary.sales_revenue} /><Metric label="COGS" value={summary.cogs} /><Metric label="Gross profit" value={summary.gross_profit} tone="positive" /><Metric label="Gross margin" value={`${summary.gross_margin_percent}%`} tone="positive" /></section>
          <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><Metric label="Purchases" value={`${summary.purchases_count} · ${summary.purchases_total}`} /><Metric label="Payments received" value={`${summary.payments_count} · ${summary.payments_total}`} /><Metric label="Outstanding invoices" value={summary.outstanding_invoices} tone={summary.outstanding_invoices ? 'warning' : 'normal'} /><Metric label="Inventory units" value={`${summary.inventory_units} · ${summary.inventory_variants} variants`} /></section>
          <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]"><TrendChart trends={overviewQuery.data?.trends ?? []} maxValue={maxTrend} /><DepartmentCard rows={overviewQuery.data?.inventory_by_department ?? []} /></div>
        </>}
        <section className="rounded-lg border border-line bg-white p-5"><div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="font-semibold text-ink-950">Detailed reports</h2><p className="mt-1 text-sm text-muted">Paginated database-backed rows for operational follow-up.</p></div><select aria-label="Report category" className="rounded-md border border-line px-3 py-2 text-sm" value={report} onChange={(event) => { setReport(event.target.value as ReportName); setOffset(0) }}>{Object.entries(reportLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></div><ReportTable report={report} columns={columns} items={pageQuery.data?.items ?? []} loading={pageQuery.isLoading} /></section>
        {pageQuery.data && <div className="flex items-center justify-between text-sm text-muted"><span>Showing {pageQuery.data.total === 0 ? 0 : offset + 1}–{Math.min(offset + 10, pageQuery.data.total)} of {pageQuery.data.total}</span><div className="flex gap-2"><button className="rounded-md border border-line px-3 py-2 disabled:opacity-40" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - 10))}>Previous</button><button className="rounded-md border border-line px-3 py-2 disabled:opacity-40" disabled={offset + 10 >= pageQuery.data.total} onClick={() => setOffset(offset + 10)}>Next</button></div></div>}
      </div>
    </>
  )
}

function Metric({ label, value, tone = 'normal' }: { label: string; value: string | number; tone?: 'normal' | 'positive' | 'warning' }) { return <div className="rounded-lg border border-line bg-white p-4"><p className="text-xs font-semibold uppercase tracking-wide text-muted">{label}</p><p className={`mt-2 text-xl font-semibold ${tone === 'positive' ? 'text-ok' : tone === 'warning' ? 'text-accent-700' : 'text-ink-950'}`}>{value}</p></div> }

function TrendChart({ trends, maxValue }: { trends: { period: string; sales_revenue: string; cogs: string; gross_profit: string }[]; maxValue: number }) { return <section className="rounded-lg border border-line bg-white p-5"><div className="flex items-start justify-between"><div><h2 className="font-semibold text-ink-950">Revenue, COGS & profit trend</h2><p className="mt-1 text-sm text-muted">Use this trend to see whether sales growth is converting into gross profit.</p></div><div className="flex gap-3 text-xs text-muted"><span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-accent-600" />Revenue</span><span><i className="mr-1 inline-block h-2 w-2 rounded-full bg-ink-800" />COGS</span></div></div><div className="mt-6 flex h-48 items-end gap-2 overflow-x-auto border-b border-line pb-1">{trends.length === 0 && <p className="w-full self-center text-center text-sm text-muted">No posted sales in this range.</p>}{trends.map((trend) => { const revenueHeight = Math.max(4, Number(trend.sales_revenue) / maxValue * 100); const cogsHeight = Math.max(4, Number(trend.cogs) / maxValue * 100); return <div key={trend.period} className="flex min-w-12 flex-1 items-end justify-center gap-1" title={`${trend.period}: revenue ${trend.sales_revenue}, COGS ${trend.cogs}, profit ${trend.gross_profit}`}><span className="w-3 rounded-t bg-accent-600" style={{ height: `${revenueHeight}%` }} /><span className="w-3 rounded-t bg-ink-800" style={{ height: `${cogsHeight}%` }} /></div> })}</div><div className="mt-2 flex gap-2 overflow-x-auto">{trends.map((trend) => <span key={trend.period} className="min-w-12 flex-1 text-center text-[10px] text-muted">{trend.period.slice(5)}</span>)}</div></section> }

function DepartmentCard({ rows }: { rows: { department: string; variants: number; units: number; low_stock_variants: number; out_of_stock_variants: number }[] }) { return <section className="rounded-lg border border-line bg-white p-5"><h2 className="font-semibold text-ink-950">Inventory by department</h2><p className="mt-1 text-sm text-muted">Spot availability and replenishment risk by Women's and Men's inventory.</p><div className="mt-5 space-y-3">{rows.map((row) => <div key={row.department} className="rounded-md border border-line p-3"><div className="flex items-center justify-between"><span className="font-semibold text-ink-950">{row.department}</span><span className="text-sm text-muted">{row.units} units</span></div><div className="mt-2 flex gap-3 text-xs text-muted"><span>{row.variants} variants</span><span className="text-accent-700">{row.low_stock_variants} low stock</span><span className="text-bad">{row.out_of_stock_variants} out</span></div></div>)}</div></section> }

function ReportTable({ report, columns, items, loading }: { report: ReportName; columns: { key: string; label: string }[]; items: Record<string, unknown>[]; loading: boolean }) { const empty = useMemo(() => !loading && items.length === 0, [items.length, loading]); return <div className="mt-5 overflow-x-auto rounded-md border border-line">{loading ? <p className="p-6 text-sm text-muted">Loading {reportLabels[report].toLowerCase()}…</p> : empty ? <p className="p-6 text-sm text-muted">No records in this date range.</p> : <table className="w-full min-w-[760px] text-left text-sm"><thead className="border-b border-line bg-paper text-xs uppercase tracking-wide text-muted"><tr>{columns.map((column) => <th key={column.key} className="p-3">{column.label}</th>)}</tr></thead><tbody>{items.map((item, index) => <tr key={String(item.id ?? index)} className="border-b border-line/70 last:border-0">{columns.map((column) => <td key={column.key} className="p-3 text-ink-800">{formatCell(item[column.key])}</td>)}</tr>)}</tbody></table>}</div> }
function formatCell(value: unknown) { if (value === null || value === undefined || value === '') return '—'; if (typeof value === 'boolean') return value ? 'Yes' : 'No'; if (typeof value === 'string' && value.includes('T')) return new Date(value).toLocaleDateString(); return String(value) }
