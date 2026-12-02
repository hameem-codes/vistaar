import { Save } from 'lucide-react'
import { useEffect, useState } from 'react'
import { MockReviewFinding } from '../../data/reviewMockData'

interface ManualCorrectionPanelProps {
  finding: MockReviewFinding
  onSaveCorrection: (payload: {
    structureType: string
    span: string
    remarks: string
  }) => void
}

export function ManualCorrectionPanel({
  finding,
  onSaveCorrection,
}: ManualCorrectionPanelProps) {
  const [structureType, setStructureType] = useState(finding.structureType)
  const [span, setSpan] = useState(finding.span)
  const [remarks, setRemarks] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [savedNotice, setSavedNotice] = useState(false)

  useEffect(() => {
    setStructureType(finding.structureType)
    setSpan(finding.span)
    setRemarks('')
    setError(null)
    setSavedNotice(false)
  }, [finding])

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    if (!structureType.trim() || !span.trim()) {
      setError('Structure Type and Span are required.')
      setSavedNotice(false)
      return
    }
    setError(null)
    onSaveCorrection({
      structureType: structureType.trim(),
      span: span.trim(),
      remarks: remarks.trim(),
    })
    setRemarks('')
    setSavedNotice(true)
  }

  return (
    <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-[14px] font-semibold text-[#F4F4F5]">
          Manual Correction (Optional)
        </h3>
        <span className="text-[10.5px] text-[#6B7280]">Local Demo State</span>
      </div>

      <form onSubmit={handleSubmit} className="space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label className="block text-[11px] text-[#8A8F98] mb-1">
              Structure Type
            </label>
            <input
              type="text"
              value={structureType}
              onChange={(e) => setStructureType(e.target.value)}
              className="w-full h-8 px-2.5 rounded-lg bg-[#0B0C0E] border border-white/[0.08] text-[12px] text-[#E4E4E7] focus:outline-none focus:border-white/[0.2]"
            />
          </div>
          <div>
            <label className="block text-[11px] text-[#8A8F98] mb-1">
              Span
            </label>
            <input
              type="text"
              value={span}
              onChange={(e) => setSpan(e.target.value)}
              className="w-full h-8 px-2.5 rounded-lg bg-[#0B0C0E] border border-white/[0.08] text-[12px] text-[#E4E4E7] focus:outline-none focus:border-white/[0.2]"
            />
          </div>
        </div>

        <div>
          <label className="block text-[11px] text-[#8A8F98] mb-1">
            Correction Remarks
          </label>
          <input
            type="text"
            value={remarks}
            onChange={(e) => setRemarks(e.target.value)}
            placeholder="Reason for manual correction..."
            className="w-full h-8 px-2.5 rounded-lg bg-[#0B0C0E] border border-white/[0.08] text-[12px] text-[#E4E4E7] placeholder:text-[#6B7280] focus:outline-none focus:border-white/[0.2]"
          />
        </div>

        {error && (
          <p className="text-[11px] text-rose-400" role="alert">
            {error}
          </p>
        )}
        {savedNotice && (
          <p className="text-[11px] text-emerald-400">
            Saved to local session state.
          </p>
        )}

        <button
          type="submit"
          className="h-8 px-3.5 rounded-lg bg-[#16181D] hover:bg-[#1C1F26] border border-white/[0.08] text-[12px] font-medium text-[#E4E4E7] inline-flex items-center gap-1.5 cursor-pointer"
        >
          <Save className="w-3.5 h-3.5 text-[#9CA3AF]" />
          Save Mock Correction
        </button>
      </form>
    </section>
  )
}
