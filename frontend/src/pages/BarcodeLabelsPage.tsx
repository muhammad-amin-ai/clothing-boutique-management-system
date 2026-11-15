import React, { useEffect, useState } from 'react'
import { PageHeader } from '@/components/PageHeader'
import { Barcode } from '@/components/Barcode'
import { getProducts } from '@/api/catalog'
import { getBusinessProfile } from '@/api/businessProfile'
import type { BusinessProfile, Product, ProductVariant } from '@/types/api'

interface SelectedLabelItem {
  variant: ProductVariant
  product: Product
  count: number
}

export const BarcodeLabelsPage: React.FC = () => {
  const [profile, setProfile] = useState<BusinessProfile | null>(null)
  const [products, setProducts] = useState<Product[]>([])
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [selectedItems, setSelectedItems] = useState<SelectedLabelItem[]>([])
  const [sheetFormat, setSheetFormat] = useState<'thermal' | 'a4_sheet'>('thermal')

  useEffect(() => {
    Promise.all([
      getBusinessProfile().catch(() => null),
      getProducts({}),
    ])
      .then(([prof, prods]) => {
        if (prof) setProfile(prof)
        setProducts(prods.items)
      })
      .finally(() => setLoading(false))
  }, [])

  const filteredProducts = products.filter((p) => {
    const q = search.toLowerCase()
    return (
      p.name.toLowerCase().includes(q) ||
      p.variants.some((v) => v.sku.toLowerCase().includes(q) || (v.barcode && v.barcode.toLowerCase().includes(q)))
    )
  })

  const addVariantToLabels = (product: Product, variant: ProductVariant) => {
    setSelectedItems((prev) => {
      const existing = prev.find((item) => item.variant.id === variant.id)
      if (existing) {
        return prev.map((item) =>
          item.variant.id === variant.id ? { ...item, count: item.count + 1 } : item
        )
      }
      return [...prev, { variant, product, count: 1 }]
    })
  }

  const updateCount = (variantId: number, count: number) => {
    if (count <= 0) {
      setSelectedItems((prev) => prev.filter((i) => i.variant.id !== variantId))
    } else {
      setSelectedItems((prev) =>
        prev.map((i) => (i.variant.id === variantId ? { ...i, count } : i))
      )
    }
  }

  const handlePrint = () => {
    window.print()
  }

  // Flatten selected items by count for printing
  const printLabelsList = selectedItems.flatMap((item) =>
    Array.from({ length: item.count }, () => ({
      product: item.product,
      variant: item.variant,
    }))
  )

  const boutiqueTitle = profile?.business_name || 'Boutique Collection'
  const currency = profile?.currency || 'PKR'

  return (
    <div className="space-y-6">
      {/* Screen Header - Hidden when printing */}
      <div className="print:hidden">
        <PageHeader
          title="Barcode & Price Tag Generator"
          description="Generate and print retail clothing barcode price tags and hangtags for stock."
          actions={
            selectedItems.length > 0 && (
              <button
                onClick={handlePrint}
                type="button"
                className="px-4 py-2 bg-neutral-900 hover:bg-neutral-800 text-white text-sm font-medium rounded-lg flex items-center gap-2 shadow-sm transition"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
                </svg>
                Print {printLabelsList.length} Label{printLabelsList.length === 1 ? '' : 's'}
              </button>
            )
          }
        />
      </div>

      {/* Main UI layout - Hidden when printing */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 print:hidden">
        {/* Left: Product Selection */}
        <div className="lg:col-span-5 bg-white rounded-xl shadow-xs border border-neutral-200 p-5 space-y-4">
          <h2 className="text-sm font-semibold text-neutral-900 uppercase tracking-wider">
            1. Select Clothing Variants
          </h2>
          <div>
            <input
              type="text"
              placeholder="Search by product name, SKU or barcode..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-neutral-300 rounded-lg focus:outline-hidden focus:ring-2 focus:ring-neutral-900"
            />
          </div>

          <div className="overflow-y-auto max-h-[60vh] space-y-3">
            {loading ? (
              <p className="text-xs text-neutral-500 py-4 text-center">Loading catalog...</p>
            ) : filteredProducts.length === 0 ? (
              <p className="text-xs text-neutral-500 py-4 text-center">No products found.</p>
            ) : (
              filteredProducts.map((p) => (
                <div key={p.id} className="p-3 border border-neutral-200 rounded-lg bg-neutral-50/50 space-y-2">
                  <div className="flex justify-between items-start">
                    <span className="font-semibold text-neutral-900 text-sm">{p.name}</span>
                    <span className="text-[10px] uppercase font-bold text-neutral-500 px-1.5 py-0.5 bg-neutral-200 rounded-sm">
                      {p.category_name}
                    </span>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {p.variants.map((v) => (
                      <button
                        key={v.id}
                        type="button"
                        onClick={() => addVariantToLabels(p, v)}
                        className="px-2.5 py-1 text-xs border border-neutral-300 bg-white hover:border-neutral-900 hover:bg-neutral-900 hover:text-white rounded-md transition flex items-center gap-1.5 cursor-pointer"
                      >
                        <span className="font-medium">{v.size}</span>
                        <span className="text-neutral-400">/</span>
                        <span>{v.color}</span>
                        <span className="font-semibold text-emerald-700 ml-1">
                          {currency} {v.selling_price}
                        </span>
                      </button>
                    ))}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right: Print Queue & Settings */}
        <div className="lg:col-span-7 bg-white rounded-xl shadow-xs border border-neutral-200 p-5 space-y-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-neutral-900 uppercase tracking-wider">
              2. Label Queue & Tag Format
            </h2>
            <div className="flex items-center gap-2">
              <label className="text-xs text-neutral-600 font-medium">Layout:</label>
              <select
                value={sheetFormat}
                onChange={(e) => setSheetFormat(e.target.value as 'thermal' | 'a4_sheet')}
                className="text-xs border border-neutral-300 rounded-md px-2 py-1 bg-white focus:ring-1 focus:ring-neutral-900"
              >
                <option value="thermal">Thermal Roll Sticker (50mm × 30mm)</option>
                <option value="a4_sheet">A4 Sticker Sheet (3 Columns)</option>
              </select>
            </div>
          </div>

          {selectedItems.length === 0 ? (
            <div className="text-center py-12 border-2 border-dashed border-neutral-200 rounded-xl">
              <p className="text-sm font-medium text-neutral-600">No items in label queue</p>
              <p className="text-xs text-neutral-400 mt-1">
                Click on sizes/colors on the left to add items to your barcode printing queue.
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="overflow-x-auto border border-neutral-200 rounded-lg">
                <table className="w-full text-xs text-left">
                  <thead className="bg-neutral-100 text-neutral-700 font-semibold uppercase text-[10px]">
                    <tr>
                      <th className="p-2.5">Item</th>
                      <th className="p-2.5">Variant</th>
                      <th className="p-2.5">Price</th>
                      <th className="p-2.5">Tags to Print</th>
                      <th className="p-2.5 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-neutral-200">
                    {selectedItems.map((item) => (
                      <tr key={item.variant.id}>
                        <td className="p-2.5 font-medium text-neutral-900">{item.product.name}</td>
                        <td className="p-2.5 text-neutral-600">
                          {item.variant.size} - {item.variant.color} ({item.variant.sku})
                        </td>
                        <td className="p-2.5 font-semibold text-neutral-900">
                          {currency} {Number(item.variant.selling_price).toFixed(2)}
                        </td>
                        <td className="p-2.5">
                          <input
                            type="number"
                            min="1"
                            max="500"
                            value={item.count}
                            onChange={(e) => updateCount(item.variant.id, parseInt(e.target.value, 10) || 1)}
                            className="w-16 px-2 py-1 border border-neutral-300 rounded-md text-center font-medium"
                          />
                        </td>
                        <td className="p-2.5 text-right">
                          <button
                            type="button"
                            onClick={() => updateCount(item.variant.id, 0)}
                            className="text-red-600 hover:text-red-800 text-xs font-medium cursor-pointer"
                          >
                            Remove
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {/* Tag Live Preview */}
              <div>
                <h3 className="text-xs font-semibold text-neutral-700 uppercase mb-2">
                  Live Tag Preview ({boutiqueTitle})
                </h3>
                <div className="p-4 bg-neutral-100 rounded-xl flex items-center justify-center">
                  {selectedItems[0] && (
                    <div className="w-[50mm] h-[32mm] bg-white border border-neutral-300 rounded-md p-2 flex flex-col justify-between items-center text-center shadow-sm">
                      <div className="w-full">
                        <p className="text-[10px] font-bold uppercase tracking-wider text-neutral-900 truncate">
                          {boutiqueTitle}
                        </p>
                        <p className="text-[9px] text-neutral-600 truncate font-medium">
                          {selectedItems[0].product.name}
                        </p>
                      </div>
                      <div className="my-0.5">
                        <Barcode
                          value={selectedItems[0].variant.barcode || selectedItems[0].variant.sku}
                          height={28}
                          widthMultiplier={1.1}
                          displayValue={true}
                        />
                      </div>
                      <div className="w-full flex justify-between items-center text-[10px] border-t border-neutral-200 pt-0.5">
                        <span className="font-bold text-neutral-800">
                          {selectedItems[0].variant.size} | {selectedItems[0].variant.color}
                        </span>
                        <span className="font-extrabold text-neutral-900">
                          {currency} {Number(selectedItems[0].variant.selling_price).toFixed(0)}
                        </span>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Printable Area - Formatted with CSS Print */}
      <div
        className={
          sheetFormat === 'thermal'
            ? 'hidden print:block print:p-0'
            : 'hidden print:grid print:grid-cols-3 print:gap-2 print:p-2'
        }
      >
        {printLabelsList.map((item, index) => (
          <div
            key={index}
            className="w-[50mm] h-[32mm] bg-white border border-dashed border-neutral-400 p-2 flex flex-col justify-between items-center text-center page-break-inside-avoid mx-auto mb-2"
          >
            <div className="w-full leading-tight">
              <p className="text-[10px] font-bold uppercase tracking-wider text-neutral-900 truncate">
                {boutiqueTitle}
              </p>
              <p className="text-[9px] text-neutral-700 truncate font-medium">
                {item.product.name}
              </p>
            </div>
            <div className="my-0.5">
              <Barcode
                value={item.variant.barcode || item.variant.sku}
                height={26}
                widthMultiplier={1.05}
                displayValue={true}
              />
            </div>
            <div className="w-full flex justify-between items-center text-[10px] border-t border-neutral-300 pt-0.5">
              <span className="font-bold text-neutral-900">
                {item.variant.size} - {item.variant.color}
              </span>
              <span className="font-black text-neutral-900 text-xs">
                {currency} {Number(item.variant.selling_price).toFixed(0)}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
