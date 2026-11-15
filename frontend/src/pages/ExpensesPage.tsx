import React, { useEffect, useState } from 'react'
import { PageHeader } from '@/components/PageHeader'
import { createExpense, deleteExpense, getExpenses, getNetProfitReport } from '@/api/expenses'
import { getBusinessProfile } from '@/api/businessProfile'
import type {
  BusinessProfile,
  Expense,
  ExpenseCategory,
  ExpenseInput,
  NetProfitReport,
  PaymentMethod,
} from '@/types/api'

const CATEGORIES: { label: string; value: ExpenseCategory }[] = [
  { label: 'Shop Rent', value: 'rent' },
  { label: 'Utilities (Electricity/Gas/Water)', value: 'utilities' },
  { label: 'Staff Salaries', value: 'salaries' },
  { label: 'Shop Maintenance', value: 'maintenance' },
  { label: 'Marketing & Ads', value: 'marketing' },
  { label: 'Shopping Bags & Packaging', value: 'packaging' },
  { label: 'Tea & Refreshment', value: 'tea_refreshment' },
  { label: 'Other Miscellaneous', value: 'other' },
]

export const ExpensesPage: React.FC = () => {
  const [profile, setProfile] = useState<BusinessProfile | null>(null)
  const [expenses, setExpenses] = useState<Expense[]>([])
  const [totalAmount, setTotalAmount] = useState('0.00')
  const [netProfitReport, setNetProfitReport] = useState<NetProfitReport | null>(null)
  const [loading, setLoading] = useState(true)
  const [filterCategory, setFilterCategory] = useState<ExpenseCategory | ''>('')
  const [search, setSearch] = useState('')
  const [showModal, setShowModal] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  // Form State
  const [form, setForm] = useState<ExpenseInput>({
    expense_date: new Date().toISOString().split('T')[0],
    category: 'utilities',
    title: '',
    amount: '',
    payment_method: 'cash',
    reference: '',
    notes: '',
  })

  const loadData = async () => {
    setLoading(true)
    try {
      const [prof, expData, netReport] = await Promise.all([
        getBusinessProfile().catch(() => null),
        getExpenses({
          category: filterCategory || undefined,
          search: search || undefined,
          limit: 100,
        }),
        getNetProfitReport().catch(() => null),
      ])
      if (prof) setProfile(prof)
      setExpenses(expData.items)
      setTotalAmount(expData.total_amount)
      if (netReport) setNetProfitReport(netReport)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [filterCategory])

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    loadData()
  }

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.title.trim() || !form.amount || Number(form.amount) <= 0) {
      setError('Please provide a valid title and positive expense amount.')
      return
    }

    setSubmitting(true)
    setError(null)
    try {
      await createExpense(form)
      setShowModal(false)
      setForm({
        expense_date: new Date().toISOString().split('T')[0],
        category: 'utilities',
        title: '',
        amount: '',
        payment_method: 'cash',
        reference: '',
        notes: '',
      })
      await loadData()
    } catch (err: any) {
      setError(err?.response?.data?.error?.message || err?.message || 'Failed to save expense.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (id: number) => {
    if (!window.confirm('Are you sure you want to remove this expense entry?')) return
    try {
      await deleteExpense(id)
      await loadData()
    } catch (err: any) {
      alert(err?.response?.data?.error?.message || 'Failed to delete expense.')
    }
  }

  const currency = profile?.currency || 'PKR'

  return (
    <div className="space-y-6">
      <PageHeader
        title="Operating Expenses & Net Profit"
        description="Track boutique operating overheads, bills, salaries, and calculate true Net Profit."
        actions={
          <button
            type="button"
            onClick={() => setShowModal(true)}
            className="px-4 py-2 bg-neutral-900 hover:bg-neutral-800 text-white text-xs font-semibold rounded-lg shadow-sm transition flex items-center gap-1.5 cursor-pointer"
          >
            <span>+</span> Record Expense
          </button>
        }
      />

      {/* Financial Health Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Sales Revenue */}
        <div className="bg-white p-4 rounded-xl border border-neutral-200 shadow-xs">
          <span className="text-[11px] font-bold uppercase text-neutral-500 tracking-wider">
            Total Sales Revenue
          </span>
          <div className="text-xl font-bold text-neutral-900 mt-1">
            {currency} {Number(netProfitReport?.sales_revenue || 0).toLocaleString()}
          </div>
          <div className="text-[11px] text-neutral-500 mt-0.5">From all posted sales</div>
        </div>

        {/* COGS & Gross Profit */}
        <div className="bg-white p-4 rounded-xl border border-neutral-200 shadow-xs">
          <span className="text-[11px] font-bold uppercase text-neutral-500 tracking-wider">
            Gross Profit
          </span>
          <div className="text-xl font-bold text-neutral-900 mt-1">
            {currency} {Number(netProfitReport?.gross_profit || 0).toLocaleString()}
          </div>
          <div className="text-[11px] text-emerald-600 font-medium mt-0.5">
            Margin: {netProfitReport?.gross_margin_percent || '0.00'}%
          </div>
        </div>

        {/* Total Operating Expenses */}
        <div className="bg-white p-4 rounded-xl border border-neutral-200 shadow-xs">
          <span className="text-[11px] font-bold uppercase text-red-600 tracking-wider">
            Total Expenses
          </span>
          <div className="text-xl font-bold text-red-600 mt-1">
            {currency} {Number(totalAmount || 0).toLocaleString()}
          </div>
          <div className="text-[11px] text-neutral-500 mt-0.5">
            {expenses.length} expense voucher{expenses.length === 1 ? '' : 's'}
          </div>
        </div>

        {/* Net Profit (صافی منافع) */}
        <div className="bg-emerald-50 border border-emerald-200 p-4 rounded-xl shadow-xs">
          <span className="text-[11px] font-bold uppercase text-emerald-800 tracking-wider">
            True Net Profit (صافی منافع)
          </span>
          <div className="text-xl font-extrabold text-emerald-700 mt-1">
            {currency} {Number(netProfitReport?.net_profit || 0).toLocaleString()}
          </div>
          <div className="text-[11px] text-emerald-800 font-semibold mt-0.5">
            Net Margin: {netProfitReport?.net_margin_percent || '0.00'}%
          </div>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="bg-white p-4 rounded-xl border border-neutral-200 shadow-xs flex flex-col sm:flex-row gap-3 justify-between items-center">
        <div className="flex items-center gap-2 w-full sm:w-auto">
          <label className="text-xs font-semibold text-neutral-600">Category:</label>
          <select
            value={filterCategory}
            onChange={(e) => setFilterCategory(e.target.value as ExpenseCategory | '')}
            className="text-xs border border-neutral-300 rounded-lg px-3 py-1.5 bg-white focus:ring-1 focus:ring-neutral-900 font-medium"
          >
            <option value="">All Categories</option>
            {CATEGORIES.map((c) => (
              <option key={c.value} value={c.value}>{c.label}</option>
            ))}
          </select>
        </div>

        <form onSubmit={handleSearchSubmit} className="flex gap-2 w-full sm:w-72">
          <input
            type="text"
            placeholder="Search expense description..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full text-xs border border-neutral-300 rounded-lg px-3 py-1.5 focus:ring-1 focus:ring-neutral-900"
          />
          <button
            type="submit"
            className="px-3 py-1.5 bg-neutral-100 hover:bg-neutral-200 text-neutral-800 text-xs font-semibold rounded-lg"
          >
            Search
          </button>
        </form>
      </div>

      {/* Expenses Table */}
      <div className="bg-white rounded-xl border border-neutral-200 shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-neutral-50 text-neutral-700 font-semibold uppercase text-[10px] border-b border-neutral-200">
              <tr>
                <th className="p-3">Date</th>
                <th className="p-3">Category</th>
                <th className="p-3">Description / Title</th>
                <th className="p-3">Method</th>
                <th className="p-3">Reference</th>
                <th className="p-3 text-right">Amount</th>
                <th className="p-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-200">
              {loading ? (
                <tr>
                  <td colSpan={7} className="p-8 text-center text-neutral-400">Loading expenses...</td>
                </tr>
              ) : expenses.length === 0 ? (
                <tr>
                  <td colSpan={7} className="p-8 text-center text-neutral-400">
                    No expense records found. Click "+ Record Expense" to log overheads.
                  </td>
                </tr>
              ) : (
                expenses.map((item) => (
                  <tr key={item.id} className="hover:bg-neutral-50/50">
                    <td className="p-3 text-neutral-600 font-mono">{item.expense_date}</td>
                    <td className="p-3">
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider bg-neutral-100 text-neutral-700">
                        {item.category.replace('_', ' ')}
                      </span>
                    </td>
                    <td className="p-3 font-semibold text-neutral-900">{item.title}</td>
                    <td className="p-3 uppercase text-[10px] text-neutral-500 font-bold">
                      {item.payment_method}
                    </td>
                    <td className="p-3 text-neutral-500 font-mono text-[11px]">{item.reference || '—'}</td>
                    <td className="p-3 text-right font-bold text-neutral-900">
                      {currency} {Number(item.amount).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                    </td>
                    <td className="p-3 text-right">
                      <button
                        type="button"
                        onClick={() => handleDelete(item.id)}
                        className="text-red-600 hover:text-red-800 font-medium cursor-pointer"
                      >
                        Delete
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Record Expense Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-md w-full p-6 space-y-4">
            <div className="flex justify-between items-center border-b border-neutral-100 pb-3">
              <h3 className="font-bold text-sm text-neutral-900">Record Boutique Expense</h3>
              <button onClick={() => setShowModal(false)} className="text-neutral-400 hover:text-neutral-700">×</button>
            </div>

            {error && (
              <div className="p-2.5 bg-red-50 text-red-700 text-xs rounded-lg">{error}</div>
            )}

            <form onSubmit={handleCreate} className="space-y-3 text-xs">
              <div>
                <label className="font-semibold text-neutral-700 block mb-1">Expense Date</label>
                <input
                  type="date"
                  required
                  value={form.expense_date}
                  onChange={(e) => setForm({ ...form, expense_date: e.target.value })}
                  className="w-full px-3 py-2 border border-neutral-300 rounded-lg"
                />
              </div>

              <div>
                <label className="font-semibold text-neutral-700 block mb-1">Expense Category</label>
                <select
                  value={form.category}
                  onChange={(e) => setForm({ ...form, category: e.target.value as ExpenseCategory })}
                  className="w-full px-3 py-2 border border-neutral-300 rounded-lg bg-white"
                >
                  {CATEGORIES.map((c) => (
                    <option key={c.value} value={c.value}>{c.label}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="font-semibold text-neutral-700 block mb-1">Title / Paid To</label>
                <input
                  type="text"
                  placeholder="e.g. October Electricity Bill (IESCO)"
                  required
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  className="w-full px-3 py-2 border border-neutral-300 rounded-lg"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="font-semibold text-neutral-700 block mb-1">Amount ({currency})</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0.01"
                    placeholder="0.00"
                    required
                    value={form.amount}
                    onChange={(e) => setForm({ ...form, amount: e.target.value })}
                    className="w-full px-3 py-2 border border-neutral-300 rounded-lg font-bold"
                  />
                </div>
                <div>
                  <label className="font-semibold text-neutral-700 block mb-1">Payment Method</label>
                  <select
                    value={form.payment_method}
                    onChange={(e) => setForm({ ...form, payment_method: e.target.value as PaymentMethod })}
                    className="w-full px-3 py-2 border border-neutral-300 rounded-lg bg-white"
                  >
                    <option value="cash">Cash</option>
                    <option value="bank_transfer">Bank Transfer</option>
                    <option value="card">Card</option>
                    <option value="other">Other</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="font-semibold text-neutral-700 block mb-1">Reference / Cheque #</label>
                <input
                  type="text"
                  placeholder="e.g. CHQ-99238"
                  value={form.reference || ''}
                  onChange={(e) => setForm({ ...form, reference: e.target.value })}
                  className="w-full px-3 py-2 border border-neutral-300 rounded-lg"
                />
              </div>

              <div className="flex justify-end gap-2 pt-3 border-t border-neutral-100">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 border border-neutral-300 rounded-lg font-medium text-neutral-700 hover:bg-neutral-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="px-4 py-2 bg-neutral-900 text-white rounded-lg font-semibold hover:bg-neutral-800 disabled:opacity-50"
                >
                  {submitting ? 'Saving...' : 'Save Expense'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
