import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useParams } from 'react-router-dom'
import { createInvoice, createInvoicePayment, downloadInvoicePdf, getInvoice, getInvoices, reverseInvoicePayment } from '@/api/invoices'
import { getSales } from '@/api/sales'
import { ApiError } from '@/api/errors'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/PageHeader'
import type { PaymentMethod } from '@/types/api'
import { usePageTitle } from '@/hooks/usePageTitle'

const inputClass = 'mt-1.5 w-full rounded-md border border-line px-3 py-2 text-sm text-ink-950 outline-none focus:border-accent-600'
const canManage = (role?: string) => role === 'owner' || role === 'admin' || role === 'manager'
function message(error: unknown, fallback: string) { return error instanceof ApiError ? error.message : fallback }
function statusClass(status: string) {
  if (status === 'paid') return 'badge-active'
  if (status === 'partially_paid') return 'badge-warning'
  return 'badge-inactive'
}

export function InvoicesPage() {
  usePageTitle('Invoices')
  const { invoiceId } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const editable = canManage(user?.role)
  const queryClient = useQueryClient()
  const selectedId = invoiceId && Number.isInteger(Number(invoiceId)) ? Number(invoiceId) : undefined
  const [search, setSearch] = useState('')
  const [saleId, setSaleId] = useState('')
  const [invoiceNumber, setInvoiceNumber] = useState(`INV-${Date.now()}`)
  const [invoiceDate, setInvoiceDate] = useState(new Date().toISOString().slice(0, 10))
  const [notes, setNotes] = useState('')
  const [paymentAmount, setPaymentAmount] = useState('')
  const [paymentDate, setPaymentDate] = useState(new Date().toISOString().slice(0, 10))
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>('cash')
  const [paymentReference, setPaymentReference] = useState('')
  const [paymentNotes, setPaymentNotes] = useState('')
  const [paymentKey, setPaymentKey] = useState(() => crypto.randomUUID())

  const invoicesQuery = useQuery({ queryKey: ['invoices', search], queryFn: () => getInvoices(search ? { search } : {}) })
  const salesQuery = useQuery({ queryKey: ['sales-for-invoices'], queryFn: () => getSales({ limit: 200 }) })
  const detailQuery = useQuery({ queryKey: ['invoice', selectedId], queryFn: () => getInvoice(selectedId as number), enabled: Boolean(selectedId) })
  const invoiceMutation = useMutation({
    mutationFn: () => createInvoice({ sale_id: Number(saleId), invoice_number: invoiceNumber, invoice_date: invoiceDate, notes: notes || null }),
    onSuccess: (invoice) => { void queryClient.invalidateQueries({ queryKey: ['invoices'] }); setSaleId(''); setNotes(''); setInvoiceNumber(`INV-${Date.now()}`); navigate(`/invoices/${invoice.id}`) },
  })
  const paymentMutation = useMutation({
    mutationFn: () => createInvoicePayment(selectedId as number, { payment_date: paymentDate, amount: paymentAmount, payment_method: paymentMethod, idempotency_key: paymentKey, reference: paymentReference || null, notes: paymentNotes || null }),
    onSuccess: () => { void queryClient.invalidateQueries({ queryKey: ['invoice', selectedId] }); void queryClient.invalidateQueries({ queryKey: ['invoices'] }); setPaymentAmount(''); setPaymentReference(''); setPaymentNotes(''); setPaymentKey(crypto.randomUUID()) },
  })
  const reversalMutation = useMutation({
    mutationFn: ({ paymentId, reason }: { paymentId: number; reason: string }) => reverseInvoicePayment(selectedId as number, paymentId, { reversal_date: new Date().toISOString().slice(0, 10), idempotency_key: crypto.randomUUID(), reason }),
    onSuccess: () => { void queryClient.invalidateQueries({ queryKey: ['invoice', selectedId] }); void queryClient.invalidateQueries({ queryKey: ['invoices'] }) },
  })

  function submitInvoice(event: FormEvent) { event.preventDefault(); invoiceMutation.mutate() }
  function submitPayment(event: FormEvent) { event.preventDefault(); paymentMutation.mutate() }
  function reversePayment(paymentId: number) {
    const reason = window.prompt('Enter the reason for reversing this payment:')
    if (reason?.trim()) reversalMutation.mutate({ paymentId, reason: reason.trim() })
  }
  async function openPdf(id: number) {
    const blob = await downloadInvoicePdf(id)
    const url = URL.createObjectURL(blob)
    window.open(url, '_blank', 'noopener,noreferrer')
    window.setTimeout(() => URL.revokeObjectURL(url), 60_000)
  }

  return <>
    <PageHeader title="Invoices & billing" description="Create invoices from posted sales, record payments, and track outstanding balances." />
    <div className="space-y-6">
      {editable && <section className="rounded-lg border border-line bg-white p-5"><div><h2 className="font-semibold text-ink-950">Create invoice from sale</h2><p className="mt-1 text-sm text-muted">Invoices remain connected to their source sale and customer.</p></div><form onSubmit={submitInvoice} className="mt-4 grid gap-4 sm:grid-cols-2"><label className="text-sm font-medium sm:col-span-2">Posted sale<select required className={inputClass} value={saleId} onChange={(event) => setSaleId(event.target.value)}><option value="">Select a sale without an invoice</option>{(salesQuery.data?.items ?? []).map((sale) => <option key={sale.id} value={sale.id}>{sale.sale_number} · {sale.customer_name} · PKR {sale.total_amount}</option>)}</select></label><label className="text-sm font-medium">Invoice number<input required className={inputClass} value={invoiceNumber} onChange={(event) => setInvoiceNumber(event.target.value)} /></label><label className="text-sm font-medium">Invoice date<input required type="date" className={inputClass} value={invoiceDate} onChange={(event) => setInvoiceDate(event.target.value)} /></label><label className="text-sm font-medium sm:col-span-2">Notes<textarea rows={2} className={inputClass} value={notes} onChange={(event) => setNotes(event.target.value)} /></label>{invoiceMutation.error && <p role="alert" className="text-sm text-bad sm:col-span-2">{message(invoiceMutation.error, 'Invoice could not be created.')}</p>}<button disabled={invoiceMutation.isPending || !saleId} className="w-fit rounded-md bg-accent-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">{invoiceMutation.isPending ? 'Creating…' : 'Create invoice'}</button></form></section>}

      <section className="rounded-lg border border-line bg-white p-5"><div className="flex flex-wrap items-end justify-between gap-3"><div><h2 className="font-semibold text-ink-950">Invoice history</h2><p className="mt-1 text-sm text-muted">Search invoices and review their payment state.</p></div><input aria-label="Search invoices" className={`${inputClass} mt-0 min-w-64`} placeholder="Search invoice, sale, or customer…" value={search} onChange={(event) => setSearch(event.target.value)} /></div>{invoicesQuery.error && <p role="alert" className="mt-4 text-sm text-bad">{message(invoicesQuery.error, 'Invoices could not be loaded.')}</p>}{invoicesQuery.isLoading && <p className="mt-4 text-sm text-muted">Loading invoices…</p>}{!invoicesQuery.isLoading && invoicesQuery.data?.items.length === 0 && <p className="mt-4 rounded-md border border-dashed border-line p-6 text-center text-sm text-muted">No invoices recorded yet.</p>}{invoicesQuery.data && invoicesQuery.data.items.length > 0 && <div className="mt-4 overflow-x-auto rounded-md border border-line"><table className="w-full min-w-[900px] text-left text-sm"><thead className="border-b border-line text-xs uppercase tracking-wide text-muted"><tr><th className="p-3">Invoice</th><th className="p-3">Sale</th><th className="p-3">Customer</th><th className="p-3">Date</th><th className="p-3">Total</th><th className="p-3">Paid</th><th className="p-3">Status</th><th className="p-3" /></tr></thead><tbody>{invoicesQuery.data.items.map((invoice) => <tr key={invoice.id} className="border-b border-line/70 last:border-0 hover:bg-accent-50"><td className="cursor-pointer p-3 font-semibold" onClick={() => navigate(`/invoices/${invoice.id}`)}>{invoice.invoice_number}</td><td className="p-3">{invoice.sale_number}</td><td className="p-3">{invoice.customer_name}{invoice.customer_is_walk_in ? ' · Walk-in' : ''}</td><td className="p-3">{new Date(invoice.invoice_date).toLocaleDateString()}</td><td className="p-3 font-semibold">PKR {invoice.total_amount}</td><td className="p-3">PKR {invoice.amount_paid}<br /><span className="text-xs text-muted">Due {invoice.remaining_amount}</span></td><td className="p-3"><span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${statusClass(invoice.payment_status)}`}>{invoice.payment_status.replace('_', ' ')}</span></td><td className="p-3 text-right"><button type="button" onClick={() => void openPdf(invoice.id)} className="text-sm font-semibold text-accent-700">Print / PDF</button></td></tr>)}</tbody></table></div>}</section>

      {selectedId && <section className="invoice-paper rounded-lg border border-line bg-white p-6 shadow-sm print:shadow-none">{detailQuery.isLoading && <p className="text-sm text-muted">Loading invoice…</p>}{detailQuery.error && <p role="alert" className="text-sm text-bad">{message(detailQuery.error, 'Invoice could not be loaded.')}</p>}{detailQuery.data && <><div className="flex flex-wrap items-start justify-between gap-4 border-b border-line pb-5"><div><p className="text-xs font-semibold uppercase tracking-[0.2em] text-accent-700">Invoice billing</p><h2 className="mt-1 text-2xl font-semibold text-ink-950">Invoice {detailQuery.data.invoice_number}</h2><p className="mt-1 text-sm text-muted">Issued {new Date(detailQuery.data.invoice_date).toLocaleDateString()} · Sale {detailQuery.data.sale_number}</p></div><div className="flex gap-2 print:hidden"><button type="button" onClick={() => void openPdf(detailQuery.data.id)} className="rounded-md bg-accent-600 px-3 py-2 text-sm font-semibold text-white">Open PDF</button><button type="button" onClick={() => window.print()} className="rounded-md border border-accent-600 px-3 py-2 text-sm font-semibold text-accent-700">Print</button></div></div><div className="grid gap-4 py-5 sm:grid-cols-3"><div><p className="text-xs font-semibold uppercase tracking-wide text-muted">Bill to</p><p className="mt-1 font-semibold text-ink-950">{detailQuery.data.customer_name}</p><p className="text-sm text-muted">{detailQuery.data.customer_is_walk_in ? 'Walk-in customer' : 'Customer account'}</p></div><div><p className="text-xs font-semibold uppercase tracking-wide text-muted">Invoice status</p><span className="mt-1 inline-block badge-active">{detailQuery.data.status}</span></div><div className="sm:text-right"><p className="text-xs font-semibold uppercase tracking-wide text-muted">Payment status</p><span className={`mt-1 inline-block rounded-full px-3 py-1 text-xs font-semibold ${statusClass(detailQuery.data.payment_status)}`}>{detailQuery.data.payment_status.replace('_', ' ')}</span></div></div><div className="grid gap-3 rounded-md bg-surface p-4 text-sm sm:grid-cols-3"><div><span className="text-muted">Total</span><strong className="ml-2">PKR {detailQuery.data.total_amount}</strong></div><div><span className="text-muted">Amount paid</span><strong className="ml-2">PKR {detailQuery.data.amount_paid}</strong></div><div><span className="text-muted">Remaining</span><strong className="ml-2">PKR {detailQuery.data.remaining_amount}</strong></div></div><div className="mt-5 overflow-x-auto rounded-md border border-line"><table className="w-full min-w-[720px] text-left text-sm"><thead className="bg-surface text-xs uppercase tracking-wide text-muted"><tr><th className="p-3">Item / Variant</th><th className="p-3">Qty</th><th className="p-3">Unit price</th><th className="p-3">Discount</th><th className="p-3">Total</th></tr></thead><tbody>{detailQuery.data.items.map((item) => <tr key={item.id} className="border-t border-line/70"><td className="p-3"><p className="font-semibold">{item.product_name}</p><p className="text-xs text-muted">{item.color} / {item.size} · {item.sku}</p></td><td className="p-3">{item.quantity}</td><td className="p-3">PKR {item.unit_price}</td><td className="p-3">PKR {item.discount_amount}</td><td className="p-3 font-semibold">PKR {item.line_total}</td></tr>)}</tbody></table></div><div className="ml-auto mt-5 max-w-xs space-y-2 text-sm"><div className="flex justify-between"><span className="text-muted">Subtotal</span><strong>PKR {detailQuery.data.subtotal}</strong></div><div className="flex justify-between"><span className="text-muted">Discount</span><strong>PKR {detailQuery.data.discount_total}</strong></div><div className="flex justify-between"><span className="text-muted">Paid</span><strong>PKR {detailQuery.data.amount_paid}</strong></div><div className="flex justify-between border-t border-line pt-2 text-lg"><span>Remaining</span><strong>PKR {detailQuery.data.remaining_amount}</strong></div></div>

        {editable && Number(detailQuery.data.remaining_amount) > 0 && <form onSubmit={submitPayment} className="mt-6 rounded-lg border border-accent-50 bg-accent-50/40 p-5"><h3 className="font-semibold text-ink-950">Record payment</h3><p className="mt-1 text-sm text-muted">The payment cannot exceed the remaining amount. Retries are protected by an idempotency key, and posted payments can be reversed with a reason.</p><div className="mt-4 grid gap-4 sm:grid-cols-2"><label className="text-sm font-medium">Amount<input required min="0.01" max={detailQuery.data.remaining_amount} step="0.01" type="number" className={inputClass} value={paymentAmount} onChange={(event) => setPaymentAmount(event.target.value)} /></label><label className="text-sm font-medium">Payment date<input required type="date" className={inputClass} value={paymentDate} onChange={(event) => setPaymentDate(event.target.value)} /></label><label className="text-sm font-medium">Payment method<select className={inputClass} value={paymentMethod} onChange={(event) => setPaymentMethod(event.target.value as PaymentMethod)}><option value="cash">Cash</option><option value="bank_transfer">Bank Transfer</option><option value="card">Card</option><option value="other">Other</option></select></label><label className="text-sm font-medium">Reference<input className={inputClass} value={paymentReference} onChange={(event) => setPaymentReference(event.target.value)} placeholder="Receipt or transaction reference" /></label><label className="text-sm font-medium sm:col-span-2">Notes<textarea rows={2} className={inputClass} value={paymentNotes} onChange={(event) => setPaymentNotes(event.target.value)} /></label>{paymentMutation.error && <p role="alert" className="text-sm text-bad sm:col-span-2">{message(paymentMutation.error, 'Payment could not be recorded.')}</p>}<button disabled={paymentMutation.isPending || !paymentAmount} className="w-fit rounded-md bg-accent-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">{paymentMutation.isPending ? 'Recording…' : 'Record payment'}</button></div></form>}

        <div className="mt-6"><h3 className="font-semibold text-ink-950">Payment history</h3>{detailQuery.data.payments.length === 0 ? <p className="mt-2 text-sm text-muted">No payments recorded.</p> : <div className="mt-3 overflow-x-auto rounded-md border border-line"><table className="w-full min-w-[650px] text-left text-sm"><thead className="bg-surface text-xs uppercase tracking-wide text-muted"><tr><th className="p-3">Date</th><th className="p-3">Amount</th><th className="p-3">Method</th><th className="p-3">Reference</th><th className="p-3">Notes</th><th className="p-3">Action</th></tr></thead><tbody>{detailQuery.data.payments.map((payment) => <tr key={payment.id} className="border-t border-line/70"><td className="p-3">{new Date(payment.payment_date).toLocaleDateString()}</td><td className="p-3 font-semibold">PKR {payment.amount}</td><td className="p-3">{payment.payment_method.replace('_', ' ')}</td><td className="p-3">{payment.reference || '—'}</td><td className="p-3">{payment.notes || '—'}</td><td className="p-3">{editable && !payment.is_reversal && payment.reversal_of_id === null ? <button type="button" onClick={() => reversePayment(payment.id)} disabled={reversalMutation.isPending} className="text-sm font-semibold text-bad disabled:opacity-60">Reverse</button> : payment.is_reversal ? <span className="text-xs text-muted">Reversal</span> : <span className="text-xs text-muted">Reversed</span>}</td></tr>)}</tbody></table></div>}</div>{detailQuery.data.notes && <p className="mt-5 text-sm text-muted">Notes: {detailQuery.data.notes}</p>}</>}</section>}
    </div>
  </>
}
