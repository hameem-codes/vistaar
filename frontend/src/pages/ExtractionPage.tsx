import {
  ArrowRight,
  ChevronLeft,
  ChevronRight,
  Download,
  FileSpreadsheet,
  FileText,
  Layers,
  MapPin,
  Play,
  Table2,
} from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import {
  DocumentPreviewResponse,
  ExtractedRecordItem,
  ExtractionSummaryStats,
  fetchDocumentPreview,
  fetchExtractionRecords,
  fetchExtractionSummary,
  OverviewDataBundle,
  runAllExtraction,
} from '../api/vistaar'
import { AIObservationsPanel } from '../components/extraction/AIObservationsPanel'
import { FormulaErrorGroupsPanel } from '../components/extraction/FormulaErrorGroupsPanel'
import { MatchingEntitiesPanel } from '../components/extraction/MatchingEntitiesPanel'
import { MatchingAmbiguousPanel } from '../components/extraction/MatchingAmbiguousPanel'

interface ExtractionPageProps {
  data: OverviewDataBundle | null
  onRefresh: () => Promise<void>
}

type TopTab = 'extracted' | 'errors' | 'ambiguous' | 'entities' | 'matching_ambiguous' | 'ai_observations'
type DataSubTab = 'text' | 'tables' | 'chainage' | 'structures' | 'boq'

