import type { ComponentType, SVGProps } from 'react'
import {
  CatalogIcon,
  CoinsIcon,
  HomeIcon,
  InventoryIcon,
  PackageIcon,
  PulseIcon,
  ReceiptIcon,
  RotateCcwIcon,
  SettingsIcon,
  ShoppingCartIcon,
  TagIcon,
  TrendingUpIcon,
  UsersIcon,
} from '@/components/icons'

export interface NavItem {
  label: string
  to: string
  icon: ComponentType<SVGProps<SVGSVGElement>>
  end?: boolean
  badge?: string
}

export interface NavSection {
  title: string
  items: NavItem[]
}

export const navigationSections: NavSection[] = [
  {
    title: 'OPERATIONS',
    items: [
      { label: 'Point of Sale (POS)', to: '/pos', icon: ShoppingCartIcon },
      { label: 'Overview', to: '/', icon: HomeIcon, end: true },
      { label: 'Sales Orders', to: '/sales', icon: ReceiptIcon },
      { label: 'Invoices & Billing', to: '/invoices', icon: ReceiptIcon },
      { label: 'Returns & Refunds', to: '/returns', icon: RotateCcwIcon },
    ],
  },
  {
    title: 'CATALOG & INVENTORY',
    items: [
      { label: 'Product Catalog', to: '/catalog/products', icon: CatalogIcon },
      { label: 'Barcode Printing', to: '/catalog/labels', icon: TagIcon },
      { label: 'Stock Ledger', to: '/inventory', icon: InventoryIcon },
      { label: 'Purchase Orders', to: '/purchasing', icon: PackageIcon },
      { label: 'Customers', to: '/customers', icon: UsersIcon },
    ],
  },
  {
    title: 'FINANCIAL MANAGEMENT',
    items: [
      { label: 'Gross Profit (WAC)', to: '/reports/gross-profit', icon: TrendingUpIcon },
      { label: 'Operating Expenses', to: '/expenses', icon: CoinsIcon },
      { label: 'Reports & Analytics', to: '/reports', icon: PulseIcon },
    ],
  },
  {
    title: 'ADMINISTRATION',
    items: [
      { label: 'Business Profile', to: '/settings/business', icon: SettingsIcon },
      { label: 'System Diagnostics', to: '/system', icon: PulseIcon },
    ],
  },
]

export const navigation: NavItem[] = navigationSections.flatMap((s) => s.items)
