import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { getCategories, getDepartments } from '@/api/catalog'
import { getInventory, getInventoryDashboard, getInventoryDetail, postStockMovement } from '@/api/inventory'
import { ApiError } from '@/api/errors'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/PageHeader'
import { usePageTitle } from '@/hooks/usePageTitle'
import type { DepartmentCode, InventoryItem, StockMovementInput, StockMovementType } from '@/types/api'

const inputClass = 'mt-1.5 w-full rounded-md border border-line px-3 py-2 text-sm text-ink-950 outline-none focus:border-accent-600'
const inboundTypes: StockMovementType[] = ['opening_stock', 'purchase', 'sale_return', 'adjustment_in']
const movementLabels: Record<StockMovementType, string> = {
  opening_stock: 'Opening stock', purchase: 'Purchase', sale: 'Sale', sale_return: 'Sale return', purchase_return: 'Purchase return', adjustment_in: 'Stock adjustment in', adjustment_out: 'Stock adjustment out',
}
const canManage = (role?: string) => role === 'owner' || role === 'admin' || role === 'manager'
function errorMessage(error: unknown, fallback: string) { return error instanceof ApiError ? error.message : fallback }

function MovementForm({ item, onDone }: { item: InventoryItem; onDone: () => void }) {
  const queryClient = useQueryClient()
  const [movementType, setMovementType] = useState<StockMovementType>('opening_stock')
  const [quantity, setQuantity] = useState('')
  const [unitCost, setUnitCost] = useState('')
  const [reference, setReference] = useState('')
  const [notes, setNotes] = useState('')
  const mutation = useMutation({
    mutationFn: (payload: StockMovementInput) => postStockMovement(item.variant_id, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['inventory'] })
      void queryClient.invalidateQueries({ queryKey: ['inventory-dashboard'] })
      void queryClient.invalidateQueries({ queryKey: ['inventory-detail', item.variant_id] })
      onDone()
    },
  })
  const requiresCost = inboundTypes.includes(movementType)
  function submit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate({ movement_type: movementType, quantity: Number(quantity), unit_cost: unitCost || null, reference_type: reference ? 'manual' : null, reference_id: reference || null, notes: notes || null })
  }
  return (
    <form onSubmit={submit} className="mt-4 rounded-md border border-line bg-paper p-4">
      <div className="flex flex-wrap items-center justify-between gap-2"><div><h3 className="font-semibold text-ink-950">Post stock movement</h3><p className="text-xs text-muted">{item.product_name} · {item.color} / {item.size} · {item.sku}</p></div><button type="button" onClick={onDone} className="text-sm text-muted hover:text-ink-950">Close</button></div>
      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">Movement type<select className={inputClass} value={movementType} onChange={(event) => setMovementType(event.target.value as StockMovementType)}>{Object.entries(movementLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">Quantity<input required min="1" step="1" type="number" className={inputClass} value={quantity} onChange={(event) => setQuantity(event.target.value)} /></label>
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">Unit cost{requiresCost ? <span className="text-bad"> *</span> : null}<input required={requiresCost} min="0" step="0.01" type="number" className={inputClass} value={unitCost} onChange={(event) => setUnitCost(event.target.value)} placeholder={requiresCost ? 'Required for inbound' : 'Optional'} /></label>
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">Reference<input maxLength={128} className={inputClass} value={reference} onChange={(event) => setReference(event.target.value)} placeholder="e.g. opening-2026" /></label>
        <label className="text-xs font-semibold uppercase tracking-wide text-muted sm:col-span-2 lg:col-span-4">Notes<textarea rows={2} maxLength={2000} className={inputClass} value={notes} onChange={(event) => setNotes(event.target.value)} /></label>
      </div>
      {mutation.error && <p role="alert" className="mt-3 text-sm text-bad">{errorMessage(mutation.error, 'Stock movement could not be posted.')}</p>}
      <button disabled={mutation.isPending} className="mt-4 rounded-md bg-accent-600 px-4 py-2 text-sm font-semibold text-white hover:bg-accent-700 disabled:opacity-60">{mutation.isPending ? 'Posting…' : 'Post movement'}</button>
    </form>
  )
}

