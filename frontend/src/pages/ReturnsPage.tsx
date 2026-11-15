import React, { useEffect, useState } from 'react'
import { PageHeader } from '@/components/PageHeader'
import { createSaleReturn, getSaleReturns } from '@/api/returns'
import { getSales } from '@/api/sales'
import { getBusinessProfile } from '@/api/businessProfile'
import type {
  BusinessProfile,
  PaymentMethod,
  Sale,
  SaleReturn,
  SaleReturnItemInput,
} from '@/types/api'

export const ReturnsPage: React.FC = () => {
  const [profile, setProfile] = useState<BusinessProfile | null>(null)
  const [returns, setReturns] = useState<SaleReturn[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [showModal, setShowModal] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  // Process Return Modal State
  const [salesList, setSalesList] = useState<Sale[]>([])
  const [selectedSaleId, setSelectedSaleId] = useState<number | null>(null)
  const [reason, setReason] = useState('Size exchange: customer requested different size')
  const [refundMethod, setRefundMethod] = useState<PaymentMethod>('cash')
  const [notes, setNotes] = useState('')
  const [returnItems, setReturnItems] = useState<{
    [saleItemId: number]: { selected: boolean; quantity: number; refundAmount: string; restock: boolean }
  }>({})

  const loadData = async () => {
    setLoading(true)
    try {
      const [prof, retData] = await Promise.all([
        getBusinessProfile().catch(() => null),
        getSaleReturns({ search: search || undefined, limit: 100 }),
      ])
      if (prof) setProfile(prof)
      setReturns(retData.items)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleOpenModal = async () => {
    setError(null)
    setShowModal(true)
    try {
      const res = await getSales({ limit: 50 })
      setSalesList(res.items)
      if (res.items.length > 0) {
        selectSale(res.items[0])
      }
    } catch {
      setError('Failed to load recent sales.')
    }
  }

  const selectSale = (sale: Sale) => {
    setSelectedSaleId(sale.id)
    const initItems: typeof returnItems = {}
    for (const item of sale.items) {
      initItems[item.id] = {
        selected: false,
        quantity: 1,
        refundAmount: (Number(item.unit_price) - Number(item.discount_amount || 0)).toFixed(2),
        restock: true,
      }
    }
    setReturnItems(initItems)
  }

  const selectedSale = salesList.find((s) => s.id === selectedSaleId)

  const handleSubmitReturn = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!selectedSaleId || !selectedSale) {
      setError('Please select a sale.')
      return
    }

    const itemsToReturn: SaleReturnItemInput[] = []
    for (const saleItem of selectedSale.items) {
      const state = returnItems[saleItem.id]
      if (state && state.selected) {
        itemsToReturn.push({
          sale_item_id: saleItem.id,
          variant_id: saleItem.variant_id,
          quantity: state.quantity,
          refund_amount: state.refundAmount,
          restock: state.restock,
        })
      }
    }

    if (itemsToReturn.length === 0) {
      setError('Please select at least one item from the sale to return.')
      return
    }

    setSubmitting(true)
    setError(null)
    try {
      await createSaleReturn({
        sale_id: selectedSaleId,
        reason,
        refund_method: refundMethod,
        notes,
        items: itemsToReturn,
      })
      setShowModal(false)
      await loadData()
    } catch (err: any) {
      setError(err?.response?.data?.error?.message || err?.message || 'Failed to process return.')
    } finally {
      setSubmitting(false)
    }
  }

  const currency = profile?.currency || 'PKR'

  return (
    <div className="space-y-6">
      <PageHeader
        title="Sales Returns & Exchanges"
        description="Process customer returns, size/color exchanges, and automatic inventory restock."
        actions={
          <button
            type="button"
            onClick={handleOpenModal}
            className="px-4 py-2 bg-neutral-900 hover:bg-neutral-800 text-white text-xs font-semibold rounded-lg shadow-sm transition flex items-center gap-1.5 cursor-pointer"
          >
            <span>+</span> Process Return / Exchange
          </button>
        }
      />

      {/* Search Bar */}
      <form
        onSubmit={(e) => {
          e.preventDefault()
          loadData()
        }}
        className="flex gap-2 max-w-sm"
      >
        <input
          type="text"
          placeholder="Search return # or reason..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full text-xs border border-neutral-300 rounded-lg px-3 py-2 bg-white focus:ring-1 focus:ring-neutral-900"
        />
        <button
          type="submit"
          className="px-3.5 py-2 bg-neutral-100 hover:bg-neutral-200 text-neutral-800 text-xs font-semibold rounded-lg"
        >
          Search
        </button>
      </form>

      {/* Returns List Table */}
      <div className="bg-white rounded-xl border border-neutral-200 shadow-xs overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-neutral-50 text-neutral-700 font-semibold uppercase text-[10px] border-b border-neutral-200">
              <tr>
                <th className="p-3">Return #</th>
                <th className="p-3">Sale Ref</th>
                <th className="p-3">Customer</th>
                <th className="p-3">Reason / Exchange Note</th>
                <th className="p-3">Returned Items</th>
                <th className="p-3">Method</th>
                <th className="p-3 text-right">Refund Amount</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-neutral-200">
              {loading ? (
                <tr>
                  <td colSpan={7} className="p-8 text-center text-neutral-400">Loading returns...</td>
                </tr>
              ) : returns.length === 0 ? (
                <tr>
                  <td colSpan={7} className="p-8 text-center text-neutral-400">
                    No returns processed yet. Click "+ Process Return / Exchange" to start.
                  </td>
                </tr>
              ) : (
                returns.map((ret) => (
                  <tr key={ret.id} className="hover:bg-neutral-50/50">
                    <td className="p-3 font-mono font-bold text-neutral-900">{ret.return_number}</td>
                    <td className="p-3 font-mono text-neutral-600">{ret.sale_number}</td>
                    <td className="p-3 font-medium text-neutral-800">{ret.customer_name || 'Walk-in Customer'}</td>
                    <td className="p-3 text-neutral-700">{ret.reason}</td>
                    <td className="p-3 text-neutral-600">
                      {ret.items.map((i, idx) => (
                        <div key={idx} className="text-[11px]">
                          • {i.product_name} ({i.size}/{i.color}) x{i.quantity}
                          {i.restock && <span className="text-emerald-600 font-medium ml-1">[Restocked]</span>}
                        </div>
                      ))}
                    </td>
                    <td className="p-3 uppercase text-[10px] font-bold text-neutral-500">
                      {ret.refund_method}
                    </td>
                    <td className="p-3 text-right font-bold text-neutral-900">
                      {currency} {Number(ret.total_refund_amount).toLocaleString(undefined, { minimumFractionDigits: 2 })}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Process Return Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full p-6 space-y-4 max-h-[90vh] overflow-y-auto">
            <div className="flex justify-between items-center border-b border-neutral-100 pb-3">
              <h3 className="font-bold text-sm text-neutral-900">Process Sale Return / Exchange</h3>
              <button onClick={() => setShowModal(false)} className="text-neutral-400 hover:text-neutral-700">×</button>
            </div>

            {error && (
              <div className="p-2.5 bg-red-50 text-red-700 text-xs rounded-lg">{error}</div>
            )}

            <form onSubmit={handleSubmitReturn} className="space-y-4 text-xs">
              {/* Select Sale */}
              <div>
                <label className="font-semibold text-neutral-700 block mb-1">
                  1. Select Sale / Invoice to Return Against
                </label>
                <select
                  value={selectedSaleId || ''}
                  onChange={(e) => {
                    const s = salesList.find((item) => item.id === parseInt(e.target.value, 10))
                    if (s) selectSale(s)
                  }}
                  className="w-full px-3 py-2 border border-neutral-300 rounded-lg bg-white font-medium"
                >
                  {salesList.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.sale_number} • {s.customer_name} • {currency} {s.total_amount} ({s.sale_date.split('T')[0]})
                    </option>
                  ))}
                </select>
              </div>

              {/* Items from selected sale */}
              {selectedSale && (
                <div>
                  <label className="font-semibold text-neutral-700 block mb-1.5">
                    2. Select Item(s) Being Returned
                  </label>
                  <div className="border border-neutral-200 rounded-xl divide-y divide-neutral-200 overflow-hidden">
                    {selectedSale.items.map((saleItem) => {
                      const state = returnItems[saleItem.id] || {
                        selected: false,
                        quantity: 1,
                        refundAmount: '0.00',
                        restock: true,
                      }
                      return (
                        <div
                          key={saleItem.id}
                          className={`p-3 flex items-center justify-between gap-3 ${state.selected ? 'bg-neutral-50' : ''}`}
                        >
                          <div className="flex items-center gap-2.5">
                            <input
                              type="checkbox"
                              checked={state.selected}
                              onChange={(e) =>
                                setReturnItems({
                                  ...returnItems,
                                  [saleItem.id]: { ...state, selected: e.target.checked },
                                })
                              }
                              className="w-4 h-4 text-neutral-900 rounded-md"
                            />
                            <div>
                              <span className="font-semibold text-neutral-900">{saleItem.product_name}</span>
                              <div className="text-[11px] text-neutral-500">
                                {saleItem.size} | {saleItem.color} • Sold Qty: {saleItem.quantity} @ {currency} {saleItem.unit_price}
                              </div>
                            </div>
                          </div>

                          {state.selected && (
                            <div className="flex items-center gap-3">
                              <div>
                                <label className="text-[10px] text-neutral-500 block">Return Qty</label>
                                <input
                                  type="number"
                                  min="1"
                                  max={saleItem.quantity}
                                  value={state.quantity}
                                  onChange={(e) => {
                                    const qty = parseInt(e.target.value, 10) || 1
                                    const ref = (Number(saleItem.unit_price) * qty).toFixed(2)
                                    setReturnItems({
                                      ...returnItems,
                                      [saleItem.id]: { ...state, quantity: qty, refundAmount: ref },
                                    })
                                  }}
                                  className="w-16 px-2 py-1 border border-neutral-300 rounded-md text-center font-bold"
                                />
                              </div>

                              <div>
                                <label className="text-[10px] text-neutral-500 block">Refund ({currency})</label>
                                <input
                                  type="number"
                                  step="0.01"
                                  value={state.refundAmount}
                                  onChange={(e) =>
                                    setReturnItems({
                                      ...returnItems,
                                      [saleItem.id]: { ...state, refundAmount: e.target.value },
                                    })
                                  }
                                  className="w-20 px-2 py-1 border border-neutral-300 rounded-md text-right font-bold"
                                />
                              </div>

                              <label className="flex items-center gap-1.5 cursor-pointer text-[11px] font-medium text-emerald-800 mt-3">
                                <input
                                  type="checkbox"
                                  checked={state.restock}
                                  onChange={(e) =>
                                    setReturnItems({
                                      ...returnItems,
                                      [saleItem.id]: { ...state, restock: e.target.checked },
                                    })
                                  }
                                  className="w-3.5 h-3.5"
                                />
                                Restock Item
                              </label>
                            </div>
                          )}
                        </div>
                      )
                    })}
                  </div>
                </div>
              )}

              {/* Reason & Refund Method */}
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="font-semibold text-neutral-700 block mb-1">
                    3. Return Reason / Exchange Note
                  </label>
                  <select
                    value={reason}
                    onChange={(e) => setReason(e.target.value)}
                    className="w-full px-3 py-2 border border-neutral-300 rounded-lg bg-white"
                  >
                    <option value="Size exchange: customer requested different size">Size Exchange</option>
                    <option value="Color exchange: customer requested different color">Color Exchange</option>
                    <option value="Fabric defect or damage identified">Defective Item</option>
                    <option value="Customer change of mind">Customer Change of Mind</option>
                    <option value="Incorrect item billed">Incorrect Item</option>
                  </select>
                </div>

                <div>
                  <label className="font-semibold text-neutral-700 block mb-1">
                    4. Refund / Settlement Method
                  </label>
                  <select
                    value={refundMethod}
                    onChange={(e) => setRefundMethod(e.target.value as PaymentMethod)}
                    className="w-full px-3 py-2 border border-neutral-300 rounded-lg bg-white uppercase font-medium"
                  >
                    <option value="cash">Cash Refund</option>
                    <option value="card">Card Refund</option>
                    <option value="bank_transfer">Bank Transfer</option>
                    <option value="other">Store Credit / Advance</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="font-semibold text-neutral-700 block mb-1">Optional Notes</label>
                <input
                  type="text"
                  placeholder="Additional details about the return or customer exchange..."
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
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
                  {submitting ? 'Processing...' : 'Confirm Return & Restock'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
