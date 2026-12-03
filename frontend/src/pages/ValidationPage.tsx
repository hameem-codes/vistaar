import {
  ArrowRight,
  ChevronRight,
  Clock,
  Folder,
  Play,
  Search,
} from 'lucide-react'
import { useEffect, useMemo, useState } from 'react'
import {
  fetchLatestValidation,
  OverviewDataBundle,
  RuleMetadata,
  triggerValidationRun,
  ValidationRunReport,
} from '../api/vistaar'

interface ValidationPageProps {
  data: OverviewDataBundle | null
  onRefresh: () => Promise<void>
}

type ValidationSubTab = 'overview' | 'catalogue' | 'results' | 'history'
type RuleCategoryId =
  | 'chainage'
  | 'cross_doc'
  | 'boq'
  | 'completeness'
  | 'irc'

const CATEGORIES: { id: RuleCategoryId; label: string; desc: string }[] = [
  {
    id: 'chainage',
    label: 'Chainage Validation',
    desc: 'Checks for chainage continuity, gaps, overlaps and project limits.',
  },
  {
    id: 'cross_doc',
    label: 'Cross-document Validation',
    desc: 'Checks structure dimensions and corridor lengths across DPR documents.',
  },
  {
    id: 'boq',
    label: 'BOQ Validation',
    desc: 'Checks BOQ arithmetic, intra-sheet duplicates and schedule quantities.',
  },
  {
    id: 'completeness',
    label: 'Completeness Checks',
    desc: 'Verifies required DPR schedules, drawings and TCS reconciliation.',
  },
  {
    id: 'irc',
    label: 'IRC Compliance Checks',
    desc: 'Verifies IRC:SP:84-2019 horizontal clearance standards from Schedule D/B.',
  },
]

function getRuleCategory(ruleId: string): RuleCategoryId {
  if (ruleId.startsWith('CH')) return 'chainage'
  if (ruleId.startsWith('XD')) return 'cross_doc'
  if (ruleId.startsWith('BQ')) return 'boq'
  if (ruleId.startsWith('CP')) return 'completeness'
  return 'irc'
}

function formatUtc(iso: string | null | undefined): string {
  if (!iso) return 'Not yet run'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toISOString().slice(0, 16).replace('T', ' ') + ' UTC'
}

