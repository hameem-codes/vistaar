import {
  ChevronDown,
  ChevronUp,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  Link2,
  MapPin,
  MoreHorizontal,
} from 'lucide-react'
import { useState } from 'react'
import { MockFinding, MockSourceReference } from '../../data/findingsMockData'
import { FindingSeverityBadge, FindingStatusBadge } from './FindingSeverityBadge'

interface FindingDetailsPanelProps {
  finding: MockFinding | null
  onSimulateOpenSource: (ref: MockSourceReference) => void
}

function SourceIcon({ name }: { name: string }) {
  const lower = name.toLowerCase()
  if (lower.endsWith('.xlsx')) return <FileSpreadsheet className="w-3.5 h-3.5 text-[#8A8F98] shrink-0" />
  if (lower.endsWith('.kmz')) return <MapPin className="w-3.5 h-3.5 text-[#8A8F98] shrink-0" />
  return <FileText className="w-3.5 h-3.5 text-[#8A8F98] shrink-0" />
}

export function FindingDetailsPanel({
  finding,
  onSimulateOpenSource,
}: FindingDetailsPanelProps) {
  const [sourcesExpanded, setSourcesExpanded] = useState(true)

  if (!finding) {
    return (
      <aside className="rounded-xl bg-[#111317] border border-white/[0.08] p-6 text-center text-[12.5px] text-[#6B7280]">
        Select a finding from the table to inspect its details, source references, and corrective actions.
      </aside>
    )
  }

  const dotColor =
    finding.severity === 'Critical'
      ? 'bg-[#EF4444]'
      : finding.severity === 'Major'
      ? 'bg-[#F59E0B]'
      : finding.severity === 'Minor'
      ? 'bg-[#9CA3AF]'
      : 'bg-[#6B7280]'

  return (
    <aside className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-5">
      {/* Top ID & Actions */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className={`w-2 h-2 rounded-full ${dotColor}`} />
          <span className="font-mono text-[13px] font-semibold text-[#F4F4F5]">
            {finding.id}
          </span>
        </div>
        <div className="flex items-center gap-2 text-[#8A8F98]">
          <Link2 className="w-3.5 h-3.5" />
          <ExternalLink className="w-3.5 h-3.5" />
          <MoreHorizontal className="w-3.5 h-3.5" />
        </div>
      </div>

      {/* Title & Full Description */}
      <div>
        {finding.reviewLabel && (
          <p className="text-[11px] font-medium text-[#D8A648] mb-1.5">
            {finding.reviewLabel}
          </p>
        )}
        <h2 className="text-[18px] font-semibold text-[#F4F4F5] leading-snug">
          {finding.title}
        </h2>
        <p className="text-[12.5px] text-[#9CA3AF] mt-2 leading-relaxed">
          {finding.fullDescription}
        </p>
      </div>

      {/* Metadata Badges */}
      <div className="grid grid-cols-3 gap-2 pt-2 border-t border-white/[0.07]">
        <div>
          <div className="text-[11px] text-[#6B7280] mb-1.5">Severity</div>
          <FindingSeverityBadge severity={finding.severity} />
        </div>
        <div>
          <div className="text-[11px] text-[#6B7280] mb-1.5">Status</div>
          <FindingStatusBadge status={finding.status} />
        </div>
        <div>
          <div className="text-[11px] text-[#6B7280] mb-1.5">Check</div>
          <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-[#181A20] border border-white/[0.08] text-[11px] text-[#D1D5DB] whitespace-nowrap">
            <span className="w-1.5 h-1.5 rounded-full bg-[#9CA3AF]" />
            {finding.checkCategory}
          </span>
        </div>
      </div>

      {/* Source References */}
      <div className="pt-2 border-t border-white/[0.07] space-y-2.5">
        <button
          type="button"
          onClick={() => setSourcesExpanded((v) => !v)}
          className="w-full flex items-center justify-between text-left cursor-pointer"
        >
          <span className="flex items-center gap-2 text-[13px] font-semibold text-[#F4F4F5]">
            Source References
            <span className="px-2 py-0.5 rounded-full bg-[#181A20] border border-white/[0.07] text-[11px] text-[#9CA3AF]">
              {finding.sourceReferences.length}
            </span>
          </span>
          {sourcesExpanded ? (
            <ChevronUp className="w-4 h-4 text-[#8A8F98]" />
          ) : (
            <ChevronDown className="w-4 h-4 text-[#8A8F98]" />
          )}
        </button>

        {sourcesExpanded && (
          <div className="space-y-2">
            {finding.sourceReferences.map((ref, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => onSimulateOpenSource(ref)}
                className="w-full flex items-center justify-between px-3 py-2.5 rounded-lg bg-[#0B0C0E] border border-white/[0.07] hover:border-white/[0.2] text-[12px] transition-colors cursor-pointer"
              >
                <span className="flex items-center gap-2 text-[#E4E4E7] truncate">
                  <SourceIcon name={ref.documentName} />
                  <span className="truncate">{ref.documentName}</span>
                </span>
                <span className="px-2 py-0.5 rounded bg-[#181A20] text-[11px] text-[#9CA3AF] shrink-0 ml-2">
                  {ref.location}
                </span>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Suggested Corrective Action */}
      <div className="pt-2 border-t border-white/[0.07] space-y-2.5">
        <h3 className="text-[13px] font-semibold text-[#F4F4F5]">
          Suggested Corrective Action
        </h3>
        <div className="rounded-lg bg-[#0B0C0E] border border-white/[0.07] p-3.5">
          <ul className="list-disc pl-4 space-y-1.5 text-[12px] text-[#D1D5DB] leading-relaxed">
            {finding.suggestedActions.map((act, idx) => (
              <li key={idx}>{act}</li>
            ))}
          </ul>
        </div>
      </div>
    </aside>
  )
}
