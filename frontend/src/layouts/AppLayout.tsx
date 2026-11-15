import { useEffect, useState } from 'react'
import { Link, Outlet, useLocation } from 'react-router-dom'
import { CloseIcon, MenuIcon, ShoppingCartIcon } from '@/components/icons'
import { Sidebar } from '@/components/Sidebar'

export function AppLayout() {
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)

  useEffect(() => {
    if (!menuOpen) return
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [menuOpen])

  return (
    <div className="min-h-screen bg-[#f8f7f4] text-[#191c1b] flex flex-col">
      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 hidden w-64 lg:block z-30 shadow-xs">
        <Sidebar />
      </aside>

      {/* Top Console Header */}
      <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-[#e8e6df] bg-white/90 backdrop-blur-md px-4 lg:pl-68 lg:pr-8">
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={() => setMenuOpen(true)}
            aria-label="Open navigation menu"
            aria-expanded={menuOpen}
            className="rounded p-1.5 text-[#5e6662] hover:bg-[#f2f0ea] lg:hidden"
          >
            <MenuIcon />
          </button>

          <div className="flex items-center gap-2 text-xs">
            <span className="font-semibold text-[#191c1b]">Boutique Console</span>
            <span className="text-[#aba89e]">/</span>
            <span className="text-[#5e6662]">Live Operations</span>
          </div>
        </div>

        {/* Right Status & Actions */}
        <div className="flex items-center gap-3.5">
          <div className="hidden sm:flex items-center gap-2 text-xs text-[#5e6662]">
            <span className="h-2 w-2 rounded-full bg-[#059669]" />
            <span>Database Online</span>
            <span className="text-[#d8d6cd]">|</span>
            <span className="font-mono text-[11px] font-semibold text-[#92580a] bg-[#fef9ed] border border-[#fde68a] px-1.5 py-0.5 rounded">
              PKR
            </span>
          </div>

          <Link
            to="/pos"
            className="inline-flex items-center gap-1.5 rounded bg-[#064e3b] px-3.5 py-1.5 text-xs font-medium text-white hover:bg-[#043d2e] transition-colors shadow-xs"
          >
            <ShoppingCartIcon className="w-3.5 h-3.5" />
            <span>Point of Sale</span>
          </Link>
        </div>
      </header>

      {/* Mobile drawer */}
      {menuOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden" id="mobile-menu">
          <div className="relative w-64 max-w-[85%]">
            <Sidebar onNavigate={() => setMenuOpen(false)} />
            <button
              type="button"
              onClick={() => setMenuOpen(false)}
              aria-label="Close menu"
              autoFocus
              className="absolute right-3 top-3.5 rounded p-1.5 text-[#7d9b8e] hover:bg-[#0a2e23] hover:text-white"
            >
              <CloseIcon />
            </button>
          </div>
          <button
            type="button"
            aria-label="Close menu backdrop"
            tabIndex={-1}
            onClick={() => setMenuOpen(false)}
            className="flex-1 bg-[#051f18]/40 backdrop-blur-xs"
          />
        </div>
      )}

      {/* Main Content Area */}
      <main className="flex-1 lg:pl-64">
        <div className="mx-auto max-w-7xl px-4 py-6 sm:px-8 sm:py-8">
          <div key={location.pathname} className="page-tab-slide-enter">
            <Outlet />
          </div>
        </div>
      </main>
    </div>
  )
}
