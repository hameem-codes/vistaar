import { useEffect, useState } from 'react'
import { fetchMatchingEntities, MatchingEntityItem } from '../../api/vistaar'

export function MatchingEntitiesPanel() {
  const [items, setItems] = useState<MatchingEntityItem[]>([])
  const [reportAvailable, setReportAvailable] = useState(true)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [selected, setSelected] = useState<MatchingEntityItem | null>(null)

  useEffect(() => {
    let active = true
    setLoading(true)
    fetchMatchingEntities()
      .then((res) => {
        if (!active) return
        setReportAvailable(res.report_available)
        setItems(res.items ?? [])
        setSelected(res.items?.[0] ?? null)
        setError(null)
      })
      .catch((err) => {
        if (!active) return
        setError(err instanceof Error ? err.message : 'Failed to load matching entities.')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const filtered = items.filter((it) => {
    const q = search.trim().toLowerCase()
    if (!q) return true
    return (
      it.entity_id.toLowerCase().includes(q) ||
      it.left_summary.toLowerCase().includes(q) ||
      (it.right_summary ?? '').toLowerCase().includes(q) ||
      it.classification.toLowerCase().includes(q)
    )
  })

  if (loading) {
    return <div className="p-6 text-[12px] text-[#8A8F98]">Loading canonical entities...</div>
  }
  if (error) {
    return <div className="p-6 text-[12px] text-red-400">Error: {error}</div>
  }
  if (!reportAvailable || items.length === 0) {
    return (
      <div className="p-6 text-[12px] text-[#8A8F98]">
        No matching report or canonical entities available for the active project.
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 p-4">
      <div className="lg:col-span-6 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter entities by ID, summary, or classification..."
            className="w-full rounded bg-[#0B0D10] border border-white/[0.08] px-3 py-1.5 text-[12px] text-[#E4E4E7] placeholder-[#8A8F98]"
          />
          <span className="text-[11px] text-[#8A8F98] whitespace-nowrap">{filtered.length} entities</span>
        </div>
        <div className="divide-y divide-white/[0.06] border border-white/[0.08] rounded bg-[#0B0D10] max-h-[460px] overflow-y-auto">
          {filtered.map((item) => (
            <button
              key={item.entity_id}
              type="button"
              onClick={() => setSelected(item)}
              className={`w-full text-left px-3 py-2.5 text-[12px] transition-colors cursor-pointer ${
                selected?.entity_id === item.entity_id ? 'bg-white/[0.06]' : 'hover:bg-white/[0.03]'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] text-[#E4E4E7]">{item.entity_id}</span>
                <span className="text-[11px] px-1.5 py-0.5 rounded border border-white/[0.1] text-[#D1D5DB]">
                  {item.classification}
                </span>
              </div>
              <div className="text-[11px] text-[#8A8F98] mt-1 truncate">{item.left_summary}</div>
            </button>
          ))}
        </div>
      </div>

      <div className="lg:col-span-6 border border-white/[0.08] rounded bg-[#0B0D10] p-4 space-y-3">
        {selected ? (
          <>
            <div className="flex items-center justify-between">
              <h3 className="text-[13px] font-medium text-[#F4F4F5] font-mono">{selected.entity_id}</h3>
              <span className="text-[11px] text-[#8A8F98]">
                Status: {selected.overall_status ?? selected.conflict_status} ({selected.entity_type})
              </span>
            </div>
            <div className="text-[12px] text-[#D1D5DB] space-y-1">
              <div><span className="text-[#8A8F98]">Left:</span> {selected.left_summary}</div>
              <div><span className="text-[#8A8F98]">Right:</span> {selected.right_summary ?? '—'}</div>
              <div>
                <span className="text-[#8A8F98]">Match score (heuristic, not probability):</span>{' '}
                {selected.match_score !== null ? selected.match_score.toFixed(4) : 'Unavailable'}
              </div>
              <div>
                <span className="text-[#8A8F98]">Chainage diff / Tolerance:</span>{' '}
                {selected.normalized_chainage_diff_m !== null ? `${selected.normalized_chainage_diff_m} m` : '—'} /{' '}
                {selected.effective_tolerance_m !== null ? `${selected.effective_tolerance_m} m` : '—'}
              </div>
            </div>
            {Object.keys(selected.confidence_factors).length > 0 && (
              <div className="text-[11px] text-[#8A8F98] border-t border-white/[0.06] pt-2">
                <div className="text-[#D1D5DB] mb-1">Confidence Factors</div>
                <div className="grid grid-cols-2 gap-1">
                  {Object.entries(selected.confidence_factors).map(([k, v]) => (
                    <div key={k} className="font-mono">{k}: {String(v ?? 'null')}</div>
                  ))}
                </div>
              </div>
            )}
            <div className="text-[11px] text-[#8A8F98] border-t border-white/[0.06] pt-2">
              <div className="text-[#D1D5DB] mb-1">Source Claims ({selected.claims?.length ?? 0})</div>
              {selected.claims && selected.claims.length > 0 ? (
                <div className="space-y-1.5">
                  {selected.claims.map((cl) => (
                    <div key={cl.claim_id} className="rounded border border-white/[0.06] p-2 space-y-0.5">
                      <div className="flex items-center justify-between font-mono text-[#E4E4E7]">
                        <span>{cl.source_category ?? 'unknown_source'}</span>
                        <span>{cl.source_file ?? '—'}</span>
                      </div>
                      <div>Name: {cl.raw_name ?? '—'} | Chainage: {cl.raw_chainage ?? '—'} ({cl.canonical_chainage_m !== null && cl.canonical_chainage_m !== undefined ? `${cl.canonical_chainage_m} m` : '—'})</div>
                      <div>Dimensions: {cl.raw_dimensions ?? '—'} | Ref: {cl.doc_ref?.reference ?? '—'}</div>
                    </div>
                  ))}
                </div>
              ) : (
                <div>Source claims are unavailable in this legacy matching report.</div>
              )}
            </div>

            {selected.conflicts && selected.conflicts.length > 0 && (
              <div className="text-[11px] text-amber-300 border-t border-white/[0.06] pt-2 space-y-1">
                <div className="font-medium">Unresolved Conflicts ({selected.conflicts.length}) — requires engineering review</div>
                {selected.conflicts.map((cf) => (
                  <div key={cf.conflict_id} className="rounded border border-amber-500/30 p-2 text-[#E4E4E7]">
                    <div className="font-mono">{cf.field} [{cf.status}] {cf.difference !== null && cf.difference !== undefined ? `(${cf.difference} ${cf.unit ?? ''})` : ''}</div>
                    <div className="text-[#8A8F98]">{cf.description}</div>
                  </div>
                ))}
              </div>
            )}

            {selected.alternative_candidates && selected.alternative_candidates.length > 0 && (
              <div className="text-[11px] text-[#8A8F98] border-t border-white/[0.06] pt-2">
                <div className="text-[#D1D5DB] mb-1">Alternative Candidates (unconfirmed)</div>
                <div className="font-mono">{selected.alternative_candidates.join(', ')}</div>
              </div>
            )}

            <div className="text-[11px] text-[#8A8F98] border-t border-white/[0.06] pt-2">
              <div className="text-[#D1D5DB] mb-1">Source References ({selected.source_references.length})</div>
              <ul className="space-y-1">
                {selected.source_references.map((sr, i) => (
                  <li key={`${sr.document_id}-${i}`} className="font-mono">
                    {sr.file_name} ({sr.reference})
                  </li>
                ))}
              </ul>
            </div>
          </>
        ) : (
          <div className="text-[12px] text-[#8A8F98]">Select an entity to inspect details.</div>
        )}
      </div>
    </div>
  )
}
