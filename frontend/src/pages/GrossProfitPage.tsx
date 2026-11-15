import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { getGrossProfitReport } from '@/api/financial'
import { ApiError } from '@/api/errors'
import { PageHeader } from '@/components/PageHeader'
import { CoinsIcon } from '@/components/icons'
import { usePageTitle } from '@/hooks/usePageTitle'
import type { GrossProfitGroupBy } from '@/types/api'

const inputClass = 'mt-1.5 w-full rounded-md border border-line px-3 py-2 text-sm text-ink-950 outline-none focus:border-accent-600'
function message(error: unknown) { return error instanceof ApiError ? error.message : 'The gross-profit report could not be loaded.' }
function money(value: string) { return `PKR ${value}` }

export function GrossProfitPage() {
  usePageTitle('Gross profit')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [groupBy, setGroupBy] = useState<GrossProfitGroupBy>('day')
  const reportQuery = useQuery({
    queryKey: ['gross-profit', startDate, endDate, groupBy],
    queryFn: () => getGrossProfitReport({ ...(startDate ? { start_date: startDate } : {}), ...(endDate ? { end_date: endDate } : {}), group_by: groupBy }),
  })

  return <>
    <PageHeader
      title="Gross profit"
      description="Sales revenue less the actual WAC-based cost of goods sold."
      actions={
        <Link
          to="/expenses"
          className="rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 shadow-2xs flex items-center gap-1.5 transition-colors"
        >
          <CoinsIcon className="w-3.5 h-3.5 text-slate-500" />
          <span>Expenses & Net Profit</span>
        </Link>
      }
    />
    <div className="space-y-6">
      <section className="rounded-lg border border-line bg-white p-5"><div><h2 className="font-semibold text-ink-950">Report filters</h2><p className="mt-1 text-sm text-muted">Revenue and COGS come from posted sales and immutable SaleItem cost snapshots.</p></div><div className="mt-4 grid gap-4 sm:grid-cols-3"><label className="text-sm font-medium">Start date<input type="date" className={inputClass} value={startDate} onChange={(event) => setStartDate(event.target.value)} /></label><label className="text-sm font-medium">End date<input type="date" className={inputClass} value={endDate} onChange={(event) => setEndDate(event.target.value)} /></label><label className="text-sm font-medium">Group by<select className={inputClass} value={groupBy} onChange={(event) => setGroupBy(event.target.value as GrossProfitGroupBy)}><option value="day">Day</option><option value="month">Month</option></select></label></div></section>

      {reportQuery.error && <p role="alert" className="rounded-md border border-bad/30 bg-bad-bg p-4 text-sm text-bad">{message(reportQuery.error)}</p>}
      {reportQuery.isLoading && <p className="text-sm text-muted">Loading gross-profit report…</p>}
      {reportQuery.data && <>
        <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4"><div className="rounded-lg border border-line bg-white p-5"><p className="text-xs font-semibold uppercase tracking-wide text-muted">Sales revenue</p><p className="mt-2 text-2xl font-semibold text-ink-950">{money(reportQuery.data.sales_revenue)}</p><p className="mt-1 text-xs text-muted">{reportQuery.data.sales_count} posted sale(s)</p></div><div className="rounded-lg border border-line bg-white p-5"><p className="text-xs font-semibold uppercase tracking-wide text-muted">COGS</p><p className="mt-2 text-2xl font-semibold text-ink-950">{money(reportQuery.data.cogs)}</p><p className="mt-1 text-xs text-muted">{reportQuery.data.units_sold} unit(s) sold</p></div><div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-5"><p className="text-xs font-semibold uppercase tracking-wide text-emerald-800">Gross profit</p><p className="mt-2 text-2xl font-semibold text-emerald-900">{money(reportQuery.data.gross_profit)}</p><p className="mt-1 text-xs text-emerald-700">Actual gross margin {reportQuery.data.gross_margin_percent}%</p></div><div className="rounded-lg border border-line bg-white p-5"><p className="text-xs font-semibold uppercase tracking-wide text-muted">Method</p><p className="mt-2 text-lg font-semibold text-ink-950">Weighted Average Cost</p><p className="mt-1 text-xs text-muted">Immutable sale cost snapshots</p></div></section>

        <section className="rounded-lg border border-line bg-white p-5"><h2 className="font-semibold text-ink-950">{groupBy === 'day' ? 'Daily' : 'Monthly'} detail</h2>{reportQuery.data.periods.length === 0 ? <p className="mt-4 rounded-md border border-dashed border-line p-6 text-center text-sm text-muted">No posted sales match the selected dates.</p> : <div className="mt-4 overflow-x-auto rounded-md border border-line"><table className="w-full min-w-[760px] text-left text-sm"><thead className="bg-surface text-xs uppercase tracking-wide text-muted"><tr><th className="p-3">Period</th><th className="p-3">Sales</th><th className="p-3">Units</th><th className="p-3">Revenue</th><th className="p-3">COGS</th><th className="p-3">Gross profit</th><th className="p-3">Margin</th></tr></thead><tbody>{reportQuery.data.periods.map((period) => <tr key={period.period} className="border-t border-line/70"><td className="p-3 font-semibold">{period.period}</td><td className="p-3">{period.sales_count}</td><td className="p-3">{period.units_sold}</td><td className="p-3">{money(period.sales_revenue)}</td><td className="p-3">{money(period.cogs)}</td><td className="p-3 font-semibold text-emerald-700">{money(period.gross_profit)}</td><td className="p-3">{period.gross_margin_percent}%</td></tr>)}</tbody></table></div>}</section>
      </>}
    </div>
  </>
}
