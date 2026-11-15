import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  createCategory,
  createProduct,
  createVariant,
  deactivateProduct,
  deactivateVariant,
  getCategories,
  getDepartments,
  getProducts,
  updateCategory,
  updateProduct,
  updateVariant,
} from '@/api/catalog'
import { ApiError } from '@/api/errors'
import { useAuth } from '@/auth/AuthContext'
import { PageHeader } from '@/components/PageHeader'
import { PlusIcon, TagIcon } from '@/components/icons'
import { usePageTitle } from '@/hooks/usePageTitle'
import type { Category, DepartmentCode, Product, ProductInput, ProductVariant, ProductVariantInput } from '@/types/api'

const inputClass = 'mt-1.5 w-full rounded-md border border-line px-3 py-2 text-sm text-ink-950 outline-none focus:border-accent-600 disabled:bg-paper'
const canManage = (role?: string) => role === 'owner' || role === 'admin' || role === 'manager'

function errorMessage(error: unknown, fallback: string) {
  return error instanceof ApiError ? error.message : fallback
}

interface ProductFormProps {
  categories: Category[]
  initial?: Product | null
  onSaved: () => void
  onCancel: () => void
}

function ProductForm({ categories, initial, onSaved, onCancel }: ProductFormProps) {
  const queryClient = useQueryClient()
  const [name, setName] = useState(initial?.name ?? '')
  const [categoryId, setCategoryId] = useState(String(initial?.category_id ?? categories[0]?.id ?? ''))
  const [description, setDescription] = useState(initial?.description ?? '')
  const [isActive, setIsActive] = useState(initial?.is_active ?? true)
  const mutation = useMutation({
    mutationFn: (payload: ProductInput) => initial ? updateProduct(initial.id, payload) : createProduct(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['products'] })
      onSaved()
    },
  })
  useEffect(() => {
    if (!categoryId && categories[0]) setCategoryId(String(categories[0].id))
  }, [categories, categoryId])
  function submit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate({ category_id: Number(categoryId), name, description: description.trim() || null, is_active: isActive })
  }
  return (
    <form onSubmit={submit} className="rounded-lg border border-line bg-white p-5">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="font-semibold text-ink-950">{initial ? 'Edit product' : 'Add product'}</h2>
        <button type="button" onClick={onCancel} className="text-sm text-muted hover:text-ink-950">Cancel</button>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="text-sm font-medium">Product name<input required minLength={2} maxLength={160} className={inputClass} value={name} onChange={(event) => setName(event.target.value)} /></label>
        <label className="text-sm font-medium">Category<select required className={inputClass} value={categoryId} onChange={(event) => setCategoryId(event.target.value)}>{categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label>
        <label className="text-sm font-medium sm:col-span-2">Description<textarea rows={2} maxLength={2000} className={inputClass} value={description} onChange={(event) => setDescription(event.target.value)} /></label>
      </div>
      <label className="mt-3 flex items-center gap-2 text-sm text-muted"><input type="checkbox" checked={isActive} onChange={(event) => setIsActive(event.target.checked)} /> Active product</label>
      {mutation.error && <p role="alert" className="mt-3 text-sm text-bad">{errorMessage(mutation.error, 'Product could not be saved.')}</p>}
      <button disabled={mutation.isPending || !categoryId} className="mt-5 rounded-md bg-accent-600 px-4 py-2 text-sm font-semibold text-white hover:bg-accent-700 disabled:opacity-60">{mutation.isPending ? 'Saving…' : 'Save product'}</button>
    </form>
  )
}

interface VariantFormProps {
  productId: number
  initial?: ProductVariant | null
  onSaved: () => void
  onCancel: () => void
}

