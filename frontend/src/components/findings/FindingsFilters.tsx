import { Search, X } from 'lucide-react'

interface FindingsFiltersProps {
  searchQuery: string
  onSearchChange: (v: string) => void
  severityFilter: string
  onSeverityChange: (v: string) => void
  checkFilter: string
  onCheckChange: (v: string) => void
  documentFilter: string
  onDocumentChange: (v: string) => void
  statusFilter: string
  onStatusChange: (v: string) => void
  checkOptions: string[]
  documentOptions: string[]
  filteredCount: number
  hasActiveFilters: boolean
  onClearFilters: () => void
}

export function FindingsFilters({
  searchQuery,
  onSearchChange,
  severityFilter,
  onSeverityChange,
  checkFilter,
  onCheckChange,
  documentFilter,
  onDocumentChange,
  statusFilter,
  onStatusChange,
  checkOptions,
  documentOptions,
  filteredCount,
  hasActiveFilters,
  onClearFilters,
}: FindingsFiltersProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3">
      <div className="flex flex-wrap items-center gap-2.5">
        <div className="relative flex items-center">
          <Search className="w-3.5 h-3.5 text-[#6B7280] absolute left-3 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search findings..."
            className="w-[220px] h-9 pl-8 pr-8 rounded-lg bg-[#111317] border border-white/[0.08] text-[12.5px] text-[#E4E4E7] placeholder:text-[#6B7280] focus:outline-none focus:border-white/[0.2]"
          />
          <span className="absolute right-2.5 text-[10px] text-[#6B7280] font-mono">/</span>
        </div>

        <select
          value={severityFilter}
          onChange={(e) => onSeverityChange(e.target.value)}
          className="h-9 px-3 rounded-lg bg-[#111317] border border-white/[0.08] text-[12px] text-[#D1D5DB] focus:outline-none"
        >
          <option value="all">Severity</option>
          <option value="Critical">Critical</option>
          <option value="Major">Major</option>
          <option value="Minor">Minor</option>
          <option value="Advisory">Advisory</option>
        </select>

        <select
          value={checkFilter}
          onChange={(e) => onCheckChange(e.target.value)}
          className="h-9 px-3 rounded-lg bg-[#111317] border border-white/[0.08] text-[12px] text-[#D1D5DB] focus:outline-none"
        >
          <option value="all">Check</option>
          {checkOptions.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>

        <select
          value={documentFilter}
          onChange={(e) => onDocumentChange(e.target.value)}
          className="h-9 px-3 max-w-[170px] rounded-lg bg-[#111317] border border-white/[0.08] text-[12px] text-[#D1D5DB] focus:outline-none"
        >
          <option value="all">Document</option>
          {documentOptions.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>

        <select
          value={statusFilter}
          onChange={(e) => onStatusChange(e.target.value)}
          className="h-9 px-3 rounded-lg bg-[#111317] border border-white/[0.08] text-[12px] text-[#D1D5DB] focus:outline-none"
        >
          <option value="all">Status</option>
          <option value="Confirmed">Confirmed</option>
          <option value="Unverified">Unverified</option>
        </select>

        {hasActiveFilters && (
          <button
            type="button"
            onClick={onClearFilters}
            className="h-9 px-2.5 rounded-lg bg-[#181A20] hover:bg-[#20232B] border border-white/[0.08] text-[11.5px] text-[#9CA3AF] hover:text-[#F4F4F5] inline-flex items-center gap-1 cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
            Clear
          </button>
        )}
      </div>

      <div className="text-[12px] text-[#8A8F98] tabular-nums">
        {filteredCount} findings
      </div>
    </div>
  )
}
