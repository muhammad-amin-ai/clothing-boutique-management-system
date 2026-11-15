/** Shapes returned by the backend API (see backend/app/schemas). */

export interface ApiErrorBody {
  error: {
    code: string
    message: string
    details?: unknown
  }
  request_id?: string | null
}

export interface HealthResponse {
  status: 'ok'
  app: string
  version: string
  environment: string
  timestamp: string
}

export type GrossProfitGroupBy = 'day' | 'month'
export interface GrossProfitPeriod {
  period: string
  sales_count: number
  units_sold: number
  sales_revenue: string
  cogs: string
  gross_profit: string
  gross_margin_percent: string
}
export interface GrossProfitReport {
  start_date: string | null
  end_date: string | null
  group_by: GrossProfitGroupBy
  sales_count: number
  units_sold: number
  sales_revenue: string
  cogs: string
  gross_profit: string
  gross_margin_percent: string
  periods: GrossProfitPeriod[]
}

export interface DatabaseHealthResponse {
  status: 'ok'
  database: 'connected'
}

export type UserRole = 'owner' | 'admin' | 'manager' | 'staff'

export interface User {
  id: number
  email: string
  full_name: string
  role: UserRole
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface LoginRequest {
  email: string
  password: string
}

export interface TokenResponse {
  access_token: string
  token_type: 'bearer'
  expires_in: number
  user: User
}

export interface BusinessProfile {
  id: number
  business_name: string
  business_type: string
  logo_url: string | null
  phone: string | null
  email: string | null
  address: string | null
  currency: string
  timezone: string
  created_at: string
  updated_at: string
}

export type BusinessProfileUpdate = Omit<BusinessProfile, 'id' | 'created_at' | 'updated_at'>

export type DepartmentCode = 'women' | 'men'
export interface Department {
  id: number
  code: DepartmentCode
  name: string
  is_active: boolean
  created_at: string
  updated_at: string
}
export interface Category {
  id: number
  department_id: number
  department_code: DepartmentCode
  department_name: string
  name: string
  is_active: boolean
  created_at: string
  updated_at: string
}
export interface CategoryInput {
  department_id: number
  name: string
  is_active: boolean
}
export interface ProductVariant {
  id: number
  product_id: number
  size: string
  color: string
  sku: string
  barcode: string | null
  purchase_price: string
  selling_price: string
  average_cost: string
  low_stock_threshold: number
  is_active: boolean
  created_at: string
  updated_at: string
}
export interface ProductVariantInput {
  size: string
  color: string
  sku: string
  barcode: string | null
  purchase_price: string
  selling_price: string
  low_stock_threshold: number
  is_active: boolean
}
export interface Product {
  id: number
  category_id: number
  category_name: string
  department_id: number
  department_code: DepartmentCode
  department_name: string
  name: string
  description: string | null
  is_active: boolean
  variants: ProductVariant[]
  created_at: string
  updated_at: string
}
export interface ProductInput {
  category_id: number
  name: string
  description: string | null
  is_active: boolean
}
export interface ProductListResponse {
  items: Product[]
  total: number
  limit: number
  offset: number
}

export type StockMovementType = 'opening_stock' | 'purchase' | 'sale' | 'sale_return' | 'purchase_return' | 'adjustment_in' | 'adjustment_out'
export interface StockMovement {
  id: number
  variant_id: number
  purchase_id: number | null
  purchase_item_id: number | null
  sale_id: number | null
  sale_item_id: number | null
  movement_type: StockMovementType
  quantity: number
  unit_cost: string | null
  reference_type: string | null
  reference_id: string | null
  notes: string | null
  created_by_id: number | null
  created_at: string
}
export interface InventoryItem {
  variant_id: number
  product_id: number
  product_name: string
  department_code: DepartmentCode
  department_name: string
  category_name: string
  size: string
  color: string
  sku: string
  barcode: string | null
  purchase_price: string
  selling_price: string
  average_cost: string
  current_stock: number
  low_stock_threshold: number
  is_low_stock: boolean
  is_out_of_stock: boolean
  is_active: boolean
}
export interface InventoryListResponse {
  items: InventoryItem[]
  total: number
  limit: number
  offset: number
}
export interface InventoryDashboard {
  total_variants: number
  total_units: number
  low_stock_variants: number
  out_of_stock_variants: number
  women_units: number
  men_units: number
}
export interface InventoryDetail extends InventoryItem {
  movements: StockMovement[]
}
export interface StockMovementInput {
  movement_type: StockMovementType
  quantity: number
  unit_cost: string | null
  reference_type: string | null
  reference_id: string | null
  notes: string | null
}

export interface Supplier {
  id: number
  name: string
  contact_person: string | null
  phone: string | null
  email: string | null
  address: string | null
  notes: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}
export type SupplierInput = Omit<Supplier, 'id' | 'created_at' | 'updated_at'>
export interface PurchaseItem {
  id: number
  variant_id: number
  product_name: string
  sku: string
  size: string
  color: string
  quantity: number
  unit_cost: string
  line_total: string
}
export interface Purchase {
  id: number
  supplier_id: number
  supplier_name: string
  purchase_number: string
  purchase_date: string
  status: string
  subtotal: string
  total_amount: string
  notes: string | null
  created_by_id: number | null
  posted_by_id: number | null
  posted_at: string | null
  created_at: string
  updated_at: string
  items: PurchaseItem[]
}
export interface PurchaseListResponse {
  items: Purchase[]
  total: number
  limit: number
  offset: number
}
export interface PurchaseItemInput {
  variant_id: number
  quantity: number
  unit_cost: string
}
export interface PurchaseInput {
  supplier_id: number
  purchase_number: string
  purchase_date: string
  items: PurchaseItemInput[]
  notes: string | null
}

export interface Customer {
  id: number
  name: string
  phone: string | null
  email: string | null
  address: string | null
  notes: string | null
  is_walk_in: boolean
  is_active: boolean
  created_by_id: number | null
  created_at: string
  updated_at: string
}
export type CustomerInput = Omit<Customer, 'id' | 'is_walk_in' | 'created_by_id' | 'created_at' | 'updated_at'>
export interface CustomerHistoryFoundation {
  sales: unknown[]
  invoices: unknown[]
  purchases: unknown[]
}
export interface CustomerDetail extends Customer {
  history: CustomerHistoryFoundation
}
export interface CustomerListResponse {
  items: Customer[]
  total: number
  limit: number
  offset: number
}

export interface SaleItem {
  id: number
  variant_id: number
  product_name: string
  sku: string
  size: string
  color: string
  quantity: number
  unit_price: string
  discount_amount: string
  line_subtotal: string
  line_total: string
  cost_snapshot: string
}
export interface Sale {
  id: number
  customer_id: number
  customer_name: string
  customer_is_walk_in: boolean
  sale_number: string
  sale_date: string
  status: string
  subtotal: string
  discount_total: string
  total_amount: string
  notes: string | null
  created_by_id: number | null
  posted_by_id: number | null
  posted_at: string | null
  created_at: string
  updated_at: string
  items: SaleItem[]
}
export interface SaleItemInput {
  variant_id: number
  quantity: number
  unit_price: string | null
  discount_amount: string
}
export interface SaleInput {
  customer_id: number
  sale_number: string
  sale_date: string
  items: SaleItemInput[]
  notes: string | null
}
export interface SaleListResponse {
  items: Sale[]
  total: number
  limit: number
  offset: number
}

export interface InvoiceItem {
  id: number
  sale_item_id: number
  variant_id: number
  product_name: string
  sku: string
  size: string
  color: string
  quantity: number
  unit_price: string
  discount_amount: string
  line_subtotal: string
  line_total: string
}
export type PaymentMethod = 'cash' | 'bank_transfer' | 'card' | 'other'
export type PaymentStatus = 'unpaid' | 'partially_paid' | 'paid'
export interface Payment {
  id: number
  invoice_id: number
  payment_date: string
  amount: string
  payment_method: PaymentMethod
  idempotency_key: string
  reference: string | null
  notes: string | null
  is_reversal: boolean
  reversal_of_id: number | null
  created_by_id: number | null
  created_at: string
}
export interface Invoice {
  id: number
  sale_id: number
  sale_number: string
  customer_id: number
  customer_name: string
  customer_is_walk_in: boolean
  invoice_number: string
  invoice_date: string
  status: string
  payment_status: PaymentStatus
  subtotal: string
  discount_total: string
  total_amount: string
  amount_paid: string
  remaining_amount: string
  notes: string | null
  created_by_id: number | null
  created_at: string
  updated_at: string
  items: InvoiceItem[]
  payments: Payment[]
}
export interface InvoiceInput {
  sale_id: number
  invoice_number: string
  invoice_date: string
  notes: string | null
}
export interface InvoiceListResponse {
  items: Invoice[]
  total: number
  limit: number
  offset: number
}
export interface PaymentInput {
  payment_date: string
  amount: string
  payment_method: PaymentMethod
  idempotency_key: string
  reference: string | null
  notes: string | null
}
export interface PaymentReversalInput {
  reversal_date: string
  idempotency_key: string
  reason: string
}

export type ExpenseCategory =
  | 'rent'
  | 'utilities'
  | 'salaries'
  | 'maintenance'
  | 'marketing'
  | 'packaging'
  | 'tea_refreshment'
  | 'other'

export interface Expense {
  id: number
  expense_date: string
  category: ExpenseCategory
  title: string
  amount: string
  payment_method: PaymentMethod
  reference: string | null
  notes: string | null
  created_by_id: number | null
  created_at: string
  updated_at: string
}

export interface ExpenseInput {
  expense_date: string
  category: ExpenseCategory
  title: string
  amount: string
  payment_method: PaymentMethod
  reference?: string | null
  notes?: string | null
}

export interface ExpenseListResponse {
  items: Expense[]
  total: number
  total_amount: string
}

export interface ExpenseCategoryBreakdown {
  category: ExpenseCategory
  total_amount: string
  count: number
}

export interface NetProfitReport {
  start_date: string | null
  end_date: string | null
  sales_revenue: string
  cogs: string
  gross_profit: string
  gross_margin_percent: string
  total_expenses: string
  net_profit: string
  net_margin_percent: string
  expense_breakdown: ExpenseCategoryBreakdown[]
}

export interface SaleReturnItem {
  id: number
  sale_return_id: number
  sale_item_id: number
  variant_id: number
  quantity: number
  unit_price: string
  refund_amount: string
  restock: boolean
  variant_sku?: string | null
  product_name?: string | null
  size?: string | null
  color?: string | null
}

export interface SaleReturn {
  id: number
  return_number: string
  sale_id: number
  customer_id: number
  customer_name?: string | null
  sale_number?: string | null
  return_date: string
  reason: string
  total_refund_amount: string
  refund_method: PaymentMethod
  notes?: string | null
  created_by_id?: number | null
  created_at: string
  items: SaleReturnItem[]
}

export interface SaleReturnItemInput {
  sale_item_id: number
  variant_id: number
  quantity: number
  refund_amount: string
  restock?: boolean
}

export interface SaleReturnInput {
  sale_id: number
  reason: string
  refund_method: PaymentMethod
  notes?: string | null
  items: SaleReturnItemInput[]
}

export interface SaleReturnListResponse {
  items: SaleReturn[]
  total: number
}

export interface POSCartItemInput {
  variant_id: number
  quantity: number
  unit_price: string
  discount_amount?: string
}

export interface POSCheckoutInput {
  customer_id: number
  items: POSCartItemInput[]
  payment_method: PaymentMethod
  cash_tendered?: string | null
  notes?: string | null
}

export interface POSReceiptItem {
  product_name: string
  size: string
  color: string
  sku: string
  quantity: number
  unit_price: string
  discount_amount: string
  total_amount: string
}

export interface POSReceiptData {
  boutique_name: string
  boutique_phone: string | null
  boutique_address: string | null
  currency: string
  sale_number: string
  invoice_number: string
  date_str: string
  customer_name: string
  cashier_name: string
  items: POSReceiptItem[]
  subtotal: string
  discount_total: string
  total_amount: string
  amount_paid: string
  change_due: string
  payment_method: string
  return_policy_note: string
}

export interface POSCheckoutResponse {
  sale: Sale
  invoice: Invoice
  receipt: POSReceiptData
}
