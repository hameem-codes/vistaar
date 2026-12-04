import { useCallback, useEffect, useState } from 'react'
import {
  fetchAIObservationDetail,
  fetchAIObservations,
  submitAIObservationReview,
  type AIObservation,
  type AIObservationDetailResponse,
  type AIObservationReviewDecision,
} from '../../api/vistaar'

const DECISIONS: { value: AIObservationReviewDecision; label: string }[] = [
  { value: 'accepted', label: 'Accept' },
  { value: 'rejected', label: 'Reject' },
  { value: 'needs_clarification', label: 'Needs Clarification' },
  { value: 'deferred', label: 'Defer' },
]

export function AIObservationsPanel() {
  const [observations, setObservations] = useState<AIObservation[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [detail, setDetail] = useState<AIObservationDetailResponse | null>(null)
  const [decision, setDecision] = useState<AIObservationReviewDecision>('accepted')
  const [notes, setNotes] = useState('')
  const [saving, setSaving] = useState(false)
  const [msg, setMsg] = useState<string | null>(null)

  const loadList = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const list = await fetchAIObservations()
      setObservations(list)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load AI observations')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void loadList()
  }, [loadList])

  useEffect(() => {
    if (!selectedId) {
      setDetail(null)
      return
    }
    let cancelled = false
    fetchAIObservationDetail(selectedId)
      .then((res) => {
        if (!cancelled) {
          setDetail(res)
          if (res.review) {
            setDecision(res.review.decision)
            setNotes(res.review.notes)
          } else {
            setNotes('')
          }
        }
      })
      .catch(() => {
        if (!cancelled) setDetail(null)
      })
    return () => {
      cancelled = true
    }
  }, [selectedId])

  const handleSave = async () => {
    if (!selectedId) return
    setSaving(true)
    setMsg(null)
    try {
      const updated = await submitAIObservationReview(selectedId, { decision, notes })
      setDetail(updated)
      setMsg('Officer review recorded (verification status remains unverified).')
    } catch (err) {
      setMsg(err instanceof Error ? err.message : 'Failed to save review')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return <div className="rounded-lg border border-white/[0.06] bg-[#14161B] p-6 text-xs text-zinc-400">Loading AI observations...</div>
  }
  if (error) {
    return (
      <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-xs text-red-300 flex items-center justify-between">
        <span>{error}</span>
        <button type="button" onClick={() => void loadList()} className="underline">Retry</button>
      </div>
    )
  }
  if (observations.length === 0) {
    return (
      <div className="rounded-lg border border-white/[0.06] bg-[#14161B] p-6 text-xs text-zinc-400">
        No AI observations recorded for the active project.
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <div className="space-y-2">
        {observations.map((obs) => (
          <button
            key={obs.observation_id}
            type="button"
            onClick={() => setSelectedId(obs.observation_id)}
            className={`w-full text-left rounded-lg border p-3 space-y-1 bg-[#14161B] ${
              selectedId === obs.observation_id ? 'border-[#E4F222]/50' : 'border-white/[0.06]'
            }`}
          >
            <div className="flex items-center justify-between gap-2 text-[11px]">
              <span className="font-mono text-[#E4F222]">{obs.observation_id}</span>
              <span className="rounded bg-white/[0.06] px-1.5 py-0.5 text-zinc-300">{obs.verification_status}</span>
            </div>
            <div className="text-xs text-white truncate">{obs.source_document} · {obs.observation_type}</div>
            <div className="text-[11px] text-zinc-400 line-clamp-2">{obs.supporting_evidence}</div>
          </button>
        ))}
      </div>

      {detail && (
        <div className="rounded-lg border border-white/[0.06] bg-[#14161B] p-4 space-y-3 text-xs">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-white">{detail.observation.observation_id}</span>
            <span className="text-[11px] text-zinc-400">
              {detail.observation.model_provider} / {detail.observation.model_name}
              {detail.observation.model_confidence !== null ? ` · confidence ${detail.observation.model_confidence}` : ''}
            </span>
          </div>
          <div className="rounded border border-white/[0.06] bg-[#0B0C0E] p-2.5 space-y-1 text-[11px]">
            <div className="text-zinc-400">
              Source: <span className="text-zinc-200">{detail.observation.source_document}</span>
              {detail.observation.source_page ? ` (p. ${detail.observation.source_page})` : ''}
              {detail.observation.source_sheet ? ` [${detail.observation.source_sheet}]` : ''}
            </div>
            <div className="text-zinc-300">{detail.observation.supporting_evidence}</div>
          </div>

          <div className="space-y-2 border-t border-white/[0.06] pt-3">
            <div className="flex flex-wrap gap-1.5">
              {DECISIONS.map((d) => (
                <button
                  key={d.value}
                  type="button"
                  onClick={() => setDecision(d.value)}
                  className={`rounded px-2.5 py-1 text-[11px] ${
                    decision === d.value ? 'bg-[#E4F222] font-medium text-black' : 'bg-white/[0.05] text-zinc-300'
                  }`}
                >
                  {d.label}
                </button>
              ))}
            </div>
            <textarea
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Officer review notes..."
              className="w-full rounded border border-white/[0.08] bg-[#0B0C0E] p-2 text-xs text-white"
            />
            <button
              type="button"
              onClick={() => void handleSave()}
              disabled={saving}
              className="rounded bg-[#E4F222] px-3 py-1.5 text-xs font-medium text-black disabled:opacity-50"
            >
              {saving ? 'Saving...' : 'Save Observation Review'}
            </button>
            {msg && <div className="text-[11px] text-[#E4F222]">{msg}</div>}
          </div>

          {detail.history.length > 0 && (
            <div className="space-y-1 border-t border-white/[0.06] pt-2 text-[10.5px] text-zinc-400">
              {detail.history.map((h) => (
                <div key={h.history_id} className="flex justify-between gap-2">
                  <span>
                    {h.previous_decision ? `${h.previous_decision} -> ` : ''}
                    <b className="text-zinc-200">{h.new_decision}</b>
                    {h.notes ? `: ${h.notes}` : ''}
                  </span>
                  <span>{h.changed_at_utc.slice(0, 16)}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
