import { useEffect, useState } from 'react'
import { AmbiguousMatchItem, fetchAmbiguousMatches } from '../../api/vistaar'

export function MatchingAmbiguousPanel() {
  const [items, setItems] = useState<AmbiguousMatchItem[]>([])
  const [reportAvailable, setReportAvailable] = useState(true)
  const [candidateScoresAvailable, setCandidateScoresAvailable] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    setLoading(true)
    fetchAmbiguousMatches()
      .then((res) => {
        if (!active) return
        setReportAvailable(res.report_available)
        setCandidateScoresAvailable(res.candidate_scores_available)
        setItems(res.items ?? [])
        setError(null)
      })
      .catch((err) => {
        if (!active) return
        setError(err instanceof Error ? err.message : 'Failed to load ambiguous matching links.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  if (loading) {
    return <div className="p-6 text-[12px] text-[#8A8F98]">Loading ambiguous matching links...</div>
  }
  if (error) {
    return <div className="p-6 text-[12px] text-red-400">Error: {error}</div>
  }
  if (!reportAvailable || items.length === 0) {
    return (
      <div className="p-6 text-[12px] text-[#8A8F98]">
        No ambiguous matching links found in the latest matching report.
      </div>
    )
  }

  return (
    <div className="p-4 space-y-3">
      {!candidateScoresAvailable && (
        <div className="rounded border border-white/[0.08] bg-[#0B0D10] px-3 py-2 text-[11px] text-[#8A8F98]">
          Read-only view: individual candidate scores are unavailable in the current matching report; candidates are not ranked.
        </div>
      )}
      <div className="divide-y divide-white/[0.06] border border-white/[0.08] rounded bg-[#0B0D10]">
        {items.map((item) => (
          <div key={item.match_id} className="p-3 space-y-1.5 text-[12px]">
            <div className="flex items-center justify-between">
              <span className="font-mono text-[11px] text-[#E4E4E7]">{item.match_id}</span>
              <span className="text-[11px] text-amber-300">{item.classification}</span>
            </div>
            <div className="text-[#D1D5DB]">{item.left_summary}</div>
            {item.ambiguity_reasons.length > 0 && (
              <div className="text-[11px] text-[#8A8F98]">
                Reason: {item.ambiguity_reasons.join('; ')}
              </div>
            )}
            {item.candidate_alternatives.length > 0 && (
              <div className="text-[11px] text-[#8A8F98] font-mono">
                Candidate alternatives: {item.candidate_alternatives.join(', ')}
              </div>
            )}
            <div className="text-[11px] text-[#8A8F98]">
              Sources: {item.left_sources.map((s) => `${s.file_name} (${s.reference})`).join(', ')}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
