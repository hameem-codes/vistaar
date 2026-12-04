import { MockReviewFinding } from '../../data/reviewMockData'
import { FindingSeverityBadge } from '../findings/FindingSeverityBadge'

export function FindingSummary({ finding }: { finding: MockReviewFinding }) {
  return (
    <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="font-mono text-[13px] font-semibold text-[#F4F4F5]">
            {finding.id}
          </span>
          <FindingSeverityBadge severity={finding.severity} />
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full bg-[#181A20] border border-white/[0.08] text-[11px] text-[#D1D5DB]">
            {finding.checkCategory}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {(finding as { reviewLabel?: string }).reviewLabel && (
            <span className="px-2.5 py-0.5 rounded-full bg-[#332713] border border-[#4C3A1C] text-[11px] text-[#D8A648]">
              {(finding as { reviewLabel?: string }).reviewLabel}
            </span>
          )}
          <span className="px-2.5 py-0.5 rounded-full bg-[#181A20] border border-white/[0.08] text-[11px] text-[#9CA3AF]">
            Decision: {finding.decisionStatus}
          </span>
        </div>
      </div>

      <div>
        <h2 className="text-[17px] font-semibold text-[#F4F4F5]">{finding.title}</h2>
        <p className="text-[12.5px] text-[#9CA3AF] mt-1 leading-relaxed">
          {finding.description}
        </p>
      </div>
    </section>
  )
}
