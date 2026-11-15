import type { ReactNode } from 'react'

interface PageHeaderProps {
  title: string
  description?: string
  actions?: ReactNode
}

export function PageHeader({ title, description, actions }: PageHeaderProps) {
  return (
    <div className="mb-6 flex flex-wrap items-center justify-between gap-4 border-b border-[#e8e6df] pb-4">
      <div>
        <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-[#191c1b]">{title}</h1>
        {description && <p className="mt-1 text-xs sm:text-sm text-[#5e6662]">{description}</p>}
      </div>
      {actions && <div className="flex items-center gap-2">{actions}</div>}
    </div>
  )
}
