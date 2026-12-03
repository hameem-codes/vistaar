import {
  AlertCircle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  FolderOpen,
  Lock,
  MapPin,
  MoreHorizontal,
  Presentation,
  RefreshCw,
  Search,
  Upload,
} from 'lucide-react'
import { useEffect, useMemo, useRef, useState } from 'react'
import {
  DatasetFileRecord,
  DocumentPreviewResponse,
  ExtractionDocSummary,
  fetchDocumentPreview,
  fetchUploadedDocuments,
  getDocumentFileUrl,
  OverviewDataBundle,
  reprocessDocument,
  uploadDocumentFile,
} from '../api/vistaar'

interface DocumentsPageProps {
  data: OverviewDataBundle | null
  loading: boolean
  error: string | null
  onRefresh: () => Promise<void>
}

type CategoryGroup =
  | 'all'
  | 'dpr_reports'
  | 'technical_schedules'
  | 'drawings'
  | 'estimates_boq'
  | 'alignment'
  | 'other'

interface UploadQueueItem {
  id: string
  name: string
  sizeMb: string
  format: string
  progress: number
  status: 'uploading' | 'uploaded' | 'failed'
  errorDetail?: string
}

const CATEGORY_ITEMS: { id: CategoryGroup; label: string }[] = [
  { id: 'all', label: 'All Documents' },
  { id: 'dpr_reports', label: 'DPR Reports' },
  { id: 'technical_schedules', label: 'Technical Schedules' },
  { id: 'drawings', label: 'Drawings' },
  { id: 'estimates_boq', label: 'Estimates / BOQ' },
  { id: 'alignment', label: 'Alignment' },
  { id: 'other', label: 'Other' },
]

function mapCategoryGroup(rawCategory: string): CategoryGroup {
  if (
    rawCategory === 'dpr_report' ||
    rawCategory === 'pavement_design_report' ||
    rawCategory === 'traffic_survey_report'
  ) {
    return 'dpr_reports'
  }
  if (rawCategory === 'technical_schedule' || rawCategory === 'tcs_schedule') {
    return 'technical_schedules'
  }
  if (
    rawCategory === 'plan_and_profile' ||
    rawCategory === 'road_furniture_drawing' ||
    rawCategory === 'typical_cross_section'
  ) {
    return 'drawings'
  }
  if (rawCategory === 'cost_estimate') {
    return 'estimates_boq'
  }
  if (rawCategory === 'alignment_kmz' || rawCategory === 'curve_report') {
    return 'alignment'
  }
  return 'other'
}

function formatCategoryBadge(group: CategoryGroup): string {
  switch (group) {
    case 'dpr_reports':
      return 'DPR Report'
    case 'technical_schedules':
      return 'Schedule'
    case 'drawings':
      return 'Drawings'
    case 'estimates_boq':
      return 'Estimate / BOQ'
    case 'alignment':
      return 'Alignment'
    default:
      return 'Other'
  }
}

function FileIcon({ format }: { format: string }) {
  if (format === 'xlsx') return <FileSpreadsheet className="w-4 h-4 text-[#8A8F98] shrink-0" />
  if (format === 'pptx') return <Presentation className="w-4 h-4 text-[#8A8F98] shrink-0" />
  if (format === 'kmz') return <MapPin className="w-4 h-4 text-[#8A8F98] shrink-0" />
  return <FileText className="w-4 h-4 text-[#8A8F98] shrink-0" />
}

