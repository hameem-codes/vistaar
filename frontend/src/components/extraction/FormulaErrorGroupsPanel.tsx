import { useEffect, useState } from 'react'
import { ChevronLeft, ChevronRight, AlertTriangle, Copy, X } from 'lucide-react'
import {
  createFormulaGroupReview,
  getFormulaErrorGroup,
  getFormulaErrorGroupMembers,
  getFormulaErrorGroups,
  getFormulaErrorReviewSummary,
  getFormulaErrorSummary,
  getFormulaGroupReviews,
  type FormulaErrorGroupDetail,
  type FormulaErrorGroupSummary,
  type FormulaErrorMembersResponse,
  type FormulaErrorReviewSummary,
  type FormulaErrorSummary,
  type FormulaGroupReviewsResponse,
  type FormulaReviewDecision,
} from '../../api/vistaar'
import { ReviewEvidenceViewer } from './ReviewEvidenceViewer'

const GROUP_PAGE_SIZE = 12
const MEMBER_PAGE_SIZE = 25

export function FormulaErrorGroupsPanel() {
  const [summary, setSummary] = useState<FormulaErrorSummary | null>(null)
  const [summaryError, setSummaryError] = useState<string | null>(null)
  const [reviewSummary, setReviewSummary] = useState<FormulaErrorReviewSummary | null>(null)
  const [reviewFilter, setReviewFilter] = useState<string>('')
  const [refreshTick, setRefreshTick] = useState(0)

  const [groups, setGroups] = useState<FormulaErrorGroupSummary[]>([])
  const [totalGroups, setTotalGroups] = useState(0)
  const [loadingGroups, setLoadingGroups] = useState(true)
  const [groupsError, setGroupsError] = useState<string | null>(null)

  const [workbook, setWorkbook] = useState('')
  const [worksheet, setWorksheet] = useState('')
  const [groupType, setGroupType] = useState('')
  const [errorType, setErrorType] = useState('')
  const [confidenceLabel, setConfidenceLabel] = useState('')
  const [cellSearch, setCellSearch] = useState('')
  const [offset, setOffset] = useState(0)

  const [selectedGroupId, setSelectedGroupId] = useState<string | null>(null)
  const [detail, setDetail] = useState<FormulaErrorGroupDetail | null>(null)
  const [loadingDetail, setLoadingDetail] = useState(false)
  const [detailError, setDetailError] = useState<string | null>(null)

  const [membersPage, setMembersPage] = useState<FormulaErrorMembersResponse | null>(null)
  const [memberOffset, setMemberOffset] = useState(0)
  const [loadingMembers, setLoadingMembers] = useState(false)

  const [reviewsData, setReviewsData] = useState<FormulaGroupReviewsResponse | null>(null)
  const [reviewsLoading, setReviewsLoading] = useState(false)
  const [reviewsError, setReviewsError] = useState<string | null>(null)

  const refreshReviews = (groupId: string) => {
    setReviewsLoading(true)
    setReviewsError(null)
    getFormulaGroupReviews(groupId)
      .then((res) => {
        setReviewsData(res)
      })
      .catch((err) => {
        setReviewsError(err instanceof Error ? err.message : 'Failed to load review evidence')
      })
      .finally(() => {
        setReviewsLoading(false)
      })
  }
  const [reviewDecision, setReviewDecision] = useState<FormulaReviewDecision>('needs_clarification')
  const [reviewNotes, setReviewNotes] = useState('')
  const [savingReview, setSavingReview] = useState(false)
  const [reviewMsg, setReviewMsg] = useState<string | null>(null)

  const [selectedCell, setSelectedCell] = useState<{
    workbook: string
    worksheet: string
    cell: string
    formula: string
    cached_value: string
    original_classification: string
    role: string
  } | null>(null)
  const [copiedMsg, setCopiedMsg] = useState<string | null>(null)

  const handleCopy = (label: string, text: string) => {
    navigator.clipboard?.writeText(text).catch(() => {})
    setCopiedMsg(`Copied ${label}`)
    setTimeout(() => setCopiedMsg(null), 2000)
  }

  useEffect(() => {
    let cancelled = false
    getFormulaErrorSummary()
      .then((res) => {
        if (!cancelled) setSummary(res)
      })
      .catch((err) => {
        if (!cancelled) setSummaryError(err instanceof Error ? err.message : 'Failed to load summary')
      })
    getFormulaErrorReviewSummary()
      .then((res) => {
        if (!cancelled) setReviewSummary(res)
      })
      .catch(() => {
        if (!cancelled) setReviewSummary(null)
      })
    return () => {
      cancelled = true
    }
  }, [refreshTick])

  useEffect(() => {
    let cancelled = false
    setLoadingGroups(true)
    setGroupsError(null)
    getFormulaErrorGroups({
      workbook: workbook || undefined,
      worksheet: worksheet || undefined,
      group_type: groupType || undefined,
      error_type: errorType || undefined,
      confidence_label: confidenceLabel || undefined,
      cell_search: cellSearch.trim() || undefined,
      review_status: reviewFilter === 'pending_review' ? 'pending_review' : undefined,
      review_decision:
        reviewFilter && reviewFilter !== 'pending_review' ? reviewFilter : undefined,
      limit: GROUP_PAGE_SIZE,
      offset,
    })
      .then((res) => {
        if (cancelled) return
        setGroups(res.items)
        setTotalGroups(res.total_matching)
      })
      .catch((err) => {
        if (!cancelled) {
          setGroups([])
          setGroupsError(err instanceof Error ? err.message : 'Failed to load formula-error groups')
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingGroups(false)
      })
    return () => {
      cancelled = true
    }
  }, [workbook, worksheet, groupType, errorType, confidenceLabel, cellSearch, reviewFilter, offset, refreshTick])

  useEffect(() => {
    if (!selectedGroupId) {
      setDetail(null)
      setMembersPage(null)
      return
    }
    let cancelled = false
    setLoadingDetail(true)
    setDetailError(null)
    setDetail(null)
    getFormulaErrorGroup(selectedGroupId)
      .then((res) => {
        if (!cancelled) setDetail(res)
      })
      .catch((err) => {
        if (!cancelled) setDetailError(err instanceof Error ? err.message : 'Failed to load group detail')
      })
      .finally(() => {
        if (!cancelled) setLoadingDetail(false)
      })
    setReviewsLoading(true)
    setReviewsError(null)
    getFormulaGroupReviews(selectedGroupId)
      .then((res) => {
        if (!cancelled) setReviewsData(res)
      })
      .catch((err) => {
        if (!cancelled) {
          setReviewsData(null)
          setReviewsError(err instanceof Error ? err.message : 'Failed to load review evidence')
        }
      })
      .finally(() => {
        if (!cancelled) setReviewsLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [selectedGroupId])

  useEffect(() => {
    if (!selectedGroupId) return
    let cancelled = false
    setLoadingMembers(true)
    getFormulaErrorGroupMembers(selectedGroupId, {
      limit: MEMBER_PAGE_SIZE,
      offset: memberOffset,
    })
      .then((res) => {
        if (!cancelled) setMembersPage(res)
      })
      .catch(() => {
        if (!cancelled) setMembersPage(null)
      })
      .finally(() => {
        if (!cancelled) setLoadingMembers(false)
      })
    return () => {
      cancelled = true
    }
  }, [selectedGroupId, memberOffset])

  return (
    <div className="space-y-4">
      {/* Overview Strip */}
      {summaryError ? (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
          {summaryError}
        </div>
      ) : !summary ? (
        <div className="grid grid-cols-2 sm:grid-cols-6 gap-2 animate-pulse">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-14 rounded-lg bg-[#0B0C0E] border border-white/[0.06]" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
          {[
            ['Total Records', summary.total_input_records.toLocaleString()],
            ['Groups', summary.total_groups.toLocaleString()],
            ['Root Candidates', summary.total_root_candidates.toLocaleString()],
            ['Dep. Members', summary.total_dependency_members.toLocaleString()],
            ['Standalone', summary.total_standalone_errors.toLocaleString()],
            ['Unresolved', summary.total_unresolved_records.toLocaleString()],
          ].map(([label, val]) => (
            <div
              key={label}
              className="rounded-lg border border-white/[0.07] bg-[#0B0C0E] px-3 py-2"
            >
              <div className="text-[11px] text-[#8A8F98]">{label}</div>
              <div className="text-[15px] font-semibold text-[#F4F4F5] tabular-nums mt-0.5">
                {val}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Officer Review Summary (interactive filter strip) */}
      {reviewSummary && (
        <div className="flex flex-wrap items-center gap-2 text-[11px]">
          <span className="text-[#8A8F98] mr-1">Officer Review:</span>
          {[
            ['', `All (${reviewSummary.total_groups})`],
            ['pending_review', `Pending (${reviewSummary.pending_review})`],
            ['confirmed_issue', `Confirmed (${reviewSummary.by_decision.confirmed_issue ?? 0})`],
            ['not_an_issue', `Not an issue (${reviewSummary.by_decision.not_an_issue ?? 0})`],
            ['needs_clarification', `Needs clarification (${reviewSummary.by_decision.needs_clarification ?? 0})`],
            ['deferred', `Deferred (${reviewSummary.by_decision.deferred ?? 0})`],
          ].map(([key, label]) => (
            <button
              key={key || 'all'}
              type="button"
              onClick={() => {
                setReviewFilter(key)
                setOffset(0)
              }}
              className={`rounded-md border px-2.5 py-1 transition-colors cursor-pointer ${
                reviewFilter === key
                  ? 'border-white/30 bg-[#1B1E24] text-white'
                  : 'border-white/[0.07] bg-[#0B0C0E] text-[#9CA3AF] hover:text-white'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <input
          type="text"
          value={cellSearch}
          onChange={(e) => {
            setCellSearch(e.target.value)
            setOffset(0)
          }}
          placeholder="Search cell (e.g. F14)..."
          className="h-8 w-40 rounded-lg border border-white/[0.08] bg-[#0B0C0E] px-2.5 text-xs text-[#E4E4E7] placeholder:text-[#6B7280] focus:outline-none"
        />
        <select
          value={workbook}
          onChange={(e) => {
            setWorkbook(e.target.value)
            setOffset(0)
          }}
          className="h-8 rounded-lg border border-white/[0.08] bg-[#0B0C0E] px-2 text-xs text-[#E4E4E7]"
        >
          <option value="">All Workbooks</option>
          {summary &&
            Object.keys(summary.distribution_by_workbook).map((wb) => (
              <option key={wb} value={wb}>
                {wb}
              </option>
            ))}
        </select>
        <input
          type="text"
          value={worksheet}
          onChange={(e) => {
            setWorksheet(e.target.value)
            setOffset(0)
          }}
          placeholder="Worksheet..."
          className="h-8 w-32 rounded-lg border border-white/[0.08] bg-[#0B0C0E] px-2.5 text-xs text-[#E4E4E7] placeholder:text-[#6B7280] focus:outline-none"
        />
        <select
          value={groupType}
          onChange={(e) => {
            setGroupType(e.target.value)
            setOffset(0)
          }}
          className="h-8 rounded-lg border border-white/[0.08] bg-[#0B0C0E] px-2 text-xs text-[#E4E4E7]"
        >
          <option value="">All Types</option>
          <option value="dependency_group">dependency_group</option>
          <option value="standalone_error">standalone_error</option>
          <option value="unresolved">unresolved</option>
          <option value="cyclic_group">cyclic_group</option>
        </select>
        <select
          value={errorType}
          onChange={(e) => {
            setErrorType(e.target.value)
            setOffset(0)
          }}
          className="h-8 rounded-lg border border-white/[0.08] bg-[#0B0C0E] px-2 text-xs text-[#E4E4E7]"
        >
          <option value="">All Errors</option>
          <option value="#REF!">#REF!</option>
          <option value="#N/A">#N/A</option>
          <option value="#DIV/0!">#DIV/0!</option>
          <option value="#VALUE!">#VALUE!</option>
        </select>
        <select
          value={confidenceLabel}
          onChange={(e) => {
            setConfidenceLabel(e.target.value)
            setOffset(0)
          }}
          className="h-8 rounded-lg border border-white/[0.08] bg-[#0B0C0E] px-2 text-xs text-[#E4E4E7]"
        >
          <option value="">All Confidence</option>
          <option value="structural_dependency_only">structural_dependency_only</option>
          <option value="static_classification_only">static_classification_only</option>
        </select>
      </div>

      {/* Groups Table */}
      {groupsError ? (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
          {groupsError}
        </div>
      ) : loadingGroups ? (
        <div className="h-48 rounded-lg bg-[#0B0C0E] border border-white/[0.06] animate-pulse" />
      ) : groups.length === 0 ? (
        <div className="rounded-lg border border-white/[0.07] bg-[#0B0C0E] p-6 text-center text-xs text-[#8A8F98]">
          No formula-error groups match the current filters.
        </div>
      ) : (
        <div className="rounded-lg border border-white/[0.08] bg-[#0B0C0E] overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[11.5px]">
              <thead className="border-b border-white/[0.07] text-[#8A8F98]">
                <tr>
                  <th className="px-3 py-2 font-medium">Group ID</th>
                  <th className="px-3 py-2 font-medium">Type</th>
                  <th className="px-3 py-2 font-medium">Size</th>
                  <th className="px-3 py-2 font-medium">Roots</th>
                  <th className="px-3 py-2 font-medium">Deps</th>
                  <th className="px-3 py-2 font-medium">Errors</th>
                  <th className="px-3 py-2 font-medium">Review</th>
                  <th className="px-3 py-2 font-medium">Workbook</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.05]">
                {groups.map((g) => {
                  const active = selectedGroupId === g.group_id
                  return (
                    <tr
                      key={g.group_id}
                      onClick={() => {
                        setSelectedGroupId(g.group_id)
                        setMemberOffset(0)
                        setSelectedCell(null)
                      }}
                      className={`cursor-pointer transition-colors ${
                        active ? 'bg-[#1B1E24]' : 'hover:bg-white/[0.03]'
                      }`}
                    >
                      <td className="px-3 py-2 font-mono text-[#F4F4F5]">{g.group_id}</td>
                      <td className="px-3 py-2 text-[#D1D5DB]">{g.group_type}</td>
                      <td className="px-3 py-2 tabular-nums text-[#F4F4F5]">{g.group_size}</td>
                      <td className="px-3 py-2 tabular-nums text-[#D1D5DB]">{g.root_candidate_count}</td>
                      <td className="px-3 py-2 tabular-nums text-[#D1D5DB]">{g.dependency_member_count}</td>
                      <td className="px-3 py-2 font-mono text-[#D1D5DB]">{g.error_types.join(', ')}</td>
                      <td className="px-3 py-2 text-[#9CA3AF]">
                        {g.review_status ?? 'pending_review'}
                      </td>
                      <td className="px-3 py-2 truncate max-w-[180px] text-[#8A8F98]">
                        {g.workbooks.join(', ')}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-between border-t border-white/[0.07] px-3 py-2 text-[11px] text-[#8A8F98]">
            <span>
              Showing {offset + 1}–{Math.min(offset + GROUP_PAGE_SIZE, totalGroups)} of {totalGroups}
            </span>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => setOffset((o) => Math.max(0, o - GROUP_PAGE_SIZE))}
                className="rounded border border-white/[0.08] p-1 disabled:opacity-40 cursor-pointer"
                aria-label="Previous groups page"
              >
                <ChevronLeft className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                disabled={offset + GROUP_PAGE_SIZE >= totalGroups}
                onClick={() => setOffset((o) => o + GROUP_PAGE_SIZE)}
                className="rounded border border-white/[0.08] p-1 disabled:opacity-40 cursor-pointer"
                aria-label="Next groups page"
              >
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Selected Group Detail */}
      {selectedGroupId && (
        <div className="rounded-lg border border-white/[0.08] bg-[#0B0C0E] p-4 space-y-4">
          {loadingDetail ? (
            <div className="h-32 animate-pulse rounded bg-[#14161A]" />
          ) : detailError ? (
            <p className="text-xs text-rose-400">{detailError}</p>
          ) : detail ? (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-white/[0.07] pb-2.5">
                <div>
                  <span className="font-mono text-xs font-semibold text-white">
                    {detail.summary.group_id}
                  </span>
                  <span className="ml-2 text-[11px] text-[#8A8F98]">
                    {detail.summary.group_type} &middot; {detail.summary.group_size} cell(s)
                  </span>
                </div>
                <span className="inline-flex items-center gap-1 rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[10.5px] text-amber-300">
                  <AlertTriangle className="w-3 h-3" />
                  Runtime propagation unverified
                </span>
              </div>

              <p className="text-[11.5px] text-[#9CA3AF]">
                {detail.evidence_explanation} &mdash; {detail.known_limitations}
              </p>

              {/* Root Candidates */}
              {detail.root_candidates.length > 0 && (
                <div className="space-y-1.5">
                  <h4 className="text-xs font-semibold text-[#F4F4F5]">
                    Root Candidates ({detail.root_candidates.length})
                  </h4>
                  <div className="max-h-40 overflow-y-auto space-y-1.5">
                    {detail.root_candidates.slice(0, 10).map((rc) => (
                      <button
                        key={`${rc.worksheet}!${rc.cell}`}
                        type="button"
                        onClick={() =>
                          setSelectedCell({
                            workbook: rc.workbook,
                            worksheet: rc.worksheet,
                            cell: rc.cell,
                            formula: rc.formula,
                            cached_value: rc.cached_value,
                            original_classification: rc.original_classification,
                            role: 'root_candidate',
                          })
                        }
                        className="w-full text-left rounded border border-white/[0.06] bg-[#14161A] hover:border-white/[0.2] p-2 text-[11px] cursor-pointer transition-colors"
                      >
                        <div className="flex items-center justify-between">
                          <span className="font-mono text-white">
                            {rc.worksheet}!{rc.cell}
                          </span>
                          <span className="text-[#8A8F98]">
                            {rc.original_classification} ({rc.cached_value})
                          </span>
                        </div>
                        <div className="mt-1 font-mono text-[10.5px] text-[#9CA3AF] truncate">
                          {rc.formula}
                        </div>
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* Dependency Edges */}
              {detail.dependency_edges.length > 0 && (
                <div className="space-y-1.5">
                  <h4 className="text-xs font-semibold text-[#F4F4F5]">
                    Dependency Relationships ({detail.dependency_edges.length})
                  </h4>
                  <div className="max-h-36 overflow-y-auto space-y-1">
                    {detail.dependency_edges.slice(0, 15).map((e, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between rounded border border-white/[0.05] bg-[#14161A] px-2.5 py-1.5 text-[11px]"
                      >
                        <span className="font-mono text-[#D1D5DB]">
                          {e.source_cell} &rarr; {e.target_cell}
                        </span>
                        <span className="text-[10px] text-[#8A8F98]">
                          {e.dependency_type} &middot; unverified
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Officer Group Review (SQLite-persisted) */}
              <div className="rounded border border-white/[0.07] bg-[#14161A] p-3 space-y-2.5">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-semibold text-[#F4F4F5]">
                    Officer Group Review
                  </h4>
                  <span className="text-[10.5px] text-[#8A8F98]">
                    Current: {reviewsData?.reviews[0]?.decision ?? 'Pending'}
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <select
                    value={reviewDecision}
                    onChange={(e) => setReviewDecision(e.target.value as FormulaReviewDecision)}
                    className="h-8 rounded border border-white/[0.08] bg-[#0B0C0E] px-2 text-xs text-[#E4E4E7]"
                  >
                    <option value="confirmed_issue">confirmed_issue</option>
                    <option value="not_an_issue">not_an_issue</option>
                    <option value="needs_clarification">needs_clarification</option>
                    <option value="deferred">deferred</option>
                  </select>
                  <button
                    type="button"
                    disabled={savingReview}
                    onClick={async () => {
                      if (!selectedGroupId || savingReview) return
                      setSavingReview(true)
                      setReviewMsg(null)
                      try {
                        await createFormulaGroupReview(selectedGroupId, {
                          decision: reviewDecision,
                          notes: reviewNotes.trim(),
                          reviewer: null,
                        })
                        const refreshed = await getFormulaGroupReviews(selectedGroupId)
                        setReviewsData(refreshed)
                        setReviewNotes('')
                        setReviewMsg('Review persisted to SQLite.')
                        setRefreshTick((t) => t + 1)
                      } catch (err) {
                        setReviewMsg(err instanceof Error ? err.message : 'Failed to save review')
                      } finally {
                        setSavingReview(false)
                      }
                    }}
                    className="h-8 rounded bg-[#E4F222] px-3 text-xs font-semibold text-black hover:opacity-90 disabled:opacity-50 cursor-pointer"
                  >
                    {savingReview ? 'Saving...' : 'Save Review'}
                  </button>
                </div>
                <textarea
                  rows={2}
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  placeholder="Add officer review notes..."
                  className="w-full resize-none rounded border border-white/[0.08] bg-[#0B0C0E] px-2.5 py-1.5 text-xs text-[#E4E4E7] placeholder:text-[#6B7280]"
                />
                {reviewMsg && <div className="text-[11px] text-[#E4F222]">{reviewMsg}</div>}
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[10.5px] text-[#9CA3AF]">
                    {reviewsLoading ? 'Refreshing review evidence...' : 'Saved Reviews'}
                  </span>
                  {selectedGroupId && (
                    <button
                      type="button"
                      onClick={() => refreshReviews(selectedGroupId)}
                      disabled={reviewsLoading}
                      className="rounded border border-white/[0.1] bg-[#16181D] px-2 py-0.5 text-[10.5px] text-[#D1D5DB] hover:border-[#E4F222]/40 hover:text-[#E4F222] disabled:opacity-50"
                    >
                      Refresh Evidence
                    </button>
                  )}
                </div>
                {reviewsError && (
                  <div className="flex items-center justify-between gap-2 rounded border border-red-500/30 bg-red-500/10 px-2 py-1 text-[10.5px] text-red-300">
                    <span>{reviewsError}</span>
                    {selectedGroupId && (
                      <button
                        type="button"
                        onClick={() => refreshReviews(selectedGroupId)}
                        className="shrink-0 underline hover:text-red-200"
                      >
                        Retry
                      </button>
                    )}
                  </div>
                )}
                {reviewsData && reviewsData.reviews.length > 0 && (
                  <div className="space-y-1.5">
                    {reviewsData.reviews.map((rev) => (
                      <ReviewEvidenceViewer
                        key={rev.review_id}
                        review={rev}
                        currentDetail={detail}
                        onExpand={() => {
                          if (selectedGroupId) refreshReviews(selectedGroupId)
                        }}
                      />
                    ))}
                  </div>
                )}
                {reviewsData && reviewsData.history.length > 0 && (
                  <div className="max-h-28 overflow-y-auto space-y-1 border-t border-white/[0.06] pt-2 text-[10.5px] text-[#9CA3AF]">
                    {reviewsData.history.map((h) => (
                      <div key={h.history_id} className="flex justify-between gap-2">
                        <span>
                          {h.previous_decision ? `${h.previous_decision} -> ` : ''}
                          <b className="text-[#E4E4E7]">{h.new_decision}</b>
                          {h.notes ? `: ${h.notes}` : ''}
                        </span>
                        <span className="shrink-0 text-[#6B7280]">{h.changed_at_utc.slice(0, 16)}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Paginated Members */}
              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-semibold text-[#F4F4F5]">
                    Group Members ({membersPage?.total_members ?? detail.summary.group_size})
                  </h4>
                  {membersPage && (
                    <div className="flex items-center gap-1.5 text-[11px] text-[#8A8F98]">
                      <span>
                        {memberOffset + 1}–
                        {Math.min(memberOffset + MEMBER_PAGE_SIZE, membersPage.total_members)} of{' '}
                        {membersPage.total_members}
                      </span>
                      <button
                        type="button"
                        disabled={memberOffset === 0 || loadingMembers}
                        onClick={() => setMemberOffset((o) => Math.max(0, o - MEMBER_PAGE_SIZE))}
                        className="rounded border border-white/[0.08] p-1 disabled:opacity-40 cursor-pointer"
                      >
                        <ChevronLeft className="w-3 h-3" />
                      </button>
                      <button
                        type="button"
                        disabled={
                          memberOffset + MEMBER_PAGE_SIZE >= membersPage.total_members ||
                          loadingMembers
                        }
                        onClick={() => setMemberOffset((o) => o + MEMBER_PAGE_SIZE)}
                        className="rounded border border-white/[0.08] p-1 disabled:opacity-40 cursor-pointer"
                      >
                        <ChevronRight className="w-3 h-3" />
                      </button>
                    </div>
                  )}
                </div>

                {membersPage && (
                  <div className="max-h-48 overflow-y-auto divide-y divide-white/[0.05] rounded border border-white/[0.06] bg-[#14161A]">
                    {membersPage.items.map((m) => (
                      <button
                        key={`${m.worksheet}!${m.cell}`}
                        type="button"
                        onClick={() => setSelectedCell(m)}
                        className="w-full text-left flex items-center justify-between px-2.5 py-1.5 text-[11px] hover:bg-white/[0.04] cursor-pointer"
                      >
                        <div className="min-w-0">
                          <span className="font-mono text-white">
                            {m.worksheet}!{m.cell}
                          </span>
                          <span className="ml-2 text-[#8A8F98]">{m.role}</span>
                        </div>
                        <span className="text-[10.5px] text-[#9CA3AF]">
                          {m.original_classification} ({m.cached_value})
                        </span>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </>
          ) : null}
        </div>
      )}

      {/* Individual Cell Evidence Viewer */}
      {selectedCell && detail && (
        <div className="rounded-lg border border-white/[0.12] bg-[#0B0C0E] p-4 space-y-3">
          <div className="flex items-start justify-between gap-2 border-b border-white/[0.07] pb-2.5">
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-xs font-semibold text-white">
                  {selectedCell.worksheet}!{selectedCell.cell}
                </span>
                <span className="rounded border border-white/[0.08] bg-[#14161A] px-2 py-0.5 text-[10.5px] text-[#D1D5DB]">
                  {selectedCell.role}
                </span>
              </div>
              <div className="mt-0.5 text-[11px] text-[#8A8F98]">
                {selectedCell.workbook} &middot; Group {detail.summary.group_id}
              </div>
            </div>
            <div className="flex items-center gap-1.5">
              {copiedMsg && (
                <span className="text-[10.5px] text-[#E4F222]">{copiedMsg}</span>
              )}
              <button
                type="button"
                onClick={() =>
                  handleCopy(
                    'Ref',
                    `${selectedCell.workbook} :: ${selectedCell.worksheet}!${selectedCell.cell}`
                  )
                }
                className="inline-flex items-center gap-1 rounded border border-white/[0.08] bg-[#14161A] px-2 py-1 text-[10.5px] text-[#D1D5DB] hover:border-white/[0.2] cursor-pointer"
              >
                <Copy className="w-3 h-3" />
                Copy Ref
              </button>
              <button
                type="button"
                onClick={() => setSelectedCell(null)}
                aria-label="Close cell evidence viewer"
                className="rounded p-1 text-[#8A8F98] hover:text-white cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-[11.5px]">
            <div className="rounded border border-white/[0.06] bg-[#14161A] p-2.5">
              <div className="text-[10.5px] text-[#8A8F98]">Original Classification</div>
              <div className="mt-0.5 font-medium text-[#F4F4F5]">
                {selectedCell.original_classification || 'Unavailable'}
              </div>
            </div>
            <div className="rounded border border-white/[0.06] bg-[#14161A] p-2.5">
              <div className="text-[10.5px] text-[#8A8F98]">Cached Excel Value</div>
              <div className="mt-0.5 font-mono text-[#F4F4F5]">
                {selectedCell.cached_value || 'Unavailable'}
              </div>
            </div>
          </div>

          <div className="rounded border border-white/[0.06] bg-[#14161A] p-2.5 space-y-1.5">
            <div className="flex items-center justify-between">
              <span className="text-[10.5px] text-[#8A8F98]">Exact Original Formula</span>
              {selectedCell.formula && (
                <button
                  type="button"
                  onClick={() => handleCopy('Formula', selectedCell.formula)}
                  className="inline-flex items-center gap-1 text-[10.5px] text-[#9CA3AF] hover:text-white cursor-pointer"
                >
                  <Copy className="w-3 h-3" />
                  Copy Formula
                </button>
              )}
            </div>
            <pre className="overflow-x-auto font-mono text-[11px] text-[#E4E4E7] whitespace-pre-wrap break-all">
              {selectedCell.formula || 'Unavailable (empty formula)'}
            </pre>
          </div>

          {(() => {
            const addr = `${selectedCell.worksheet}!${selectedCell.cell}`
            const upstream = detail.dependency_edges.filter((e) => e.target_cell === addr)
            const downstream = detail.dependency_edges.filter((e) => e.source_cell === addr)
            return (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-[11px]">
                <div className="rounded border border-white/[0.06] bg-[#14161A] p-2.5 space-y-1">
                  <div className="font-medium text-[#F4F4F5]">
                    Upstream Cells ({upstream.length})
                  </div>
                  {upstream.length === 0 ? (
                    <div className="text-[#8A8F98]">None recorded in this group.</div>
                  ) : (
                    upstream.map((e, i) => (
                      <div key={i} className="font-mono text-[#D1D5DB]">
                        {e.source_cell} ({e.dependency_type} &middot; unverified)
                      </div>
                    ))
                  )}
                </div>
                <div className="rounded border border-white/[0.06] bg-[#14161A] p-2.5 space-y-1">
                  <div className="font-medium text-[#F4F4F5]">
                    Downstream Cells ({downstream.length})
                  </div>
                  {downstream.length === 0 ? (
                    <div className="text-[#8A8F98]">
                      No downstream error edges recorded in this group.
                    </div>
                  ) : (
                    downstream.map((e, i) => (
                      <div key={i} className="font-mono text-[#D1D5DB]">
                        {e.target_cell} ({e.dependency_type} &middot; unverified)
                      </div>
                    ))
                  )}
                </div>
              </div>
            )
          })()}

          <p className="text-[10.5px] text-[#8A8F98]">
            {detail.known_limitations}
          </p>
        </div>
      )}
    </div>
  )
}
