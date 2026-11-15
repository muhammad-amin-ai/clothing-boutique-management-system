import { useEffect, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useParams } from 'react-router-dom'
import { createCustomer, getCustomer, getCustomers, getWalkInCustomer, updateCustomer } from '@/api/customer'
import { ApiError } from '@/api/errors'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/PageHeader'
import { usePageTitle } from '@/hooks/usePageTitle'
import type { CustomerInput } from '@/types/api'

const inputClass = 'mt-1.5 w-full rounded-md border border-line px-3 py-2 text-sm text-ink-950 outline-none focus:border-accent-600'
const canManage = (role?: string) => role === 'owner' || role === 'admin' || role === 'manager'
function message(error: unknown, fallback: string) { return error instanceof ApiError ? error.message : fallback }
const blankCustomer: CustomerInput = { name: '', phone: null, email: null, address: null, notes: null, is_active: true }

export function CustomersPage() {
  usePageTitle('Customers')
  const { customerId } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const editable = canManage(user?.role)
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [form, setForm] = useState<CustomerInput>(blankCustomer)
  const [formOpen, setFormOpen] = useState(false)
  const [walkInError, setWalkInError] = useState<string | null>(null)
  const selectedId = customerId ? Number(customerId) : undefined
  const customersQuery = useQuery({ queryKey: ['customers', search], queryFn: () => getCustomers(search ? { search } : {}) })
  const detailQuery = useQuery({ queryKey: ['customer', selectedId], queryFn: () => getCustomer(selectedId as number), enabled: Boolean(selectedId) })

  useEffect(() => {
    if (detailQuery.data) setForm({ name: detailQuery.data.name, phone: detailQuery.data.phone, email: detailQuery.data.email, address: detailQuery.data.address, notes: detailQuery.data.notes, is_active: detailQuery.data.is_active })
  }, [detailQuery.data])

  const createMutation = useMutation({
    mutationFn: () => createCustomer(form),
    onSuccess: (customer) => { void queryClient.invalidateQueries({ queryKey: ['customers'] }); setForm(blankCustomer); setFormOpen(false); navigate(`/customers/${customer.id}`) },
  })
  const updateMutation = useMutation({
    mutationFn: () => updateCustomer(selectedId as number, form),
    onSuccess: () => { void queryClient.invalidateQueries({ queryKey: ['customers'] }); void queryClient.invalidateQueries({ queryKey: ['customer', selectedId] }) },
  })

  function submit(event: FormEvent) { event.preventDefault(); selectedId ? updateMutation.mutate() : createMutation.mutate() }
  async function openWalkIn() {
    setWalkInError(null)
    try {
      const customer = await getWalkInCustomer()
      navigate(`/customers/${customer.id}`)
    } catch (error) {
      setWalkInError(message(error, 'The walk-in customer could not be loaded.'))
    }
  }
  const mutationError = createMutation.error ?? updateMutation.error

  return (
    <>
      <PageHeader title="Customers" description="Manage customer profiles and review customer-linked sales and future invoice history." />
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(360px,0.8fr)]">
        <section className="rounded-lg border border-line bg-white p-5">
          <div className="flex flex-wrap items-end justify-between gap-3"><div><h2 className="font-semibold text-ink-950">Customer list</h2><p className="mt-1 text-sm text-muted">Search by name, phone, or email.</p></div><span className="text-sm text-muted">{customersQuery.data?.total ?? 0} customers</span></div>
          <div className="mt-4 flex flex-wrap gap-2"><input aria-label="Search customers" className={`${inputClass} mt-0 min-w-64 flex-1`} placeholder="Search customers…" value={search} onChange={(event) => setSearch(event.target.value)} /><button type="button" onClick={() => void openWalkIn()} className="rounded-md border border-accent-600 px-3 py-2 text-sm font-semibold text-accent-600">Walk-in customer</button>{editable && <button type="button" onClick={() => { navigate('/customers'); setForm(blankCustomer); setFormOpen(true) }} className="rounded-md bg-accent-600 px-3 py-2 text-sm font-semibold text-white">Add customer</button>}</div>
          {walkInError && <p role="alert" className="mt-3 text-sm text-bad">{walkInError}</p>}
          {customersQuery.error && <p role="alert" className="mt-4 text-sm text-bad">{message(customersQuery.error, 'Customers could not be loaded.')}</p>}
          {customersQuery.isLoading && <p className="mt-5 text-sm text-muted">Loading customers…</p>}
          <div className="mt-4 divide-y divide-line">{(customersQuery.data?.items ?? []).map((customer) => <button type="button" key={customer.id} onClick={() => { navigate(`/customers/${customer.id}`); setFormOpen(false) }} className={`block w-full py-4 text-left ${selectedId === customer.id ? 'rounded-md bg-accent-50 px-3' : ''}`}><div className="flex items-center justify-between gap-3"><span className="font-semibold text-ink-950">{customer.name}</span><span className="text-xs text-muted">{customer.is_walk_in ? 'Walk-in' : customer.is_active ? 'Active' : 'Inactive'}</span></div><p className="mt-1 text-sm text-muted">{customer.phone || customer.email || 'No contact details recorded'}</p></button>)}</div>
          {!customersQuery.isLoading && customersQuery.data?.items.length === 0 && <p className="mt-5 rounded-md border border-dashed border-line p-6 text-center text-sm text-muted">No customers match this search.</p>}
        </section>

        <section className="rounded-lg border border-line bg-white p-5">
          {formOpen || selectedId ? <><div className="flex items-start justify-between gap-3"><div><h2 className="font-semibold text-ink-950">{selectedId ? 'Customer detail' : 'New customer'}</h2><p className="mt-1 text-sm text-muted">Customer details are ready for sales and future invoice history.</p></div>{selectedId && <button type="button" onClick={() => navigate('/customers')} className="text-sm text-accent-700">Back to list</button>}</div>{detailQuery.error && <p role="alert" className="mt-4 text-sm text-bad">{message(detailQuery.error, 'Customer could not be loaded.')}</p>}<form onSubmit={submit} className="mt-5 space-y-3"> <label className="block text-sm font-medium">Name<input required minLength={2} className={inputClass} value={form.name} disabled={Boolean(selectedId && detailQuery.data?.is_walk_in)} onChange={(event) => setForm({ ...form, name: event.target.value })} /></label><label className="block text-sm font-medium">Phone<input className={inputClass} value={form.phone ?? ''} onChange={(event) => setForm({ ...form, phone: event.target.value || null })} /></label><label className="block text-sm font-medium">Email<input type="email" className={inputClass} value={form.email ?? ''} onChange={(event) => setForm({ ...form, email: event.target.value || null })} /></label><label className="block text-sm font-medium">Address<textarea rows={2} className={inputClass} value={form.address ?? ''} onChange={(event) => setForm({ ...form, address: event.target.value || null })} /></label><label className="block text-sm font-medium">Notes<textarea rows={2} className={inputClass} value={form.notes ?? ''} onChange={(event) => setForm({ ...form, notes: event.target.value || null })} /></label>{selectedId && !detailQuery.data?.is_walk_in && <label className="flex items-center gap-2 text-sm font-medium"><input type="checkbox" checked={form.is_active} onChange={(event) => setForm({ ...form, is_active: event.target.checked })} /> Active customer</label>}{mutationError && <p role="alert" className="text-sm text-bad">{message(mutationError, 'Customer could not be saved.')}</p>} {editable && <button disabled={createMutation.isPending || updateMutation.isPending || Boolean(selectedId && detailQuery.data?.is_walk_in)} className="rounded-md bg-accent-600 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">{createMutation.isPending || updateMutation.isPending ? 'Saving…' : selectedId ? 'Save changes' : 'Create customer'}</button>}</form>{selectedId && detailQuery.data && <div className="mt-6 grid gap-3 sm:grid-cols-3"><div className="rounded-md border border-line p-3"><p className="text-xs uppercase text-muted">Sales history</p><p className="mt-1 font-semibold">{detailQuery.data.history.sales.length} records</p></div><div className="rounded-md border border-line p-3"><p className="text-xs uppercase text-muted">Invoice history</p><p className="mt-1 font-semibold">{detailQuery.data.history.invoices.length} records</p></div><div className="rounded-md border border-line p-3"><p className="text-xs uppercase text-muted">Purchase history</p><p className="mt-1 font-semibold">{detailQuery.data.history.purchases.length} records</p></div></div>}</> : <div className="rounded-md border border-dashed border-line p-8 text-center"><h2 className="font-semibold text-ink-950">Select a customer</h2><p className="mt-2 text-sm text-muted">Choose a customer from the list or create a new profile.</p></div>}
        </section>
      </div>
    </>
  )
}
