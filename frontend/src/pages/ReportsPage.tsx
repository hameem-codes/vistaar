import { useState } from 'react';
import {
  FileText,
  FileSpreadsheet,
  Braces,
  Download,
  ChevronDown,
  ChevronRight,
  FolderOpen,
  Calendar,
  FileCheck2,
  AlertTriangle,
  Users,
  Layers,
  Check,
  Loader2,
} from 'lucide-react';
import { OverviewDataBundle, triggerPdfReport } from '../api/vistaar';

interface ReportsPageProps {
  data: OverviewDataBundle | null;
}

interface GeneratedReportRecord {
  id: string;
  filename: string;
  format: ReportFormat;
  generatedAt: string;
  sizeLabel: string;
  status: string;
}

type ReportsSubTab = 'generate' | 'history' | 'audit';
type ReportFormat = 'PDF' | 'Excel' | 'JSON';

interface ReportTypeOption {
  id: string;
  title: string;
  description: string;
}

const REPORT_TYPES: ReportTypeOption[] = [
  {
    id: 'executive',
    title: 'Executive Summary',
    description: 'Project overview and key outcomes',
  },
  {
    id: 'confirmed',
    title: 'Confirmed Findings',
    description: 'All confirmed validation findings',
  },
  {
    id: 'unverified',
    title: 'Unverified Findings',
    description: 'Findings requiring further verification',
  },
  {
    id: 'skipped',
    title: 'Skipped Checks',
    description: 'Rules not executed and reasons',
  },
  {
    id: 'decisions',
    title: 'Officer Decisions',
    description: 'Review decisions and remarks',
  },
  {
    id: 'audit',
    title: 'Audit History',
    description: 'Chronological audit trail',
  },
];

const FORMAT_OPTIONS: { value: ReportFormat; label: string; icon: typeof FileText }[] = [
  { value: 'PDF', label: 'PDF', icon: FileText },
  { value: 'Excel', label: 'Excel', icon: FileSpreadsheet },
  { value: 'JSON', label: 'JSON', icon: Braces },
];