export function InventoryPage() {
  usePageTitle('Inventory')
  const { user } = useAuth()
  const editable = canManage(user?.role)
  const queryClient = useQueryClient()
  const [department, setDepartment] = useState<DepartmentCode>('women')
  const [search, setSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState<'all' | 'low' | 'out'>('all')
  const [offset, setOffset] = useState(0)
  const [selectedVariant, setSelectedVariant] = useState<number | null>(null)
  const dashboardQuery = useQuery({ queryKey: ['inventory-dashboard'], queryFn: getInventoryDashboard })
  const departmentsQuery = useQuery({ queryKey: ['departments'], queryFn: () => getDepartments() })
  const selectedDepartment = departmentsQuery.data?.find((item) => item.code === department)
  const categoriesQuery = useQuery({ queryKey: ['categories', selectedDepartment?.id], queryFn: () => getCategories(selectedDepartment!.id), enabled: Boolean(selectedDepartment?.id) })
  const inventoryQuery = useQuery({
    queryKey: ['inventory', department, search, categoryFilter, statusFilter, offset],
    queryFn: () => getInventory({ department, search: search || undefined, category_id: categoryFilter ? Number(categoryFilter) : undefined, low_stock: statusFilter === 'low', out_of_stock: statusFilter === 'out', is_active: true, limit: 20, offset }),
  })
  const detailQuery = useQuery({ queryKey: ['inventory-detail', selectedVariant], queryFn: () => getInventoryDetail(selectedVariant!), enabled: selectedVariant !== null })
  const total = inventoryQuery.data?.total ?? 0
  const hasPrevious = offset > 0
  const hasNext = offset + 20 < total
  function changeDepartment(next: DepartmentCode) { setDepartment(next); setCategoryFilter(''); setOffset(0); setSelectedVariant(null) }
  return (
    <>
      <PageHeader title="Inventory" description="Track variant-level stock from a traceable movement ledger. Purchasing and sales post their movements through the same ledger." />
      <div className="space-y-6">
        <section className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><Metric label="Total units" value={dashboardQuery.data?.total_units ?? '—'} /><Metric label="Low stock variants" value={dashboardQuery.data?.low_stock_variants ?? '—'} tone="warning" /><Metric label="Out of stock" value={dashboardQuery.data?.out_of_stock_variants ?? '—'} tone="danger" /><Metric label="Women / Men units" value={dashboardQuery.data ? `${dashboardQuery.data.women_units} / ${dashboardQuery.data.men_units}` : '—'} /></section>
        <div className="inline-flex rounded-md border border-slate-200 bg-white p-0.5 shadow-xs">
          <button
            type="button"
            onClick={() => changeDepartment('women')}
            className={`rounded px-4 py-1.5 text-xs font-medium transition-colors ${
              department === 'women'
                ? 'bg-slate-900 text-white'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
          >
            Women's Inventory
          </button>
          <button
            type="button"
            onClick={() => changeDepartment('men')}
            className={`rounded px-4 py-1.5 text-xs font-medium transition-colors ${
              department === 'men'
                ? 'bg-slate-900 text-white'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
          >
            Men's Inventory
          </button>
        </div>
        <div key={department} className="space-y-6 tab-content-slide">
        <section className="rounded-lg border border-line bg-white p-5"><div className="flex flex-wrap items-end gap-3"><label className="min-w-56 flex-1 text-sm font-medium">Search<input className={inputClass} placeholder="Product, SKU, or barcode" value={search} onChange={(event) => { setSearch(event.target.value); setOffset(0) }} /></label><label className="min-w-48 text-sm font-medium">Category<select className={inputClass} value={categoryFilter} onChange={(event) => { setCategoryFilter(event.target.value); setOffset(0) }}><option value="">All categories</option>{(categoriesQuery.data ?? []).map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label><label className="min-w-40 text-sm font-medium">Stock status<select className={inputClass} value={statusFilter} onChange={(event) => { setStatusFilter(event.target.value as typeof statusFilter); setOffset(0) }}><option value="all">All stock</option><option value="low">Low stock</option><option value="out">Out of stock</option></select></label></div></section>
        {inventoryQuery.error && <p role="alert" className="rounded-lg border border-line bg-bad-bg px-5 py-4 text-sm text-bad">{errorMessage(inventoryQuery.error, 'Inventory could not be loaded.')}</p>}
        {inventoryQuery.isLoading && <p className="text-sm text-muted">Loading inventory…</p>}
        {!inventoryQuery.isLoading && inventoryQuery.data?.items.length === 0 && <div className="rounded-lg border border-dashed border-line bg-white p-10 text-center"><p className="font-semibold text-ink-950">No inventory variants in this view</p><p className="mt-1 text-sm text-muted">Create product variants first, then post opening stock or an adjustment.</p></div>}
        {inventoryQuery.data && inventoryQuery.data.items.length > 0 && <section className="overflow-x-auto rounded-lg border border-line bg-white"><table className="w-full min-w-[920px] text-left text-sm"><thead className="border-b border-line text-xs uppercase tracking-wide text-muted"><tr><th className="p-4">Variant</th><th className="p-4">SKU / barcode</th><th className="p-4">Stock</th><th className="p-4">WAC</th><th className="p-4">Selling</th><th className="p-4">Status</th><th className="p-4" /></tr></thead><tbody>{inventoryQuery.data.items.map((item) => <tr key={item.variant_id} className="border-b border-line/70 last:border-0"><td className="p-4"><div className="font-semibold text-ink-950">{item.product_name}</div><div className="mt-1 text-xs text-muted">{item.color} / {item.size} · {item.category_name}</div></td><td className="p-4"><div className="font-mono text-xs">{item.sku}</div><div className="mt-1 text-xs text-muted">{item.barcode ?? 'No barcode'}</div></td><td className="p-4 font-semibold">{item.current_stock}<span className="ml-1 text-xs font-normal text-muted">units</span><div className="mt-1 text-xs text-muted">Threshold: {item.low_stock_threshold}</div></td><td className="p-4">{item.average_cost}</td><td className="p-4">{item.selling_price}</td><td className="p-4"><Status item={item} /></td><td className="p-4 text-right"><button onClick={() => setSelectedVariant(selectedVariant === item.variant_id ? null : item.variant_id)} className="text-sm font-semibold text-accent-600">{selectedVariant === item.variant_id ? 'Close' : editable ? 'Manage' : 'View'}</button></td></tr>)}</tbody></table></section>}
        {inventoryQuery.data && <div className="flex items-center justify-between text-sm text-muted"><span>Showing {total === 0 ? 0 : offset + 1}–{Math.min(offset + 20, total)} of {total}</span><div className="flex gap-2"><button disabled={!hasPrevious} onClick={() => setOffset(Math.max(0, offset - 20))} className="rounded-md border border-line px-3 py-2 disabled:opacity-40">Previous</button><button disabled={!hasNext} onClick={() => setOffset(offset + 20)} className="rounded-md border border-line px-3 py-2 disabled:opacity-40">Next</button></div></div>}
        {selectedVariant !== null && detailQuery.data && <section className="rounded-lg border border-line bg-white p-5"><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="font-semibold text-ink-950">{detailQuery.data.product_name} · {detailQuery.data.color} / {detailQuery.data.size}</h2><p className="mt-1 text-sm text-muted">Current stock: {detailQuery.data.current_stock} · Weighted average cost: {detailQuery.data.average_cost}</p></div><button onClick={() => setSelectedVariant(null)} className="text-sm text-muted">Close detail</button></div>{editable && <MovementForm item={detailQuery.data} onDone={() => { setSelectedVariant(null); void queryClient.invalidateQueries({ queryKey: ['inventory'] }) }} />}<div className="mt-5"><h3 className="text-sm font-semibold text-ink-950">Movement history</h3><div className="mt-2 divide-y divide-line rounded-md border border-line">{detailQuery.data.movements.length === 0 && <p className="p-4 text-sm text-muted">No movements posted yet.</p>}{detailQuery.data.movements.map((movement) => <div key={movement.id} className="flex flex-wrap items-center justify-between gap-2 p-3 text-sm"><span className="font-medium">{movementLabels[movement.movement_type]}</span><span>{movement.quantity} units{movement.unit_cost ? ` · cost ${movement.unit_cost}` : ''}</span><span className="text-xs text-muted">{new Date(movement.created_at).toLocaleString()}</span></div>)}</div></div></section>}
        </div>
      </div>
    </>
  )
}

function Metric({ label, value, tone = 'normal' }: { label: string; value: string | number; tone?: 'normal' | 'warning' | 'danger' }) {
  return <div className="rounded-lg border border-line bg-white p-5"><p className="text-xs font-semibold uppercase tracking-wide text-muted">{label}</p><p className={`mt-3 text-2xl font-semibold ${tone === 'danger' ? 'text-bad' : tone === 'warning' ? 'text-accent-600' : 'text-ink-950'}`}>{value}</p></div>
}

function Status({ item }: { item: InventoryItem }) {
  if (item.is_out_of_stock) return <span className="rounded-full bg-bad-bg px-2.5 py-1 text-xs font-semibold text-bad">Out of stock</span>
  if (item.is_low_stock) return <span className="rounded-full bg-accent-50 px-2.5 py-1 text-xs font-semibold text-accent-700">Low stock</span>
  return <span className="rounded-full bg-ok-bg px-2.5 py-1 text-xs font-semibold text-ok">In stock</span>
}
