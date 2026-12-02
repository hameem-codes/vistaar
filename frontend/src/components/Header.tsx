import { Bell, Menu, Search } from 'lucide-react'

interface HeaderProps {
  projectLabel: string
  activeTabLabel: string
  searchQuery: string
  onSearchChange: (value: string) => void
  onOpenMobileMenu?: () => void
}

export function Header({
  projectLabel,
  activeTabLabel,
  searchQuery,
  onSearchChange,
  onOpenMobileMenu,
}: HeaderProps) {
  return (
    <header className="h-14 border-b border-white/[0.07] px-4 sm:px-6 flex items-center justify-between bg-[#0A0B0D] shrink-0 gap-2">
      {/* Breadcrumb + Mobile Menu Trigger */}
      <div className="flex items-center gap-2 text-[13px] min-w-0">
        {onOpenMobileMenu && (
          <button
            type="button"
            onClick={onOpenMobileMenu}
            aria-label="Open navigation menu"
            className="lg:hidden -ml-1.5 flex h-10 w-10 items-center justify-center rounded-md text-[#9CA3AF] hover:text-[#F4F4F5] hover:bg-white/[0.04]"
          >
            <Menu className="w-5 h-5" />
          </button>
        )}
        <span className="hidden sm:inline text-[#6B7280]">Projects</span>
        <span className="hidden sm:inline text-[#4B5563]">/</span>
        <span className="hidden md:inline text-[#9CA3AF]">{projectLabel}</span>
        <span className="hidden md:inline text-[#4B5563]">/</span>
        <span className="truncate text-[#F4F4F5] font-medium">{activeTabLabel}</span>
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-2 sm:gap-3 shrink-0">
        <div className="relative hidden md:flex items-center">
          <Search className="w-3.5 h-3.5 text-[#6B7280] absolute left-3 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search or run a command..."
            className="w-[260px] h-8 pl-8 pr-12 rounded-md bg-[#121316] border border-white/[0.08] text-[12px] text-[#E4E4E7] placeholder:text-[#6B7280] focus:outline-none focus:border-white/[0.2]"
          />
          <span className="absolute right-2.5 text-[10px] text-[#6B7280] font-mono">
            Ctrl K
          </span>
        </div>

        <button
          type="button"
          title="Notifications"
          className="w-8 h-8 rounded-md flex items-center justify-center text-[#9CA3AF] hover:text-[#F4F4F5] hover:bg-white/[0.04] transition-colors"
        >
          <Bell className="w-4 h-4" />
        </button>

        <div
          title="NHAI Officer Profile"
          className="w-8 h-8 rounded-full bg-[#1C1E24] border border-white/[0.1] flex items-center justify-center text-[11px] font-medium text-[#E4E4E7]"
        >
          SS
        </div>
      </div>
    </header>
  )
}
