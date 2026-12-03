import { useState } from 'react'
import type {
  EvidenceSnapshot,
  EvidenceSnapshotCell,
  FormulaErrorGroupDetail,
  FormulaGroupReviewRecord,
} from '../../api/vistaar'

interface ReviewEvidenceViewerProps {
  review: FormulaGroupReviewRecord
  currentDetail: FormulaErrorGroupDetail | null
  onExpand?: () => void
}

function CopyFormulaButton({ formula }: { formula: string }) {
  const [copied, setCopied] = useState(false)
  return (
    <button
      type="button"
      onClick={() => {
        navigator.clipboard?.writeText(formula).catch(() => {})
        setCopied(true)
        setTimeout(() => setCopied(false), 1200)
      }}
      className="shrink-0 rounded border border-white/[0.08] bg-[#16181D] px-1.5 py-0.5 text-[10px] text-[#9CA3AF] hover:border-[#E4F222]/40 hover:text-[#E4F222]"
    >
      {copied ? 'Copied' : 'Copy'}
    </button>
  )
}

function SnapshotCellList({
  title,
  cells,
}: {
  title: string
  cells: EvidenceSnapshotCell[] | undefined
}) {
  if (!cells || cells.length === 0) {
    return (
      <div className="text-[10.5px] text-[#6B7280]">
        {title}: None recorded
      </div>
    )
  }
  return (
    <div className="space-y-1">
      <div className="text-[10.5px] font-medium text-[#D1D5DB]">
        {title} ({cells.length})
      </div>
      <div className="max-h-36 overflow-y-auto space-y-1.5 pr-1">
        {cells.map((c, idx) => (
          <div
            key={`${c.workbook ?? ''}-${c.worksheet ?? ''}-${c.cell ?? idx}`}
            className="rounded border border-white/[0.06] bg-[#0B0C0E] p-1.5 text-[10.5px] space-y-1"
          >
            <div className="flex flex-wrap items-center justify-between gap-1 text-[#9CA3AF]">
              <span className="font-mono text-[#E4E4E7] break-all">
                {[c.workbook, c.worksheet, c.cell].filter(Boolean).join(' :: ') || '—'}
              </span>
              {c.original_classification && (
                <span className="rounded bg-white/[0.06] px-1.5 py-0.5 text-[10px] text-[#D1D5DB]">
                  {c.original_classification}
                </span>
              )}
            </div>
            {c.formula !== undefined && c.formula !== '' && (
              <div className="flex items-start justify-between gap-2">
                <code className="font-mono text-[10px] text-[#A3E635] break-all whitespace-pre-wrap">
                  {c.formula}
                </code>
                <CopyFormulaButton formula={c.formula} />
              </div>
            )}
            {c.cached_value !== undefined && c.cached_value !== '' && (
              <div className="text-[10px] text-[#9CA3AF] break-all">
                Cached: <span className="text-[#E4E4E7]">{c.cached_value}</span>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

export function ReviewEvidenceViewer({ review, currentDetail, onExpand }: ReviewEvidenceViewerProps) {
  const [expanded, setExpanded] = useState(false)
  const snap: EvidenceSnapshot | null | undefined = review.evidence_snapshot
  const diffFields = review.evidence_diff_fields ?? []

  return (
    <div className="rounded border border-white/[0.07] bg-[#111317] p-2 text-[11px] space-y-1.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5 text-[10.5px] text-[#9CA3AF]">
          <span className="rounded bg-white/[0.06] px-1.5 py-0.5 font-medium text-[#E4E4E7]">
            {review.decision}
          </span>
          {review.reviewer && <span>by {review.reviewer}</span>}
          <span className="text-[#6B7280]">{review.updated_at_utc.slice(0, 16)}</span>
        </div>
        {snap && (
          <button
            type="button"
            onClick={() => {
              const next = !expanded
              setExpanded(next)
              if (next) onExpand?.()
            }}
            className="rounded border border-white/[0.1] bg-[#16181D] px-2 py-0.5 text-[10.5px] text-[#E4F222] hover:bg-[#E4F222]/10"
          >
            {expanded ? 'Hide Historical Evidence' : 'Inspect Historical Evidence'}
          </button>
        )}
      </div>

      {review.notes && (
        <div className="text-[10.5px] text-[#D1D5DB] break-words">{review.notes}</div>
      )}

      {snap ? (
        <div className="text-[10.5px] text-[#9CA3AF] flex flex-wrap items-center gap-1.5">
          <span>
            {review.evidence_changed === true
              ? `Changed fields: ${diffFields.join(', ')}`
              : review.evidence_changed === false
                ? 'Matches current technical evidence'
                : 'Current technical evidence unavailable'}
          </span>
          {snap.is_partial && (
            <span className="rounded border border-amber-400/30 bg-amber-500/10 px-1.5 py-0.5 text-[10px] text-amber-300">
              Partial snapshot
            </span>
          )}
        </div>
      ) : (
        <div className="text-[10.5px] text-[#6B7280]">
          Historical evidence snapshot unavailable.
        </div>
      )}

      {expanded && snap && (
        <div className="mt-2 space-y-3 border-t border-white/[0.08] pt-2">
          {snap.is_partial && (
            <div className="rounded border border-amber-400/30 bg-amber-500/10 px-2 py-1 text-[10.5px] text-amber-200">
              Partial historical snapshot: capped at 10 root candidates, 10 dependency members, and 20 dependency edges.
            </div>
          )}

          {/* Historical Evidence (immutable snapshot) */}
          <div className="rounded border border-[#E4F222]/20 bg-[#0D0F13] p-2 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-[10.5px] font-semibold uppercase tracking-wide text-[#E4F222]">
                Historical Evidence (Captured at Review Time)
              </span>
            </div>
            <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-[10.5px] text-[#9CA3AF]">
              <div>
                Group ID: <span className="text-[#E4E4E7] break-all">{snap.group_id ?? '—'}</span>
              </div>
              <div>
                Group Type: <span className="text-[#E4E4E7]">{snap.group_type ?? '—'}</span>
              </div>
              <div>
                Member Count: <span className="text-[#E4E4E7]">{snap.member_count ?? '—'}</span>
              </div>
              <div>
                Error Types:{' '}
                <span className="text-[#E4E4E7]">{(snap.error_types ?? []).join(', ') || '—'}</span>
              </div>
              <div className="col-span-2">
                Workbooks:{' '}
                <span className="text-[#E4E4E7] break-all">
                  {(snap.workbooks ?? []).join(', ') || '—'}
                </span>
              </div>
              <div className="col-span-2">
                Worksheets:{' '}
                <span className="text-[#E4E4E7] break-all">
                  {(snap.worksheets ?? []).join(', ') || '—'}
                </span>
              </div>
            </div>

            <SnapshotCellList title="Root Candidates" cells={snap.root_candidates} />
            <SnapshotCellList title="Dependency Members" cells={snap.dependency_members} />

            <div className="space-y-1">
              <div className="text-[10.5px] font-medium text-[#D1D5DB]">
                Dependency Edges ({(snap.dependency_edges ?? []).length})
              </div>
              {(snap.dependency_edges ?? []).length === 0 ? (
                <div className="text-[10.5px] text-[#6B7280]">None recorded</div>
              ) : (
                <div className="max-h-24 overflow-y-auto space-y-0.5 text-[10px] font-mono text-[#9CA3AF]">
                  {(snap.dependency_edges ?? []).map((edge, idx) => (
                    <div key={idx} className="break-all">
                      {JSON.stringify(edge)}
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Current Technical Evidence */}
          <div className="rounded border border-white/[0.1] bg-[#0B0C0E] p-2 space-y-1.5">
            <div className="text-[10.5px] font-semibold uppercase tracking-wide text-[#9CA3AF]">
              Current Technical Evidence (Latest)
            </div>
            {currentDetail && review.evidence_changed !== null ? (
              <div className="grid grid-cols-2 gap-x-3 gap-y-1 text-[10.5px] text-[#9CA3AF]">
                <div>
                  Group Type:{' '}
                  <span className={diffFields.includes('group_type') ? 'text-[#E4F222]' : 'text-[#E4E4E7]'}>
                    {currentDetail.summary.group_type}
                  </span>
                </div>
                <div>
                  Member Count:{' '}
                  <span className={diffFields.includes('member_count') ? 'text-[#E4F222]' : 'text-[#E4E4E7]'}>
                    {currentDetail.root_candidates.length + currentDetail.dependency_members.length}
                  </span>
                </div>
                <div className="col-span-2">
                  Workbooks:{' '}
                  <span className={diffFields.includes('workbooks') ? 'text-[#E4F222]' : 'text-[#E4E4E7]'}>
                    {currentDetail.summary.workbooks.join(', ') || '—'}
                  </span>
                </div>
                <div className="col-span-2">
                  Worksheets:{' '}
                  <span className={diffFields.includes('worksheets') ? 'text-[#E4F222]' : 'text-[#E4E4E7]'}>
                    {currentDetail.summary.worksheets.join(', ') || '—'}
                  </span>
                </div>
                <div>
                  Error Types:{' '}
                  <span className={diffFields.includes('error_types') ? 'text-[#E4F222]' : 'text-[#E4E4E7]'}>
                    {currentDetail.summary.error_types.join(', ') || '—'}
                  </span>
                </div>
                <div>
                  Edges:{' '}
                  <span className={diffFields.includes('dependency_edges') ? 'text-[#E4F222]' : 'text-[#E4E4E7]'}>
                    {currentDetail.dependency_edges.length}
                  </span>
                </div>
              </div>
            ) : (
              <div className="text-[10.5px] text-[#6B7280]">
                Current technical evidence unavailable.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
