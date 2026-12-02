import { ArrowRight, FileText, Layers, Play, RefreshCw, Upload } from 'lucide-react'
import { useState } from 'react'
import {
  OverviewDataBundle,
  triggerValidationRun,
} from '../api/vistaar'
import { NavTabId } from '../components/Sidebar'

interface OverviewPageProps {
  data: OverviewDataBundle | null
  loading: boolean
  error: string | null
  searchQuery: string
  onRefresh: () => Promise<void>
  onNavigateTab: (tab: NavTabId) => void
}

function formatRelativeOrIso(iso: string | null | undefined): string {
  if (!iso) return 'Unavailable'
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return iso
  const diffMin = Math.round((Date.now() - date.getTime()) / 60000)
  if (diffMin < 1) return 'Just now'
  if (diffMin < 60) return `${diffMin} min ago`
  const diffHr = Math.round(diffMin / 60)
  if (diffHr < 24) return `${diffHr} hr ago`
  return date.toISOString().slice(0, 16).replace('T', ' ') + ' UTC'
}

function severityBadge(severity: string) {
  const s = severity.toLowerCase()
  if (s === 'critical' || s === 'high') {
    return 'bg-[#35181B] text-[#E57373] border-[#522428]'
  }
  if (s === 'medium') {
    return 'bg-[#332713] text-[#D8A648] border-[#4C3A1C]'
  }
  return 'bg-[#1A222D] text-[#7D97B8] border-[#2A3646]'
}

function statusBadge(status: string) {
  if (status === 'confirmed') {
    return 'bg-[#142D20] text-[#4ADE80] border-[#1E4631]'
  }
  return 'bg-[#1E2026] text-[#9CA3AF] border-[#2D3039]'
}

