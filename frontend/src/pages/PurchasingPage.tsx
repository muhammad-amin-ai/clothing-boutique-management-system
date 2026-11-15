import { useMemo, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { getProducts } from '@/api/catalog'
import { ApiError } from '@/api/errors'
import { createPurchase, createSupplier, getPurchases, getSuppliers } from '@/api/purchasing'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/PageHeader'
import { usePageTitle } from '@/hooks/usePageTitle'
import type { Product, PurchaseItemInput, SupplierInput } from '@/types/api'

const inputClass = 'mt-1.5 w-full rounded-md border border-line px-3 py-2 text-sm text-ink-950 outline-none focus:border-accent-600'
const canManage = (role?: string) => role === 'owner' || role === 'admin' || role === 'manager'
function message(error: unknown, fallback: string) { return error instanceof ApiError ? error.message : fallback }

type DraftLine = PurchaseItemInput
const blankLine = (): DraftLine => ({ variant_id: 0, quantity: 1, unit_cost: '' })

export function PurchasingPage() {
  usePageTitle('Suppliers & purchases')
  const { user } = useAuth()
  const editable = canManage(user?.role)
  const queryClient = useQueryClient()
  const [supplierForm, setSupplierForm] = useState<SupplierInput>({ name: '', contact_person: null, phone: null, email: null, address: null, notes: null, is_active: true })
  const [purchaseNumber, setPurchaseNumber] = useState(`PUR-${new Date().toISOString().replace(/[-:TZ.]/g, '').slice(0, 14)}`)
  const [purchaseDate, setPurchaseDate] = useState(new Date().toISOString().slice(0, 10))
  const [supplierId, setSupplierId] = useState('')
  const [lines, setLines] = useState<DraftLine[]>([blankLine()])
  const [notes, setNotes] = useState('')
  const [historySupplier, setHistorySupplier] = useState('')

  const suppliersQuery = useQuery({ queryKey: ['suppliers'], queryFn: () => getSuppliers() })
  const productsQuery = useQuery({ queryKey: ['products-for-purchase'], queryFn: () => getProducts({ is_active: true }) })
  const purchasesQuery = useQuery({ queryKey: ['purchases', historySupplier], queryFn: () => getPurchases(historySupplier ? { supplier_id: Number(historySupplier) } : {}) })
  const variants = useMemo(() => (productsQuery.data?.items ?? []).flatMap((product: Product) => product.variants.filter((variant) => variant.is_active).map((variant) => ({ ...variant, productName: product.name }))), [productsQuery.data])

  const supplierMutation = useMutation({
    mutationFn: () => createSupplier(supplierForm),
    onSuccess: () => { void queryClient.invalidateQueries({ queryKey: ['suppliers'] }); setSupplierForm({ name: '', contact_person: null, phone: null, email: null, address: null, notes: null, is_active: true }) },
  })
  const purchaseMutation = useMutation({
    mutationFn: () => createPurchase({ supplier_id: Number(supplierId), purchase_number: purchaseNumber, purchase_date: purchaseDate, items: lines, notes: notes || null }),
    onSuccess: () => { void queryClient.invalidateQueries({ queryKey: ['purchases'] }); void queryClient.invalidateQueries({ queryKey: ['inventory'] }); void queryClient.invalidateQueries({ queryKey: ['inventory-dashboard'] }); setLines([blankLine()]); setNotes(''); setPurchaseNumber(`PUR-${Date.now()}`) },
  })

  function updateLine(index: number, field: keyof DraftLine, value: string) {
    setLines((current) => current.map((line, lineIndex) => lineIndex === index ? { ...line, [field]: field === 'variant_id' || field === 'quantity' ? Number(value) : value } : line))
  }
  function submitSupplier(event: FormEvent) { event.preventDefault(); supplierMutation.mutate() }
  function submitPurchase(event: FormEvent) { event.preventDefault(); purchaseMutation.mutate() }

  return (
    <>
      <PageHeader title="Suppliers & purchases" description="Record supplier purchases and update the correct variant stock and weighted-average cost in one transaction." />
      <div className="space-y-6">
        {suppliersQuery.error && <p role="alert" className="rounded-lg border border-line bg-bad-bg px-5 py-4 text-sm text-bad">{message(suppliersQuery.error, 'Suppliers could not be loaded.')}</p>}
        {editable && <section className="rounded-lg border border-line bg-white p-5">
          <div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="font-semibold text-ink-950">Supplier profiles</h2><p className="mt-1 text-sm text-muted">Create active suppliers for purchasing history and traceability.</p></div><span className="text-sm text-muted">{suppliersQuery.data?.length ?? 0} active</span></div>
          <form onSubmit={submitSupplier} className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <label className="text-sm font-medium">Supplier name<input required minLength={2} className={inputClass} value={supplierForm.name} onChange={(event) => setSupplierForm({ ...supplierForm, name: event.target.value })} /></label>
            <label className="text-sm font-medium">Contact person<input className={inputClass} value={supplierForm.contact_person ?? ''} onChange={(event) => setSupplierForm({ ...supplierForm, contact_person: event.target.value || null })} /></label>
            <label className="text-sm font-medium">Phone<input className={inputClass} value={supplierForm.phone ?? ''} onChange={(event) => setSupplierForm({ ...supplierForm, phone: event.target.value || null })} /></label>
            <label className="text-sm font-medium">Email<input type="email" className={inputClass} value={supplierForm.email ?? ''} onChange={(event) => setSupplierForm({ ...supplierForm, email: event.target.value || null })} /></label>
            <label className="text-sm font-medium sm:col-span-2">Address<textarea rows={2} className={inputClass} value={supplierForm.address ?? ''} onChange={(event) => setSupplierForm({ ...supplierForm, address: event.target.value || null })} /></label>
            <label className="text-sm font-medium sm:col-span-2">Notes<textarea rows={2} className={inputClass} value={supplierForm.notes ?? ''} onChange={(event) => setSupplierForm({ ...supplierForm, notes: event.target.value || null })} /></label>
            <div className="sm:col-span-2 lg:col-span-4">{supplierMutation.error && <p role="alert" className="mb-2 text-sm text-bad">{message(supplierMutation.error, 'Supplier could not be created.')}</p>}<button disabled={supplierMutation.isPending} className="rounded-md bg-accent-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">{supplierMutation.isPending ? 'Saving…' : 'Add supplier'}</button></div>
          </form>
        </section>}

        {editable && <section className="rounded-lg border border-line bg-white p-5">
          <h2 className="font-semibold text-ink-950">Post purchase</h2><p className="mt-1 text-sm text-muted">Posting creates purchase history, purchase-linked stock movements, and a WAC update for every line.</p>
          <form onSubmit={submitPurchase} className="mt-4 space-y-4">
            <div className="grid gap-3 sm:grid-cols-3"><label className="text-sm font-medium">Supplier<select required className={inputClass} value={supplierId} onChange={(event) => setSupplierId(event.target.value)}><option value="">Select supplier</option>{(suppliersQuery.data ?? []).map((supplier) => <option key={supplier.id} value={supplier.id}>{supplier.name}</option>)}</select></label><label className="text-sm font-medium">Purchase number<input required className={inputClass} value={purchaseNumber} onChange={(event) => setPurchaseNumber(event.target.value)} /></label><label className="text-sm font-medium">Purchase date<input required type="date" className={inputClass} value={purchaseDate} onChange={(event) => setPurchaseDate(event.target.value)} /></label></div>
            <div className="overflow-x-auto rounded-md border border-line"><table className="w-full min-w-[720px] text-left text-sm"><thead className="border-b border-line text-xs uppercase tracking-wide text-muted"><tr><th className="p-3">Variant</th><th className="p-3">Quantity</th><th className="p-3">Unit cost</th><th className="p-3">Line total</th><th className="p-3" /></tr></thead><tbody>{lines.map((line, index) => { const variant = variants.find((item) => item.id === line.variant_id); const total = (Number(line.quantity) * Number(line.unit_cost || 0)).toFixed(2); return <tr key={index} className="border-b border-line/70 last:border-0"><td className="p-3"><select required className={inputClass} value={line.variant_id || ''} onChange={(event) => updateLine(index, 'variant_id', event.target.value)}><option value="">Select variant</option>{variants.map((item) => <option key={item.id} value={item.id}>{item.productName} · {item.color}/{item.size} · {item.sku}</option>)}</select>{variant && <span className="mt-1 block text-xs text-muted">Current WAC: {variant.average_cost}</span>}</td><td className="p-3"><input required min="1" type="number" className={inputClass} value={line.quantity} onChange={(event) => updateLine(index, 'quantity', event.target.value)} /></td><td className="p-3"><input required min="0" step="0.01" type="number" className={inputClass} value={line.unit_cost} onChange={(event) => updateLine(index, 'unit_cost', event.target.value)} /></td><td className="p-3 font-semibold">PKR {total}</td><td className="p-3 text-right"><button type="button" disabled={lines.length === 1} onClick={() => setLines((current) => current.filter((_, lineIndex) => lineIndex !== index))} className="text-sm text-bad disabled:opacity-30">Remove</button></td></tr> })}</tbody></table></div>
            <div className="flex flex-wrap items-center justify-between gap-3"><button type="button" onClick={() => setLines((current) => [...current, blankLine()])} className="rounded-md border border-accent-600 px-3 py-2 text-sm font-semibold text-accent-600">Add line</button><div className="text-right"><p className="text-sm text-muted">Purchase total</p><p className="text-xl font-semibold text-ink-950">PKR {lines.reduce((sum, line) => sum + Number(line.quantity) * Number(line.unit_cost || 0), 0).toFixed(2)}</p></div></div>
            <label className="block text-sm font-medium">Notes<textarea rows={2} className={inputClass} value={notes} onChange={(event) => setNotes(event.target.value)} /></label>
            {purchaseMutation.error && <p role="alert" className="text-sm text-bad">{message(purchaseMutation.error, 'Purchase could not be posted.')}</p>}<button disabled={purchaseMutation.isPending || !supplierId || lines.some((line) => !line.variant_id || !line.unit_cost)} className="rounded-md bg-accent-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">{purchaseMutation.isPending ? 'Posting…' : 'Post purchase and receive stock'}</button>
          </form>
        </section>}

        <section className="rounded-lg border border-line bg-white p-5"><div className="flex flex-wrap items-end justify-between gap-3"><div><h2 className="font-semibold text-ink-950">Purchase history</h2><p className="mt-1 text-sm text-muted">Every posted purchase remains linked to its supplier, items, costs, and stock movement.</p></div><label className="min-w-56 text-sm font-medium">Supplier history<select className={inputClass} value={historySupplier} onChange={(event) => setHistorySupplier(event.target.value)}><option value="">All suppliers</option>{(suppliersQuery.data ?? []).map((supplier) => <option key={supplier.id} value={supplier.id}>{supplier.name}</option>)}</select></label></div>{purchasesQuery.error && <p role="alert" className="mt-4 text-sm text-bad">{message(purchasesQuery.error, 'Purchase history could not be loaded.')}</p>}{purchasesQuery.isLoading && <p className="mt-4 text-sm text-muted">Loading purchase history…</p>}{!purchasesQuery.isLoading && purchasesQuery.data?.items.length === 0 && <p className="mt-4 rounded-md border border-dashed border-line p-6 text-center text-sm text-muted">No purchases recorded yet.</p>}{purchasesQuery.data && purchasesQuery.data.items.length > 0 && <div className="mt-4 overflow-x-auto rounded-md border border-line"><table className="w-full min-w-[760px] text-left text-sm"><thead className="border-b border-line text-xs uppercase tracking-wide text-muted"><tr><th className="p-3">Purchase</th><th className="p-3">Supplier</th><th className="p-3">Date</th><th className="p-3">Items</th><th className="p-3">Total</th></tr></thead><tbody>{purchasesQuery.data.items.map((purchase) => <tr key={purchase.id} className="border-b border-line/70 last:border-0"><td className="p-3 font-semibold">{purchase.purchase_number}</td><td className="p-3">{purchase.supplier_name}</td><td className="p-3">{new Date(purchase.purchase_date).toLocaleDateString()}</td><td className="p-3">{purchase.items.map((item) => <div key={item.id}>{item.product_name} · {item.sku} × {item.quantity} @ PKR {item.unit_cost}</div>)}</td><td className="p-3 font-semibold">PKR {purchase.total_amount}</td></tr>)}</tbody></table></div>}</section>
      </div>
    </>
  )
}
