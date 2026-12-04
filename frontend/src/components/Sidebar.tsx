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
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  X,
} from 'lucide-react'
import { useEffect, useState } from 'react'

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

const SIDEBAR_STORAGE_KEY = 'vistaar-sidebar-collapsed'

export function Sidebar({
  activeTab,
  onSelectTab,
  mobileOpen = false,
  onCloseMobile,
}: SidebarProps) {
  const [collapsed, setCollapsed] = useState<boolean>(() => {
    try {
      return localStorage.getItem(SIDEBAR_STORAGE_KEY) === 'true'
    } catch {
      return false
    }
  })

  useEffect(() => {
    try {
      localStorage.setItem(SIDEBAR_STORAGE_KEY, String(collapsed))
    } catch {
      // Ignore storage errors in restricted environments
    }
  }, [collapsed])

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

  const renderSidebar = (isCollapsed: boolean, isMobile = false) => {
    const renderItem = (item: NavItem) => {
      const Icon = item.icon
      const isActive = activeTab === item.id
      return (
        <button
          key={item.id}
          type="button"
          onClick={() => handleSelect(item.id)}
          title={isCollapsed ? item.label : undefined}
          aria-label={item.label}
          className={`group relative w-full flex items-center ${
            isCollapsed ? 'justify-center px-0' : 'gap-3 px-3'
          } py-2 rounded-lg text-[13px] font-medium transition-all duration-200 ${
            isActive
              ? 'bg-[#1B1D22] text-[#F4F4F5] border border-white/[0.06] shadow-sm'
              : 'text-[#8A8F98] hover:text-[#E4E4E7] hover:bg-white/[0.03] border border-transparent'
          }`}
        >
          <Icon
            className={`w-4 h-4 shrink-0 transition-colors duration-200 ${
              isActive ? 'text-[#F4F4F5]' : 'text-[#6B7280] group-hover:text-[#D1D5DB]'
            }`}
          />
          <span
            className={`truncate whitespace-nowrap transition-all duration-200 ${
              isCollapsed ? 'w-0 opacity-0 overflow-hidden' : 'w-auto opacity-100'
            }`}
          >
            {item.label}
          </span>
          {isCollapsed && (
            <span
              role="tooltip"
              className="pointer-events-none absolute left-full ml-3 z-50 px-2.5 py-1.5 rounded-md bg-[#181A1F] border border-white/[0.08] text-[12px] font-medium text-[#F4F4F5] whitespace-nowrap shadow-lg opacity-0 -translate-x-1 group-hover:opacity-100 group-hover:translate-x-0 transition-all duration-150"
            >
              {item.label}
            </span>
          )}
        </button>
      )
    }

    return (
      <aside
        className={`${
          isCollapsed ? 'w-[68px]' : 'w-[220px]'
        } shrink-0 bg-[#0B0C0E] border-r border-white/[0.07] flex flex-col justify-between min-h-screen select-none transition-[width] duration-300 ease-[cubic-bezier(0.22,1,0.36,1)]`}
      >
        <div>
          {/* Brand Header */}
          <div
            className={`pt-5 pb-4 flex items-center ${
              isCollapsed ? 'justify-center px-2' : 'justify-between px-4'
            } transition-all duration-300`}
          >
            <div
              className={`overflow-hidden whitespace-nowrap transition-all duration-200 ${
                isCollapsed ? 'w-0 opacity-0' : 'w-auto opacity-100'
              }`}
            >
              <div className="text-[15px] font-semibold tracking-tight text-[#F4F4F5]">
                Vistaar
              </div>
              <div className="text-[11px] text-[#6B7280] mt-0.5">
                NHAI DPR Workbench
              </div>
            </div>
            {isMobile && onCloseMobile ? (
              <button
                type="button"
                onClick={onCloseMobile}
                aria-label="Close navigation menu"
                className="lg:hidden p-2 rounded-md text-[#8A8F98] hover:text-white hover:bg-white/[0.05] transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setCollapsed((prev) => !prev)}
                aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
                aria-expanded={!isCollapsed}
                title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
                className="hidden lg:flex items-center justify-center p-1.5 rounded-md text-[#8A8F98] hover:text-[#F4F4F5] hover:bg-white/[0.06] transition-colors duration-150"
              >
                {isCollapsed ? (
                  <PanelLeftOpen className="w-4 h-4" />
                ) : (
                  <PanelLeftClose className="w-4 h-4" />
                )}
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
          <div
            title={isCollapsed ? 'PIU Ekta Nagar — Team Workspace' : undefined}
            className={`flex items-center ${
              isCollapsed ? 'justify-center px-0' : 'justify-between px-2'
            } py-1.5 rounded-lg hover:bg-white/[0.03] transition-all duration-200 cursor-default`}
          >
            <div className="flex items-center gap-2.5 min-w-0">
              <div className="w-7 h-7 rounded-full bg-[#1F2228] border border-white/[0.08] flex items-center justify-center text-[11px] font-medium text-[#D1D5DB] shrink-0">
                NH
              </div>
              <div
                className={`min-w-0 overflow-hidden whitespace-nowrap transition-all duration-200 ${
                  isCollapsed ? 'w-0 opacity-0' : 'w-auto opacity-100'
                }`}
              >
                <div className="text-[12px] font-medium text-[#E4E4E7] truncate">
                  PIU Ekta Nagar
                </div>
                <div className="text-[10px] text-[#6B7280] truncate">
                  Team Workspace
                </div>
              </div>
            </div>
            <ChevronDown
              className={`w-3.5 h-3.5 text-[#6B7280] shrink-0 transition-all duration-200 ${
                isCollapsed ? 'w-0 opacity-0 overflow-hidden' : 'opacity-100'
              }`}
            />
          </div>
        </div>
      </aside>
    )
  }

  return (
    <>
      <div className="hidden lg:flex">{renderSidebar(collapsed, false)}</div>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-10 flex">{renderSidebar(false, true)}</div>
        </div>
      )}
    </>
  )
}
