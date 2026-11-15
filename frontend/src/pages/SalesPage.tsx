import { useMemo, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { getCustomers } from '@/api/customer'
import { ApiError } from '@/api/errors'
import { getInventory } from '@/api/inventory'
import { createSale, getSale, getSales } from '@/api/sales'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/PageHeader'
import { RotateCcwIcon, ShoppingCartIcon } from '@/components/icons'
import { usePageTitle } from '@/hooks/usePageTitle'
import type { SaleItemInput } from '@/types/api'

const inputClass = 'mt-1.5 w-full rounded-md border border-line px-3 py-2 text-sm text-ink-950 outline-none focus:border-accent-600'
const canManage = (role?: string) => role === 'owner' || role === 'admin' || role === 'manager'
function message(error: unknown, fallback: string) { return error instanceof ApiError ? error.message : fallback }

type DraftLine = SaleItemInput
const blankLine = (): DraftLine => ({ variant_id: 0, quantity: 1, unit_price: null, discount_amount: '0.00' })

export function SalesPage() {
  usePageTitle('Sales')
  const { saleId } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const editable = canManage(user?.role)
  const queryClient = useQueryClient()
  const selectedId = saleId && Number.isInteger(Number(saleId)) ? Number(saleId) : undefined
  const [customerId, setCustomerId] = useState('')
  const [saleNumber, setSaleNumber] = useState(`SAL-${new Date().toISOString().replace(/[-:TZ.]/g, '').slice(0, 14)}`)
  const [saleDate, setSaleDate] = useState(new Date().toISOString().slice(0, 10))
  const [lines, setLines] = useState<DraftLine[]>([blankLine()])
  const [notes, setNotes] = useState('')
  const [historySearch, setHistorySearch] = useState('')

  const customersQuery = useQuery({ queryKey: ['customers-for-sales'], queryFn: () => getCustomers({ limit: 200 }) })
  const inventoryQuery = useQuery({ queryKey: ['inventory-for-sales'], queryFn: () => getInventory({ is_active: true, limit: 200 }) })
  const salesQuery = useQuery({ queryKey: ['sales', historySearch], queryFn: () => getSales(historySearch ? { search: historySearch } : {}) })
  const detailQuery = useQuery({ queryKey: ['sale', selectedId], queryFn: () => getSale(selectedId as number), enabled: Boolean(selectedId) })
  const variants = inventoryQuery.data?.items ?? []

  const totals = useMemo(() => lines.reduce((result, line) => {
    const subtotal = Number(line.quantity || 0) * Number(line.unit_price || 0)
    const discount = Number(line.discount_amount || 0)
    return { subtotal: result.subtotal + subtotal, discount: result.discount + discount, total: result.total + Math.max(0, subtotal - discount) }
  }, { subtotal: 0, discount: 0, total: 0 }), [lines])

  const saleMutation = useMutation({
    mutationFn: () => createSale({ customer_id: Number(customerId), sale_number: saleNumber, sale_date: saleDate, items: lines, notes: notes || null }),
    onSuccess: (sale) => {
      void queryClient.invalidateQueries({ queryKey: ['sales'] })
      void queryClient.invalidateQueries({ queryKey: ['inventory'] })
      void queryClient.invalidateQueries({ queryKey: ['inventory-dashboard'] })
      setLines([blankLine()])
      setNotes('')
      setSaleNumber(`SAL-${Date.now()}`)
      navigate(`/sales/${sale.id}`)
    },
  })

  function updateLine(index: number, field: keyof DraftLine, value: string) {
    setLines((current) => current.map((line, lineIndex) => {
      if (lineIndex !== index) return line
      if (field === 'variant_id') {
        const variant = variants.find((item) => item.variant_id === Number(value))
        return { ...line, variant_id: Number(value), unit_price: variant?.selling_price ?? null }
      }
      if (field === 'quantity') return { ...line, quantity: Number(value) }
      return { ...line, [field]: value }
    }))
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    saleMutation.mutate()
  }

  return (
    <>
      <PageHeader
        title="Sales"
        description="Post customer or walk-in sales against exact product variants and reduce stock in one transaction."
        actions={
          <div className="flex gap-2">
            <Link
              to="/pos"
              className="rounded bg-[#064e3b] px-3.5 py-1.5 text-xs font-medium text-white hover:bg-[#043d2e] shadow-xs flex items-center gap-1.5 transition-colors"
            >
              <ShoppingCartIcon className="w-3.5 h-3.5" />
              <span>POS Terminal</span>
            </Link>
            <Link
              to="/returns"
              className="rounded border border-[#e8e6df] bg-white px-3 py-1.5 text-xs font-medium text-[#191c1b] hover:bg-[#f8f7f4] shadow-xs flex items-center gap-1.5 transition-colors"
            >
              <RotateCcwIcon className="w-3.5 h-3.5" />
              <span>Returns</span>
            </Link>
          </div>
        }
      />
      <div className="space-y-6">
        {customersQuery.error && <p role="alert" className="rounded-lg border border-line bg-bad-bg px-5 py-4 text-sm text-bad">{message(customersQuery.error, 'Customers could not be loaded.')}</p>}
        {inventoryQuery.error && <p role="alert" className="rounded-lg border border-line bg-bad-bg px-5 py-4 text-sm text-bad">{message(inventoryQuery.error, 'Inventory could not be loaded.')}</p>}

        {editable && <section className="rounded-lg border border-line bg-white p-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div><h2 className="font-semibold text-ink-950">Create sale</h2><p className="mt-1 text-sm text-muted">Stock is checked and locked on the server before the sale is committed.</p></div>
            <span className="rounded-full bg-accent-50 px-3 py-1 text-xs font-semibold text-accent-700">WAC cost is snapshotted</span>
          </div>
          <form onSubmit={submit} className="mt-4 space-y-4">
            <div className="grid gap-3 sm:grid-cols-3">
              <label className="text-sm font-medium">Customer<select required className={inputClass} value={customerId} onChange={(event) => setCustomerId(event.target.value)}><option value="">Select customer</option>{(customersQuery.data?.items ?? []).map((customer) => <option key={customer.id} value={customer.id}>{customer.name}{customer.is_walk_in ? ' (Walk-in)' : ''}</option>)}</select></label>
              <label className="text-sm font-medium">Sale number<input required className={inputClass} value={saleNumber} onChange={(event) => setSaleNumber(event.target.value)} /></label>
              <label className="text-sm font-medium">Sale date<input required type="date" className={inputClass} value={saleDate} onChange={(event) => setSaleDate(event.target.value)} /></label>
            </div>
            <div className="overflow-x-auto rounded-md border border-line"><table className="w-full min-w-[900px] text-left text-sm"><thead className="border-b border-line text-xs uppercase tracking-wide text-muted"><tr><th className="p-3">Exact variant</th><th className="p-3">Available</th><th className="p-3">Quantity</th><th className="p-3">Selling price</th><th className="p-3">Discount</th><th className="p-3">Line total</th><th className="p-3" /></tr></thead><tbody>{lines.map((line, index) => { const variant = variants.find((item) => item.variant_id === line.variant_id); const subtotal = Number(line.quantity || 0) * Number(line.unit_price || 0); const total = Math.max(0, subtotal - Number(line.discount_amount || 0)); return <tr key={index} className="border-b border-line/70 last:border-0"><td className="p-3"><select required className={inputClass} value={line.variant_id || ''} onChange={(event) => updateLine(index, 'variant_id', event.target.value)}><option value="">Select product / variant</option>{variants.map((item) => <option key={item.variant_id} value={item.variant_id}>{item.product_name} · {item.color}/{item.size} · {item.sku}</option>)}</select>{variant && <span className="mt-1 block text-xs text-muted">{variant.department_name} · {variant.color} / {variant.size} · {variant.sku}</span>}</td><td className="p-3 font-semibold">{variant?.current_stock ?? '—'}</td><td className="p-3"><input required min="1" type="number" className={inputClass} value={line.quantity} onChange={(event) => updateLine(index, 'quantity', event.target.value)} /></td><td className="p-3"><input required min="0" step="0.01" type="number" className={inputClass} value={line.unit_price ?? ''} onChange={(event) => updateLine(index, 'unit_price', event.target.value)} /></td><td className="p-3"><input min="0" step="0.01" type="number" className={inputClass} value={line.discount_amount} onChange={(event) => updateLine(index, 'discount_amount', event.target.value)} /></td><td className="p-3 font-semibold">PKR {total.toFixed(2)}</td><td className="p-3 text-right"><button type="button" disabled={lines.length === 1} onClick={() => setLines((current) => current.filter((_, lineIndex) => lineIndex !== index))} className="text-sm text-bad disabled:opacity-30">Remove</button></td></tr> })}</tbody></table></div>
            <div className="flex flex-wrap items-center justify-between gap-3"><button type="button" onClick={() => setLines((current) => [...current, blankLine()])} className="rounded-md border border-accent-600 px-3 py-2 text-sm font-semibold text-accent-600">Add line</button><div className="grid grid-cols-3 gap-5 text-right text-sm"><div><p className="text-muted">Subtotal</p><p className="font-semibold">PKR {totals.subtotal.toFixed(2)}</p></div><div><p className="text-muted">Discount</p><p className="font-semibold">PKR {totals.discount.toFixed(2)}</p></div><div><p className="text-muted">Total</p><p className="text-xl font-semibold text-ink-950">PKR {totals.total.toFixed(2)}</p></div></div></div>
            <label className="block text-sm font-medium">Notes<textarea rows={2} className={inputClass} value={notes} onChange={(event) => setNotes(event.target.value)} /></label>
            {saleMutation.error && <p role="alert" className="text-sm text-bad">{message(saleMutation.error, 'Sale could not be posted. Stock was not changed.')}</p>}
            <button disabled={saleMutation.isPending || !customerId || lines.some((line) => !line.variant_id || !line.unit_price || line.quantity < 1)} className="rounded-md bg-accent-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">{saleMutation.isPending ? 'Posting…' : 'Post sale and reduce stock'}</button>
          </form>
        </section>}

        <section className="rounded-lg border border-line bg-white p-5"><div className="flex flex-wrap items-end justify-between gap-3"><div><h2 className="font-semibold text-ink-950">Sales history</h2><p className="mt-1 text-sm text-muted">Posted sales remain linked to the customer, exact variants, stock movements, and WAC cost snapshots.</p></div><input aria-label="Search sales" className={`${inputClass} mt-0 min-w-64`} placeholder="Search sale or customer…" value={historySearch} onChange={(event) => setHistorySearch(event.target.value)} /></div>{salesQuery.error && <p role="alert" className="mt-4 text-sm text-bad">{message(salesQuery.error, 'Sales history could not be loaded.')}</p>}{salesQuery.isLoading && <p className="mt-4 text-sm text-muted">Loading sales history…</p>}{!salesQuery.isLoading && salesQuery.data?.items.length === 0 && <p className="mt-4 rounded-md border border-dashed border-line p-6 text-center text-sm text-muted">No sales recorded yet.</p>}{salesQuery.data && salesQuery.data.items.length > 0 && <div className="mt-4 overflow-x-auto rounded-md border border-line"><table className="w-full min-w-[760px] text-left text-sm"><thead className="border-b border-line text-xs uppercase tracking-wide text-muted"><tr><th className="p-3">Sale</th><th className="p-3">Customer</th><th className="p-3">Date</th><th className="p-3">Items</th><th className="p-3">Total</th></tr></thead><tbody>{salesQuery.data.items.map((sale) => <tr key={sale.id} className="cursor-pointer border-b border-line/70 last:border-0 hover:bg-accent-50" onClick={() => navigate(`/sales/${sale.id}`)}><td className="p-3 font-semibold">{sale.sale_number}</td><td className="p-3">{sale.customer_name}{sale.customer_is_walk_in ? ' · Walk-in' : ''}</td><td className="p-3">{new Date(sale.sale_date).toLocaleDateString()}</td><td className="p-3">{sale.items.length}</td><td className="p-3 font-semibold">PKR {sale.total_amount}</td></tr>)}</tbody></table></div>}</section>

        {selectedId && <section className="rounded-lg border border-line bg-white p-5">{detailQuery.isLoading && <p className="text-sm text-muted">Loading sale detail…</p>}{detailQuery.error && <p role="alert" className="text-sm text-bad">{message(detailQuery.error, 'Sale detail could not be loaded.')}</p>}{detailQuery.data && <><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="font-semibold text-ink-950">Sale {detailQuery.data.sale_number}</h2><p className="mt-1 text-sm text-muted">{detailQuery.data.customer_name}{detailQuery.data.customer_is_walk_in ? ' · Walk-in customer' : ''} · {new Date(detailQuery.data.sale_date).toLocaleDateString()}</p></div><button type="button" onClick={() => navigate('/sales')} className="text-sm text-accent-700">Close detail</button></div><div className="mt-4 overflow-x-auto rounded-md border border-line"><table className="w-full min-w-[720px] text-left text-sm"><thead className="border-b border-line text-xs uppercase tracking-wide text-muted"><tr><th className="p-3">Variant</th><th className="p-3">Quantity</th><th className="p-3">Price</th><th className="p-3">Discount</th><th className="p-3">WAC snapshot</th><th className="p-3">Total</th></tr></thead><tbody>{detailQuery.data.items.map((item) => <tr key={item.id} className="border-b border-line/70 last:border-0"><td className="p-3">{item.product_name} · {item.color}/{item.size} · {item.sku}</td><td className="p-3">{item.quantity}</td><td className="p-3">PKR {item.unit_price}</td><td className="p-3">PKR {item.discount_amount}</td><td className="p-3">PKR {item.cost_snapshot}</td><td className="p-3 font-semibold">PKR {item.line_total}</td></tr>)}</tbody></table></div><div className="mt-4 flex flex-wrap justify-end gap-6 text-sm"><span>Subtotal: <strong>PKR {detailQuery.data.subtotal}</strong></span><span>Discount: <strong>PKR {detailQuery.data.discount_total}</strong></span><span>Total: <strong>PKR {detailQuery.data.total_amount}</strong></span></div></>}</section>}
      </div>
    </>
  )
}