export function ExtractionPage({ data, onRefresh }: ExtractionPageProps) {
  const [topTab, setTopTab] = useState<TopTab>('extracted')
  const [dataSubTab, setDataSubTab] = useState<DataSubTab>('text')
  const [selectedDocId, setSelectedDocId] = useState<string>('')

  const [summary, setSummary] = useState<ExtractionSummaryStats | null>(null)
  const [records, setRecords] = useState<ExtractedRecordItem[]>([])
  const [recordSearch, setRecordSearch] = useState('')
  const [loadingRecords, setLoadingRecords] = useState(false)
  const [runningExtraction, setRunningExtraction] = useState(false)
  const [banner, setBanner] = useState<string | null>(null)

  const [viewerMode, setViewerMode] = useState<'pdf' | 'excel'>('pdf')
  const [preview, setPreview] = useState<DocumentPreviewResponse | null>(null)
  const [previewIdx, setPreviewIdx] = useState(0)

  const docs = data?.extractionStatus ?? []

  useEffect(() => {
    if (!selectedDocId && docs.length > 0) {
      const dpr = docs.find((d) => d.file_name.toLowerCase().includes('draft dpr')) ?? docs[0]
      setSelectedDocId(dpr.document_id)
    }
  }, [docs, selectedDocId])

  useEffect(() => {
    fetchExtractionSummary()
      .then(setSummary)
      .catch(() => setSummary(null))
  }, [data])

  const contentTypeFilter = useMemo(() => {
    if (topTab === 'errors') return 'formula_error'
    if (topTab === 'ambiguous') return 'engineering_candidate'
    if (dataSubTab === 'text') return 'page_text'
    if (dataSubTab === 'tables') return 'table'
    return 'engineering_candidate'
  }, [topTab, dataSubTab])

  useEffect(() => {
    let cancelled = false
    setLoadingRecords(true)
    const isCrossDocTab =
      topTab === 'errors' ||
      topTab === 'ambiguous' ||
      dataSubTab === 'chainage' ||
      dataSubTab === 'structures' ||
      dataSubTab === 'boq'

    fetchExtractionRecords({
      document_id: isCrossDocTab ? undefined : selectedDocId || undefined,
      content_type: contentTypeFilter,
      limit: isCrossDocTab ? 100 : 40,
    })
      .then((res) => {
        if (cancelled) return
        let items = res.items
        if (topTab === 'extracted' && dataSubTab === 'chainage') {
          items = items.filter((i) => typeof i.content === 'object' && i.content !== null && 'tcs_reference' in i.content)
        } else if (topTab === 'extracted' && dataSubTab === 'structures') {
          items = items.filter((i) => typeof i.content === 'object' && i.content !== null && 'structure_chainage' in i.content)
        } else if (topTab === 'extracted' && dataSubTab === 'boq') {
          items = items.filter((i) => typeof i.content === 'object' && i.content !== null && 'boq_item_description' in i.content)
        } else if (topTab === 'ambiguous') {
          items = items.filter((i) => typeof i.content === 'object' && i.content !== null && 'structure_chainage' in i.content).slice(0, 1)
        }
        setRecords(items.slice(0, 40))
      })
      .catch(() => {
        if (!cancelled) setRecords([])
      })
      .finally(() => {
        if (!cancelled) setLoadingRecords(false)
      })
    return () => {
      cancelled = true
    }
  }, [selectedDocId, contentTypeFilter, topTab, dataSubTab])

  const activeDoc = docs.find((d) => d.document_id === selectedDocId) ?? docs[0]

  useEffect(() => {
    if (!activeDoc) return
    setViewerMode(activeDoc.file_name.toLowerCase().endsWith('.xlsx') ? 'excel' : 'pdf')
    setPreviewIdx(0)
    fetchDocumentPreview(activeDoc.relative_path, activeDoc.document_id)
      .then(setPreview)
      .catch(() => setPreview(null))
  }, [activeDoc])

  const handleRunExtraction = async () => {
    setRunningExtraction(true)
    setBanner(null)
    try {
      const res = await runAllExtraction(false)
      await onRefresh()
      const s = await fetchExtractionSummary()
      setSummary(s)
      setBanner(
        `Extraction run complete: ${res.processed_count} processed, ${res.skipped_count} cached (${res.total_records_extracted.toLocaleString()} records).`
      )
    } catch (err) {
      setBanner(`Extraction failed: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setRunningExtraction(false)
    }
  }

  const handleExportJson = () => {
    const blob = new Blob([JSON.stringify(records, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `vistaar_extraction_${topTab}_${dataSubTab}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  const filteredRecords = useMemo(() => {
    const q = recordSearch.trim().toLowerCase()
    if (!q) return records
    return records.filter(
      (r) =>
        r.file_name.toLowerCase().includes(q) ||
        r.reference.toLowerCase().includes(q) ||
        JSON.stringify(r.content).toLowerCase().includes(q)
    )
  }, [records, recordSearch])

  const samples = preview?.samples ?? []
  const activeSample = samples[previewIdx]
  const uniqueSources = Array.from(
    new Map(filteredRecords.map((r) => [`${r.file_name}:${r.reference}`, r])).values()
  ).slice(0, 6)

  return (
    <div className="px-7 py-6 w-full space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-[11px] font-medium tracking-wider uppercase text-[#8A8F98]">
            NH-753B &nbsp;·&nbsp; EXTRACTION
          </div>
          <h1 className="text-[28px] font-semibold tracking-tight text-[#F4F4F5] mt-1 leading-tight">
            Extraction
          </h1>
          <p className="text-[13px] text-[#8A8F98] mt-1">
            View and validate extracted data from DPR documents.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            disabled={runningExtraction}
            onClick={() => void handleRunExtraction()}
            className="h-9 px-4 rounded-lg bg-[#E4F222] hover:bg-[#d8e61e] text-[#0A0B0D] font-semibold text-[13px] inline-flex items-center gap-2 transition-colors disabled:opacity-60 cursor-pointer"
          >
            <Play className="w-3.5 h-3.5" />
            {runningExtraction ? 'Running...' : 'Run Extraction'}
          </button>
          <button
            type="button"
            onClick={handleExportJson}
            className="h-9 px-4 rounded-lg bg-[#16181D] hover:bg-[#1C1F26] border border-white/[0.08] text-[13px] font-medium text-[#E4E4E7] inline-flex items-center gap-2 transition-colors cursor-pointer"
          >
            <Download className="w-3.5 h-3.5 text-[#9CA3AF]" />
            Export
          </button>
          <input
            type="text"
            value={recordSearch}
            onChange={(e) => setRecordSearch(e.target.value)}
            placeholder="Filter records..."
            className="h-9 w-44 rounded-lg bg-[#111317] border border-white/[0.08] px-3 text-[12.5px] text-[#E4E4E7] placeholder:text-[#6B7280] focus:outline-none focus:border-white/[0.2]"
          />
        </div>
      </div>

      {/* Top Tabs */}
      <div className="border-b border-white/[0.08] flex items-center gap-6 text-[13px]">
        <button
          type="button"
          onClick={() => setTopTab('extracted')}
          className={`pb-2.5 font-medium border-b-2 transition-colors cursor-pointer ${
            topTab === 'extracted'
              ? 'border-[#F4F4F5] text-[#F4F4F5]'
              : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
          }`}
        >
          Extracted Data
        </button>
        <button
          type="button"
          onClick={() => setTopTab('errors')}
          className={`pb-2.5 font-medium border-b-2 transition-colors cursor-pointer ${
            topTab === 'errors'
              ? 'border-[#F4F4F5] text-[#F4F4F5]'
              : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
          }`}
        >
          Errors ({summary?.extraction_errors ?? 0})
        </button>
        <button
          type="button"
          onClick={() => setTopTab('ambiguous')}
          className={`pb-2.5 font-medium border-b-2 transition-colors cursor-pointer ${
            topTab === 'ambiguous'
              ? 'border-[#F4F4F5] text-[#F4F4F5]'
              : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
          }`}
        >
          Ambiguous ({summary?.ambiguous_records ?? 0})
        </button>
        <button
          type="button"
          onClick={() => setTopTab('ai_observations')}
          className={`pb-2.5 font-medium border-b-2 transition-colors cursor-pointer ${
            topTab === 'ai_observations'
              ? 'border-[#F4F4F5] text-[#F4F4F5]'
              : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
          }`}
        >
          AI Observations
        </button>
        <button
          type="button"
          onClick={() => setTopTab('entities')}
          className={`pb-2.5 font-medium border-b-2 transition-colors cursor-pointer ${
            topTab === 'entities'
              ? 'border-[#F4F4F5] text-[#F4F4F5]'
              : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
          }`}
        >
          Canonical Entities
        </button>
        <button
          type="button"
          onClick={() => setTopTab('matching_ambiguous')}
          className={`pb-2.5 font-medium border-b-2 transition-colors cursor-pointer ${
            topTab === 'matching_ambiguous'
              ? 'border-[#F4F4F5] text-[#F4F4F5]'
              : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
          }`}
        >
          Matching Ambiguities
        </button>
      </div>

      {banner && (
        <div className="rounded-lg bg-[#14161A] border border-white/[0.1] px-4 py-2 text-[12px] text-[#E4E4E7] flex items-center justify-between">
          <span>{banner}</span>
          <button type="button" onClick={() => setBanner(null)} className="text-[#8A8F98] text-[11px]">
            Dismiss
          </button>
        </div>
      )}

      {/* 3-Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
        {/* Left: Extraction Summary */}
        <aside className="lg:col-span-3 rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-5">
          <div>
            <h2 className="text-[14px] font-semibold text-[#F4F4F5] mb-3.5">
              Extraction Summary
            </h2>
            <div className="space-y-3 text-[12.5px]">
              <div className="flex justify-between">
                <span className="text-[#8A8F98]">Total Records</span>
                <span className="text-[#F4F4F5] font-medium tabular-nums">
                  {summary ? summary.total_records.toLocaleString() : '—'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#8A8F98]">Tables</span>
                <span className="text-[#F4F4F5] font-medium tabular-nums">
                  {summary ? summary.total_tables : '—'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#8A8F98]">Chainage Records</span>
                <span className="text-[#F4F4F5] font-medium tabular-nums">
                  {summary ? summary.chainage_records : '—'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#8A8F98]">Structures</span>
                <span className="text-[#F4F4F5] font-medium tabular-nums">
                  {summary ? summary.structures : '—'}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#8A8F98]">BOQ Items</span>
                <span className="text-[#F4F4F5] font-medium tabular-nums">
                  {summary ? summary.boq_items.toLocaleString() : '—'}
                </span>
              </div>
            </div>
          </div>

          <div className="pt-4 border-t border-white/[0.07]">
            <h3 className="text-[13px] font-semibold text-[#F4F4F5] mb-3">Issues</h3>
            <div className="space-y-2.5 text-[12.5px]">
              <button
                type="button"
                onClick={() => setTopTab('errors')}
                className="w-full flex items-center justify-between hover:text-white cursor-pointer"
              >
                <span className="flex items-center gap-2 text-[#D1D5DB]">
                  <span className="w-2 h-2 rounded-full bg-[#EF4444]" />
                  Extraction Errors
                </span>
                <span className="text-[#F4F4F5] font-medium tabular-nums">
                  {summary ? summary.extraction_errors : '—'}
                </span>
              </button>
              <button
                type="button"
                onClick={() => setTopTab('ambiguous')}
                className="w-full flex items-center justify-between hover:text-white cursor-pointer"
              >
                <span className="flex items-center gap-2 text-[#D1D5DB]">
                  <span className="w-2 h-2 rounded-full bg-[#818CF8]" />
                  Ambiguous Records
                </span>
                <span className="text-[#F4F4F5] font-medium tabular-nums">
                  {summary ? summary.ambiguous_records : '—'}
                </span>
              </button>
            </div>
          </div>
        </aside>

        {/* Centre: Extracted Data */}
        <section className="lg:col-span-5 rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-[15px] font-semibold text-[#F4F4F5]">
              {topTab === 'errors'
                ? 'Extraction Errors'
                : topTab === 'ambiguous'
                ? 'Ambiguous Records'
                : 'Extracted Data'}
            </h2>
            {topTab === 'extracted' && (
              <select
                value={selectedDocId}
                onChange={(e) => setSelectedDocId(e.target.value)}
                className="h-8 px-2.5 max-w-[230px] rounded-lg bg-[#0B0C0E] border border-white/[0.08] text-[12px] text-[#E4E4E7] focus:outline-none"
              >
                {docs.map((d) => (
                  <option key={d.document_id} value={d.document_id}>
                    {d.file_name}
                  </option>
                ))}
              </select>
            )}
          </div>

          {topTab === 'extracted' && (
            <div className="flex items-center gap-5 border-b border-white/[0.07] text-[12px]">
              {(['text', 'tables', 'chainage', 'structures', 'boq'] as DataSubTab[]).map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setDataSubTab(t)}
                  className={`pb-2 capitalize font-medium border-b-2 transition-colors cursor-pointer ${
                    dataSubTab === t
                      ? 'border-[#F4F4F5] text-[#F4F4F5]'
                      : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
                  }`}
                >
                  {t === 'boq' ? 'BOQ' : t}
                </button>
              ))}
            </div>
          )}

          {/* Records List */}
          <div className="space-y-2.5 max-h-[430px] overflow-y-auto pr-1">
            {topTab === 'ai_observations' ? (
              <AIObservationsPanel />
            ) : topTab === 'entities' ? (
              <MatchingEntitiesPanel />
            ) : topTab === 'matching_ambiguous' ? (
              <MatchingAmbiguousPanel />
            ) : topTab === 'errors' ? (
              <FormulaErrorGroupsPanel />
            ) : loadingRecords ? (
              <div className="py-12 text-center text-[12.5px] text-[#6B7280]">
                Loading extracted records...
              </div>
            ) : records.length === 0 ? (
              <div className="py-12 text-center text-[12.5px] text-[#6B7280]">
                No {topTab === 'extracted' ? dataSubTab : topTab} records found for this selection.
              </div>
            ) : (
              records.map((rec, idx) => (
                <div
                  key={`${rec.document_id}-${rec.reference}-${idx}`}
                  onClick={() => setSelectedDocId(rec.document_id)}
                  className="rounded-lg bg-[#0B0C0E] border border-white/[0.07] p-3.5 space-y-1.5 hover:border-white/[0.15] transition-colors cursor-pointer"
                >
                  <div className="flex items-center justify-between gap-2 text-[11px]">
                    <span className="font-mono text-[#9CA3AF] truncate">
                      {rec.file_name} · {rec.reference}
                    </span>
                    <span className="text-[#6B7280] shrink-0">
                      {rec.extraction_method} · {rec.extraction_status}
                    </span>
                  </div>
                  <div className="text-[12px] text-[#D1D5DB] font-mono whitespace-pre-wrap break-words max-h-[96px] overflow-hidden">
                    {typeof rec.content === 'string'
                      ? rec.content.slice(0, 260) || '(Empty)'
                      : JSON.stringify(rec.content)}
                  </div>
                </div>
              ))
            )}
          </div>

          {topTab === 'extracted' && (
            <div className="pt-2 border-t border-white/[0.07] space-y-1.5">
              <div className="text-[11px] font-medium uppercase tracking-wider text-[#6B7280] mb-2">
                Quick Jump
              </div>
              {[
                { label: 'Chainage Data', count: summary?.chainage_records ?? 0, tab: 'chainage' as DataSubTab, icon: MapPin },
                { label: 'Structure Information', count: summary?.structures ?? 0, tab: 'structures' as DataSubTab, icon: Layers },
                { label: 'BOQ Data', count: summary?.boq_items ?? 0, tab: 'boq' as DataSubTab, icon: Table2 },
              ].map((row) => {
                const Icon = row.icon
                return (
                  <button
                    key={row.tab}
                    type="button"
                    onClick={() => setDataSubTab(row.tab)}
                    className="w-full flex items-center justify-between px-3 py-2 rounded-lg bg-[#0B0C0E] border border-white/[0.06] hover:border-white/[0.15] text-[12px] cursor-pointer"
                  >
                    <span className="flex items-center gap-2 text-[#E4E4E7]">
                      <Icon className="w-3.5 h-3.5 text-[#8A8F98]" />
                      {row.label}
                    </span>
                    <span className="flex items-center gap-2 text-[#8A8F98]">
                      <span>{row.count.toLocaleString()}</span>
                      <ArrowRight className="w-3.5 h-3.5" />
                    </span>
                  </button>
                )
              })}
            </div>
          )}
        </section>

        {/* Right: Source Document & Source References */}
        <div className="lg:col-span-4 space-y-4">
          <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-4 space-y-3">
            <h2 className="text-[14px] font-semibold text-[#F4F4F5]">Source Document</h2>
            <div className="flex items-center gap-4 border-b border-white/[0.07] text-[12px]">
              <button
                type="button"
                onClick={() => setViewerMode('pdf')}
                className={`pb-2 font-medium border-b-2 cursor-pointer ${
                  viewerMode === 'pdf'
                    ? 'border-[#F4F4F5] text-[#F4F4F5]'
                    : 'border-transparent text-[#8A8F98]'
                }`}
              >
                PDF Viewer
              </button>
              <button
                type="button"
                onClick={() => setViewerMode('excel')}
                className={`pb-2 font-medium border-b-2 cursor-pointer ${
                  viewerMode === 'excel'
                    ? 'border-[#F4F4F5] text-[#F4F4F5]'
                    : 'border-transparent text-[#8A8F98]'
                }`}
              >
                Excel Viewer
              </button>
            </div>

            <div className="rounded-lg bg-[#0B0C0E] border border-white/[0.07] p-3 space-y-2">
              <div className="flex items-center justify-between text-[11px] text-[#8A8F98]">
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={previewIdx <= 0}
                    onClick={() => setPreviewIdx((i) => Math.max(0, i - 1))}
                    className="p-0.5 hover:text-white disabled:opacity-30 cursor-pointer"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" />
                  </button>
                  <span>{samples.length > 0 ? `${previewIdx + 1} / ${samples.length}` : '0 / 0'}</span>
                  <button
                    type="button"
                    disabled={previewIdx >= samples.length - 1}
                    onClick={() => setPreviewIdx((i) => Math.min(samples.length - 1, i + 1))}
                    className="p-0.5 hover:text-white disabled:opacity-30 cursor-pointer"
                  >
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
                <span className="font-mono text-[10.5px]">{activeSample?.reference ?? '—'}</span>
              </div>

              <div className="min-h-[160px] max-h-[200px] overflow-y-auto rounded bg-[#14161B] p-3 text-[11.5px] text-[#D1D5DB] font-mono whitespace-pre-wrap">
                {activeSample
                  ? typeof activeSample.content === 'string'
                    ? activeSample.content || '(Empty)'
                    : JSON.stringify(activeSample.content, null, 2)
                  : 'Select a document to preview extracted content.'}
              </div>
            </div>
          </section>

          <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-4 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-[14px] font-semibold text-[#F4F4F5]">Source References</h2>
              <span className="text-[11px] text-[#6B7280]">{uniqueSources.length} references</span>
            </div>
            <div className="space-y-2">
              {uniqueSources.map((src, i) => (
                <button
                  key={i}
                  type="button"
                  onClick={() => setSelectedDocId(src.document_id)}
                  className="w-full flex items-center justify-between px-3 py-2 rounded-lg bg-[#0B0C0E] border border-white/[0.06] hover:border-white/[0.15] text-[11.5px] cursor-pointer"
                >
                  <span className="flex items-center gap-2 text-[#D1D5DB] truncate">
                    {src.file_format === 'xlsx' ? (
                      <FileSpreadsheet className="w-3.5 h-3.5 text-[#8A8F98] shrink-0" />
                    ) : (
                      <FileText className="w-3.5 h-3.5 text-[#8A8F98] shrink-0" />
                    )}
                    <span className="truncate">{src.file_name}</span>
                  </span>
                  <span className="font-mono text-[10.5px] text-[#8A8F98] shrink-0 ml-2">
                    {src.reference}
                  </span>
                </button>
              ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  )
}