export function OverviewPage({
  data,
  loading,
  error,
  searchQuery,
  onRefresh,
  onNavigateTab,
}: OverviewPageProps) {
  const [actionBanner, setActionBanner] = useState<string | null>(null)
  const [busyAction, setBusyAction] = useState<string | null>(null)

  const totalDocs = data?.inventory.total_files ?? 0
  const dash = data?.dashboard
  const totalRules = data?.rules.length ?? 0
  const skippedRules = dash?.skipped_validation_checks ?? 0
  const executedRules = Math.max(0, totalRules - skippedRules)
  const progressPct = totalRules > 0 ? Math.round((executedRules / totalRules) * 100) : 0

  const sev = dash?.findings_by_severity ?? {}
  const highCount = (sev.critical ?? 0) + (sev.high ?? 0)
  const medCount = sev.medium ?? 0
  const lowCount = sev.low ?? 0

  // Prioritize confirmed and non-BOQ2 findings first so the 5-row preview is representative,
  // while respecting searchQuery filtering.
  const allItems = data?.findings.items ?? []
  const filteredItems = searchQuery.trim()
    ? allItems.filter((item) => {
        const q = searchQuery.toLowerCase()
        return (
          item.finding.finding_id.toLowerCase().includes(q) ||
          item.finding.rule_id.toLowerCase().includes(q) ||
          item.finding.explanation.toLowerCase().includes(q) ||
          item.finding.source_documents.some((s) => s.file_name.toLowerCase().includes(q))
        )
      })
    : allItems

  const recentFindings = [...filteredItems]
    .sort((a, b) => {
      const rank = (v: string) => (v === 'confirmed' ? 0 : 1)
      return rank(a.finding.verification_status) - rank(b.finding.verification_status)
    })
    .slice(0, 5)

  const sortedExtractions = data?.extractionStatus
    .map((d) => d.extracted_at_utc)
    .sort()
  const latestExtractionTime =
    sortedExtractions && sortedExtractions.length > 0
      ? sortedExtractions[sortedExtractions.length - 1]
      : undefined

  const activityItems = [
    data?.demoStatus.validation_run_id
      ? {
          title: `Validation run completed (${data.demoStatus.validation_run_id})`,
          time: formatRelativeOrIso(data.demoStatus.cached_generated_at_utc),
        }
      : null,
    dash
      ? {
          title: `${dash.total_findings} findings queued (${dash.confirmed_findings} confirmed, ${dash.unverified_findings} unverified)`,
          time: formatRelativeOrIso(data?.demoStatus.cached_generated_at_utc),
        }
      : null,
    data?.extractionStatus.length
      ? {
          title: `${data.extractionStatus.length} DPR documents extracted (${data.extractionStatus
            .reduce((acc, d) => acc + d.records_extracted, 0)
            .toLocaleString()} records)`,
          time: formatRelativeOrIso(latestExtractionTime),
        }
      : null,
    data?.inventory
      ? {
          title: `Dataset inventory scanned (${data.inventory.total_files} files, ${data.inventory.total_size_mb} MiB)`,
          time: formatRelativeOrIso(data.inventory.scanned_at_utc),
        }
      : null,
  ].filter((x): x is { title: string; time: string } => x !== null)

  const handleRunValidation = async () => {
    setBusyAction('validate')
    setActionBanner(null)
    try {
      const res = await triggerValidationRun()
      await onRefresh()
      setActionBanner(`Validation completed (${res.run_id}): ${res.total_findings} findings synced.`)
    } catch (err) {
      setActionBanner(`Validation failed: ${err instanceof Error ? err.message : String(err)}`)
    } finally {
      setBusyAction(null)
    }
  }

  return (
    <div className="px-7 py-6 w-full space-y-5">
      {/* Page Title Row */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-[11px] font-medium tracking-wider uppercase text-[#8A8F98]">
            NH-753B &nbsp;·&nbsp; DPR VALIDATION
          </div>
          <h1 className="text-[28px] font-semibold tracking-tight text-[#F4F4F5] mt-1 leading-tight">
            Overview
          </h1>
          <p className="text-[13px] text-[#8A8F98] mt-1">
            DPR Intelligence &amp; Validation Workbench for NHAI.
          </p>
        </div>

        <div className="flex items-center gap-3 pt-1">
          <span className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#14161A] border border-white/[0.08] text-[12px] text-[#D1D5DB]">
            <span
              className={`w-1.5 h-1.5 rounded-full ${
                error && !data ? 'bg-[#E57373]' : 'bg-[#9CA3AF]'
              }`}
            />
            {error && !data
              ? 'Backend Unavailable'
              : data?.demoStatus.demo_mode
                ? 'Cached Demo'
                : 'In Progress'}
          </span>
          <span className="text-[12px] text-[#6B7280]">
            Last updated {formatRelativeOrIso(data?.demoStatus.cached_generated_at_utc)}
          </span>
          <button
            type="button"
            onClick={() => void onRefresh()}
            disabled={loading}
            title="Refresh Overview"
            className="w-7 h-7 rounded-md flex items-center justify-center text-[#8A8F98] hover:text-[#F4F4F5] hover:bg-white/[0.04] border border-transparent hover:border-white/[0.08] transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Backend Error / Action Banner */}
      {error && (
        <div className="rounded-lg bg-[#2A1416] border border-[#522428] px-4 py-2.5 text-[12.5px] text-[#FCA5A5] flex items-center justify-between gap-4">
          <span>{error}</span>
          <button
            type="button"
            onClick={() => void onRefresh()}
            className="text-[#FCA5A5] hover:text-white text-[11.5px] font-medium underline shrink-0"
          >
            Retry
          </button>
        </div>
      )}

      {actionBanner && (
        <div className="rounded-lg bg-[#14161A] border border-white/[0.1] px-4 py-2.5 text-[12px] text-[#E4E4E7] flex items-center justify-between gap-4">
          <span className="truncate">{actionBanner}</span>
          <button
            type="button"
            onClick={() => setActionBanner(null)}
            className="text-[#8A8F98] hover:text-[#F4F4F5] text-[11px] shrink-0"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Loading Skeleton */}
      {loading && !data && (
        <div className="space-y-5 animate-pulse">
          <div className="h-28 rounded-xl bg-[#111317] border border-white/[0.08]" />
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
            <div className="lg:col-span-8 h-80 rounded-xl bg-[#111317] border border-white/[0.08]" />
            <div className="lg:col-span-4 space-y-5">
              <div className="h-28 rounded-xl bg-[#111317] border border-white/[0.08]" />
              <div className="h-36 rounded-xl bg-[#111317] border border-white/[0.08]" />
            </div>
          </div>
        </div>
      )}

      {/* Unprocessed Project Empty State */}
      {!loading && !error && !dash && totalDocs === 0 && (
        <div className="rounded-xl bg-[#111317] border border-white/[0.08] p-8 text-center">
          <h2 className="text-[16px] font-semibold text-[#F4F4F5]">
            Project not yet processed
          </h2>
          <p className="text-[13px] text-[#8A8F98] mt-1">
            Upload DPR documents and run validation to populate project metrics and findings.
          </p>
        </div>
      )}

      {/* B. Project Summary & C. Project Metrics */}
      <section className="rounded-xl bg-[#111317] border border-white/[0.08] px-6 py-5">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
          {/* Project Identity */}
          <div className="lg:col-span-3">
            <div className="text-[12px] font-medium text-[#8A8F98]">Project Summary</div>
            <div className="text-[22px] font-semibold text-[#F4F4F5] mt-1 tracking-tight">
              NH-753B
            </div>
            <div className="text-[12px] text-[#8A8F98] mt-0.5">
              GJ/MH Border – Netrang (56.23 km)
            </div>
          </div>

          {/* Description */}
          <div className="lg:col-span-3 lg:border-l lg:border-white/[0.08] lg:pl-6">
            <p className="text-[12.5px] leading-relaxed text-[#9CA3AF]">
              Automated extraction, completeness and validation for the NH-753B 4-laning DPR package.
            </p>
          </div>

          {/* Metrics Strip */}
          <div className="lg:col-span-6 grid grid-cols-2 sm:grid-cols-5 gap-4 lg:pl-4">
            <div>
              <div className="text-[11px] text-[#8A8F98]">Documents</div>
              <div className="text-[22px] font-semibold text-[#F4F4F5] mt-1 tabular-nums">
                {data ? String(totalDocs).padStart(2, '0') : '—'}
              </div>
            </div>
            <div>
              <div className="text-[11px] text-[#8A8F98]">Findings</div>
              <div className="text-[22px] font-semibold text-[#F4F4F5] mt-1 tabular-nums">
                {dash ? dash.total_findings : '—'}
              </div>
            </div>
            <div>
              <div className="text-[11px] text-[#8A8F98]">Confirmed</div>
              <div className="text-[22px] font-semibold text-[#F4F4F5] mt-1 tabular-nums">
                {dash ? dash.confirmed_findings : '—'}
              </div>
            </div>
            <div>
              <div className="text-[11px] text-[#8A8F98]">Unverified</div>
              <div className="text-[22px] font-semibold text-[#F4F4F5] mt-1 tabular-nums">
                {dash ? dash.unverified_findings : '—'}
              </div>
            </div>
            <div>
              <div className="text-[11px] text-[#8A8F98]">Severity</div>
              <div className="text-[13px] font-medium text-[#D1D5DB] mt-2.5 tabular-nums whitespace-nowrap">
                {dash ? `H ${highCount} · M ${medCount} · L ${lowCount}` : '—'}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Main 2-Column Workspace Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* D. Recent Findings (Left 8 cols) */}
        <section className="lg:col-span-8 rounded-xl bg-[#111317] border border-white/[0.08] overflow-hidden">
          <div className="px-6 py-4 flex items-center justify-between border-b border-white/[0.06]">
            <h2 className="text-[16px] font-semibold text-[#F4F4F5]">Recent Findings</h2>
            <button
              type="button"
              onClick={() => onNavigateTab('findings')}
              className="inline-flex items-center gap-1.5 text-[12px] text-[#9CA3AF] hover:text-[#F4F4F5] transition-colors"
            >
              View all <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-white/[0.06] text-[10.5px] font-medium uppercase tracking-wider text-[#6B7280]">
                  <th className="py-3 pl-6 pr-3">ID</th>
                  <th className="py-3 px-3">Finding</th>
                  <th className="py-3 px-3">Reference</th>
                  <th className="py-3 px-3">Severity</th>
                  <th className="py-3 pl-3 pr-6">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06] text-[12.5px]">
                {recentFindings.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="py-10 px-6 text-center text-[#6B7280]">
                      {loading ? 'Loading findings...' : 'No findings available.'}
                    </td>
                  </tr>
                ) : (
                  recentFindings.map(({ finding }) => {
                    const firstSrc = finding.source_documents[0]
                    const refLabel = firstSrc
                      ? `${firstSrc.file_name} (${firstSrc.reference})`
                      : 'No source ref'
                    return (
                      <tr
                        key={finding.finding_id}
                        className="hover:bg-white/[0.02] transition-colors"
                      >
                        <td className="py-4 pl-6 pr-3 font-mono text-[12px] text-[#9CA3AF] whitespace-nowrap">
                          {finding.rule_id}
                        </td>
                        <td className="py-4 px-3 text-[#E4E4E7] max-w-[300px] truncate" title={finding.explanation}>
                          {finding.explanation}
                        </td>
                        <td className="py-4 px-3 text-[#8A8F98] max-w-[210px] truncate" title={refLabel}>
                          {refLabel}
                        </td>
                        <td className="py-4 px-3 whitespace-nowrap">
                          <span
                            className={`inline-flex items-center px-2.5 py-0.5 rounded text-[11px] font-medium border capitalize ${severityBadge(
                              finding.severity
                            )}`}
                          >
                            {finding.severity}
                          </span>
                        </td>
                        <td className="py-4 pl-3 pr-6 whitespace-nowrap">
                          <span
                            className={`inline-flex items-center px-2.5 py-0.5 rounded text-[11px] font-medium border capitalize ${statusBadge(
                              finding.verification_status
                            )}`}
                          >
                            {finding.verification_status}
                          </span>
                        </td>
                      </tr>
                    )
                  })
                )}
              </tbody>
            </table>
          </div>
        </section>

        {/* Right Column (4 cols): Validation Progress, Recent Activity, Quick Actions */}
        <div className="lg:col-span-4 space-y-5">
          {/* E. Validation Progress */}
          <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5">
            <h2 className="text-[15px] font-semibold text-[#F4F4F5]">
              Validation Progress
            </h2>
            <div className="mt-3 flex items-baseline gap-3">
              <span className="text-[28px] font-semibold text-[#F4F4F5] tabular-nums leading-none">
                {data ? `${progressPct}%` : '—'}
              </span>
              <span className="text-[12px] text-[#8A8F98]">
                {data
                  ? `${executedRules} / ${totalRules} checks executed (${skippedRules} skipped)`
                  : 'Waiting for backend'}
              </span>
            </div>
            <div className="mt-3.5 h-2 w-full rounded-full bg-[#1E2026] overflow-hidden">
              <div
                className="h-full rounded-full bg-[#D1D5DB] transition-all duration-300"
                style={{ width: `${progressPct}%` }}
              />
            </div>
          </section>

          {/* F. Recent Activity */}
          <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-[15px] font-semibold text-[#F4F4F5]">
                Recent Activity
              </h2>
              <button
                type="button"
                onClick={() => onNavigateTab('extraction')}
                className="inline-flex items-center gap-1 text-[12px] text-[#9CA3AF] hover:text-[#F4F4F5] transition-colors"
              >
                View all <ArrowRight className="w-3.5 h-3.5" />
              </button>
            </div>

            {activityItems.length === 0 ? (
              <p className="text-[12px] text-[#6B7280]">No recent activity recorded.</p>
            ) : (
              <div className="relative pl-5 space-y-4">
                <div className="absolute left-[5px] top-1.5 bottom-1.5 w-px bg-white/[0.08]" />
                {activityItems.map((act, idx) => (
                  <div key={idx} className="relative">
                    <span className="absolute -left-[20px] top-1.5 w-2.5 h-2.5 rounded-full bg-[#6B7280] ring-4 ring-[#111317]" />
                    <div className="text-[12.5px] text-[#E4E4E7] leading-snug">
                      {act.title}
                    </div>
                    <div className="text-[11px] text-[#6B7280] mt-0.5">{act.time}</div>
                  </div>
                ))}
              </div>
            )}
          </section>

          {/* G. Quick Actions */}
          <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5">
            <h2 className="text-[15px] font-semibold text-[#F4F4F5] mb-3.5">
              Quick Actions
            </h2>

            <button
              type="button"
              onClick={() => onNavigateTab('documents')}
              className="w-full h-10 rounded-lg bg-[#E4F222] hover:opacity-90 text-black font-semibold text-[13px] flex items-center justify-center gap-2 transition-opacity cursor-pointer"
            >
              <Upload className="w-4 h-4" />
              Upload DPR
            </button>

            <div className="grid grid-cols-3 gap-2.5 mt-2.5">
              <button
                type="button"
                disabled={busyAction !== null || !data}
                onClick={() => void handleRunValidation()}
                className="h-11 px-2.5 rounded-lg bg-[#16181D] hover:bg-[#1C1F26] border border-white/[0.08] text-[11.5px] font-medium text-[#E4E4E7] flex items-center justify-center gap-1.5 transition-colors disabled:opacity-50 cursor-pointer"
              >
                <Play className="w-3.5 h-3.5 text-[#9CA3AF] shrink-0" />
                <span className="leading-tight text-left">
                  {busyAction === 'validate' ? 'Running...' : 'Run Validation'}
                </span>
              </button>

              <button
                type="button"
                onClick={() => onNavigateTab('reports')}
                className="h-11 px-2.5 rounded-lg bg-[#16181D] hover:bg-[#1C1F26] border border-white/[0.08] text-[11.5px] font-medium text-[#E4E4E7] flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
              >
                <FileText className="w-3.5 h-3.5 text-[#9CA3AF] shrink-0" />
                <span className="leading-tight text-left">Generate Report</span>
              </button>

              <button
                type="button"
                onClick={() => onNavigateTab('validation')}
                className="h-11 px-2.5 rounded-lg bg-[#16181D] hover:bg-[#1C1F26] border border-white/[0.08] text-[11.5px] font-medium text-[#E4E4E7] flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
              >
                <Layers className="w-3.5 h-3.5 text-[#9CA3AF] shrink-0" />
                <span className="leading-tight text-left">Configure Checks</span>
              </button>
            </div>
          </section>
        </div>
      </div>
    </div>
  )
}
