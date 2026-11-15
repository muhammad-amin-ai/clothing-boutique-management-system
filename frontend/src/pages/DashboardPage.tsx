import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { getReportsOverview } from '@/api/reports'
import { useAuth } from '@/auth/AuthContext'
import {
  CatalogIcon,
  CoinsIcon,
  InventoryIcon,
  PulseIcon,
  ReceiptIcon,
  ShoppingCartIcon,
  TagIcon,
  TrendingUpIcon,
} from '@/components/icons'
import { usePageTitle } from '@/hooks/usePageTitle'
import type { ReportsOverview } from '@/types/reports'

export function DashboardPage() {
  usePageTitle('Executive Overview')
  const { user } = useAuth()
  const [data, setData] = useState<ReportsOverview | null>(null)
  const [preset, setPreset] = useState<'today' | 'this_week' | 'this_month'>('this_month')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let isMounted = true
    setLoading(true)
    getReportsOverview({ preset })
      .then((res) => {
        if (isMounted) setData(res)
      })
      .catch((err) => console.error('Error fetching overview:', err))
      .finally(() => {
        if (isMounted) setLoading(false)
      })
    return () => {
      isMounted = false
    }
  }, [preset])

  const summary = data?.summary
  const deptData = data?.inventory_by_department ?? []

  return (
    <div className="space-y-6">
      {/* Header with Title and Segmented Time Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#e8e6df] pb-4">
        <div>
          <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-[#191c1b]">
            Overview
          </h1>
          <p className="mt-1 text-xs sm:text-sm text-[#5e6662]">
            Financial performance, inventory balances, and counter operations for {user?.full_name ?? 'Boutique'}.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-md border border-[#e8e6df] bg-white p-0.5 shadow-xs text-xs">
            <button
              type="button"
              onClick={() => setPreset('today')}
              className={`rounded px-3 py-1 font-medium transition-colors ${
                preset === 'today'
                  ? 'bg-[#064e3b] text-white shadow-xs'
                  : 'text-[#5e6662] hover:text-[#191c1b] hover:bg-[#f8f7f4]'
              }`}
            >
              Today
            </button>
            <button
              type="button"
              onClick={() => setPreset('this_week')}
              className={`rounded px-3 py-1 font-medium transition-colors ${
                preset === 'this_week'
                  ? 'bg-[#064e3b] text-white shadow-xs'
                  : 'text-[#5e6662] hover:text-[#191c1b] hover:bg-[#f8f7f4]'
              }`}
            >
              7 Days
            </button>
            <button
              type="button"
              onClick={() => setPreset('this_month')}
              className={`rounded px-3 py-1 font-medium transition-colors ${
                preset === 'this_month'
                  ? 'bg-[#064e3b] text-white shadow-xs'
                  : 'text-[#5e6662] hover:text-[#191c1b] hover:bg-[#f8f7f4]'
              }`}
            >
              30 Days
            </button>
          </div>
        </div>
      </div>

      {/* Primary KPI Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Net Revenue */}
        <div className="rounded-lg border border-[#e8e6df] bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#5e6662] uppercase tracking-wider">
              Sales Revenue
            </span>
            <div className="p-1.5 rounded bg-[#ecfdf5] text-[#064e3b]">
              <ReceiptIcon className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-2.5">
            <span className="font-mono text-2xl font-bold tracking-tight text-[#191c1b]">
              PKR {loading ? '...' : parseFloat(summary?.sales_revenue ?? '0').toLocaleString(undefined, { minimumFractionDigits: 2 })}
            </span>
          </div>
          <div className="mt-2 flex items-center gap-1.5 text-xs text-[#5e6662]">
            <span className="font-semibold text-[#191c1b]">{summary?.sales_count ?? 0}</span>
            <span>orders settled</span>
          </div>
        </div>

        {/* Gross Profit */}
        <div className="rounded-lg border border-[#e8e6df] bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#5e6662] uppercase tracking-wider">
              Gross Profit (WAC)
            </span>
            <div className="p-1.5 rounded bg-[#ecfdf5] text-[#047857]">
              <TrendingUpIcon className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-2.5">
            <span className="font-mono text-2xl font-bold tracking-tight text-[#191c1b]">
              PKR {loading ? '...' : parseFloat(summary?.gross_profit ?? '0').toLocaleString(undefined, { minimumFractionDigits: 2 })}
            </span>
          </div>
          <div className="mt-2 flex items-center gap-1 text-xs text-[#5e6662]">
            <span className="font-semibold text-[#047857] bg-[#ecfdf5] border border-[#a7f3d0] px-1.5 py-0.2 rounded">
              {summary?.gross_margin_percent ?? '0.00'}%
            </span>
            <span>gross margin</span>
          </div>
        </div>

        {/* Inventory Units */}
        <div className="rounded-lg border border-[#e8e6df] bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#5e6662] uppercase tracking-wider">
              Available Inventory
            </span>
            <div className="p-1.5 rounded bg-[#fef9ed] text-[#92580a]">
              <InventoryIcon className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-2.5">
            <span className="font-mono text-2xl font-bold tracking-tight text-[#191c1b]">
              {loading ? '...' : (summary?.inventory_units ?? 0).toLocaleString()}
            </span>
            <span className="ml-1.5 text-xs text-[#5e6662] font-normal">units</span>
          </div>
          <div className="mt-2 text-xs text-[#5e6662]">
            Across <span className="font-semibold text-[#191c1b]">{summary?.inventory_variants ?? 0}</span> active variants
          </div>
        </div>

        {/* Attention Reorder Thresholds */}
        <div className="rounded-lg border border-[#e8e6df] bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-[#5e6662] uppercase tracking-wider">
              Reorder Alerts
            </span>
            <div className="p-1.5 rounded bg-[#fffbeb] text-[#b45309]">
              <PulseIcon className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-2.5">
            <span className="font-mono text-2xl font-bold tracking-tight text-[#191c1b]">
              {loading ? '...' : (summary?.low_stock_variants ?? 0) + (summary?.out_of_stock_variants ?? 0)}
            </span>
            <span className="ml-1.5 text-xs text-[#5e6662] font-normal">items alert</span>
          </div>
          <div className="mt-2 text-xs text-[#5e6662]">
            <span className="font-semibold text-[#be123c]">{summary?.out_of_stock_variants ?? 0}</span> variants at zero
          </div>
        </div>
      </div>

      {/* Operational Fast Navigation */}
      <div>
        <h2 className="text-xs font-semibold uppercase tracking-wider text-[#5e6662] mb-2.5">
          Operational Services
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          <Link
            to="/pos"
            className="rounded-lg border border-[#e8e6df] bg-white p-3.5 hover:border-[#064e3b]/50 hover:bg-[#fbfbf9] transition-all shadow-xs flex flex-col justify-between group"
          >
            <div className="w-7 h-7 rounded bg-[#ecfdf5] border border-[#a7f3d0] flex items-center justify-center text-[#064e3b] mb-2 group-hover:bg-[#064e3b] group-hover:text-white transition-colors">
              <ShoppingCartIcon className="w-4 h-4" />
            </div>
            <div>
              <div className="text-xs font-medium text-[#191c1b] group-hover:text-[#064e3b] transition-colors">Point of Sale</div>
              <div className="text-[11px] text-[#5e6662]">Counter Terminal</div>
            </div>
          </Link>

          <Link
            to="/catalog/products"
            className="rounded-lg border border-[#e8e6df] bg-white p-3.5 hover:border-[#064e3b]/50 hover:bg-[#fbfbf9] transition-all shadow-xs flex flex-col justify-between group"
          >
            <div className="w-7 h-7 rounded bg-[#ecfdf5] border border-[#a7f3d0] flex items-center justify-center text-[#064e3b] mb-2 group-hover:bg-[#064e3b] group-hover:text-white transition-colors">
              <CatalogIcon className="w-4 h-4" />
            </div>
            <div>
              <div className="text-xs font-medium text-[#191c1b] group-hover:text-[#064e3b] transition-colors">Products</div>
              <div className="text-[11px] text-[#5e6662]">Catalog Registry</div>
            </div>
          </Link>

          <Link
            to="/catalog/labels"
            className="rounded-lg border border-[#e8e6df] bg-white p-3.5 hover:border-[#064e3b]/50 hover:bg-[#fbfbf9] transition-all shadow-xs flex flex-col justify-between group"
          >
            <div className="w-7 h-7 rounded bg-[#ecfdf5] border border-[#a7f3d0] flex items-center justify-center text-[#064e3b] mb-2 group-hover:bg-[#064e3b] group-hover:text-white transition-colors">
              <TagIcon className="w-4 h-4" />
            </div>
            <div>
              <div className="text-xs font-medium text-[#191c1b] group-hover:text-[#064e3b] transition-colors">Price Tags</div>
              <div className="text-[11px] text-[#5e6662]">Barcode Labels</div>
            </div>
          </Link>

          <Link
            to="/inventory"
            className="rounded-lg border border-[#e8e6df] bg-white p-3.5 hover:border-[#064e3b]/50 hover:bg-[#fbfbf9] transition-all shadow-xs flex flex-col justify-between group"
          >
            <div className="w-7 h-7 rounded bg-[#ecfdf5] border border-[#a7f3d0] flex items-center justify-center text-[#064e3b] mb-2 group-hover:bg-[#064e3b] group-hover:text-white transition-colors">
              <InventoryIcon className="w-4 h-4" />
            </div>
            <div>
              <div className="text-xs font-medium text-[#191c1b] group-hover:text-[#064e3b] transition-colors">Stock Ledger</div>
              <div className="text-[11px] text-[#5e6662]">Balance Auditing</div>
            </div>
          </Link>

          <Link
            to="/expenses"
            className="rounded-lg border border-[#e8e6df] bg-white p-3.5 hover:border-[#064e3b]/50 hover:bg-[#fbfbf9] transition-all shadow-xs flex flex-col justify-between group"
          >
            <div className="w-7 h-7 rounded bg-[#fef9ed] border border-[#fde68a] flex items-center justify-center text-[#92580a] mb-2 group-hover:bg-[#92580a] group-hover:text-white transition-colors">
              <CoinsIcon className="w-4 h-4" />
            </div>
            <div>
              <div className="text-xs font-medium text-[#191c1b] group-hover:text-[#064e3b] transition-colors">Expenses</div>
              <div className="text-[11px] text-[#5e6662]">Operating Outflow</div>
            </div>
          </Link>

          <Link
            to="/reports"
            className="rounded-lg border border-[#e8e6df] bg-white p-3.5 hover:border-[#064e3b]/50 hover:bg-[#fbfbf9] transition-all shadow-xs flex flex-col justify-between group"
          >
            <div className="w-7 h-7 rounded bg-[#ecfdf5] border border-[#a7f3d0] flex items-center justify-center text-[#064e3b] mb-2 group-hover:bg-[#064e3b] group-hover:text-white transition-colors">
              <TrendingUpIcon className="w-4 h-4" />
            </div>
            <div>
              <div className="text-xs font-medium text-[#191c1b] group-hover:text-[#064e3b] transition-colors">Reports</div>
              <div className="text-[11px] text-[#5e6662]">Audit Analytics</div>
            </div>
          </Link>
        </div>
      </div>

      {/* Two Column Layout: Department Inventory Breakdown + System Specifications */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Department Inventory Breakdown (2 cols) */}
        <div className="lg:col-span-2 rounded-lg border border-[#e8e6df] bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-semibold text-[#191c1b]">Departmental Inventory</h3>
              <p className="text-xs text-[#5e6662]">Stock distribution across shared product architecture</p>
            </div>
            <span className="text-[11px] font-mono font-medium text-[#92580a] bg-[#fef9ed] border border-[#fde68a] px-2 py-0.5 rounded">
              LEDGER AUDITED
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {deptData.length === 0 ? (
              <div className="col-span-2 py-8 text-center text-xs text-[#8e9792] bg-[#f8f7f4] rounded border border-dashed border-[#e8e6df]">
                No active department stock records found.
              </div>
            ) : (
              deptData.map((d) => (
                <div key={d.department} className="rounded-lg border border-[#e8e6df] bg-[#fbfbfa] p-4">
                  <div className="flex items-center justify-between pb-2 border-b border-[#e8e6df]">
                    <span className="text-xs font-semibold uppercase text-[#191c1b] tracking-wider">
                      {d.department} Department
                    </span>
                    <span className="font-mono text-xs font-semibold text-[#064e3b] bg-[#ecfdf5] border border-[#a7f3d0] px-2 py-0.5 rounded">
                      {d.units} units
                    </span>
                  </div>
                  <div className="mt-3 space-y-1.5 text-xs text-[#3e4843]">
                    <div className="flex justify-between">
                      <span className="text-[#5e6662]">Registered variants:</span>
                      <span className="font-mono font-medium text-[#191c1b]">{d.variants}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[#5e6662]">Low stock count:</span>
                      <span className={`font-mono font-medium ${d.low_stock_variants > 0 ? 'text-[#b45309]' : 'text-[#191c1b]'}`}>
                        {d.low_stock_variants}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-[#5e6662]">Out of stock count:</span>
                      <span className={`font-mono font-medium ${d.out_of_stock_variants > 0 ? 'text-[#be123c]' : 'text-[#191c1b]'}`}>
                        {d.out_of_stock_variants}
                      </span>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* System & Architecture Specifications (1 col) */}
        <div className="rounded-lg border border-[#e8e6df] bg-white p-5 shadow-xs flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-sm font-semibold text-[#191c1b]">System Parameters</h3>
              <span className="h-2 w-2 rounded-full bg-[#059669]" />
            </div>
            <p className="text-xs text-[#5e6662] mb-4">
              Core platform configuration and accounting enforcement.
            </p>

            <div className="space-y-2.5 text-xs">
              <div className="flex items-center justify-between py-1.5 border-b border-[#f0eeea]">
                <span className="text-[#5e6662]">Persistence Engine</span>
                <span className="font-mono text-[#191c1b] font-medium">MySQL 8 / InnoDB</span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[#f0eeea]">
                <span className="text-[#5e6662]">Costing Policy</span>
                <span className="text-[#191c1b] font-medium">Weighted Average Cost (WAC)</span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[#f0eeea]">
                <span className="text-[#5e6662]">Standard Currency</span>
                <span className="font-mono text-[#191c1b] font-medium">PKR</span>
              </div>
              <div className="flex items-center justify-between py-1.5 border-b border-[#f0eeea]">
                <span className="text-[#5e6662]">Authorized Operator</span>
                <span className="font-mono text-[#191c1b] capitalize font-medium">{user?.role ?? 'Owner'}</span>
              </div>
            </div>
          </div>

          <div className="mt-5 pt-3 border-t border-[#f0eeea]">
            <Link
              to="/system"
              className="w-full text-center block text-xs font-medium text-[#064e3b] bg-[#f8f7f4] hover:bg-[#f2f0ea] py-2 rounded border border-[#e8e6df] transition-colors"
            >
              View System Diagnostics
            </Link>
          </div>
        </div>
      </div>
    </div>
  )
}
