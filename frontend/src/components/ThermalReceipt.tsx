import React from 'react'
import type { POSReceiptData } from '@/types/api'
import { Barcode } from './Barcode'

interface ThermalReceiptProps {
  receipt: POSReceiptData
  onClose?: () => void
}

export const ThermalReceipt: React.FC<ThermalReceiptProps> = ({ receipt, onClose }) => {
  const handlePrint = () => {
    window.print()
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-xs">
      <div className="bg-white rounded-xl shadow-2xl max-w-sm w-full overflow-hidden flex flex-col max-h-[92vh]">
        {/* Action Header - Hidden on Print */}
        <div className="p-3 bg-neutral-100 border-b border-neutral-200 flex items-center justify-between print:hidden">
          <div className="flex items-center gap-2">
            <span className="inline-block w-2.5 h-2.5 rounded-full bg-emerald-500 animate-pulse" />
            <span className="text-xs font-semibold text-neutral-800 uppercase tracking-wider">
              POS Thermal Receipt
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={handlePrint}
              type="button"
              className="px-3 py-1.5 bg-neutral-900 hover:bg-neutral-800 text-white text-xs font-medium rounded-lg flex items-center gap-1.5 shadow-sm transition"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
              </svg>
              Print Receipt
            </button>
            {onClose && (
              <button
                onClick={onClose}
                type="button"
                className="p-1.5 text-neutral-500 hover:text-neutral-900 rounded-lg transition"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            )}
          </div>
        </div>

        {/* Printable Receipt Paper Container */}
        <div className="p-6 overflow-y-auto font-mono text-xs text-neutral-900 bg-white print:p-0 print:m-0 print:max-w-[80mm] print:w-[80mm] select-text">
          {/* Boutique Header */}
          <div className="text-center pb-3 border-b border-dashed border-neutral-400">
            <h1 className="text-base font-bold tracking-wider uppercase font-sans">
              {receipt.boutique_name}
            </h1>
            {receipt.boutique_address && (
              <p className="text-[11px] text-neutral-600 mt-0.5">{receipt.boutique_address}</p>
            )}
            {receipt.boutique_phone && (
              <p className="text-[11px] text-neutral-600">Tel: {receipt.boutique_phone}</p>
            )}
            <p className="text-[10px] font-sans text-neutral-500 uppercase mt-1 tracking-widest font-semibold">
              Sale Receipt / Invoice
            </p>
          </div>

          {/* Metadata */}
          <div className="py-2.5 border-b border-dashed border-neutral-400 text-[11px] space-y-0.5">
            <div className="flex justify-between">
              <span className="text-neutral-500">Invoice:</span>
              <span className="font-semibold">{receipt.invoice_number}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-neutral-500">Sale Ref:</span>
              <span>{receipt.sale_number}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-neutral-500">Date:</span>
              <span>{receipt.date_str}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-neutral-500">Cashier:</span>
              <span>{receipt.cashier_name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-neutral-500">Customer:</span>
              <span>{receipt.customer_name}</span>
            </div>
          </div>

          {/* Items Table */}
          <div className="py-2.5 border-b border-dashed border-neutral-400">
            <div className="flex justify-between text-[11px] font-bold border-b border-neutral-300 pb-1 mb-1">
              <span>Item / Description</span>
              <span>Total</span>
            </div>
            <div className="space-y-2">
              {receipt.items.map((item, idx) => (
                <div key={idx} className="text-[11px]">
                  <div className="font-medium text-neutral-900">{item.product_name}</div>
                  <div className="flex justify-between text-neutral-600 text-[10px]">
                    <span>
                      {item.size} | {item.color} (x{item.quantity} @ {receipt.currency} {Number(item.unit_price).toFixed(2)})
                    </span>
                    <span className="font-semibold text-neutral-900">
                      {receipt.currency} {Number(item.total_amount).toFixed(2)}
                    </span>
                  </div>
                  {Number(item.discount_amount) > 0 && (
                    <div className="text-[10px] text-emerald-600">
                      Discount: -{receipt.currency} {Number(item.discount_amount).toFixed(2)}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Financial Totals */}
          <div className="py-2.5 border-b border-dashed border-neutral-400 text-[11px] space-y-1">
            <div className="flex justify-between text-neutral-600">
              <span>Subtotal:</span>
              <span>{receipt.currency} {Number(receipt.subtotal).toFixed(2)}</span>
            </div>
            {Number(receipt.discount_total) > 0 && (
              <div className="flex justify-between text-emerald-600">
                <span>Discount:</span>
                <span>-{receipt.currency} {Number(receipt.discount_total).toFixed(2)}</span>
              </div>
            )}
            <div className="flex justify-between text-sm font-bold text-neutral-900 border-t border-neutral-300 pt-1">
              <span>GRAND TOTAL:</span>
              <span>{receipt.currency} {Number(receipt.total_amount).toFixed(2)}</span>
            </div>
            <div className="flex justify-between text-neutral-700 pt-1">
              <span>Payment ({receipt.payment_method}):</span>
              <span>{receipt.currency} {Number(receipt.amount_paid).toFixed(2)}</span>
            </div>
            {Number(receipt.change_due) > 0 && (
              <div className="flex justify-between text-neutral-900 font-semibold">
                <span>Change Returned:</span>
                <span>{receipt.currency} {Number(receipt.change_due).toFixed(2)}</span>
              </div>
            )}
          </div>

          {/* Barcode & Footer Policy */}
          <div className="pt-3 text-center space-y-2">
            <Barcode value={receipt.invoice_number} height={32} widthMultiplier={1.2} />
            <p className="text-[10px] text-neutral-600 font-sans leading-tight">
              {receipt.return_policy_note}
            </p>
            <p className="text-[11px] font-bold font-sans uppercase tracking-wider text-neutral-800">
              Thank You For Shopping!
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