function VariantForm({ productId, initial, onSaved, onCancel }: VariantFormProps) {
  const queryClient = useQueryClient()
  const [size, setSize] = useState(initial?.size ?? '')
  const [color, setColor] = useState(initial?.color ?? '')
  const [sku, setSku] = useState(initial?.sku ?? '')
  const [barcode, setBarcode] = useState(initial?.barcode ?? '')
  const [purchasePrice, setPurchasePrice] = useState(initial?.purchase_price ?? '')
  const [sellingPrice, setSellingPrice] = useState(initial?.selling_price ?? '')
  const [lowStockThreshold, setLowStockThreshold] = useState(String(initial?.low_stock_threshold ?? 0))
  const [isActive, setIsActive] = useState(initial?.is_active ?? true)
  const mutation = useMutation({
    mutationFn: (payload: ProductVariantInput) => initial ? updateVariant(productId, initial.id, payload) : createVariant(productId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['products'] })
      onSaved()
    },
  })
  function submit(event: FormEvent) {
    event.preventDefault()
    mutation.mutate({ size, color, sku, barcode: barcode.trim() || null, purchase_price: purchasePrice, selling_price: sellingPrice, low_stock_threshold: Number(lowStockThreshold), is_active: isActive })
  }
  return (
    <form onSubmit={submit} className="mt-4 rounded-md border border-line bg-paper p-4">
      <div className="grid gap-3 sm:grid-cols-3">
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">Size<input required className={inputClass} value={size} onChange={(event) => setSize(event.target.value)} /></label>
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">Color<input required className={inputClass} value={color} onChange={(event) => setColor(event.target.value)} /></label>
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">SKU<input required className={inputClass} value={sku} onChange={(event) => setSku(event.target.value.toUpperCase())} /></label>
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">Barcode<input className={inputClass} value={barcode} onChange={(event) => setBarcode(event.target.value)} /></label>
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">Purchase price<input required min="0" step="0.01" type="number" className={inputClass} value={purchasePrice} onChange={(event) => setPurchasePrice(event.target.value)} /></label>
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">Selling price<input required min="0" step="0.01" type="number" className={inputClass} value={sellingPrice} onChange={(event) => setSellingPrice(event.target.value)} /></label>
        <label className="text-xs font-semibold uppercase tracking-wide text-muted">Low-stock threshold<input required min="0" step="1" type="number" className={inputClass} value={lowStockThreshold} onChange={(event) => setLowStockThreshold(event.target.value)} /></label>
      </div>
      <div className="mt-3 flex items-center gap-4 text-sm text-muted"><label className="flex items-center gap-2"><input type="checkbox" checked={isActive} onChange={(event) => setIsActive(event.target.checked)} /> Active variant</label><button type="button" onClick={onCancel} className="hover:text-ink-950">Cancel</button><button disabled={mutation.isPending} className="rounded-md bg-accent-600 px-3 py-2 font-semibold text-white hover:bg-accent-700 disabled:opacity-60">{mutation.isPending ? 'Saving…' : 'Save variant'}</button></div>
      {mutation.error && <p role="alert" className="mt-3 text-sm text-bad">{errorMessage(mutation.error, 'Variant could not be saved.')}</p>}
    </form>
  )
}

function ProductCard({ product, editable, onEdit, onRefresh }: { product: Product; editable: boolean; onEdit: () => void; onRefresh: () => void }) {
  const [variantEditing, setVariantEditing] = useState<number | 'new' | null>(null)
  const deactivateProductMutation = useMutation({ mutationFn: () => deactivateProduct(product.id), onSuccess: onRefresh })
  const deactivateVariantMutation = useMutation({ mutationFn: (variantId: number) => deactivateVariant(product.id, variantId), onSuccess: onRefresh })
  return (
    <article className="rounded-lg border border-line bg-white p-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div><div className="flex items-center gap-2"><h2 className="text-lg font-semibold text-ink-950">{product.name}</h2>{!product.is_active && <span className="rounded-full bg-wait-bg px-2 py-0.5 text-xs text-muted">Inactive</span>}</div><p className="mt-1 text-sm text-muted">{product.category_name} · {product.department_name}{product.description && ` · ${product.description}`}</p></div>
        {editable && product.is_active && <div className="flex gap-3 text-sm"><button onClick={onEdit} className="font-medium text-accent-600 hover:text-accent-700">Edit</button><button onClick={() => deactivateProductMutation.mutate()} className="font-medium text-bad hover:underline">Deactivate</button></div>}
      </div>
      <div className="mt-5 overflow-x-auto"><table className="w-full min-w-[680px] text-left text-sm"><thead className="border-b border-line text-xs uppercase tracking-wide text-muted"><tr><th className="pb-2 pr-4">Variant</th><th className="pb-2 pr-4">SKU</th><th className="pb-2 pr-4">Barcode</th><th className="pb-2 pr-4">Purchase</th><th className="pb-2 pr-4">Selling</th><th className="pb-2">Status</th><th className="pb-2" /></tr></thead><tbody>{product.variants.map((variant) => <tr key={variant.id} className="border-b border-line/70 last:border-0"><td className="py-3 pr-4 font-medium">{variant.color} / {variant.size}</td><td className="py-3 pr-4 font-mono text-xs">{variant.sku}</td><td className="py-3 pr-4 text-muted">{variant.barcode ?? '—'}</td><td className="py-3 pr-4">{variant.purchase_price}</td><td className="py-3 pr-4">{variant.selling_price}</td><td className="py-3 pr-4">{variant.is_active ? 'Active' : 'Inactive'}</td><td className="py-3 text-right">{editable && <span className="flex justify-end gap-3"><button onClick={() => setVariantEditing(variant.id)} className="text-accent-600">Edit</button>{variant.is_active && <button onClick={() => deactivateVariantMutation.mutate(variant.id)} className="text-bad">Deactivate</button>}</span>}</td></tr>)}</tbody></table></div>
      {product.variants.length === 0 && <p className="mt-4 text-sm text-muted">No active variants yet. Add the first size/color combination below.</p>}
      {editable && variantEditing === null && product.is_active && <button onClick={() => setVariantEditing('new')} className="mt-4 rounded-md border border-accent-600 px-3 py-2 text-sm font-semibold text-accent-600 hover:bg-accent-50">Add variant</button>}
      {editable && variantEditing === 'new' && <VariantForm productId={product.id} onSaved={() => { setVariantEditing(null); onRefresh() }} onCancel={() => setVariantEditing(null)} />}
      {editable && typeof variantEditing === 'number' && (() => { const variant = product.variants.find((item) => item.id === variantEditing); return variant ? <VariantForm productId={product.id} initial={variant} onSaved={() => { setVariantEditing(null); onRefresh() }} onCancel={() => setVariantEditing(null)} /> : null })()}
    </article>
  )
}

