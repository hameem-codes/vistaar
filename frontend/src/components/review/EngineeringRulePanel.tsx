import { MockReviewFinding } from '../../data/reviewMockData'

export function EngineeringRulePanel({ finding }: { finding: MockReviewFinding }) {
  return (
    <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-2.5">
      <div className="flex items-center justify-between">
        <h3 className="text-[14px] font-semibold text-[#F4F4F5]">
          Applicable Engineering Rule
        </h3>
        <span className="text-[10.5px] text-[#6B7280]">Illustrative Reference</span>
      </div>

      <div className="space-y-1.5 text-[12px]">
        <div className="flex justify-between gap-2">
          <span className="text-[#6B7280]">Rule</span>
          <span className="text-[#E4E4E7] font-medium text-right">{finding.ruleCode}</span>
        </div>
        <div className="flex justify-between gap-2">
          <span className="text-[#6B7280]">Reference</span>
          <span className="text-[#D1D5DB] text-right">{finding.ruleReference}</span>
        </div>
        <div className="flex justify-between gap-2">
          <span className="text-[#6B7280]">Clause</span>
          <span className="text-[#D1D5DB] text-right">{finding.ruleClause}</span>
        </div>
      </div>

      <p className="text-[12px] text-[#9CA3AF] pt-1 leading-relaxed">
        {finding.ruleExplanation}
      </p>
    </section>
  )
}
