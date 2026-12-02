import { CheckCircle2, Download } from 'lucide-react'

interface FindingsHeaderProps {
  selectedCount: number
  onConfirmSelected: () => void
  onExportReport: () => void
}

export function FindingsHeader({
  selectedCount,
  onConfirmSelected,
  onExportReport,
}: FindingsHeaderProps) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div>
        <div className="text-[11px] font-medium tracking-wider uppercase text-[#8A8F98]">
          NH-753B &nbsp;·&nbsp; FINDINGS
        </div>
        <h1 className="text-[28px] font-semibold tracking-tight text-[#F4F4F5] mt-1 leading-tight">
          Findings
        </h1>
        <p className="text-[13px] text-[#8A8F98] mt-1">
          Review, verify and take action on validation findings.
        </p>
      </div>

      <div className="flex items-center gap-2.5">
        <button
          type="button"
          onClick={onConfirmSelected}
          className="h-9 px-4 rounded-lg bg-[#E4F222] hover:bg-[#d8e61e] text-[#0A0B0D] font-semibold text-[13px] inline-flex items-center gap-2 transition-colors cursor-pointer"
        >
          <CheckCircle2 className="w-4 h-4" />
          Confirm Finding{selectedCount > 1 ? ` (${selectedCount})` : ''}
        </button>
        <button
          type="button"
          onClick={onExportReport}
          className="h-9 px-4 rounded-lg bg-[#16181D] hover:bg-[#1C1F26] border border-white/[0.08] text-[13px] font-medium text-[#E4E4E7] inline-flex items-center gap-2 transition-colors cursor-pointer"
        >
          <Download className="w-3.5 h-3.5 text-[#9CA3AF]" />
          Export Report
        </button>
      </div>
    </div>
  )
}