export function ValidationPage({ data, onRefresh }: ValidationPageProps) {
  const [subTab, setSubTab] = useState<ValidationSubTab>('overview')
  const [selectedCategory, setSelectedCategory] = useState<RuleCategoryId>('chainage')
  const [ruleSearch, setRuleSearch] = useState('')
  const [selectedRuleId, setSelectedRuleId] = useState<string>('CH001')

  const [latestReport, setLatestReport] = useState<ValidationRunReport | null>(null)
  const [runHistory, setRunHistory] = useState<ValidationRunReport[]>([])
  const [running, setRunning] = useState(false)
  const [banner, setBanner] = useState<string | null>(null)

  const rules: RuleMetadata[] = data?.rules ?? []

  useEffect(() => {
    fetchLatestValidation()
      .then((rep) => {
        if (rep) {
          setLatestReport(rep)
          setRunHistory((prev) =>
            prev.some((r) => r.run_id === rep.run_id) ? prev : [rep, ...prev]
          )
        }
      })
      .catch((err) => {
        console.error('[ValidationPage] Failed to load latest validation report:', err)
        setLatestReport(null)
        setBanner('Unable to load the latest validation report. Please check your connection and try again.')
      })
  }, [data])

  const summaryByRuleId = useMemo(() => {
    const map = new Map(
      (latestReport?.rule_summaries ?? []).map((rs) => [rs.rule_id, rs])
    )
    return map
  }, [latestReport])

  const categoryCounts = useMemo(() => {
    const counts: Record<RuleCategoryId, number> = {
      chainage: 0,
      cross_doc: 0,
      boq: 0,
      completeness: 0,
      irc: 0,
    }
    for (const r of rules) {
      counts[getRuleCategory(r.rule_id)] += 1
    }
    return counts
  }, [rules])

  const filteredRules = useMemo(() => {
    const q = ruleSearch.trim().toLowerCase()
    return rules.filter((r) => {
      if (q) {
        return (
          r.rule_id.toLowerCase().includes(q) ||
          r.rule_name.toLowerCase().includes(q) ||
          r.description.toLowerCase().includes(q)
        )
      }
      return getRuleCategory(r.rule_id) === selectedCategory
    })
  }, [rules, ruleSearch, selectedCategory])

  useEffect(() => {
    if (filteredRules.length > 0 && !filteredRules.some((r) => r.rule_id === selectedRuleId)) {
      setSelectedRuleId(filteredRules[0].rule_id)
    }
  }, [filteredRules, selectedRuleId])

  const selectedRule = rules.find((r) => r.rule_id === selectedRuleId) ?? rules[0]
  const selectedRuleSummary = selectedRule ? summaryByRuleId.get(selectedRule.rule_id) : undefined

  const totalRules = rules.length
  const skippedRuleIds = useMemo(
    () => new Set(data?.dashboard.skipped_rule_ids ?? []),
    [data?.dashboard.skipped_rule_ids]
  )
  const executedRules =
    latestReport?.executed_rules ??
    (data?.demoStatus.cached_outputs_available ? Math.max(0, totalRules - skippedRuleIds.size) : 0)
  const skippedRules =
    latestReport?.skipped_rules ??
    (data?.demoStatus.cached_outputs_available ? skippedRuleIds.size : 0)
  const totalFindings = latestReport?.total_findings ?? data?.dashboard.total_findings ?? 0
  const lastValidationIso =
    latestReport?.executed_at_utc ?? data?.demoStatus.cached_generated_at_utc
  const progressPct = totalRules > 0 ? Math.round((executedRules / totalRules) * 100) : 0

  const handleRunValidation = async () => {
    if (running) return
    setRunning(true)
    setBanner('Running validation checks across registered rules...')
    try {
      const res = await triggerValidationRun()
      await onRefresh()
      const rep = await fetchLatestValidation()
      if (rep) {
        setLatestReport(rep)
        setRunHistory((prev) =>
          prev.some((r) => r.run_id === rep.run_id) ? prev : [rep, ...prev]
        )
        setBanner(
          `Validation completed: ${rep.executed_rules} executed, ${rep.skipped_rules} skipped, ${rep.total_findings} findings.`
        )
      } else {
        setBanner(`Validation run ${res.run_id} completed (${res.total_findings} findings).`)
      }
    } catch (err) {
      console.error('[ValidationPage] Validation run failed:', err)
      setBanner('Validation run could not be completed. Please try again.')
    } finally {
      setRunning(false)
    }
  }

  const activeCategoryMeta = CATEGORIES.find((c) => c.id === selectedCategory) ?? CATEGORIES[0]

  return (
    <div className="px-7 py-6 w-full space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <div className="text-[11px] font-medium tracking-wider uppercase text-[#8A8F98]">
            NH-753B &nbsp;·&nbsp; VALIDATION
          </div>
          <h1 className="text-[28px] font-semibold tracking-tight text-[#F4F4F5] mt-1 leading-tight">
            Validation
          </h1>
          <p className="text-[13px] text-[#8A8F98] mt-1">
            Run rule-based checks, verify completeness and ensure IRC compliance.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            type="button"
            disabled={running}
            onClick={() => void handleRunValidation()}
            className="h-9 px-4 rounded-lg bg-[#E4F222] hover:bg-[#d8e61e] text-[#0A0B0D] font-semibold text-[13px] inline-flex items-center gap-2 transition-colors disabled:opacity-60 cursor-pointer"
          >
            <Play className="w-3.5 h-3.5" />
            {running ? 'Running...' : 'Run Validation'}
          </button>
          <button
            type="button"
            onClick={() => setSubTab('history')}
            className="h-9 px-4 rounded-lg bg-[#16181D] hover:bg-[#1C1F26] border border-white/[0.08] text-[13px] font-medium text-[#E4E4E7] inline-flex items-center gap-2 transition-colors cursor-pointer"
          >
            <Clock className="w-3.5 h-3.5 text-[#9CA3AF]" />
            History
          </button>
        </div>
      </div>

      {/* Sub-tabs */}
      <div className="border-b border-white/[0.08] flex items-center gap-6 text-[13px]">
        {([
          { id: 'overview', label: 'Overview' },
          { id: 'catalogue', label: 'Rule Catalogue' },
          { id: 'results', label: 'Results' },
          { id: 'history', label: 'History' },
        ] as const).map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setSubTab(t.id)}
            className={`pb-2.5 font-medium border-b-2 transition-colors cursor-pointer ${
              subTab === t.id
                ? 'border-[#F4F4F5] text-[#F4F4F5]'
                : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {banner && (
        <div className="rounded-lg bg-[#14161A] border border-white/[0.1] px-4 py-2 text-[12px] text-[#E4E4E7] flex items-center justify-between">
          <span>{banner}</span>
          <button type="button" onClick={() => setBanner(null)} className="text-[#8A8F98] text-[11px]">
            Dismiss
          </button>
        </div>
      )}

      {(subTab === 'overview' || subTab === 'catalogue') && (
        <>
          {/* Top Metrics Strip */}
          {subTab === 'overview' && (
            <section className="rounded-xl bg-[#111317] border border-white/[0.08] px-6 py-4 grid grid-cols-2 lg:grid-cols-12 gap-4 items-center">
              <div className="lg:col-span-3">
                <div className="text-[11px] text-[#8A8F98]">Last Validation</div>
                <div className="text-[14px] font-medium text-[#F4F4F5] mt-1">
                  {formatUtc(lastValidationIso)}
                </div>
              </div>
              <div className="lg:col-span-2">
                <div className="text-[11px] text-[#8A8F98]">Executed Rules</div>
                <div className="text-[22px] font-semibold text-[#F4F4F5] mt-0.5 tabular-nums">
                  {executedRules}
                </div>
              </div>
              <div className="lg:col-span-2">
                <div className="text-[11px] text-[#8A8F98]">Skipped Rules</div>
                <div className="text-[22px] font-semibold text-[#F4F4F5] mt-0.5 tabular-nums">
                  {skippedRules}
                </div>
              </div>
              <div className="lg:col-span-2">
                <div className="text-[11px] text-[#8A8F98]">Findings</div>
                <div className="text-[22px] font-semibold text-[#F4F4F5] mt-0.5 tabular-nums">
                  {totalFindings}
                </div>
              </div>
              <div className="lg:col-span-3">
                <div className="text-[11px] text-[#8A8F98]">Completeness</div>
                <div className="mt-1 flex items-center gap-3">
                  <span className="text-[20px] font-semibold text-[#F4F4F5] tabular-nums">
                    {progressPct}%
                  </span>
                  <div className="flex-1 h-2 rounded-full bg-[#1E2026] overflow-hidden">
                    <div
                      className="h-full rounded-full bg-[#D1D5DB]"
                      style={{ width: `${progressPct}%` }}
                    />
                  </div>
                </div>
              </div>
            </section>
          )}

          {/* 3-Column Rule Workspace */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-start">
            {/* Left: Rule Catalogue */}
            <aside className="lg:col-span-3 rounded-xl bg-[#111317] border border-white/[0.08] p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-[14px] font-semibold text-[#F4F4F5]">Rule Catalogue</h2>
                <span className="text-[11px] text-[#6B7280]">{totalRules} rules</span>
              </div>

              <div className="relative flex items-center">
                <Search className="w-3.5 h-3.5 text-[#6B7280] absolute left-3 pointer-events-none" />
                <input
                  type="text"
                  value={ruleSearch}
                  onChange={(e) => setRuleSearch(e.target.value)}
                  placeholder="Search rules..."
                  className="w-full h-8 pl-8 pr-3 rounded-lg bg-[#0B0C0E] border border-white/[0.08] text-[12px] text-[#E4E4E7] placeholder:text-[#6B7280] focus:outline-none focus:border-white/[0.2]"
                />
              </div>

              <div className="space-y-1">
                {CATEGORIES.map((cat) => {
                  const active = !ruleSearch.trim() && selectedCategory === cat.id
                  return (
                    <button
                      key={cat.id}
                      type="button"
                      onClick={() => {
                        setRuleSearch('')
                        setSelectedCategory(cat.id)
                      }}
                      className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-[12.5px] transition-colors cursor-pointer ${
                        active
                          ? 'bg-[#1B1D22] text-[#F4F4F5] font-medium'
                          : 'text-[#8A8F98] hover:text-[#E4E4E7] hover:bg-white/[0.03]'
                      }`}
                    >
                      <span className="flex items-center gap-2 truncate">
                        <Folder className="w-3.5 h-3.5 shrink-0 text-[#6B7280]" />
                        <span className="truncate">{cat.label}</span>
                      </span>
                      <span className="text-[11px] text-[#6B7280] tabular-nums">
                        {categoryCounts[cat.id]}
                      </span>
                    </button>
                  )
                })}
              </div>
            </aside>

            {/* Centre: Rule List */}
            <section className="lg:col-span-5 rounded-xl bg-[#111317] border border-white/[0.08] p-4 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="text-[15px] font-semibold text-[#F4F4F5]">
                    {ruleSearch.trim() ? 'Search Results' : activeCategoryMeta.label}
                  </h2>
                  <p className="text-[11.5px] text-[#8A8F98] mt-0.5">
                    {ruleSearch.trim()
                      ? `Matching "${ruleSearch}"`
                      : activeCategoryMeta.desc}
                  </p>
                </div>
                <span className="text-[11px] px-2 py-0.5 rounded bg-[#181A20] border border-white/[0.07] text-[#9CA3AF] shrink-0">
                  {filteredRules.length} rules
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead>
                    <tr className="border-b border-white/[0.06] text-[10.5px] font-medium uppercase tracking-wider text-[#6B7280]">
                      <th className="py-2.5 pr-2">Rule ID</th>
                      <th className="py-2.5 px-2">Rule</th>
                      <th className="py-2.5 px-2">Status</th>
                      <th className="py-2.5 pl-2 text-right">Findings</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/[0.06] text-[12px]">
                    {filteredRules.map((rule) => {
                      const rs = summaryByRuleId.get(rule.rule_id)
                      const isSel = rule.rule_id === selectedRule?.rule_id
                      const st = rs?.status ?? 'pending'
                      return (
                        <tr
                          key={rule.rule_id}
                          onClick={() => setSelectedRuleId(rule.rule_id)}
                          className={`cursor-pointer transition-colors ${
                            isSel ? 'bg-[#191B20]' : 'hover:bg-white/[0.02]'
                          }`}
                        >
                          <td className="py-3 pr-2 font-mono text-[#D1D5DB] whitespace-nowrap">
                            {rule.rule_id}
                          </td>
                          <td className="py-3.5 px-2">
                            <div className="text-[#F4F4F5] font-medium">{rule.rule_name}</div>
                            <div className="text-[11.5px] text-[#8A8F98] line-clamp-1 mt-0.5">
                              {rule.description}
                            </div>
                          </td>
                          <td className="py-3 px-2 whitespace-nowrap">
                            <span
                              className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[11px] border capitalize ${
                                st === 'executed'
                                  ? 'bg-[#142D20] text-[#4ADE80] border-[#1E4631]'
                                  : st === 'skipped'
                                  ? 'bg-[#1E2026] text-[#9CA3AF] border-[#2D3039]'
                                  : 'bg-[#181A20] text-[#8A8F98] border-white/[0.07]'
                              }`}
                            >
                              <span
                                className={`w-1.5 h-1.5 rounded-full ${
                                  st === 'executed' ? 'bg-[#4ADE80]' : 'bg-[#9CA3AF]'
                                }`}
                              />
                              {st}
                            </span>
                          </td>
                          <td className="py-3 pl-2 text-right text-[#E4E4E7] tabular-nums whitespace-nowrap">
                            <span className="inline-flex items-center gap-1.5">
                              {st === 'skipped' ? '—' : rs?.findings_count ?? 0}
                              <ChevronRight className="w-3.5 h-3.5 text-[#6B7280]" />
                            </span>
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            </section>

            {/* Right: Rule Details & Validation History */}
            <div className="lg:col-span-4 space-y-4">
              <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-[14px] font-semibold text-[#F4F4F5]">Rule Details</h2>
                  {selectedRule && (
                    <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-[#181A20] border border-white/[0.07] text-[#D1D5DB]">
                      {selectedRule.rule_id}
                    </span>
                  )}
                </div>

                {selectedRule ? (
                  <>
                    <div>
                      <div className="text-[14px] font-semibold text-[#F4F4F5]">
                        {selectedRule.rule_name}
                      </div>
                      <p className="text-[12px] text-[#8A8F98] mt-1 leading-relaxed">
                        {selectedRule.description}
                      </p>
                    </div>

                    <div className="space-y-2 pt-2 border-t border-white/[0.07] text-[12px]">
                      <div className="flex justify-between gap-2">
                        <span className="text-[#6B7280]">Category</span>
                        <span className="text-[#D1D5DB]">
                          {CATEGORIES.find((c) => c.id === getRuleCategory(selectedRule.rule_id))?.label}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#6B7280]">Severity</span>
                        <span className="text-[#D1D5DB] capitalize">
                          {selectedRule.severity === 'high' ? 'Major' : selectedRule.severity}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#6B7280]">Standard</span>
                        <span className="text-[#D1D5DB] text-right">
                          {selectedRule.standard_reference ??
                            (selectedRule.rule_id.startsWith('IRC')
                              ? 'IRC:SP:84-2019'
                              : 'NHAI DPR / IRC Guidelines')}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#6B7280]">Clause</span>
                        <span className="text-[#D1D5DB] text-right">
                          {selectedRule.clause_number ??
                            (selectedRule.rule_id === 'IRC001'
                              ? 'Not independently verified'
                              : '—')}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#6B7280]">Verification</span>
                        <span
                          className={`text-right ${
                            selectedRule.standards_verification_status === 'Provisional / Unverified' ||
                            selectedRule.rule_id === 'IRC001'
                              ? 'text-amber-300'
                              : 'text-[#D1D5DB]'
                          }`}
                        >
                          {selectedRule.standards_verification_status ??
                            (selectedRule.rule_id === 'IRC001'
                              ? 'Provisional / Unverified'
                              : 'Verified')}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#6B7280]">Reference</span>
                        <span className="text-[#D1D5DB] text-right">
                          {selectedRule.rule_id === 'IRC001'
                            ? 'DPR Sch D p.2, Sch B p.7'
                            : selectedRule.applicable_scope}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#6B7280]">Applied On</span>
                        <span className="text-[#D1D5DB] text-right">
                          {selectedRule.required_inputs.join(', ')}
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#6B7280]">Status</span>
                        <span className="text-[#D1D5DB] capitalize">
                          {selectedRuleSummary?.status ?? 'pending'} (v{selectedRule.rule_version})
                        </span>
                      </div>
                      <div className="flex justify-between gap-2">
                        <span className="text-[#6B7280]">Findings Generated</span>
                        <span className="text-[#D1D5DB] tabular-nums">
                          {selectedRuleSummary?.status === 'skipped'
                            ? 'Skipped'
                            : selectedRuleSummary?.findings_count ?? 0}
                        </span>
                      </div>
                      {selectedRuleSummary?.status === 'skipped' && (
                        <div className="rounded bg-[#0B0C0E] border border-white/[0.06] p-2.5 text-[11.5px] text-[#9CA3AF]">
                          Skipped: {selectedRuleSummary.skip_reason || 'Required input data was not available for this run.'}
                        </div>
                      )}
                    </div>
                  </>
                ) : rules.length === 0 ? (
                  <p className="text-[12px] text-[#8A8F98]">
                    Rule metadata is currently unavailable.
                  </p>
                ) : (
                  <p className="text-[12px] text-[#6B7280]">Select a rule to inspect details.</p>
                )}
              </section>

              <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-4 space-y-3">
                <div className="flex items-center justify-between">
                  <h2 className="text-[14px] font-semibold text-[#F4F4F5]">Validation History</h2>
                  <button
                    type="button"
                    onClick={() => setSubTab('history')}
                    className="inline-flex items-center gap-1 text-[12px] text-[#9CA3AF] hover:text-[#F4F4F5] cursor-pointer"
                  >
                    View all <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>

                {runHistory.length === 0 ? (
                  <p className="text-[12px] text-[#6B7280]">No validation runs recorded.</p>
                ) : (
                  <div className="space-y-2">
                    {runHistory.slice(0, 3).map((run) => (
                      <div
                        key={run.run_id}
                        className="flex items-center justify-between px-3 py-2 rounded-lg bg-[#0B0C0E] border border-white/[0.06] text-[11.5px]"
                      >
                        <span className="text-[#D1D5DB]">{formatUtc(run.executed_at_utc)}</span>
                        <span className="text-[#8A8F98]">
                          {run.executed_rules} / {run.total_rules} rules
                        </span>
                        <span className="px-2 py-0.5 rounded bg-[#181A20] text-[#E4E4E7]">
                          {run.total_findings} findings
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </section>
            </div>
          </div>
        </>
      )}

      {subTab === 'results' && (
        <section className="rounded-xl bg-[#111317] border border-white/[0.08] overflow-hidden">
          <div className="px-5 py-4 border-b border-white/[0.07] flex items-center justify-between">
            <h2 className="text-[15px] font-semibold text-[#F4F4F5]">
              Validation Results ({data?.findings.total_matching ?? 0} findings, {skippedRules} skipped)
            </h2>
          </div>
          <div className="overflow-x-auto max-h-[500px] overflow-y-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-white/[0.06] text-[10.5px] font-medium uppercase tracking-wider text-[#6B7280]">
                  <th className="py-3 pl-5 pr-3">Finding ID</th>
                  <th className="py-3 px-3">Rule</th>
                  <th className="py-3 px-3">Explanation</th>
                  <th className="py-3 px-3">Source Evidence</th>
                  <th className="py-3 pl-3 pr-5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06] text-[12px]">
                {(data?.findings.items ?? []).map(({ finding }) => {
                  const src = finding.source_documents[0]
                  return (
                    <tr key={finding.finding_id} className="hover:bg-white/[0.02]">
                      <td className="py-3 pl-5 pr-3 font-mono text-[#D1D5DB] whitespace-nowrap">
                        {finding.finding_id}
                      </td>
                      <td className="py-3 px-3 font-mono text-[#9CA3AF] whitespace-nowrap">
                        {finding.rule_id}
                      </td>
                      <td className="py-3 px-3 text-[#E4E4E7] max-w-[360px]">
                        {finding.explanation}
                      </td>
                      <td className="py-3 px-3 text-[#8A8F98]">
                        {src ? `${src.file_name} (${src.reference})` : '—'}
                      </td>
                      <td className="py-3 pl-3 pr-5 capitalize">
                        <span
                          className={`inline-flex px-2 py-0.5 rounded text-[11px] border ${
                            finding.verification_status === 'confirmed'
                              ? 'bg-[#142D20] text-[#4ADE80] border-[#1E4631]'
                              : 'bg-[#1E2026] text-[#9CA3AF] border-[#2D3039]'
                          }`}
                        >
                          {finding.verification_status}
                        </span>
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {subTab === 'history' && (
        <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-3">
          <h2 className="text-[15px] font-semibold text-[#F4F4F5]">Validation Run History</h2>
          {runHistory.length === 0 ? (
            <p className="text-[12.5px] text-[#6B7280]">No validation runs recorded.</p>
          ) : (
            <div className="space-y-2.5">
              {runHistory.map((run) => (
                <div
                  key={run.run_id}
                  className="rounded-lg bg-[#0B0C0E] border border-white/[0.07] p-4 flex flex-wrap items-center justify-between gap-4 text-[12.5px]"
                >
                  <div>
                    <div className="font-mono text-[#F4F4F5]">{run.run_id}</div>
                    <div className="text-[11.5px] text-[#6B7280] mt-0.5">
                      {formatUtc(run.executed_at_utc)}
                    </div>
                  </div>
                  <div className="flex items-center gap-4 text-[#D1D5DB]">
                    <span>Executed: {run.executed_rules} / {run.total_rules}</span>
                    <span>Skipped: {run.skipped_rules}</span>
                    <span>Confirmed: {run.confirmed_findings}</span>
                    <span>Unverified: {run.unverified_findings}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  )
}
