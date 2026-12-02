import { Bell, Search } from 'lucide-react'

interface HeaderProps {
  projectLabel: string
  activeTabLabel: string
  searchQuery: string
  onSearchChange: (value: string) => void
}

export function Header({
  projectLabel,
  activeTabLabel,
  searchQuery,
  onSearchChange,
}: HeaderProps) {
  return (
    <header className="h-14 border-b border-white/[0.07] px-6 flex items-center justify-between bg-[#0A0B0D] shrink-0">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-[13px]">
        <span className="text-[#6B7280]">Projects</span>
        <span className="text-[#4B5563]">/</span>
        <span className="text-[#9CA3AF]">{projectLabel}</span>
        <span className="text-[#4B5563]">/</span>
        <span className="text-[#F4F4F5] font-medium">{activeTabLabel}</span>
      </div>

      {/* Right Controls */}
      <div className="flex items-center gap-3">
        <div className="relative flex items-center">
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
