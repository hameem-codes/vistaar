import { useMemo, useState } from 'react'
import { FindingDetailsPanel } from '../components/findings/FindingDetailsPanel'
import { FindingsFilters } from '../components/findings/FindingsFilters'
import { FindingsHeader } from '../components/findings/FindingsHeader'
import { FindingsTable } from '../components/findings/FindingsTable'
import { FindingsTabFilter, FindingsTabs } from '../components/findings/FindingsTabs'
import {
  INITIAL_MOCK_FINDINGS,
  MockFinding,
  MockSourceReference,
} from '../data/findingsMockData'

export function FindingsPage() {
  const [findings, setFindings] = useState<MockFinding[]>(INITIAL_MOCK_FINDINGS)
  const [activeTab, setActiveTab] = useState<FindingsTabFilter>('all')

  const [searchQuery, setSearchQuery] = useState('')
  const [severityFilter, setSeverityFilter] = useState('all')
  const [checkFilter, setCheckFilter] = useState('all')
  const [documentFilter, setDocumentFilter] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')

  const [activeFindingId, setActiveFindingId] = useState<string | null>(
    INITIAL_MOCK_FINDINGS[0].id
  )
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [demoBanner, setDemoBanner] = useState<string | null>(null)

  const checkOptions = useMemo(
    () => Array.from(new Set(findings.map((f) => f.checkCategory))),
    [findings]
  )
  const documentOptions = useMemo(
    () => Array.from(new Set(findings.map((f) => f.primarySource.documentName))),
    [findings]
  )

  const confirmedCount = useMemo(
    () => findings.filter((f) => f.status === 'Confirmed').length,
    [findings]
  )
  const unverifiedCount = useMemo(
    () => findings.filter((f) => f.status === 'Unverified').length,
    [findings]
  )

  const filteredFindings = useMemo(() => {
    return findings.filter((f) => {
      if (activeTab === 'confirmed' && f.status !== 'Confirmed') return false
      if (activeTab === 'unverified' && f.status !== 'Unverified') return false
      if (severityFilter !== 'all' && f.severity !== severityFilter) return false
      if (checkFilter !== 'all' && f.checkCategory !== checkFilter) return false
      if (documentFilter !== 'all' && f.primarySource.documentName !== documentFilter)
        return false
      if (statusFilter !== 'all' && f.status !== statusFilter) return false
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase()
        if (
          !f.id.toLowerCase().includes(q) &&
          !f.title.toLowerCase().includes(q) &&
          !f.shortDescription.toLowerCase().includes(q) &&
          !f.primarySource.documentName.toLowerCase().includes(q)
        ) {
          return false
        }
      }
      return true
    })
  }, [
    findings,
    activeTab,
    severityFilter,
    checkFilter,
    documentFilter,
    statusFilter,
    searchQuery,
  ])

  const activeFinding =
    findings.find((f) => f.id === activeFindingId) ?? filteredFindings[0] ?? null

  const hasActiveFilters =
    searchQuery.trim() !== '' ||
    severityFilter !== 'all' ||
    checkFilter !== 'all' ||
    documentFilter !== 'all' ||
    statusFilter !== 'all'

  const handleClearFilters = () => {
    setSearchQuery('')
    setSeverityFilter('all')
    setCheckFilter('all')
    setDocumentFilter('all')
    setStatusFilter('all')
  }

  const handleToggleSelect = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]
    )
  }

  const handleToggleSelectAll = () => {
    const visibleIds = filteredFindings.map((f) => f.id)
    const allSelected =
      visibleIds.length > 0 && visibleIds.every((id) => selectedIds.includes(id))
    if (allSelected) {
      setSelectedIds((prev) => prev.filter((id) => !visibleIds.includes(id)))
    } else {
      setSelectedIds((prev) => Array.from(new Set([...prev, ...visibleIds])))
    }
  }

  const handleConfirmFinding = () => {
    const targets =
      selectedIds.length > 0 ? selectedIds : activeFinding ? [activeFinding.id] : []
    if (targets.length === 0) {
      setDemoBanner('Select at least one finding to confirm (frontend demonstration).')
      return
    }
    setFindings((prev) =>
      prev.map((f) => (targets.includes(f.id) ? { ...f, status: 'Confirmed' } : f))
    )
    setDemoBanner(
      `Frontend demo: Marked ${targets.join(', ')} as Confirmed in local mock state (no backend API called).`
    )
  }

  const handleExportReport = () => {
    const blob = new Blob([JSON.stringify(filteredFindings, null, 2)], {
      type: 'application/json',
    })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `vistaar_findings_mock_export_${activeTab}.json`
    a.click()
    URL.revokeObjectURL(url)
    setDemoBanner(
      `Frontend demo: Exported ${filteredFindings.length} filtered mock findings as JSON.`
    )
  }

  const handleSimulateOpenSource = (ref: MockSourceReference) => {
    setDemoBanner(
      `Frontend demo: Simulated opening "${ref.documentName}" at ${ref.location}.`
    )
  }

  return (
    <div className="px-7 py-6 w-full space-y-5">
      <FindingsHeader
        selectedCount={selectedIds.length}
        onConfirmSelected={handleConfirmFinding}
        onExportReport={handleExportReport}
      />

      <FindingsTabs
        activeTab={activeTab}
        onChangeTab={setActiveTab}
        totalCount={findings.length}
        confirmedCount={confirmedCount}
        unverifiedCount={unverifiedCount}
      />

      {demoBanner && (
        <div className="rounded-lg bg-[#14161A] border border-white/[0.1] px-4 py-2 text-[12px] text-[#E4E4E7] flex items-center justify-between gap-4">
          <span>{demoBanner}</span>
          <button
            type="button"
            onClick={() => setDemoBanner(null)}
            className="text-[#8A8F98] hover:text-[#F4F4F5] text-[11px] shrink-0 cursor-pointer"
          >
            Dismiss
          </button>
        </div>
      )}

      <FindingsFilters
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
        severityFilter={severityFilter}
        onSeverityChange={setSeverityFilter}
        checkFilter={checkFilter}
        onCheckChange={setCheckFilter}
        documentFilter={documentFilter}
        onDocumentChange={setDocumentFilter}
        statusFilter={statusFilter}
        onStatusChange={setStatusFilter}
        checkOptions={checkOptions}
        documentOptions={documentOptions}
        filteredCount={filteredFindings.length}
        hasActiveFilters={hasActiveFilters}
        onClearFilters={handleClearFilters}
      />

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        <div className="lg:col-span-8">
          <FindingsTable
            findings={filteredFindings}
            activeFindingId={activeFinding?.id ?? null}
            selectedIds={selectedIds}
            onSelectFinding={setActiveFindingId}
            onToggleSelect={handleToggleSelect}
            onToggleSelectAll={handleToggleSelectAll}
            onClearSelection={() => setSelectedIds([])}
          />
        </div>
        <div className="lg:col-span-4">
          <FindingDetailsPanel
            finding={activeFinding}
            onSimulateOpenSource={handleSimulateOpenSource}
          />
        </div>
      </div>
    </div>
  )
}
