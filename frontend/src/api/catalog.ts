import { apiClient } from '@/api/client'
import type {
  Category,
  CategoryInput,
  Department,
  Product,
  ProductInput,
  ProductListResponse,
  ProductVariant,
  ProductVariantInput,
} from '@/types/api'

export async function getDepartments(includeInactive = false): Promise<Department[]> {
  const { data } = await apiClient.get<Department[]>('/departments', { params: { include_inactive: includeInactive } })
  return data
}

export async function getCategories(departmentId: number, includeInactive = false): Promise<Category[]> {
  const { data } = await apiClient.get<Category[]>('/categories', { params: { department_id: departmentId, include_inactive: includeInactive } })
  return data
}

export async function createCategory(payload: CategoryInput): Promise<Category> {
  const { data } = await apiClient.post<Category>('/categories', payload)
  return data
}

export async function updateCategory(id: number, payload: CategoryInput): Promise<Category> {
  const { data } = await apiClient.put<Category>(`/categories/${id}`, payload)
  return data
}

export async function getProducts(params: { search?: string; department?: string; category_id?: number; is_active?: boolean }): Promise<ProductListResponse> {
  const { data } = await apiClient.get<ProductListResponse>('/products', { params })
  return data
}

export async function createProduct(payload: ProductInput): Promise<Product> {
  const { data } = await apiClient.post<Product>('/products', payload)
  return data
}

export async function updateProduct(id: number, payload: ProductInput): Promise<Product> {
  const { data } = await apiClient.put<Product>(`/products/${id}`, payload)
  return data
}

export async function deactivateProduct(id: number): Promise<Product> {
  const { data } = await apiClient.delete<Product>(`/products/${id}`)
  return data
}

export async function createVariant(productId: number, payload: ProductVariantInput): Promise<ProductVariant> {
  const { data } = await apiClient.post<ProductVariant>(`/products/${productId}/variants`, payload)
  return data
}

export async function updateVariant(productId: number, variantId: number, payload: ProductVariantInput): Promise<ProductVariant> {
  const { data } = await apiClient.put<ProductVariant>(`/products/${productId}/variants/${variantId}`, payload)
  return data
}

export async function deactivateVariant(productId: number, variantId: number): Promise<ProductVariant> {
  const { data } = await apiClient.delete<ProductVariant>(`/products/${productId}/variants/${variantId}`)
  return data
}