export function DocumentsPage({ data, loading, error, onRefresh }: DocumentsPageProps) {
  const [subTab, setSubTab] = useState<'repository' | 'uploads'>('repository')
  const [selectedCategory, setSelectedCategory] = useState<CategoryGroup>('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [processingFilter, setProcessingFilter] = useState<string>('all')
  const [extractionFilter, setExtractionFilter] = useState<string>('all')
  const [errorsOnly, setErrorsOnly] = useState<boolean>(false)

  const [selectedRelPath, setSelectedRelPath] = useState<string | null>(null)
  const [checkedPaths, setCheckedPaths] = useState<Set<string>>(new Set())
  const [openMenuPath, setOpenMenuPath] = useState<string | null>(null)

  const [inspectorTab, setInspectorTab] = useState<'preview' | 'details' | 'logs'>('preview')
  const [pdfViewMode, setPdfViewMode] = useState<'pdf' | 'text'>('pdf')
  const [previewData, setPreviewData] = useState<DocumentPreviewResponse | null>(null)
  const [previewLoading, setPreviewLoading] = useState(false)
  const [previewError, setPreviewError] = useState<string | null>(null)
  const [previewSampleIdx, setPreviewSampleIdx] = useState(0)
  const [reprocessing, setReprocessing] = useState(false)
  const [actionMsg, setActionMsg] = useState<string | null>(null)

  const [uploadedFiles, setUploadedFiles] = useState<DatasetFileRecord[]>([])
  const [uploadQueue, setUploadQueue] = useState<UploadQueueItem[]>([])
  const [isDragging, setIsDragging] = useState(false)
  const searchInputRef = useRef<HTMLInputElement | null>(null)

  // '/' keyboard shortcut to focus search
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (
        e.key === '/' &&
        document.activeElement?.tagName !== 'INPUT' &&
        document.activeElement?.tagName !== 'TEXTAREA'
      ) {
        e.preventDefault()
        searchInputRef.current?.focus()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  // Close contextual menu on outside click
  useEffect(() => {
    if (!openMenuPath) return
    const close = () => setOpenMenuPath(null)
    window.addEventListener('click', close)
    return () => window.removeEventListener('click', close)
  }, [openMenuPath])

  // Load uploaded files stored separately from protected Datasets/
  const refreshUploads = async () => {
    const list = await fetchUploadedDocuments()
    setUploadedFiles(list)
  }

  useEffect(() => {
    void refreshUploads()
  }, [])

  const extractionByPath = useMemo(() => {
    const map = new Map<string, ExtractionDocSummary>()
    for (const item of data?.extractionStatus ?? []) {
      map.set(item.relative_path, item)
    }
    return map
  }, [data?.extractionStatus])

  const datasetFiles = useMemo(
    () => (data?.inventory.files ?? []).map((f) => ({ ...f, source: 'dataset' as const })),
    [data?.inventory.files]
  )

  const allFiles = useMemo(
    () => [...datasetFiles, ...uploadedFiles],
    [datasetFiles, uploadedFiles]
  )

  const enrichedFiles = useMemo(() => {
    return allFiles.map((file: DatasetFileRecord) => {
      const ext = extractionByPath.get(file.relative_path)
      const group = mapCategoryGroup(file.category)
      const isUpload = file.source === 'upload'
      const procStatus = isUpload
        ? 'uploaded'
        : ext
        ? ext.status === 'error'
          ? 'failed'
          : 'completed'
        : 'pending'
      const extStatus = isUpload ? 'not_run' : ext ? ext.status : 'pending'
      const hasErrors = Boolean(
        ext && (ext.error_message || ext.warnings.length > 0 || ext.formula_errors_detected > 0)
      )
      return { file, ext, group, procStatus, extStatus, hasErrors, isUpload }
    })
  }, [allFiles, extractionByPath])

  const categoryCounts = useMemo(() => {
    const counts: Record<CategoryGroup, number> = {
      all: enrichedFiles.length,
      dpr_reports: 0,
      technical_schedules: 0,
      drawings: 0,
      estimates_boq: 0,
      alignment: 0,
      other: 0,
    }
    for (const item of enrichedFiles) {
      counts[item.group] += 1
    }
    return counts
  }, [enrichedFiles])

  const filteredFiles = useMemo(() => {
    return enrichedFiles.filter((item) => {
      if (selectedCategory !== 'all' && item.group !== selectedCategory) return false
      if (processingFilter !== 'all' && item.procStatus !== processingFilter) return false
      if (extractionFilter !== 'all' && item.extStatus !== extractionFilter) return false
      if (errorsOnly && !item.hasErrors) return false
      if (searchQuery.trim()) {
        const q = searchQuery.toLowerCase()
        if (
          !item.file.file_name.toLowerCase().includes(q) &&
          !item.file.format.toLowerCase().includes(q) &&
          !item.file.category.toLowerCase().includes(q)
        ) {
          return false
        }
      }
      return true
    })
  }, [enrichedFiles, selectedCategory, processingFilter, extractionFilter, errorsOnly, searchQuery])

  useEffect(() => {
    if (!selectedRelPath && filteredFiles.length > 0) {
      setSelectedRelPath(filteredFiles[0].file.relative_path)
    }
  }, [filteredFiles, selectedRelPath])

  const selectedItem = useMemo(() => {
    return enrichedFiles.find((f) => f.file.relative_path === selectedRelPath) ?? null
  }, [enrichedFiles, selectedRelPath])

  useEffect(() => {
    if (!selectedItem) {
      setPreviewData(null)
      return
    }
    if (selectedItem.isUpload) {
      setPreviewData(null)
      setPreviewLoading(false)
      setPreviewError(
        selectedItem.file.format === 'pdf'
          ? null
          : 'Uploaded file is stored separately. Extraction preview is available for protected dataset documents.'
      )
      return
    }
    const supportedPreviewFormats = new Set(['pdf', 'xlsx', 'pptx', 'kmz'])
    if (!supportedPreviewFormats.has(selectedItem.file.format)) {
      setPreviewData(null)
      setPreviewLoading(false)
      setPreviewError(`Preview format '.${selectedItem.file.format}' is not supported.`)
      return
    }
    let cancelled = false
    setPreviewLoading(true)
    setPreviewError(null)
    setPreviewSampleIdx(0)
    fetchDocumentPreview(selectedItem.file.relative_path, selectedItem.ext?.document_id)
      .then((res) => {
        if (!cancelled) setPreviewData(res)
      })
      .catch((err) => {
        if (!cancelled) {
          setPreviewData(null)
          setPreviewError(err instanceof Error ? err.message : 'Preview unavailable')
        }
      })
      .finally(() => {
        if (!cancelled) setPreviewLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [selectedItem])

  const handleReprocess = async (relPath?: string) => {
    const targetPath = relPath ?? selectedItem?.file.relative_path
    if (!targetPath) return
    const targetName =
      enrichedFiles.find((f) => f.file.relative_path === targetPath)?.file.file_name ?? targetPath
    setReprocessing(true)
    setActionMsg(null)
    try {
      await reprocessDocument(targetPath)
      await onRefresh()
      setActionMsg(`Reprocessed ${targetName} successfully.`)
    } catch (err) {
      setActionMsg(`Reprocess failed: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setReprocessing(false)
    }
  }

  const handleFilesSelected = (fileList: FileList | null) => {
    if (!fileList || fileList.length === 0) return
    const supported = new Set(['pdf', 'xlsx', 'pptx', 'kmz'])

    Array.from(fileList).forEach((f) => {
      const ext = f.name.split('.').pop()?.toLowerCase() ?? ''
      const id = `${f.name}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`
      const sizeMb = `${(f.size / (1024 * 1024)).toFixed(2)} MB`

      if (!supported.has(ext)) {
        setUploadQueue((prev) => [
          {
            id,
            name: f.name,
            sizeMb,
            format: ext.toUpperCase() || 'UNKNOWN',
            progress: 0,
            status: 'failed',
            errorDetail: `Unsupported format '.${ext}'. Supported: PDF, XLSX, PPTX, KMZ.`,
          },
          ...prev,
        ])
        return
      }

      setUploadQueue((prev) => [
        {
          id,
          name: f.name,
          sizeMb,
          format: ext.toUpperCase(),
          progress: 0,
          status: 'uploading',
        },
        ...prev,
      ])

      uploadDocumentFile(f, (pct) => {
        setUploadQueue((prev) =>
          prev.map((item) => (item.id === id ? { ...item, progress: pct } : item))
        )
      })
        .then(async () => {
          setUploadQueue((prev) =>
            prev.map((item) =>
              item.id === id ? { ...item, progress: 100, status: 'uploaded' } : item
            )
          )
          await refreshUploads()
        })
        .catch((err) => {
          setUploadQueue((prev) =>
            prev.map((item) =>
              item.id === id
                ? {
                    ...item,
                    status: 'failed',
                    errorDetail: err instanceof Error ? err.message : 'Upload failed.',
                  }
                : item
            )
          )
        })
    })
  }

  const toggleSelectAll = () => {
    if (filteredFiles.length === 0) return
    const allSelected = filteredFiles.every((f) => checkedPaths.has(f.file.relative_path))
    if (allSelected) {
      setCheckedPaths(new Set())
    } else {
      setCheckedPaths(new Set(filteredFiles.map((f) => f.file.relative_path)))
    }
  }

  const toggleRowCheck = (relPath: string) => {
    setCheckedPaths((prev) => {
      const next = new Set(prev)
      if (next.has(relPath)) next.delete(relPath)
      else next.add(relPath)
      return next
    })
  }

  const clearFilters = () => {
    setSelectedCategory('all')
    setSearchQuery('')
    setProcessingFilter('all')
    setExtractionFilter('all')
    setErrorsOnly(false)
  }

  const samples = previewData?.samples ?? []
  const activeSample = samples[previewSampleIdx]

  // Extract unique sheet names for Excel preview
  const excelSheets = useMemo(() => {
    if (!selectedItem || selectedItem.file.format !== 'xlsx') return []
    const sheets = new Set<string>()
    for (const s of samples) {
      const ref = s.reference || ''
      const sheetPart = ref.split('!')[0]?.split(':')[0]?.trim()
      if (sheetPart) sheets.add(sheetPart)
    }
    return Array.from(sheets)
  }, [selectedItem, samples])

  const inventoryFailed = Boolean(error) || (!data && !loading)

  return (
    <div className="px-7 py-6 w-full space-y-5">
      {/* Page Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-[11px] font-medium tracking-wider uppercase text-[#8A8F98]">
            NH-753B &nbsp;·&nbsp; DPR PACKAGE
          </div>
          <h1 className="text-[28px] font-semibold tracking-tight text-[#F4F4F5] mt-1 leading-tight">
            Documents
          </h1>
          <p className="text-[13px] text-[#8A8F98] mt-1">
            Upload, manage and process all DPR documents.
          </p>
        </div>

        <button
          type="button"
          onClick={() => setSubTab('uploads')}
          className="h-9 px-4 rounded-lg bg-[#E4F222] hover:bg-[#d8e61e] text-[#0A0B0D] font-semibold text-[13px] inline-flex items-center gap-2 transition-colors cursor-pointer"
        >
          <Upload className="w-4 h-4" />
          Upload Documents
        </button>
      </div>

      {/* Sub-tabs */}
      <div className="border-b border-white/[0.08] flex items-center gap-6 text-[13px]">
        <button
          type="button"
          onClick={() => setSubTab('repository')}
          className={`pb-2.5 font-medium border-b-2 transition-colors cursor-pointer ${
            subTab === 'repository'
              ? 'border-[#F4F4F5] text-[#F4F4F5]'
              : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
          }`}
        >
          Repository
        </button>
        <button
          type="button"
          onClick={() => setSubTab('uploads')}
          className={`pb-2.5 font-medium border-b-2 transition-colors cursor-pointer ${
            subTab === 'uploads'
              ? 'border-[#F4F4F5] text-[#F4F4F5]'
              : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
          }`}
        >
          Uploads{uploadQueue.length > 0 || uploadedFiles.length > 0 ? ` (${uploadQueue.length || uploadedFiles.length})` : ''}
        </button>
      </div>

      {error && (
        <div className="rounded-lg bg-[#2A1416] border border-[#522428] px-4 py-2.5 text-[12.5px] text-[#FCA5A5] flex items-center justify-between">
          <span>{error}</span>
          <button type="button" onClick={() => void onRefresh()} className="underline text-[12px] cursor-pointer">
            Retry
          </button>
        </div>
      )}

      {actionMsg && (
        <div className="rounded-lg bg-[#14161A] border border-white/[0.1] px-4 py-2 text-[12px] text-[#E4E4E7] flex items-center justify-between">
          <span>{actionMsg}</span>
          <button type="button" onClick={() => setActionMsg(null)} className="text-[#8A8F98] text-[11px] cursor-pointer">
            Dismiss
          </button>
        </div>
      )}

      {subTab === 'repository' ? (
        <div className="space-y-4">
          {/* Search & Filter Toolbar */}
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2.5">
              <div className="relative flex items-center">
                <Search className="w-3.5 h-3.5 text-[#6B7280] absolute left-3 pointer-events-none" />
                <input
                  ref={searchInputRef}
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search documents..."
                  className="w-[240px] h-9 pl-8 pr-8 rounded-lg bg-[#111317] border border-white/[0.08] text-[12.5px] text-[#E4E4E7] placeholder:text-[#6B7280] focus:outline-none focus:border-white/[0.2]"
                />
                <span className="absolute right-2.5 text-[10px] text-[#6B7280] font-mono">/</span>
              </div>

              <select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value as CategoryGroup)}
                className="h-9 px-3 rounded-lg bg-[#111317] border border-white/[0.08] text-[12px] text-[#D1D5DB] focus:outline-none"
              >
                <option value="all">Category: All</option>
                <option value="dpr_reports">DPR Reports</option>
                <option value="technical_schedules">Technical Schedules</option>
                <option value="drawings">Drawings</option>
                <option value="estimates_boq">Estimates / BOQ</option>
                <option value="alignment">Alignment</option>
                <option value="other">Other</option>
              </select>

              <select
                value={processingFilter}
                onChange={(e) => setProcessingFilter(e.target.value)}
                className="h-9 px-3 rounded-lg bg-[#111317] border border-white/[0.08] text-[12px] text-[#D1D5DB] focus:outline-none"
              >
                <option value="all">Processing: All</option>
                <option value="completed">Completed</option>
                <option value="pending">Pending</option>
                <option value="failed">Failed</option>
                <option value="uploaded">Uploaded</option>
              </select>

              <select
                value={extractionFilter}
                onChange={(e) => setExtractionFilter(e.target.value)}
                className="h-9 px-3 rounded-lg bg-[#111317] border border-white/[0.08] text-[12px] text-[#D1D5DB] focus:outline-none"
              >
                <option value="all">Extraction: All</option>
                <option value="success">Success</option>
                <option value="partial">Partial</option>
                <option value="empty">Empty</option>
                <option value="error">Error</option>
                <option value="pending">Pending</option>
              </select>

              <button
                type="button"
                onClick={() => setErrorsOnly((v) => !v)}
                className={`h-9 px-3 rounded-lg border text-[12px] transition-colors cursor-pointer ${
                  errorsOnly
                    ? 'bg-[#35181B] border-[#522428] text-[#FCA5A5]'
                    : 'bg-[#111317] border-white/[0.08] text-[#D1D5DB] hover:bg-white/[0.03]'
                }`}
              >
                Errors {errorsOnly ? 'On' : 'All'}
              </button>
            </div>

            <div className="text-[12px] text-[#8A8F98] tabular-nums">
              {inventoryFailed
                ? 'Inventory unavailable'
                : loading && !data
                ? 'Loading...'
                : `${filteredFiles.length} documents`}
            </div>
          </div>

          {/* 3-Column Repository Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
            {/* Left Panel: Categories */}
            <aside className="lg:col-span-2 rounded-xl bg-[#111317] border border-white/[0.08] p-3">
              <div className="px-2 pb-2 text-[12px] font-semibold text-[#E4E4E7]">
                Categories
              </div>
              <div className="space-y-0.5">
                {CATEGORY_ITEMS.map((cat) => {
                  const active = selectedCategory === cat.id
                  return (
                    <button
                      key={cat.id}
                      type="button"
                      onClick={() => setSelectedCategory(cat.id)}
                      className={`w-full flex items-center justify-between px-2.5 py-2 rounded-lg text-[12px] transition-colors cursor-pointer ${
                        active
                          ? 'bg-[#1B1D22] text-[#F4F4F5] font-medium'
                          : 'text-[#8A8F98] hover:text-[#E4E4E7] hover:bg-white/[0.03]'
                      }`}
                    >
                      <span className="flex items-center gap-2 truncate">
                        <FolderOpen className="w-3.5 h-3.5 shrink-0 text-[#6B7280]" />
                        <span className="truncate">{cat.label}</span>
                      </span>
                      <span className="text-[11px] text-[#6B7280] tabular-nums">
                        {inventoryFailed ? '—' : categoryCounts[cat.id]}
                      </span>
                    </button>
                  )
                })}
              </div>
            </aside>

            {/* Centre Panel: Document Table */}
            <section className="lg:col-span-6 rounded-xl bg-[#111317] border border-white/[0.08] overflow-visible">
              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-white/[0.06] text-[10.5px] font-medium uppercase tracking-wider text-[#6B7280]">
                      <th className="py-3 pl-4 pr-2 w-8">
                        <input
                          type="checkbox"
                          aria-label="Select all documents"
                          checked={
                            filteredFiles.length > 0 &&
                            filteredFiles.every((f) => checkedPaths.has(f.file.relative_path))
                          }
                          onChange={toggleSelectAll}
                          className="rounded border-white/[0.2] bg-[#0B0C0E] accent-[#E4F222] cursor-pointer"
                        />
                      </th>
                      <th className="py-3 px-2">Name</th>
                      <th className="py-3 px-2">Category</th>
                      <th className="py-3 px-2">Processing</th>
                      <th className="py-3 px-2">Extraction</th>
                      <th className="py-3 pl-2 pr-4 text-right w-10"></th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[0.06] text-[12.5px]">
                    {inventoryFailed ? (
                      <tr>
                        <td colSpan={6} className="py-12 px-4 text-center space-y-2">
                          <div className="text-[#FCA5A5] text-[13px] font-medium">
                            Failed to load document inventory from backend
                          </div>
                          <div className="text-[#8A8F98] text-[12px]">
                            {error || 'Backend inventory service is unreachable.'}
                          </div>
                          <button
                            type="button"
                            onClick={() => void onRefresh()}
                            className="mt-2 px-3 py-1.5 rounded-lg bg-[#181A20] border border-white/[0.1] text-[12px] text-[#E4E4E7] hover:bg-white/[0.05] cursor-pointer"
                          >
                            Retry
                          </button>
                        </td>
                      </tr>
                    ) : loading && !data ? (
                      <tr>
                        <td colSpan={6} className="py-12 px-4 text-center text-[#8A8F98]">
                          Loading repository...
                        </td>
                      </tr>
                    ) : allFiles.length === 0 ? (
                      <tr>
                        <td colSpan={6} className="py-12 px-4 text-center text-[#8A8F98]">
                          No documents found in this project.
                        </td>
                      </tr>
                    ) : filteredFiles.length === 0 ? (
                      <tr>
                        <td colSpan={6} className="py-12 px-4 text-center space-y-2">
                          <div className="text-[#8A8F98]">No documents match current filters.</div>
                          <button
                            type="button"
                            onClick={clearFilters}
                            className="text-[12px] text-[#E4F222] hover:underline cursor-pointer"
                          >
                            Clear filters
                          </button>
                        </td>
                      </tr>
                    ) : (
                      filteredFiles.map(({ file, group, procStatus, extStatus, isUpload }) => {
                        const isSelected = file.relative_path === selectedRelPath
                        const isChecked = checkedPaths.has(file.relative_path)
                        const menuOpen = openMenuPath === file.relative_path
                        return (
                          <tr
                            key={file.relative_path}
                            onClick={() => setSelectedRelPath(file.relative_path)}
                            className={`cursor-pointer transition-colors ${
                              isSelected ? 'bg-[#191B20]' : 'hover:bg-white/[0.02]'
                            }`}
                          >
                            <td
                              className="py-3.5 pl-4 pr-2"
                              onClick={(e) => e.stopPropagation()}
                            >
                              <input
                                type="checkbox"
                                aria-label={`Select ${file.file_name}`}
                                checked={isChecked}
                                onChange={() => toggleRowCheck(file.relative_path)}
                                className="rounded border-white/[0.2] bg-[#0B0C0E] accent-[#E4F222] cursor-pointer"
                              />
                            </td>
                            <td className="py-3.5 px-2 max-w-[230px]">
                              <div className="flex items-center gap-2.5">
                                <FileIcon format={file.format} />
                                <div className="min-w-0">
                                  <div className="flex items-center gap-1.5">
                                    <span
                                      className="text-[#F4F4F5] font-medium truncate"
                                      title={file.file_name}
                                    >
                                      {file.file_name}
                                    </span>
                                    {isUpload && (
                                      <span className="shrink-0 px-1.5 py-0.2 rounded text-[9.5px] bg-[#1E293B] text-[#93C5FD] border border-[#334155]">
                                        Uploaded
                                      </span>
                                    )}
                                  </div>
                                  <div className="text-[11px] text-[#8A8F98] uppercase mt-0.5">
                                    {file.size_mb.toFixed(2)} MB · {file.format}
                                  </div>
                                </div>
                              </div>
                            </td>
                            <td className="py-3.5 px-2 whitespace-nowrap">
                              <span className="inline-flex px-2 py-0.5 rounded bg-[#181A20] border border-white/[0.07] text-[11px] text-[#D1D5DB]">
                                {formatCategoryBadge(group)}
                              </span>
                            </td>
                            <td className="py-3.5 px-2 whitespace-nowrap">
                              <span className="inline-flex items-center gap-1.5 text-[11.5px] text-[#D1D5DB] capitalize">
                                <span
                                  className={`w-1.5 h-1.5 rounded-full ${
                                    procStatus === 'completed'
                                      ? 'bg-[#4ADE80]'
                                      : procStatus === 'failed'
                                      ? 'bg-[#F87171]'
                                      : procStatus === 'uploaded'
                                      ? 'bg-[#60A5FA]'
                                      : 'bg-[#9CA3AF]'
                                  }`}
                                />
                                {procStatus}
                              </span>
                            </td>
                            <td className="py-3.5 px-2 whitespace-nowrap">
                              <span
                                className={`inline-flex px-2 py-0.5 rounded text-[11px] border capitalize ${
                                  extStatus === 'success'
                                    ? 'bg-[#142D20] text-[#4ADE80] border-[#1E4631]'
                                    : extStatus === 'partial'
                                    ? 'bg-[#332713] text-[#D8A648] border-[#4C3A1C]'
                                    : extStatus === 'error'
                                    ? 'bg-[#35181B] text-[#FCA5A5] border-[#522428]'
                                    : 'bg-[#1E2026] text-[#9CA3AF] border-[#2D3039]'
                                }`}
                              >
                                {extStatus === 'not_run' ? 'Not run' : extStatus}
                              </span>
                            </td>
                            <td
                              className="py-3.5 pl-2 pr-4 text-right relative"
                              onClick={(e) => e.stopPropagation()}
                            >
                              <button
                                type="button"
                                aria-label={`Actions for ${file.file_name}`}
                                onClick={() =>
                                  setOpenMenuPath(menuOpen ? null : file.relative_path)
                                }
                                className="p-1 rounded hover:bg-white/[0.06] text-[#8A8F98] hover:text-[#F4F4F5] cursor-pointer"
                              >
                                <MoreHorizontal className="w-4 h-4" />
                              </button>
                              {menuOpen && (
                                <div className="absolute right-4 top-10 z-30 w-44 rounded-lg bg-[#16181D] border border-white/[0.1] shadow-xl py-1 text-left text-[12px]">
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setSelectedRelPath(file.relative_path)
                                      setInspectorTab('preview')
                                      setOpenMenuPath(null)
                                    }}
                                    className="w-full px-3 py-1.5 text-[#E4E4E7] hover:bg-white/[0.05] cursor-pointer"
                                  >
                                    Preview Document
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setSelectedRelPath(file.relative_path)
                                      setInspectorTab('details')
                                      setOpenMenuPath(null)
                                    }}
                                    className="w-full px-3 py-1.5 text-[#E4E4E7] hover:bg-white/[0.05] cursor-pointer"
                                  >
                                    View Details
                                  </button>
                                  <button
                                    type="button"
                                    onClick={() => {
                                      setSelectedRelPath(file.relative_path)
                                      setInspectorTab('logs')
                                      setOpenMenuPath(null)
                                    }}
                                    className="w-full px-3 py-1.5 text-[#E4E4E7] hover:bg-white/[0.05] cursor-pointer"
                                  >
                                    View Logs
                                  </button>
                                  <a
                                    href={getDocumentFileUrl(file.relative_path)}
                                    target="_blank"
                                    rel="noreferrer"
                                    onClick={() => setOpenMenuPath(null)}
                                    className="block w-full px-3 py-1.5 text-[#E4E4E7] hover:bg-white/[0.05]"
                                  >
                                    Open Raw File
                                  </a>
                                  {!isUpload && (
                                    <button
                                      type="button"
                                      onClick={() => {
                                        setOpenMenuPath(null)
                                        void handleReprocess(file.relative_path)
                                      }}
                                      className="w-full px-3 py-1.5 text-[#E4F222] hover:bg-white/[0.05] border-t border-white/[0.06] mt-1 pt-1.5 cursor-pointer"
                                    >
                                      Reprocess Document
                                    </button>
                                  )}
                                </div>
                              )}
                            </td>
                          </tr>
                        )
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </section>

            {/* Right Panel: Selected Document Inspector */}
            <aside className="lg:col-span-4 rounded-xl bg-[#111317] border border-white/[0.08] p-4 space-y-4">
              {!selectedItem ? (
                <div className="py-12 text-center text-[12.5px] text-[#6B7280]">
                  Select a document to inspect preview, metadata, and processing logs.
                </div>
              ) : (
                <>
                  {/* Selected Header */}
                  <div className="flex items-start justify-between gap-2.5">
                    <div className="flex items-start gap-2.5 min-w-0">
                      <FileIcon format={selectedItem.file.format} />
                      <div className="min-w-0">
                        <div
                          className="text-[13.5px] font-semibold text-[#F4F4F5] truncate"
                          title={selectedItem.file.file_name}
                        >
                          {selectedItem.file.file_name}
                        </div>
                        <div className="text-[11px] text-[#8A8F98] uppercase mt-0.5 flex items-center gap-1.5">
                          <span>
                            {selectedItem.file.format} · {selectedItem.file.size_mb.toFixed(2)} MB
                          </span>
                          {selectedItem.isUpload ? (
                            <span className="normal-case px-1.5 py-0.2 rounded bg-[#1E293B] text-[#93C5FD] text-[10px]">
                              Uploaded
                            </span>
                          ) : (
                            <span className="normal-case inline-flex items-center gap-1 text-[#6B7280] text-[10px]">
                              <Lock className="w-2.5 h-2.5" /> Protected Source
                            </span>
                          )}
                        </div>
                      </div>
                    </div>
                    <a
                      href={getDocumentFileUrl(selectedItem.file.relative_path)}
                      target="_blank"
                      rel="noreferrer"
                      title="Open raw file in new tab"
                      className="p-1.5 rounded-lg hover:bg-white/[0.06] text-[#8A8F98] hover:text-[#F4F4F5]"
                    >
                      <ExternalLink className="w-3.5 h-3.5" />
                    </a>
                  </div>

                  {/* Inspector Tabs */}
                  <div className="flex items-center gap-5 border-b border-white/[0.07] text-[12px]">
                    {(['preview', 'details', 'logs'] as const).map((t) => (
                      <button
                        key={t}
                        type="button"
                        onClick={() => setInspectorTab(t)}
                        className={`pb-2 capitalize font-medium border-b-2 transition-colors cursor-pointer ${
                          inspectorTab === t
                            ? 'border-[#F4F4F5] text-[#F4F4F5]'
                            : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
                        }`}
                      >
                        {t}
                      </button>
                    ))}
                  </div>

                  {/* Inspector Body */}
                  {inspectorTab === 'preview' && (
                    <div className="rounded-lg bg-[#0B0C0E] border border-white/[0.07] p-3 space-y-2.5">
                      {selectedItem.file.format === 'pdf' ? (
                        <>
                          <div className="flex items-center justify-between text-[11px] text-[#8A8F98]">
                            <div className="flex items-center gap-1.5">
                              <button
                                type="button"
                                onClick={() => setPdfViewMode('pdf')}
                                className={`px-2 py-0.5 rounded text-[11px] cursor-pointer ${
                                  pdfViewMode === 'pdf'
                                    ? 'bg-[#1B1D22] text-[#F4F4F5]'
                                    : 'text-[#8A8F98] hover:text-[#E4E4E7]'
                                }`}
                              >
                                PDF Viewer
                              </button>
                              {!selectedItem.isUpload && (
                                <button
                                  type="button"
                                  onClick={() => setPdfViewMode('text')}
                                  className={`px-2 py-0.5 rounded text-[11px] cursor-pointer ${
                                    pdfViewMode === 'text'
                                      ? 'bg-[#1B1D22] text-[#F4F4F5]'
                                      : 'text-[#8A8F98] hover:text-[#E4E4E7]'
                                  }`}
                                >
                                  Extracted Text
                                </button>
                              )}
                            </div>
                            <a
                              href={getDocumentFileUrl(selectedItem.file.relative_path)}
                              target="_blank"
                              rel="noreferrer"
                              className="text-[10.5px] text-[#8A8F98] hover:text-[#F4F4F5] underline"
                            >
                              Full Screen
                            </a>
                          </div>

                          {pdfViewMode === 'pdf' ? (
                            <iframe
                              title={`PDF Preview: ${selectedItem.file.file_name}`}
                              src={`${getDocumentFileUrl(selectedItem.file.relative_path)}#toolbar=1&navpanes=0`}
                              className="w-full h-[240px] rounded bg-[#14161B] border border-white/[0.06]"
                            />
                          ) : (
                            <div className="min-h-[190px] max-h-[240px] overflow-y-auto rounded bg-[#14161B] p-3 text-[11.5px] text-[#D1D5DB] font-mono whitespace-pre-wrap leading-relaxed">
                              {previewLoading
                                ? 'Loading extracted text...'
                                : previewError
                                ? previewError
                                : activeSample
                                ? typeof activeSample.content === 'string'
                                  ? activeSample.content || '(Empty text layer on this page)'
                                  : JSON.stringify(activeSample.content, null, 2)
                                : 'No extracted records available.'}
                            </div>
                          )}
                        </>
                      ) : (
                        <>
                          {selectedItem.file.format === 'xlsx' && excelSheets.length > 0 && (
                            <div className="flex flex-wrap items-center gap-1.5 pb-1 border-b border-white/[0.06]">
                              <span className="text-[10.5px] text-[#8A8F98]">Sheets:</span>
                              {excelSheets.map((sheet) => (
                                <span
                                  key={sheet}
                                  className="px-1.5 py-0.5 rounded bg-[#181A20] border border-white/[0.07] text-[10.5px] text-[#D1D5DB]"
                                >
                                  {sheet}
                                </span>
                              ))}
                            </div>
                          )}

                          <div className="flex items-center justify-between text-[11px] text-[#8A8F98]">
                            <div className="flex items-center gap-2">
                              <button
                                type="button"
                                disabled={previewSampleIdx <= 0}
                                onClick={() => setPreviewSampleIdx((i) => Math.max(0, i - 1))}
                                className="p-0.5 hover:text-white disabled:opacity-30 cursor-pointer"
                              >
                                <ChevronLeft className="w-3.5 h-3.5" />
                              </button>
                              <span>
                                {samples.length > 0 ? `${previewSampleIdx + 1} / ${samples.length}` : '0 / 0'}
                              </span>
                              <button
                                type="button"
                                disabled={previewSampleIdx >= samples.length - 1}
                                onClick={() =>
                                  setPreviewSampleIdx((i) => Math.min(samples.length - 1, i + 1))
                                }
                                className="p-0.5 hover:text-white disabled:opacity-30 cursor-pointer"
                              >
                                <ChevronRight className="w-3.5 h-3.5" />
                              </button>
                            </div>
                            <span className="font-mono text-[10.5px] truncate max-w-[160px]">
                              {activeSample ? activeSample.reference : '—'}
                            </span>
                          </div>

                          <div className="min-h-[170px] max-h-[210px] overflow-y-auto rounded bg-[#14161B] p-3 text-[11.5px] text-[#D1D5DB] font-mono whitespace-pre-wrap leading-relaxed">
                            {previewLoading
                              ? 'Loading extracted preview...'
                              : previewError
                              ? previewError
                              : activeSample
                              ? typeof activeSample.content === 'string'
                                ? activeSample.content || '(Empty text layer on this page)'
                                : JSON.stringify(activeSample.content, null, 2)
                              : 'No extracted records available.'}
                          </div>
                        </>
                      )}
                    </div>
                  )}

                  {inspectorTab === 'details' && (
                    <div className="space-y-2 text-[12px]">
                      <div className="flex justify-between gap-2">
                        <span className="text-[#8A8F98]">Source</span>
                        <span className="text-[#D1D5DB]">
                          {selectedItem.isUpload ? 'Uploaded File' : 'Protected Original Dataset'}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#8A8F98]">Folder Group</span>
                        <span className="text-[#D1D5DB] truncate max-w-[180px]">
                          {selectedItem.file.folder_group}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#8A8F98]">Records Extracted</span>
                        <span className="text-[#D1D5DB] tabular-nums">
                          {selectedItem.ext?.records_extracted ?? 0}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#8A8F98]">Tables Extracted</span>
                        <span className="text-[#D1D5DB] tabular-nums">
                          {selectedItem.ext?.tables_extracted ?? 0}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#8A8F98]">Eng. Candidates</span>
                        <span className="text-[#D1D5DB] tabular-nums">
                          {selectedItem.ext?.engineering_candidates_extracted ?? 0}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#8A8F98]">Formula Errors</span>
                        <span className="text-[#D1D5DB] tabular-nums">
                          {selectedItem.ext?.formula_errors_detected ?? 0}
                        </span>
                      </div>
                    </div>
                  )}

                  {inspectorTab === 'logs' && (
                    <div className="rounded-lg bg-[#0B0C0E] border border-white/[0.07] p-3 text-[11.5px] space-y-2 max-h-[210px] overflow-y-auto">
                      {selectedItem.ext?.error_message && (
                        <div className="text-[#FCA5A5]">Error: {selectedItem.ext.error_message}</div>
                      )}
                      {selectedItem.ext?.warnings.length ? (
                        selectedItem.ext.warnings.map((w, i) => (
                          <div key={i} className="text-[#D8A648]">
                            Warning: {w}
                          </div>
                        ))
                      ) : (
                        <div className="text-[#8A8F98]">No extraction warnings recorded.</div>
                      )}
                    </div>
                  )}

                  {/* Bottom Status Rows */}
                  <div className="space-y-2 pt-2 border-t border-white/[0.07] text-[12px]">
                    <div className="flex items-center justify-between">
                      <span className="text-[#8A8F98]">Processing Status</span>
                      <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-[#181A20] border border-white/[0.07] text-[#E4E4E7] capitalize">
                        <span
                          className={`w-1.5 h-1.5 rounded-full ${
                            selectedItem.procStatus === 'completed'
                              ? 'bg-[#4ADE80]'
                              : selectedItem.procStatus === 'failed'
                              ? 'bg-[#F87171]'
                              : 'bg-[#60A5FA]'
                          }`}
                        />
                        {selectedItem.procStatus}
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-[#8A8F98]">Extraction Status</span>
                      <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-[#181A20] border border-white/[0.07] text-[#E4E4E7] capitalize">
                        {selectedItem.extStatus === 'not_run' ? 'Not run' : selectedItem.extStatus}
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-[#8A8F98]">Processing Errors</span>
                      <span className="text-[#D1D5DB]">
                        {selectedItem.ext?.formula_errors_detected
                          ? `${selectedItem.ext.formula_errors_detected} formula errors`
                          : selectedItem.ext?.error_message || '—'}
                      </span>
                    </div>
                  </div>

                  {!selectedItem.isUpload && (
                    <button
                      type="button"
                      disabled={reprocessing}
                      onClick={() => void handleReprocess()}
                      className="w-full h-9 rounded-lg bg-[#16181D] hover:bg-[#1C1F26] border border-white/[0.08] text-[12.5px] font-medium text-[#E4E4E7] flex items-center justify-center gap-2 transition-colors disabled:opacity-50 cursor-pointer"
                    >
                      <RefreshCw className={`w-3.5 h-3.5 ${reprocessing ? 'animate-spin' : ''}`} />
                      {reprocessing ? 'Reprocessing...' : 'Reprocess Document'}
                    </button>
                  )}
                </>
              )}
            </aside>
          </div>
        </div>
      ) : (
        /* Uploads Tab */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <section className="lg:col-span-7 rounded-xl bg-[#111317] border border-white/[0.08] p-6">
            <h2 className="text-[15px] font-semibold text-[#F4F4F5] mb-1">Upload DPR Documents</h2>
            <p className="text-[12px] text-[#8A8F98] mb-4">
              Supported formats: <span className="text-[#D1D5DB]">PDF, XLSX, PPTX, KMZ</span>. Uploaded files are stored separately in <code className="text-[#D1D5DB]">processed_data/uploads/</code> so the protected <code className="text-[#D1D5DB]">Datasets/</code> source remains unmodified.
            </p>

            <label
              onDragOver={(e) => {
                e.preventDefault()
                setIsDragging(true)
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => {
                e.preventDefault()
                setIsDragging(false)
                handleFilesSelected(e.dataTransfer.files)
              }}
              className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed py-14 px-6 text-center transition-colors cursor-pointer ${
                isDragging
                  ? 'border-[#E4F222] bg-[#17191E]'
                  : 'border-white/[0.12] bg-[#0B0C0E] hover:border-white/[0.25]'
              }`}
            >
              <Upload className="w-7 h-7 text-[#8A8F98] mb-3" />
              <div className="text-[13px] font-medium text-[#F4F4F5]">
                Drag and drop DPR files here, or click to browse
              </div>
              <div className="text-[11.5px] text-[#6B7280] mt-1">
                PDF · XLSX · PPTX · KMZ
              </div>
              <input
                type="file"
                multiple
                className="hidden"
                onChange={(e) => handleFilesSelected(e.target.files)}
              />
            </label>
          </section>

          <section className="lg:col-span-5 rounded-xl bg-[#111317] border border-white/[0.08] p-6 space-y-3">
            <h2 className="text-[15px] font-semibold text-[#F4F4F5]">Upload Queue &amp; Status</h2>
            {uploadQueue.length === 0 ? (
              <div className="py-10 text-center text-[12px] text-[#6B7280]">
                No files uploaded in this session.
              </div>
            ) : (
              <div className="space-y-2.5">
                {uploadQueue.map((u) => (
                  <div
                    key={u.id}
                    className="rounded-lg bg-[#0B0C0E] border border-white/[0.07] p-3 space-y-2"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-[12.5px] font-medium text-[#F4F4F5] truncate">
                        {u.name}
                      </span>
                      {u.status === 'uploaded' ? (
                        <span className="inline-flex items-center gap-1 text-[11px] text-[#4ADE80]">
                          <CheckCircle2 className="w-3.5 h-3.5" /> Uploaded
                        </span>
                      ) : u.status === 'uploading' ? (
                        <span className="text-[11px] text-[#93C5FD] tabular-nums">
                          {u.progress}%
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[11px] text-[#FCA5A5]">
                          <AlertCircle className="w-3.5 h-3.5" /> Failed
                        </span>
                      )}
                    </div>
                    {u.status === 'uploading' && (
                      <div className="w-full h-1.5 rounded-full bg-white/[0.06] overflow-hidden">
                        <div
                          className="h-full bg-[#E4F222] transition-all"
                          style={{ width: `${u.progress}%` }}
                        />
                      </div>
                    )}
                    <div className="text-[11px] text-[#6B7280]">
                      {u.format} · {u.sizeMb}
                    </div>
                    {u.errorDetail && (
                      <div className="text-[11px] text-[#FCA5A5]">{u.errorDetail}</div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  )
}