export function ProductCatalogPage() {
  usePageTitle('Product catalog')
  const { user } = useAuth()
  const editable = canManage(user?.role)
  const queryClient = useQueryClient()
  const [department, setDepartment] = useState<DepartmentCode>('women')
  const [search, setSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState('')
  const [showInactive, setShowInactive] = useState(false)
  const [editingProduct, setEditingProduct] = useState<Product | null>(null)
  const [addingProduct, setAddingProduct] = useState(false)
  const [newCategory, setNewCategory] = useState('')
  const departmentsQuery = useQuery({ queryKey: ['departments'], queryFn: () => getDepartments() })
  const selectedDepartment = departmentsQuery.data?.find((item) => item.code === department)
  const categoriesQuery = useQuery({ queryKey: ['categories', selectedDepartment?.id], queryFn: () => getCategories(selectedDepartment!.id), enabled: Boolean(selectedDepartment?.id) })
  const productsQuery = useQuery({
    queryKey: ['products', department, search, categoryFilter, showInactive],
    queryFn: () => getProducts({ search: search || undefined, department, category_id: categoryFilter ? Number(categoryFilter) : undefined, is_active: showInactive ? undefined : true }),
  })
  const categoryMutation = useMutation({
    mutationFn: () => createCategory({ department_id: selectedDepartment!.id, name: newCategory.trim(), is_active: true }),
    onSuccess: () => { setNewCategory(''); void queryClient.invalidateQueries({ queryKey: ['categories', selectedDepartment?.id] }) },
  })
  const categoryToggleMutation = useMutation({
    mutationFn: (category: Category) => updateCategory(category.id, { department_id: category.department_id, name: category.name, is_active: !category.is_active }),
    onSuccess: () => { void queryClient.invalidateQueries({ queryKey: ['categories', selectedDepartment?.id] }) },
  })
  useEffect(() => { setCategoryFilter(''); setAddingProduct(false); setEditingProduct(null) }, [department])
  return (
    <>
      <PageHeader
        title="Product catalog"
        description="Manage one shared catalog while keeping Women's and Men's departments clearly separated."
        actions={
          <div className="flex gap-2">
            <Link
              to="/catalog/labels"
              className="rounded border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 shadow-2xs flex items-center gap-1.5 transition-colors"
            >
              <TagIcon className="w-3.5 h-3.5 text-slate-500" />
              <span>Barcode Labels</span>
            </Link>
            {editable && (
              <button
                type="button"
                onClick={() => { setAddingProduct(true); setEditingProduct(null) }}
                className="rounded bg-slate-900 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-slate-800 shadow-2xs flex items-center gap-1.5 transition-colors"
              >
                <PlusIcon className="w-3.5 h-3.5" />
                <span>Add Product</span>
              </button>
            )}
          </div>
        }
      />
      <div className="space-y-6">
        <div className="inline-flex rounded-md border border-slate-200 bg-white p-0.5 shadow-xs">
          <button
            type="button"
            onClick={() => setDepartment('women')}
            className={`rounded px-4 py-1.5 text-xs font-medium transition-colors ${
              department === 'women'
                ? 'bg-slate-900 text-white'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
          >
            Women's Department
          </button>
          <button
            type="button"
            onClick={() => setDepartment('men')}
            className={`rounded px-4 py-1.5 text-xs font-medium transition-colors ${
              department === 'men'
                ? 'bg-slate-900 text-white'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50'
            }`}
          >
            Men's Department
          </button>
        </div>
        <div key={department} className="space-y-6 tab-content-slide">
        {editable && (addingProduct || editingProduct) && <ProductForm categories={categoriesQuery.data ?? []} initial={editingProduct} onSaved={() => { setAddingProduct(false); setEditingProduct(null) }} onCancel={() => { setAddingProduct(false); setEditingProduct(null) }} />}
        <section className="rounded-lg border border-line bg-white p-5"><div className="flex flex-wrap items-end gap-3"><label className="min-w-56 flex-1 text-sm font-medium">Search products<input className={inputClass} placeholder="Name or description" value={search} onChange={(event) => setSearch(event.target.value)} /></label><label className="min-w-48 text-sm font-medium">Category<select className={inputClass} value={categoryFilter} onChange={(event) => setCategoryFilter(event.target.value)}><option value="">All categories</option>{(categoriesQuery.data ?? []).map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}</select></label><label className="flex items-center gap-2 pb-2 text-sm text-muted"><input type="checkbox" checked={showInactive} onChange={(event) => setShowInactive(event.target.checked)} /> Show inactive</label></div></section>
        {editable && selectedDepartment && <section className="rounded-lg border border-line bg-white p-5"><div className="flex flex-wrap items-end justify-between gap-3"><div><h2 className="font-semibold text-ink-950">{selectedDepartment.name} categories</h2><p className="mt-1 text-sm text-muted">Categories are shared catalog data scoped to this department.</p></div><form onSubmit={(event) => { event.preventDefault(); categoryMutation.mutate() }} className="flex gap-2"><input required minLength={2} maxLength={100} className="rounded-md border border-line px-3 py-2 text-sm" placeholder="New category" value={newCategory} onChange={(event) => setNewCategory(event.target.value)} /><button disabled={categoryMutation.isPending} className="rounded-md border border-accent-600 px-3 py-2 text-sm font-semibold text-accent-600">Add</button></form></div><div className="mt-4 flex flex-wrap gap-2">{(categoriesQuery.data ?? []).map((category) => <button key={category.id} onClick={() => categoryToggleMutation.mutate(category)} className={`rounded-full border px-3 py-1.5 text-xs ${category.is_active ? 'border-line text-ink-800' : 'border-dashed border-muted text-muted line-through'}`}>{category.name}</button>)}</div>{categoryMutation.error && <p className="mt-3 text-sm text-bad">{errorMessage(categoryMutation.error, 'Category could not be added.')}</p>}</section>}
        {productsQuery.error && <p role="alert" className="rounded-lg border border-line bg-bad-bg px-5 py-4 text-sm text-bad">{errorMessage(productsQuery.error, 'Products could not be loaded.')}</p>}
        {productsQuery.isLoading && <p className="text-sm text-muted">Loading products…</p>}
        {!productsQuery.isLoading && productsQuery.data?.items.length === 0 && <div className="rounded-lg border border-dashed border-line bg-white p-10 text-center"><p className="font-semibold text-ink-950">No products in this view</p><p className="mt-1 text-sm text-muted">Add a product or adjust the search/filter.</p></div>}
        <div className="space-y-4">{productsQuery.data?.items.map((product) => <ProductCard key={product.id} product={product} editable={editable} onEdit={() => { setEditingProduct(product); setAddingProduct(false) }} onRefresh={() => void queryClient.invalidateQueries({ queryKey: ['products'] })} />)}</div>
        </div>
      </div>
    </>
  )
}