export function ReportsPage({ data }: ReportsPageProps) {
  const [subTab, setSubTab] = useState<ReportsSubTab>('generate');
  const [selectedTypes, setSelectedTypes] = useState<string[]>(['executive']);
  const [format, setFormat] = useState<ReportFormat>('PDF');
  const [includeExecutive, setIncludeExecutive] = useState(true);
  const [includeSelected, setIncludeSelected] = useState(true);
  const [includeDecisions, setIncludeDecisions] = useState(false);
  const [includeAudit, setIncludeAudit] = useState(false);
  const [selectedExpanded, setSelectedExpanded] = useState(false);

  const [isGenerating, setIsGenerating] = useState(false);
  const [genMessage, setGenMessage] = useState<{
    type: 'success' | 'error';
    text: string;
  } | null>(null);
  const [auditExportMsg, setAuditExportMsg] = useState<string | null>(null);
  const [sessionHistory, setSessionHistory] = useState<GeneratedReportRecord[]>([]);

  const dash = data?.dashboard;
  const totalRules = data?.rules.length ?? 0;
  const skippedRules = dash?.skipped_validation_checks ?? 0;
  const executedRules = Math.max(0, totalRules - skippedRules);
  const coveragePct = totalRules > 0 ? Math.round((executedRules / totalRules) * 100) : 0;
  const totalDocs = data?.inventory.total_files ?? 0;
  const totalFindings = dash?.total_findings ?? 0;
  const confirmedFindings = dash?.confirmed_findings ?? 0;
  const unverifiedFindings = dash?.unverified_findings ?? 0;
  const runId = data?.demoStatus.validation_run_id ?? 'Unavailable';
  const isDemo = data?.demoStatus.demo_mode ?? false;

  const toggleReportType = (id: string) => {
    setGenMessage(null);
    setSelectedTypes((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    );
  };

  const triggerBlobDownload = (content: string, mime: string, filename: string) => {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    URL.revokeObjectURL(url);
    return blob.size;
  };

  const handleGenerate = async () => {
    if (isGenerating) return;
    if (selectedTypes.length === 0) {
      setGenMessage({
        type: 'error',
        text: 'Select at least one Report Type before generating.',
      });
      return;
    }

    setGenMessage(null);
    setIsGenerating(true);
    const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

    try {
      if (format === 'PDF') {
        const meta = await triggerPdfReport();
        const filename = meta.file_path.split(/[\\/]/).pop() ?? 'NH-753B_Report.pdf';
        const sizeLabel = `${Math.max(1, Math.round(meta.file_size_bytes / 1024))} KB`;
        setSessionHistory((prev) => [
          {
            id: `rep-${Date.now()}`,
            filename,
            format: 'PDF',
            generatedAt: timestamp,
            sizeLabel,
            status: 'Generated',
          },
          ...prev,
        ]);
        setGenMessage({
          type: 'success',
          text: `PDF report generated (${sizeLabel}): ${meta.file_path}`,
        });
      } else if (format === 'JSON') {
        const payload = {
          project: 'NH-753B — GJ/MH Border to Netrang',
          validation_run_id: runId,
          demo_mode: isDemo,
          selected_types: selectedTypes,
          summary: includeExecutive ? dash ?? null : undefined,
          findings: data?.findings.items ?? [],
        };
        const filename = `NH-753B_Report_${Date.now()}.json`;
        const bytes = triggerBlobDownload(
          JSON.stringify(payload, null, 2),
          'application/json',
          filename,
        );
        const sizeLabel = `${Math.max(1, Math.round(bytes / 1024))} KB`;
        setSessionHistory((prev) => [
          {
            id: `rep-${Date.now()}`,
            filename,
            format: 'JSON',
            generatedAt: timestamp,
            sizeLabel,
            status: 'Downloaded',
          },
          ...prev,
        ]);
        setGenMessage({
          type: 'success',
          text: `JSON report downloaded (${sizeLabel}): ${filename}`,
        });
      } else {
        const rows = (data?.findings.items ?? []).map((item) => [
          item.finding.finding_id,
          item.finding.rule_id,
          item.finding.severity,
          item.finding.verification_status,
          `"${(item.finding.explanation ?? '').replace(/"/g, '""')}"`,
        ]);
        const csv = [
          ['Finding ID', 'Rule ID', 'Severity', 'Status', 'Explanation'].join(','),
          ...rows.map((r) => r.join(',')),
        ].join('\n');
        const filename = `NH-753B_Findings_${Date.now()}.csv`;
        const bytes = triggerBlobDownload(csv, 'text/csv;charset=utf-8;', filename);
        const sizeLabel = `${Math.max(1, Math.round(bytes / 1024))} KB`;
        setSessionHistory((prev) => [
          {
            id: `rep-${Date.now()}`,
            filename,
            format: 'Excel',
            generatedAt: timestamp,
            sizeLabel,
            status: 'Downloaded',
          },
          ...prev,
        ]);
        setGenMessage({
          type: 'success',
          text: `Excel-compatible CSV downloaded (${sizeLabel}): ${filename}`,
        });
      }
    } catch (err) {
      setGenMessage({
        type: 'error',
        text: `Report generation failed: ${err instanceof Error ? err.message : String(err)}`,
      });
    } finally {
      setIsGenerating(false);
    }
  };

  const handleAuditExportPreview = (kind: string) => {
    const isDecisions = kind.toLowerCase().includes('decision');
    const payload = isDecisions
      ? (data?.findings.items ?? []).map((i) => ({
          finding_id: i.finding.finding_id,
          officer_decision: i.finding.officer_decision,
          latest_reviewer: i.latest_reviewer,
          latest_reason: i.latest_reason,
          updated_at_utc: i.updated_at_utc,
        }))
      : {
          validation_run_id: runId,
          demo_mode: isDemo,
          rules_count: totalRules,
          skipped_checks: skippedRules,
          total_findings: totalFindings,
        };
    const filename = isDecisions
      ? `NH-753B_Officer_Decisions_${Date.now()}.json`
      : `NH-753B_Validation_Run_${Date.now()}.json`;
    const bytes = triggerBlobDownload(
      JSON.stringify(payload, null, 2),
      'application/json',
      filename,
    );
    setAuditExportMsg(
      `Exported ${kind} (${Math.max(1, Math.round(bytes / 1024))} KB): ${filename}`,
    );
  };

  return (
    <div className="px-7 py-6 space-y-5">
      {/* Page Header */}
      <div>
        <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
          NH-753B &middot; REPORTS
        </p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white">
          Reports
        </h1>
        <p className="mt-1 text-sm text-zinc-400">
          Generate compliance, findings and audit reports for the DPR.
        </p>
      </div>

      {/* Subtabs */}
      <div className="flex items-center gap-6 border-b border-[#22252A]">
        {(
          [
            { id: 'generate', label: 'Generate Report' },
            { id: 'history', label: 'Report History' },
            { id: 'audit', label: 'Audit Exports' },
          ] as { id: ReportsSubTab; label: string }[]
        ).map((tab) => {
          const active = subTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setSubTab(tab.id)}
              className={`border-b-2 pb-2.5 text-xs font-medium transition-colors ${
                active
                  ? 'border-white text-white'
                  : 'border-transparent text-zinc-400 hover:text-zinc-200'
              }`}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Subtab 1: Generate Report */}
      {subTab === 'generate' && (
        <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
          {/* Left Column: Report Type */}
          <div className="xl:col-span-3">
            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-4">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-medium text-white">Report Type</h2>
                <span className="rounded bg-[#22252A] px-2 py-0.5 text-[11px] font-medium text-zinc-300">
                  {selectedTypes.length} selected
                </span>
              </div>

              <div className="space-y-2">
                {REPORT_TYPES.map((opt) => {
                  const checked = selectedTypes.includes(opt.id);
                  return (
                    <button
                      key={opt.id}
                      type="button"
                      onClick={() => toggleReportType(opt.id)}
                      className={`flex w-full items-start gap-3 rounded-lg border p-3 text-left transition-colors ${
                        checked
                          ? 'border-zinc-600 bg-[#1B1E24]'
                          : 'border-[#22252A] bg-[#0F1114] hover:border-zinc-700'
                      }`}
                    >
                      <span
                        className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded border ${
                          checked
                            ? 'border-white bg-white text-black'
                            : 'border-zinc-600 bg-transparent'
                        }`}
                      >
                        {checked && <Check className="h-3 w-3 stroke-[3]" />}
                      </span>
                      <div className="min-w-0">
                        <div className="text-xs font-medium text-white">
                          {opt.title}
                        </div>
                        <div className="mt-0.5 text-[11px] text-zinc-400">
                          {opt.description}
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Centre Column: Executive Summary & Summary Preview */}
          <div className="space-y-4 xl:col-span-6">
            {/* Executive Summary Card */}
            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-2.5">
                  <FileText className="mt-0.5 h-4 w-4 text-zinc-300" />
                  <div>
                    <h2 className="text-sm font-medium text-white">
                      Executive Summary
                    </h2>
                    <p className="mt-0.5 text-xs text-zinc-400">
                      A consolidated summary of DPR validation, findings and decisions.
                    </p>
                  </div>
                </div>
                <span className="rounded border border-[#22252A] bg-[#0F1114] px-2 py-0.5 text-[10px] font-medium text-zinc-400">
                  {isDemo ? 'Cached Demo' : data ? 'Live Data' : 'Unavailable'}
                </span>
              </div>

              <div className="mt-5 grid grid-cols-2 gap-4 border-t border-[#22252A] pt-4 sm:grid-cols-5">
                <div>
                  <div className="text-lg font-semibold text-white">
                    {data ? `${executedRules} / ${totalRules}` : '—'}
                  </div>
                  <div className="text-[11px] text-zinc-400">Rules Executed</div>
                </div>
                <div>
                  <div className="text-lg font-semibold text-white">
                    {data ? totalFindings : '—'}
                  </div>
                  <div className="text-[11px] text-zinc-400">Total Findings</div>
                </div>
                <div>
                  <div className="text-lg font-semibold text-white">
                    {data ? confirmedFindings : '—'}
                  </div>
                  <div className="text-[11px] text-zinc-400">Confirmed</div>
                </div>
                <div>
                  <div className="text-lg font-semibold text-white">
                    {data ? unverifiedFindings : '—'}
                  </div>
                  <div className="text-[11px] text-zinc-400">Unverified</div>
                </div>
                <div>
                  <div className="text-lg font-semibold text-white">
                    {data ? `${coveragePct}%` : '—'}
                  </div>
                  <div className="text-[11px] text-zinc-400">Validation Coverage</div>
                </div>
              </div>
            </div>

            {/* Summary Preview Card */}
            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-medium text-white">Summary Preview</h2>
                <span className="rounded border border-[#22252A] bg-[#0F1114] px-2.5 py-1 font-mono text-[11px] text-zinc-400">
                  NH-753B_DPR_Preview
                </span>
              </div>

              <div className="divide-y divide-[#22252A] text-xs">
                <div className="flex items-center justify-between py-2.5">
                  <span className="flex items-center gap-2 text-zinc-400">
                    <FolderOpen className="h-3.5 w-3.5 text-zinc-500" />
                    Project
                  </span>
                  <span className="font-medium text-zinc-200">
                    NH-753B — GJ/MH Border to Netrang
                  </span>
                </div>
                <div className="flex items-center justify-between py-2.5">
                  <span className="flex items-center gap-2 text-zinc-400">
                    <Layers className="h-3.5 w-3.5 text-zinc-500" />
                    DPR Version
                  </span>
                  <span className="text-zinc-500">Unavailable (not recorded)</span>
                </div>
                <div className="flex items-center justify-between py-2.5">
                  <span className="flex items-center gap-2 text-zinc-400">
                    <Calendar className="h-3.5 w-3.5 text-zinc-500" />
                    Generated On
                  </span>
                  <span className="text-zinc-500">Preview — not yet generated</span>
                </div>
                <div className="flex items-center justify-between py-2.5">
                  <span className="flex items-center gap-2 text-zinc-400">
                    <FileCheck2 className="h-3.5 w-3.5 text-zinc-500" />
                    Total Documents
                  </span>
                  <span className="font-medium text-zinc-200">
                    {data ? totalDocs : '—'}
                  </span>
                </div>
                <div className="flex items-center justify-between py-2.5">
                  <span className="flex items-center gap-2 text-zinc-400">
                    <AlertTriangle className="h-3.5 w-3.5 text-zinc-500" />
                    Key Findings
                  </span>
                  <span className="font-medium text-zinc-200">
                    {data ? totalFindings : '—'}
                  </span>
                </div>
                <div className="flex items-center justify-between py-2.5">
                  <span className="flex items-center gap-2 text-zinc-400">
                    <Users className="h-3.5 w-3.5 text-zinc-500" />
                    Validation Run
                  </span>
                  <span className="font-mono text-zinc-300">{runId}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Right Column: Generate Report + Download History */}
          <div className="space-y-4 xl:col-span-3">
            {/* Generate Report Card */}
            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-4">
              <h2 className="text-sm font-medium text-white">Generate Report</h2>

              <div className="mt-3">
                <div className="mb-1.5 text-[11px] font-medium text-zinc-400">
                  Format
                </div>
                <div className="grid grid-cols-3 gap-2">
                  {FORMAT_OPTIONS.map((opt) => {
                    const Icon = opt.icon;
                    const active = format === opt.value;
                    return (
                      <button
                        key={opt.value}
                        type="button"
                        onClick={() => setFormat(opt.value)}
                        className={`flex items-center justify-center gap-1.5 rounded-lg border px-2 py-2 text-xs font-medium transition-colors ${
                          active
                            ? 'border-white bg-[#1B1E24] text-white'
                            : 'border-[#22252A] bg-[#0F1114] text-zinc-400 hover:border-zinc-700 hover:text-zinc-200'
                        }`}
                      >
                        <Icon className="h-3.5 w-3.5" />
                        {opt.label}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="mt-4">
                <div className="mb-2 text-[11px] font-medium text-zinc-400">
                  Include Sections
                </div>
                <div className="space-y-2 text-xs">
                  <label className="flex cursor-pointer items-center gap-2.5 text-zinc-200">
                    <input
                      type="checkbox"
                      checked={includeExecutive}
                      onChange={(e) => setIncludeExecutive(e.target.checked)}
                      className="h-3.5 w-3.5 rounded border-zinc-600 bg-[#0F1114] accent-white"
                    />
                    Executive Summary
                  </label>

                  <div>
                    <div className="flex items-center justify-between">
                      <label className="flex cursor-pointer items-center gap-2.5 text-zinc-200">
                        <input
                          type="checkbox"
                          checked={includeSelected}
                          onChange={(e) => setIncludeSelected(e.target.checked)}
                          className="h-3.5 w-3.5 rounded border-zinc-600 bg-[#0F1114] accent-white"
                        />
                        Selected Reports ({selectedTypes.length})
                      </label>
                      <button
                        type="button"
                        onClick={() => setSelectedExpanded((prev) => !prev)}
                        className="text-zinc-400 hover:text-white"
                        aria-label="Toggle selected reports list"
                      >
                        {selectedExpanded ? (
                          <ChevronDown className="h-3.5 w-3.5" />
                        ) : (
                          <ChevronRight className="h-3.5 w-3.5" />
                        )}
                      </button>
                    </div>
                    {selectedExpanded && (
                      <div className="mt-1.5 ml-6 space-y-1 text-[11px] text-zinc-400">
                        {selectedTypes.length === 0 ? (
                          <div>No report types selected</div>
                        ) : (
                          selectedTypes.map((id) => {
                            const found = REPORT_TYPES.find((r) => r.id === id);
                            return <div key={id}>&bull; {found?.title ?? id}</div>;
                          })
                        )}
                      </div>
                    )}
                  </div>

                  <label className="flex cursor-pointer items-center gap-2.5 text-zinc-200">
                    <input
                      type="checkbox"
                      checked={includeDecisions}
                      onChange={(e) => setIncludeDecisions(e.target.checked)}
                      className="h-3.5 w-3.5 rounded border-zinc-600 bg-[#0F1114] accent-white"
                    />
                    Officer Decisions
                  </label>

                  <label className="flex cursor-pointer items-center gap-2.5 text-zinc-200">
                    <input
                      type="checkbox"
                      checked={includeAudit}
                      onChange={(e) => setIncludeAudit(e.target.checked)}
                      className="h-3.5 w-3.5 rounded border-zinc-600 bg-[#0F1114] accent-white"
                    />
                    Audit History
                  </label>
                </div>
              </div>

              {genMessage && (
                <div
                  className={`mt-3 rounded-lg border px-3 py-2 text-[11px] ${
                    genMessage.type === 'error'
                      ? 'border-rose-500/30 bg-rose-500/10 text-rose-300'
                      : 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                  }`}
                >
                  {genMessage.text}
                </div>
              )}

              <button
                type="button"
                onClick={handleGenerate}
                disabled={isGenerating}
                className="mt-4 flex w-full items-center justify-center gap-2 rounded-lg bg-[#E4F222] px-4 py-2 text-xs font-semibold text-black transition-opacity hover:opacity-90 disabled:opacity-50"
              >
                {isGenerating ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    Simulating...
                  </>
                ) : (
                  <>
                    <Download className="h-3.5 w-3.5" />
                    Generate Report
                  </>
                )}
              </button>
            </div>

            {/* Download History Card */}
            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-4">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-medium text-white">Download History</h2>
                <button
                  type="button"
                  onClick={() => setSubTab('history')}
                  className="text-[11px] text-zinc-400 hover:text-white"
                >
                  View all &rarr;
                </button>
              </div>
              {sessionHistory.length === 0 ? (
                <div className="rounded-lg border border-dashed border-[#22252A] bg-[#0F1114] px-3 py-5 text-center">
                  <p className="text-xs font-medium text-zinc-300">
                    No generated reports yet
                  </p>
                  <p className="mt-1 text-[11px] text-zinc-500">
                    Reports generated in this session will appear here.
                  </p>
                </div>
              ) : (
                <div className="space-y-2">
                  {sessionHistory.slice(0, 3).map((rec) => (
                    <div
                      key={rec.id}
                      className="flex items-center justify-between rounded-lg border border-[#22252A] bg-[#0F1114] px-3 py-2 text-xs"
                    >
                      <div className="min-w-0">
                        <div className="truncate font-medium text-zinc-200">
                          {rec.filename}
                        </div>
                        <div className="text-[10px] text-zinc-500">
                          {rec.generatedAt} &middot; {rec.sizeLabel}
                        </div>
                      </div>
                      <span className="rounded bg-[#22252A] px-1.5 py-0.5 text-[10px] text-zinc-300">
                        {rec.format}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Subtab 2: Report History */}
      {subTab === 'history' && (
        <div className="rounded-xl border border-[#22252A] bg-[#14161A] overflow-hidden">
          <div className="border-b border-[#22252A] px-5 py-3.5">
            <h2 className="text-sm font-medium text-white">Report History</h2>
            <p className="mt-0.5 text-xs text-zinc-400">
              Previously generated compliance and audit reports for NH-753B DPR.
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#22252A] bg-[#0F1114] text-[11px] uppercase tracking-wider text-zinc-500">
                <tr>
                  <th className="px-5 py-3 font-medium">Report Name</th>
                  <th className="px-5 py-3 font-medium">Format</th>
                  <th className="px-5 py-3 font-medium">Generated Date</th>
                  <th className="px-5 py-3 font-medium">Generated By</th>
                  <th className="px-5 py-3 font-medium">Status</th>
                  <th className="px-5 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td colSpan={6} className="px-5 py-10 text-center">
                    <p className="text-xs font-medium text-zinc-300">
                      No report history available
                    </p>
                    <p className="mt-1 text-[11px] text-zinc-500">
                      Report generation history will populate here once backend report storage is connected.
                    </p>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Subtab 3: Audit Exports */}
      {subTab === 'audit' && (
        <div className="space-y-4">
          <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5">
            <h2 className="text-sm font-medium text-white">Audit Exports</h2>
            <p className="mt-1 text-xs text-zinc-400">
              Export structured JSON bundles of officer decisions and validation run history for compliance archiving (frontend-only preview).
            </p>
          </div>

          {auditExportMsg && (
            <div className="rounded-lg border border-zinc-700 bg-[#14161A] px-4 py-2.5 text-xs text-zinc-200">
              {auditExportMsg}
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 text-sm font-medium text-white">
                  <Braces className="h-4 w-4 text-zinc-400" />
                  Officer Decision History (JSON)
                </div>
                <p className="mt-1.5 text-xs text-zinc-400">
                  Chronological record of officer review decisions, remarks, and manual corrections.
                </p>
              </div>
              <button
                type="button"
                onClick={() => handleAuditExportPreview('Officer Decision History')}
                className="inline-flex w-fit items-center gap-1.5 rounded-lg border border-[#22252A] bg-[#0F1114] px-3 py-1.5 text-xs font-medium text-zinc-200 hover:border-zinc-600"
              >
                <Download className="h-3.5 w-3.5" />
                Preview JSON Export
              </button>
            </div>

            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-center gap-2 text-sm font-medium text-white">
                  <Braces className="h-4 w-4 text-zinc-400" />
                  Validation Run History (JSON)
                </div>
                <p className="mt-1.5 text-xs text-zinc-400">
                  Persisted validation run metadata, executed rules, skip reasons, and finding counts.
                </p>
              </div>
              <button
                type="button"
                onClick={() => handleAuditExportPreview('Validation Run History')}
                className="inline-flex w-fit items-center gap-1.5 rounded-lg border border-[#22252A] bg-[#0F1114] px-3 py-1.5 text-xs font-medium text-zinc-200 hover:border-zinc-600"
              >
                <Download className="h-3.5 w-3.5" />
                Preview JSON Export
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
