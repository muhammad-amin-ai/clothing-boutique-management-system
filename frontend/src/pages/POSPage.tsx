import React, { useEffect, useRef, useState } from 'react'
import { ThermalReceipt } from '@/components/ThermalReceipt'
import { SearchIcon, ShoppingCartIcon } from '@/components/icons'
import { getProducts } from '@/api/catalog'
import { getCustomers } from '@/api/customer'
import { getBusinessProfile } from '@/api/businessProfile'
import { posCheckout } from '@/api/pos'
import type {
  BusinessProfile,
  Customer,
  PaymentMethod,
  POSReceiptData,
  Product,
  ProductVariant,
} from '@/types/api'

interface CartItem {
  variant: ProductVariant
  product: Product
  quantity: number
  unit_price: string
  discount_amount: string
}

export const POSPage: React.FC = () => {
  const [profile, setProfile] = useState<BusinessProfile | null>(null)
  const [products, setProducts] = useState<Product[]>([])
  const [customers, setCustomers] = useState<Customer[]>([])
  const [selectedCustomerId, setSelectedCustomerId] = useState<number | null>(null)
  const [cart, setCart] = useState<CartItem[]>([])
  const [barcodeInput, setBarcodeInput] = useState('')
  const [productSearch, setProductSearch] = useState('')
  const [selectedDept, setSelectedDept] = useState<'all' | 'women' | 'men'>('all')
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>('cash')
  const [cashTendered, setCashTendered] = useState('')
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [completedReceipt, setCompletedReceipt] = useState<POSReceiptData | null>(null)

  const barcodeInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    Promise.all([
      getBusinessProfile().catch(() => null),
      getProducts({}),
      getCustomers({ limit: 100 }),
    ])
      .then(([prof, prods, custs]) => {
        if (prof) setProfile(prof)
        setProducts(prods.items)
        setCustomers(custs.items)
        const walkIn = custs.items.find((c) => c.is_walk_in)
        if (walkIn) setSelectedCustomerId(walkIn.id)
        else if (custs.items.length > 0) setSelectedCustomerId(custs.items[0].id)
      })
      .finally(() => {
        setLoading(false)
        barcodeInputRef.current?.focus()
      })
  }, [])

  // Auto-refocus scanner input
  const keepFocus = () => {
    barcodeInputRef.current?.focus()
  }

  const addToCart = (product: Product, variant: ProductVariant) => {
    setError(null)
    setCart((prev) => {
      const idx = prev.findIndex((item) => item.variant.id === variant.id)
      if (idx >= 0) {
        const next = [...prev]
        next[idx] = { ...next[idx], quantity: next[idx].quantity + 1 }
        return next
      }
      return [
        ...prev,
        {
          variant,
          product,
          quantity: 1,
          unit_price: variant.selling_price,
          discount_amount: '0.00',
        },
      ]
    })
  }

  const handleBarcodeSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const query = barcodeInput.trim().toLowerCase()
    if (!query) return

    let matched: { product: Product; variant: ProductVariant } | null = null
    for (const prod of products) {
      for (const variant of prod.variants) {
        if (
          variant.sku.toLowerCase() === query ||
          (variant.barcode && variant.barcode.toLowerCase() === query)
        ) {
          matched = { product: prod, variant }
          break
        }
      }
      if (matched) break
    }

    if (matched) {
      addToCart(matched.product, matched.variant)
      setBarcodeInput('')
      setError(null)
    } else {
      setError(`No product variant matched barcode / SKU "${barcodeInput}"`)
    }
  }

  const updateQuantity = (variantId: number, delta: number) => {
    setCart((prev) =>
      prev
        .map((item) => {
          if (item.variant.id === variantId) {
            const nextQty = item.quantity + delta
            return nextQty > 0 ? { ...item, quantity: nextQty } : null
          }
          return item
        })
        .filter(Boolean) as CartItem[]
    )
  }

  const removeFromCart = (variantId: number) => {
    setCart((prev) => prev.filter((item) => item.variant.id !== variantId))
  }

  const clearCart = () => {
    setCart([])
    setCashTendered('')
    setError(null)
    keepFocus()
  }

  // Financial calculations
  const subtotal = cart.reduce((acc, item) => {
    return acc + Number(item.unit_price) * item.quantity
  }, 0)

  const discountTotal = cart.reduce((acc, item) => {
    return acc + Number(item.discount_amount || 0)
  }, 0)

  const grandTotal = Math.max(0, subtotal - discountTotal)
  const tenderedNum = Number(cashTendered || grandTotal)
  const changeDue = Math.max(0, tenderedNum - grandTotal)
  const currency = profile?.currency || 'PKR'

  const handleCheckout = async () => {
    if (cart.length === 0) {
      setError('Cart is empty. Scan or select items to checkout.')
      return
    }
    if (!selectedCustomerId) {
      setError('Please select a customer or Walk-in Customer.')
      return
    }

    setSubmitting(true)
    setError(null)

    try {
      const response = await posCheckout({
        customer_id: selectedCustomerId,
        items: cart.map((i) => ({
          variant_id: i.variant.id,
          quantity: i.quantity,
          unit_price: i.unit_price,
          discount_amount: i.discount_amount,
        })),
        payment_method: paymentMethod,
        cash_tendered: cashTendered || grandTotal.toFixed(2),
        notes: 'POS Register Sale',
      })

      setCompletedReceipt(response.receipt)
      clearCart()
    } catch (err: any) {
      setError(err?.response?.data?.error?.message || err?.message || 'Checkout failed.')
    } finally {
      setSubmitting(false)
    }
  }

  const filteredProducts = products.filter((p) => {
    if (selectedDept !== 'all' && p.department_code !== selectedDept) {
      return false
    }
    const q = productSearch.toLowerCase()
    return (
      p.name.toLowerCase().includes(q) ||
      p.variants.some((v) => v.sku.toLowerCase().includes(q) || (v.barcode && v.barcode.toLowerCase().includes(q)))
    )
  })

  return (
    <div className="space-y-4">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2 border-b border-[#e8e6df] pb-3">
        <div>
          <h1 className="text-xl font-semibold text-[#191c1b] tracking-tight flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-[#059669]" />
            POS Checkout Counter
          </h1>
          <p className="text-xs text-[#5e6662]">
            Rapid barcode processing, itemized cart, and receipt settlement.
          </p>
        </div>

        {/* Barcode Scanner Input */}
        <form onSubmit={handleBarcodeSubmit} className="flex items-center gap-2 w-full sm:w-auto">
          <div className="relative w-full sm:w-72">
            <input
              ref={barcodeInputRef}
              type="text"
              placeholder="Scan Barcode / SKU [Enter]..."
              value={barcodeInput}
              onChange={(e) => setBarcodeInput(e.target.value)}
              className="w-full pl-8 pr-3 py-1.5 text-xs font-mono border border-[#dcd9ce] rounded focus:outline-hidden focus:border-[#064e3b] focus:ring-1 focus:ring-[#064e3b] bg-white text-[#191c1b]"
            />
            <span className="absolute left-2.5 top-2 text-[#8e9792]">
              <SearchIcon className="w-3.5 h-3.5" />
            </span>
          </div>
          <button
            type="submit"
            className="px-3.5 py-1.5 bg-[#064e3b] hover:bg-[#043d2e] text-white text-xs font-medium rounded shadow-xs transition cursor-pointer"
          >
            Scan
          </button>
        </form>
      </div>

      {error && (
        <div className="p-3 bg-red-50 border border-red-200 text-red-700 text-xs rounded-lg flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="font-bold">×</button>
        </div>
      )}

      {/* Main 2-column POS Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* Left: Product Catalog Grid (7 Cols) */}
        <div className="lg:col-span-7 bg-white rounded-xl shadow-xs border border-[#e8e6df] p-4 space-y-4">
          <div className="flex flex-col sm:flex-row gap-2 justify-between items-start sm:items-center">
            {/* Department Filter Pills */}
            <div className="flex gap-1.5 bg-[#f8f7f4] border border-[#e8e6df] p-1 rounded-lg text-xs font-medium">
              <button
                type="button"
                onClick={() => setSelectedDept('all')}
                className={`px-3 py-1 rounded-md transition cursor-pointer ${selectedDept === 'all' ? 'bg-[#064e3b] text-white shadow-xs font-semibold' : 'text-[#5e6662] hover:text-[#191c1b]'}`}
              >
                All Items
              </button>
              <button
                type="button"
                onClick={() => setSelectedDept('women')}
                className={`px-3 py-1 rounded-md transition cursor-pointer ${selectedDept === 'women' ? 'bg-[#064e3b] text-white shadow-xs font-semibold' : 'text-[#5e6662] hover:text-[#191c1b]'}`}
              >
                Women's
              </button>
              <button
                type="button"
                onClick={() => setSelectedDept('men')}
                className={`px-3 py-1 rounded-md transition cursor-pointer ${selectedDept === 'men' ? 'bg-[#064e3b] text-white shadow-xs font-semibold' : 'text-[#5e6662] hover:text-[#191c1b]'}`}
              >
                Men's
              </button>
            </div>

            {/* Quick Catalog Search */}
            <input
              type="text"
              placeholder="Search products by title..."
              value={productSearch}
              onChange={(e) => setProductSearch(e.target.value)}
              className="px-3 py-1.5 text-xs border border-[#dcd9ce] rounded-lg w-full sm:w-48 focus:outline-hidden focus:border-[#064e3b] focus:ring-1 focus:ring-[#064e3b] text-[#191c1b]"
            />
          </div>

          {/* Product Cards Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 overflow-y-auto max-h-[62vh] pr-1">
            {loading ? (
              <p className="text-xs text-[#5e6662] col-span-3 text-center py-10">Loading items...</p>
            ) : filteredProducts.length === 0 ? (
              <p className="text-xs text-[#5e6662] col-span-3 text-center py-10">No products found.</p>
            ) : (
              filteredProducts.map((p) => (
                <div
                  key={p.id}
                  className="border border-[#e8e6df] rounded-lg p-3 hover:border-[#064e3b]/50 hover:shadow-xs bg-[#fbfbfa] flex flex-col justify-between transition"
                >
                  <div>
                    <span className="text-[10px] font-bold uppercase text-[#8e9792]">
                      {p.department_code} • {p.category_name}
                    </span>
                    <h3 className="text-xs font-bold text-[#191c1b] line-clamp-1 mt-0.5">{p.name}</h3>
                  </div>

                  <div className="mt-2 space-y-1">
                    <p className="text-[10px] text-[#5e6662] font-medium">Select Size:</p>
                    <div className="flex flex-wrap gap-1">
                      {p.variants.map((v) => (
                        <button
                          key={v.id}
                          type="button"
                          onClick={() => addToCart(p, v)}
                          className="px-1.5 py-0.5 text-[11px] font-semibold bg-white border border-[#dcd9ce] hover:bg-[#064e3b] hover:text-white hover:border-[#064e3b] rounded-sm transition cursor-pointer"
                        >
                          {v.size}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right: Active Cart & Checkout (5 Cols) */}
        <div className="lg:col-span-5 bg-white rounded-xl shadow-xs border border-[#e8e6df] p-4 flex flex-col space-y-4">
          {/* Customer & Cart Controls */}
          <div className="flex items-center justify-between gap-2 border-b border-[#e8e6df] pb-3">
            <div className="flex-1">
              <label className="text-[10px] font-bold uppercase text-[#5e6662] block mb-0.5">
                Customer
              </label>
              <select
                value={selectedCustomerId || ''}
                onChange={(e) => setSelectedCustomerId(parseInt(e.target.value, 10) || null)}
                className="w-full text-xs border border-[#dcd9ce] rounded-md px-2 py-1.5 bg-white focus:ring-1 focus:ring-[#064e3b] font-medium text-[#191c1b]"
              >
                {customers.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} {c.is_walk_in ? '(Walk-in Counter)' : `(${c.phone || c.email || 'Registered'})`}
                  </option>
                ))}
              </select>
            </div>
            {cart.length > 0 && (
              <button
                type="button"
                onClick={clearCart}
                className="text-[11px] text-[#be123c] hover:text-[#9f1239] font-medium mt-3 cursor-pointer"
              >
                Clear Cart
              </button>
            )}
          </div>

          {/* Cart Items List */}
          <div className="overflow-y-auto max-h-[38vh] divide-y divide-[#f0eeea] pr-1">
            {cart.length === 0 ? (
              <div className="py-12 text-center text-[#8e9792] text-xs">
                <div className="w-8 h-8 rounded-full bg-[#f8f7f4] border border-[#e8e6df] text-[#8e9792] flex items-center justify-center mx-auto mb-2">
                  <ShoppingCartIcon className="w-4 h-4" />
                </div>
                <p className="font-medium text-[#191c1b]">Counter cart is empty</p>
                <p className="text-[11px] text-[#5e6662] mt-0.5">
                  Scan barcode above or select variant items from catalog.
                </p>
              </div>
            ) : (
              cart.map((item) => {
                const lineTotal = Number(item.unit_price) * item.quantity - Number(item.discount_amount || 0)
                return (
                  <div key={item.variant.id} className="py-2.5 flex justify-between items-center text-xs">
                    <div className="flex-1 pr-2">
                      <div className="font-semibold text-[#191c1b]">{item.product.name}</div>
                      <div className="text-[11px] text-[#5e6662]">
                        {item.variant.size} | {item.variant.color} • {currency} {Number(item.unit_price).toFixed(0)}
                      </div>
                    </div>

                    {/* Quantity - + */}
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => updateQuantity(item.variant.id, -1)}
                        className="w-6 h-6 rounded-md bg-[#f8f7f4] hover:bg-[#f2f0ea] border border-[#e8e6df] text-[#191c1b] font-bold flex items-center justify-center cursor-pointer"
                      >
                        -
                      </button>
                      <span className="w-5 text-center font-bold text-[#191c1b]">{item.quantity}</span>
                      <button
                        type="button"
                        onClick={() => updateQuantity(item.variant.id, 1)}
                        className="w-6 h-6 rounded-md bg-[#f8f7f4] hover:bg-[#f2f0ea] border border-[#e8e6df] text-[#191c1b] font-bold flex items-center justify-center cursor-pointer"
                      >
                        +
                      </button>
                    </div>

                    {/* Line Total & Remove */}
                    <div className="text-right pl-3 min-w-[70px]">
                      <div className="font-bold text-[#191c1b]">
                        {currency} {lineTotal.toFixed(0)}
                      </div>
                      <button
                        type="button"
                        onClick={() => removeFromCart(item.variant.id)}
                        className="text-[10px] text-[#8e9792] hover:text-[#be123c] cursor-pointer"
                      >
                        Remove
                      </button>
                    </div>
                  </div>
                )
              })
            )}
          </div>

          {/* Payment & Cash Tendring Box */}
          <div className="bg-[#faf9f6] border border-[#e8e6df] rounded-xl p-3 space-y-2 mt-auto">
            <div className="flex justify-between text-xs text-[#5e6662]">
              <span>Subtotal:</span>
              <span className="font-medium text-[#191c1b]">{currency} {subtotal.toFixed(2)}</span>
            </div>
            {discountTotal > 0 && (
              <div className="flex justify-between text-xs text-[#047857]">
                <span>Discount Total:</span>
                <span>-{currency} {discountTotal.toFixed(2)}</span>
              </div>
            )}
            <div className="flex justify-between text-sm font-extrabold text-[#191c1b] border-t border-[#e8e6df] pt-1.5">
              <span>Payable Total:</span>
              <span className="text-[#064e3b]">{currency} {grandTotal.toFixed(2)}</span>
            </div>

            {/* Payment Method Radio */}
            <div className="pt-1.5 border-t border-[#e8e6df]">
              <label className="text-[10px] font-bold uppercase text-[#5e6662] block mb-1">
                Payment Method
              </label>
              <div className="grid grid-cols-3 gap-1.5 text-xs font-semibold">
                {(['cash', 'card', 'bank_transfer'] as PaymentMethod[]).map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setPaymentMethod(m)}
                    className={`py-1.5 rounded-md border text-center uppercase tracking-wider text-[10px] transition cursor-pointer ${paymentMethod === m ? 'bg-[#064e3b] text-white border-[#064e3b]' : 'bg-white text-[#5e6662] border-[#dcd9ce] hover:bg-[#f8f7f4]'}`}
                  >
                    {m === 'bank_transfer' ? 'Transfer' : m}
                  </button>
                ))}
              </div>
            </div>

            {/* Cash Tendered Calculator (if Cash) */}
            {paymentMethod === 'cash' && (
              <div className="pt-1 space-y-1.5">
                <div className="flex justify-between items-center">
                  <label className="text-[10px] font-bold uppercase text-[#5e6662]">
                    Cash Tendered
                  </label>
                  <div className="flex gap-1 text-[10px]">
                    <button
                      type="button"
                      onClick={() => setCashTendered(grandTotal.toFixed(0))}
                      className="px-1.5 py-0.5 bg-[#f0eeea] rounded-sm font-medium hover:bg-[#e4e2da] text-[#191c1b] cursor-pointer"
                    >
                      Exact
                    </button>
                    <button
                      type="button"
                      onClick={() => setCashTendered('1000')}
                      className="px-1.5 py-0.5 bg-[#f0eeea] rounded-sm font-medium hover:bg-[#e4e2da] text-[#191c1b] cursor-pointer"
                    >
                      1k
                    </button>
                    <button
                      type="button"
                      onClick={() => setCashTendered('5000')}
                      className="px-1.5 py-0.5 bg-[#f0eeea] rounded-sm font-medium hover:bg-[#e4e2da] text-[#191c1b] cursor-pointer"
                    >
                      5k
                    </button>
                  </div>
                </div>
                <input
                  type="number"
                  placeholder={grandTotal.toFixed(0)}
                  value={cashTendered}
                  onChange={(e) => setCashTendered(e.target.value)}
                  className="w-full px-2.5 py-1 text-sm font-mono font-bold border border-[#dcd9ce] rounded-md bg-white text-[#191c1b] focus:border-[#064e3b] focus:ring-1 focus:ring-[#064e3b] outline-none"
                />
                {tenderedNum >= grandTotal && grandTotal > 0 && (
                  <div className="flex justify-between text-xs font-bold text-[#191c1b] bg-[#ecfdf5] border border-[#a7f3d0] p-2 rounded-md">
                    <span>Return Change:</span>
                    <span className="text-[#047857]">{currency} {changeDue.toFixed(2)}</span>
                  </div>
                )}
              </div>
            )}

            {/* Checkout Button */}
            <button
              type="button"
              disabled={cart.length === 0 || submitting}
              onClick={handleCheckout}
              className="w-full mt-2 py-3 bg-[#064e3b] hover:bg-[#043d2e] disabled:bg-[#dcd9ce] disabled:text-[#8e9792] disabled:cursor-not-allowed text-white font-bold text-sm rounded-xl shadow-xs transition flex items-center justify-center gap-2 cursor-pointer"
            >
              {submitting ? 'Processing Sale...' : `Charge ${currency} ${grandTotal.toFixed(2)} & Print`}
            </button>
          </div>
        </div>
      </div>

      {/* Render Thermal Receipt Modal on completed checkout */}
      {completedReceipt && (
        <ThermalReceipt
          receipt={completedReceipt}
          onClose={() => {
            setCompletedReceipt(null)
            keepFocus()
          }}
        />
      )}
    </div>
  )
}
