import { useCallback, useEffect, useMemo, useState } from 'react'
import { FindingDetailResponse, FindingsListResponse, triggerPdfReport, withActiveProject } from '../api/vistaar'
import { FindingDetailsPanel } from '../components/findings/FindingDetailsPanel'
import { FindingsFilters } from '../components/findings/FindingsFilters'
import { FindingsHeader } from '../components/findings/FindingsHeader'
import { FindingsTable } from '../components/findings/FindingsTable'
import { FindingsTabFilter, FindingsTabs } from '../components/findings/FindingsTabs'
import { MockFinding, MockSeverity, MockSourceReference } from '../data/findingsMockData'

function mapSeverity(sev: string): MockSeverity {
  const s = sev.toLowerCase()
  if (s === 'critical') return 'Critical'
  if (s === 'high' || s === 'medium') return 'Major'
  if (s === 'low') return 'Minor'
  return 'Advisory'
}

function deriveCategory(ruleId: string): string {
  const upper = ruleId.toUpperCase()
  if (upper.startsWith('CP')) return 'Completeness'
  if (upper.startsWith('CH')) return 'Chainage'
  if (upper.startsWith('IRC')) return 'IRC Compliance'
  if (upper.startsWith('BOQ')) return 'BOQ'
  if (upper.startsWith('XD')) return 'Cross-Document'
  return 'Validation'
}

function mapFinding(item: FindingDetailResponse): MockFinding {
  const f = item.finding
  const refs: MockSourceReference[] = (f.source_documents ?? []).map((s) => ({
    documentName: s.file_name,
    location: s.reference || '—',
  }))

  const primarySource: MockSourceReference = refs[0] ?? {
    documentName: '—',
    location: '—',
  }

  return {
    id: f.finding_id,
    title: f.rule_id,
    shortDescription: f.explanation,
    fullDescription: f.explanation,
    severity: mapSeverity(f.severity),
    status: f.verification_status === 'confirmed' ? 'Confirmed' : 'Unverified',
    checkCategory: deriveCategory(f.rule_id),
    primarySource,
    sourceReferences: refs,
    suggestedActions: [],
  }
}

export function FindingsPage() {
  const [findings, setFindings] = useState<MockFinding[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [activeTab, setActiveTab] = useState<FindingsTabFilter>('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [severityFilter, setSeverityFilter] = useState('all')
  const [checkFilter, setCheckFilter] = useState('all')
  const [documentFilter, setDocumentFilter] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')

  const [activeFindingId, setActiveFindingId] = useState<string | null>(null)
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [banner, setBanner] = useState<string | null>(null)

  const loadFindings = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await fetch(withActiveProject('/api/v1/workbench/findings?limit=200'))
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${await res.text()}`)
      }
      const data = (await res.json()) as FindingsListResponse
      const mapped = (data.items ?? []).map(mapFinding)
      setFindings(mapped)
      if (mapped.length > 0) {
        setActiveFindingId((prev) => prev ?? mapped[0].id)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load findings')
      setFindings([])
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadFindings()
  }, [loadFindings])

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
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    )
  }

  const handleToggleSelectAll = () => {
    const visibleIds = filteredFindings.map((f) => f.id)
    const allVisibleSelected =
      visibleIds.length > 0 && visibleIds.every((id) => selectedIds.includes(id))
    if (allVisibleSelected) {
      setSelectedIds((prev) => prev.filter((id) => !visibleIds.includes(id)))
    } else {
      setSelectedIds((prev) => Array.from(new Set([...prev, ...visibleIds])))
    }
  }

  const handleConfirmFinding = () => {
    const targetId = activeFinding?.id
    if (!targetId) return
    setBanner(
      `Officer review for ${targetId} is handled in Review Workbench.`
    )
  }

  const handleExportReport = async () => {
    setBanner(null)
    try {
      const meta = await triggerPdfReport()
      setBanner(
        `PDF report exported (${Math.round(meta.file_size_bytes / 1024)} KB): ${meta.file_path}`
      )
    } catch (err) {
      setBanner(
        `Export failed: ${err instanceof Error ? err.message : String(err)}`
      )
    }
  }

  const handleActionNotice = (message: string) => {
    setBanner(message)
  }

  return (
    <div className="px-7 py-6 w-full space-y-5">
      <FindingsHeader
        selectedCount={selectedIds.length}
        onConfirmSelected={handleConfirmFinding}
        onExportReport={() => void handleExportReport()}
      />

      {error && (
        <div className="rounded-lg bg-[#2A1416] border border-[#522428] px-4 py-2.5 text-[12.5px] text-[#FCA5A5] flex items-center justify-between gap-4">
          <span>Failed to load findings: {error}</span>
          <button
            type="button"
            onClick={() => void loadFindings()}
            className="text-[#FCA5A5] hover:text-white text-[11.5px] font-medium underline shrink-0 cursor-pointer"
          >
            Retry
          </button>
        </div>
      )}

      {banner && (
        <div className="rounded-lg bg-[#14161A] border border-white/[0.1] px-4 py-2 text-[12px] text-[#E4E4E7] flex items-center justify-between gap-4">
          <span>{banner}</span>
          <button
            type="button"
            onClick={() => setBanner(null)}
            className="text-[#8A8F98] hover:text-[#F4F4F5] text-[11px] shrink-0 cursor-pointer"
          >
            Dismiss
          </button>
        </div>
      )}

      <FindingsTabs
        activeTab={activeTab}
        totalCount={findings.length}
        confirmedCount={confirmedCount}
        unverifiedCount={unverifiedCount}
        onChangeTab={setActiveTab}
      />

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

      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 animate-pulse">
          <div className="lg:col-span-8 h-96 rounded-xl bg-[#111317] border border-white/[0.08]" />
          <div className="lg:col-span-4 h-96 rounded-xl bg-[#111317] border border-white/[0.08]" />
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
          <div className="lg:col-span-8 min-w-0">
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

          <div className="lg:col-span-4 min-w-0">
            <FindingDetailsPanel
              finding={activeFinding}
              onSimulateOpenSource={(ref) =>
                handleActionNotice(
                  `Source reference: ${ref.documentName} (${ref.location})`
                )
              }
            />
          </div>
        </div>
      )}
    </div>
  )
}
