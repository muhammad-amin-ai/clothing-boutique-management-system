import { lazy, Suspense, type ReactNode } from 'react'
import { createBrowserRouter } from 'react-router-dom'
import { ProtectedRoute } from '@/components/ProtectedRoute'
import { AppLayout } from '@/layouts/AppLayout'

const DashboardPage = lazy(() => import('@/pages/DashboardPage').then(({ DashboardPage }) => ({ default: DashboardPage })))
const BusinessProfilePage = lazy(() => import('@/pages/BusinessProfilePage').then(({ BusinessProfilePage }) => ({ default: BusinessProfilePage })))
const LoginPage = lazy(() => import('@/pages/LoginPage').then(({ LoginPage }) => ({ default: LoginPage })))
const NotFoundPage = lazy(() => import('@/pages/NotFoundPage').then(({ NotFoundPage }) => ({ default: NotFoundPage })))
const ProductCatalogPage = lazy(() => import('@/pages/ProductCatalogPage').then(({ ProductCatalogPage }) => ({ default: ProductCatalogPage })))
const InventoryPage = lazy(() => import('@/pages/InventoryPage').then(({ InventoryPage }) => ({ default: InventoryPage })))
const PurchasingPage = lazy(() => import('@/pages/PurchasingPage').then(({ PurchasingPage }) => ({ default: PurchasingPage })))
const CustomersPage = lazy(() => import('@/pages/CustomersPage').then(({ CustomersPage }) => ({ default: CustomersPage })))
const SalesPage = lazy(() => import('@/pages/SalesPage').then(({ SalesPage }) => ({ default: SalesPage })))
const InvoicesPage = lazy(() => import('@/pages/InvoicesPage').then(({ InvoicesPage }) => ({ default: InvoicesPage })))
const GrossProfitPage = lazy(() => import('@/pages/GrossProfitPage').then(({ GrossProfitPage }) => ({ default: GrossProfitPage })))
const ReportsPage = lazy(() => import('@/pages/ReportsPage').then(({ ReportsPage }) => ({ default: ReportsPage })))
const RouteErrorPage = lazy(() => import('@/pages/RouteErrorPage').then(({ RouteErrorPage }) => ({ default: RouteErrorPage })))
const SystemStatusPage = lazy(() => import('@/pages/SystemStatusPage').then(({ SystemStatusPage }) => ({ default: SystemStatusPage })))
const POSPage = lazy(() => import('@/pages/POSPage').then(({ POSPage }) => ({ default: POSPage })))
const ReturnsPage = lazy(() => import('@/pages/ReturnsPage').then(({ ReturnsPage }) => ({ default: ReturnsPage })))
const ExpensesPage = lazy(() => import('@/pages/ExpensesPage').then(({ ExpensesPage }) => ({ default: ExpensesPage })))
const BarcodeLabelsPage = lazy(() => import('@/pages/BarcodeLabelsPage').then(({ BarcodeLabelsPage }) => ({ default: BarcodeLabelsPage })))

function PageFallback() {
  return <div className="flex min-h-48 items-center justify-center text-sm text-muted">Loading page…</div>
}

function PageBoundary({ children }: { children: ReactNode }) {
  return <Suspense fallback={<PageFallback />}>{children}</Suspense>
}

export const router = createBrowserRouter([
  {
    path: '/',
    element: (
      <PageBoundary>
        <ProtectedRoute>
          <AppLayout />
        </ProtectedRoute>
      </PageBoundary>
    ),
    errorElement: <PageBoundary><RouteErrorPage /></PageBoundary>,
    children: [
      { index: true, element: <DashboardPage /> },
      { path: 'pos', element: <POSPage /> },
      { path: 'system', element: <SystemStatusPage /> },
      { path: 'settings/business', element: <BusinessProfilePage /> },
      { path: 'catalog/products', element: <ProductCatalogPage /> },
      { path: 'catalog/labels', element: <BarcodeLabelsPage /> },
      { path: 'inventory', element: <InventoryPage /> },
      { path: 'purchasing', element: <PurchasingPage /> },
      { path: 'customers', element: <CustomersPage /> },
      { path: 'customers/:customerId', element: <CustomersPage /> },
      { path: 'sales', element: <SalesPage /> },
      { path: 'sales/:saleId', element: <SalesPage /> },
      { path: 'returns', element: <ReturnsPage /> },
      { path: 'invoices', element: <InvoicesPage /> },
      { path: 'invoices/:invoiceId', element: <InvoicesPage /> },
      { path: 'expenses', element: <ExpensesPage /> },
      { path: 'reports/gross-profit', element: <GrossProfitPage /> },
      { path: 'reports', element: <ReportsPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
  { path: '/login', element: <PageBoundary><LoginPage /></PageBoundary> },
])
