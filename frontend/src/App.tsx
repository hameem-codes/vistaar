import { useCallback, useEffect, useState } from 'react'
import { fetchProjects, getProjectGeneration, loadOverviewData, OverviewDataBundle, setActiveProjectId } from './api/vistaar'
import { Header } from './components/Header'
import { NavTabId, Sidebar } from './components/Sidebar'
import { DocumentsPage } from './pages/DocumentsPage'
import { ExtractionPage } from './pages/ExtractionPage'
import { FindingsPage } from './pages/FindingsPage'
import { OverviewPage } from './pages/OverviewPage'
import { ProjectsPage } from './pages/ProjectsPage'
import { ReportsPage } from './pages/ReportsPage'
import { ReviewWorkbenchPage } from './pages/ReviewWorkbenchPage'
import { SettingsPage } from './pages/SettingsPage'
import { ValidationPage } from './pages/ValidationPage'

const TAB_LABELS: Record<NavTabId, string> = {
  overview: 'Overview',
  documents: 'Documents',
  extraction: 'Extraction',
  validation: 'Validation',
  findings: 'Findings',
  workbench: 'Review Workbench',
  reports: 'Reports',
  settings: 'Settings',
  projects: 'Projects',
}

export function App() {
  const [activeTab, setActiveTab] = useState<NavTabId>('overview')
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [data, setData] = useState<OverviewDataBundle | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refresh = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      try {
        const projRes = await fetchProjects()
        setActiveProjectId(projRes.active_project_id)
      } catch {
        // Preserve default NH-753B compatibility if project registry is unavailable
      }
      const gen = getProjectGeneration()
      const bundle = await loadOverviewData()
      if (gen === getProjectGeneration()) {
        setData(bundle)
      }
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') {
        return
      }
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refresh()
  }, [refresh])

  return (
    <div className="min-h-screen flex bg-[#0A0B0D] text-[#F4F4F5]">
      <Sidebar
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        mobileOpen={mobileNavOpen}
        onCloseMobile={() => setMobileNavOpen(false)}
      />

      <div className="flex-1 min-w-0 flex flex-col">
        <Header
          projectLabel="NH-753B DPR"
          activeTabLabel={TAB_LABELS[activeTab]}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          onOpenMobileMenu={() => setMobileNavOpen(true)}
        />

        <main className="flex-1 overflow-y-auto">
          {activeTab === 'overview' ? (
            <OverviewPage
              data={data}
              loading={loading}
              error={error}
              searchQuery={searchQuery}
              onRefresh={refresh}
              onNavigateTab={setActiveTab}
            />
          ) : activeTab === 'documents' ? (
            <DocumentsPage
              data={data}
              loading={loading}
              error={error}
              onRefresh={refresh}
            />
          ) : activeTab === 'extraction' ? (
            <ExtractionPage data={data} onRefresh={refresh} />
          ) : activeTab === 'validation' ? (
            <ValidationPage data={data} onRefresh={refresh} />
          ) : activeTab === 'findings' ? (
            <FindingsPage />
          ) : activeTab === 'workbench' ? (
            <ReviewWorkbenchPage />
          ) : activeTab === 'reports' ? (
            <ReportsPage data={data} />
          ) : activeTab === 'settings' ? (
            <SettingsPage />
          ) : activeTab === 'projects' ? (
            <ProjectsPage
              onOpenProject={setActiveTab}
              onProjectSelected={() => {
                setData(null)
                void refresh()
              }}
            />
          ) : (
            <div className="px-7 py-10 max-w-[900px]">
              <div className="rounded-xl bg-[#111317] border border-white/[0.08] p-6">
                <div className="text-[11px] font-medium uppercase tracking-wider text-[#6B7280]">
                  {TAB_LABELS[activeTab]}
                </div>
                <h1 className="text-[20px] font-semibold text-[#F4F4F5] mt-1">
                  {TAB_LABELS[activeTab]} screen not yet implemented
                </h1>
                <p className="text-[13px] text-[#8A8F98] mt-2">
                  Per the current milestone scope, only the Overview tab has been implemented.
                </p>
                <button
                  type="button"
                  onClick={() => setActiveTab('overview')}
                  className="mt-4 px-4 py-2 rounded-lg bg-[#1C1F26] hover:bg-[#242832] border border-white/[0.08] text-[12px] font-medium text-[#F4F4F5] transition-colors"
                >
                  Return to Overview
                </button>
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  )
}

export default App
