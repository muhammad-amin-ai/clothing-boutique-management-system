import { NavLink } from 'react-router-dom'
import { useAuth } from '@/auth/AuthContext'
import { navigationSections } from '@/config/navigation'

interface SidebarProps {
  onNavigate?: () => void
}

export function Sidebar({ onNavigate }: SidebarProps) {
  const { user, logout } = useAuth()

  return (
    <div className="flex h-full flex-col bg-[#051f18] text-[#c9d6cf] border-r border-[#0d3429] select-none">
      {/* Brand Header */}
      <div className="px-5 py-4 border-b border-[#0d3429] flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-8 w-8 items-center justify-center rounded bg-gradient-to-br from-[#0c3f32] to-[#04241b] border border-[#d4973b]/40 text-[#f6d78a] font-bold text-xs tracking-wider shadow-xs">
            LT
          </div>
          <div>
            <h1 className="text-sm font-semibold tracking-tight text-white leading-none">
              Luxe Threads
            </h1>
            <span className="text-[11px] text-[#7d9b8e] font-normal">
              Boutique Management
            </span>
          </div>
        </div>
        <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-[#0b2b22] text-[#e6b764] border border-[#d4973b]/30">
          v1.0
        </span>
      </div>

      {/* Nav List with Modern Luxury Sections */}
      <nav aria-label="Main Navigation" className="flex-1 overflow-y-auto px-2.5 py-4 space-y-5">
        {navigationSections.map((section) => (
          <div key={section.title} className="space-y-0.5">
            <h2 className="px-2.5 text-[10px] font-semibold tracking-wider uppercase text-[#69887b] mb-1.5">
              {section.title}
            </h2>
            <ul className="space-y-0.5">
              {section.items.map(({ label, to, icon: NavIcon, end, badge }) => (
                <li key={to}>
                  <NavLink
                    to={to}
                    end={end}
                    onClick={onNavigate}
                    className={({ isActive }) =>
                      [
                        'group flex items-center justify-between rounded px-2.5 py-1.5 text-xs font-medium transition-colors',
                        isActive
                          ? 'bg-[#0d3f32] text-white font-semibold shadow-xs border-l-2 border-[#d4973b]'
                          : 'text-[#bed0c7] hover:bg-[#0a2e23] hover:text-white',
                      ].join(' ')
                    }
                  >
                    <div className="flex items-center gap-2.5">
                      <NavIcon className="w-4 h-4 text-[#7d9b8e] group-hover:text-[#a7f3d0]" />
                      <span>{label}</span>
                    </div>
                    {badge && (
                      <span className="rounded bg-[#08281e] px-1.5 py-0.5 text-[10px] font-medium text-[#e6b764] border border-[#d4973b]/30">
                        {badge}
                      </span>
                    )}
                  </NavLink>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </nav>

      {/* User Footer Profile */}
      {user && (
        <div className="border-t border-[#0d3429] bg-[#031712]/90 p-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded bg-[#0a3126] font-semibold text-[#f6d78a] border border-[#d4973b]/30 text-xs">
              {user.full_name.charAt(0).toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <p className="truncate text-xs font-medium text-white">{user.full_name}</p>
              <p className="truncate text-[11px] text-[#7d9b8e] capitalize">{user.role}</p>
            </div>
            <button
              type="button"
              onClick={() => void logout()}
              title="Sign out of system"
              className="rounded p-1.5 text-[#7d9b8e] hover:bg-[#0a2e23] hover:text-[#f6d78a] transition-colors"
            >
              <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.75} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
              </svg>
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
