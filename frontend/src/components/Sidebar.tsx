import {
  CheckCircle2,
  ChevronDown,
  ClipboardCheck,
  Database,
  FileBarChart2,
  FileText,
  Flag,
  FolderKanban,
  Home,
  Settings,
  X,
} from 'lucide-react'
import { useEffect } from 'react'

export type NavTabId =
  | 'overview'
  | 'documents'
  | 'extraction'
  | 'validation'
  | 'findings'
  | 'workbench'
  | 'reports'
  | 'settings'
  | 'projects'

interface NavItem {
  id: NavTabId
  label: string
  icon: typeof Home
}

const PRIMARY_NAV: NavItem[] = [
  { id: 'overview', label: 'Overview', icon: Home },
  { id: 'documents', label: 'Documents', icon: FileText },
  { id: 'extraction', label: 'Extraction', icon: Database },
  { id: 'validation', label: 'Validation', icon: CheckCircle2 },
  { id: 'findings', label: 'Findings', icon: Flag },
  { id: 'workbench', label: 'Review Workbench', icon: ClipboardCheck },
  { id: 'reports', label: 'Reports', icon: FileBarChart2 },
  { id: 'settings', label: 'Settings', icon: Settings },
]

const SECONDARY_NAV: NavItem[] = [
  { id: 'projects', label: 'Projects', icon: FolderKanban },
]

interface SidebarProps {
  activeTab: NavTabId
  onSelectTab: (tab: NavTabId) => void
  mobileOpen?: boolean
  onCloseMobile?: () => void
}

export function Sidebar({
  activeTab,
  onSelectTab,
  mobileOpen = false,
  onCloseMobile,
}: SidebarProps) {
  useEffect(() => {
    if (!mobileOpen) return
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = prev
    }
  }, [mobileOpen])

  const handleSelect = (id: NavTabId) => {
    onSelectTab(id)
    onCloseMobile?.()
  }

  const renderItem = (item: NavItem) => {
    const Icon = item.icon
    const isActive = activeTab === item.id
    return (
      <button
        key={item.id}
        type="button"
        onClick={() => handleSelect(item.id)}
        className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-[13px] font-medium transition-colors ${
          isActive
            ? 'bg-[#1B1D22] text-[#F4F4F5] border border-white/[0.06]'
            : 'text-[#8A8F98] hover:text-[#E4E4E7] hover:bg-white/[0.03] border border-transparent'
        }`}
      >
        <Icon className={`w-4 h-4 shrink-0 ${isActive ? 'text-[#F4F4F5]' : 'text-[#6B7280]'}`} />
        <span className="truncate">{item.label}</span>
      </button>
    )
  }

  const sidebarContent = (
    <aside className="w-[220px] shrink-0 bg-[#0B0C0E] border-r border-white/[0.07] flex flex-col justify-between min-h-screen select-none">
      <div>
        {/* Brand Header */}
        <div className="px-4 pt-5 pb-4 flex items-center justify-between">
          <div>
            <div className="text-[15px] font-semibold tracking-tight text-[#F4F4F5]">
              Vistaar
            </div>
            <div className="text-[11px] text-[#6B7280] mt-0.5">
              NHAI DPR Workbench
            </div>
          </div>
          {onCloseMobile && (
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Close navigation menu"
              className="lg:hidden p-2 rounded-md text-[#8A8F98] hover:text-white"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        {/* Main Nav */}
        <nav className="px-2.5 space-y-0.5">
          {PRIMARY_NAV.map(renderItem)}
        </nav>

        <div className="my-3 mx-3 border-t border-white/[0.07]" />

        {/* Secondary Nav */}
        <nav className="px-2.5 space-y-0.5">
          {SECONDARY_NAV.map(renderItem)}
        </nav>
      </div>

      {/* Bottom Workspace Profile */}
      <div className="p-3 border-t border-white/[0.07]">
        <div className="flex items-center justify-between px-2 py-1.5 rounded-lg hover:bg-white/[0.03] transition-colors cursor-default">
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="w-7 h-7 rounded-full bg-[#1F2228] border border-white/[0.08] flex items-center justify-center text-[11px] font-medium text-[#D1D5DB] shrink-0">
              NH
            </div>
            <div className="min-w-0">
              <div className="text-[12px] font-medium text-[#E4E4E7] truncate">
                PIU Ekta Nagar
              </div>
              <div className="text-[10px] text-[#6B7280] truncate">
                Team Workspace
              </div>
            </div>
          </div>
          <ChevronDown className="w-3.5 h-3.5 text-[#6B7280] shrink-0" />
        </div>
      </div>
    </aside>
  )

  return (
    <>
      <div className="hidden lg:flex">{sidebarContent}</div>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-10 flex">{sidebarContent}</div>
        </div>
      )}
    </>
  )
}
