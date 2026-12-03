import { useCallback, useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, ListChecks } from 'lucide-react';
import {
  fetchFindingAudit,
  fetchFindingEvidence,
  fetchWorkbenchFindings,
  submitFindingReview,
  submitManualCorrection,
  type FindingDetailResponse,
} from '../api/vistaar';
import {
  type MockActivityEntry,
  type MockDecisionRecord,
  type MockReviewFinding,
  type ReviewDecisionOption,
} from '../data/reviewMockData';
import type { MockSeverity } from '../data/findingsMockData';
import { EvidencePanel } from '../components/review/EvidencePanel';
import { FindingSummary } from '../components/review/FindingSummary';
import { ExtractedExpectedComparison } from '../components/review/ExtractedExpectedComparison';
import { EngineeringRulePanel } from '../components/review/EngineeringRulePanel';
import { FindingExplanation } from '../components/review/FindingExplanation';
import { ManualCorrectionPanel } from '../components/review/ManualCorrectionPanel';
import { DecisionPanel } from '../components/review/DecisionPanel';
import { AuditHistoryPanel } from '../components/review/AuditHistoryPanel';

function mapSeverity(sev: string): MockSeverity {
  const s = sev.toLowerCase();
  if (s === 'critical') return 'Critical';
  if (s === 'high' || s === 'medium') return 'Major';
  if (s === 'low') return 'Minor';
  return 'Advisory';
}

function mapOfficerDecision(dec: string): ReviewDecisionOption | 'Pending' {
  const d = dec.toLowerCase();
  if (d === 'accepted' || d === 'accept') return 'Accept';
  if (d === 'rejected' || d === 'reject') return 'Reject';
  if (d === 'under_investigation' || d === 'investigate') return 'Investigate';
  return 'Pending';
}

function mapDetailToReviewFinding(item: FindingDetailResponse): MockReviewFinding {
  const f = item.finding;
  const primaryRef = f.source_documents[0];
  return {
    id: f.finding_id,
    title: f.rule_id,
    description: f.explanation,
    severity: mapSeverity(f.severity),
    checkCategory: f.rule_id.slice(0, 2).toUpperCase(),
    decisionStatus: mapOfficerDecision(f.officer_decision),
    sourceDocument: primaryRef?.file_name ?? 'Unavailable',
    referencedPage: 1,
    totalPages: 1,
    mockDocumentExcerpt: f.source_documents.map(
      (s) => `${s.file_name} (${s.reference || 'No reference'})`,
    ),
    comparisonRows: [],
    ruleCode: f.rule_id,
    ruleReference: `Version ${f.rule_version}`,
    ruleClause: '—',
    ruleExplanation: f.explanation,
    findingExplanation: f.explanation,
    structureType: '',
    span: '',
    activity: [],
    decisionTracking: item.latest_reviewer
      ? [
          {
            id: `latest-${f.finding_id}`,
            previousDecision: 'Pending',
            currentDecision: mapOfficerDecision(f.officer_decision),
            reviewer: item.latest_reviewer,
            timestamp: item.updated_at_utc ?? '—',
            remarks: item.latest_reason ?? '',
          },
        ]
      : [],
  };
}

export function ReviewWorkbenchPage() {
  const [findings, setFindings] = useState<MockReviewFinding[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [auditTab, setAuditTab] = useState<'activity' | 'tracking'>('activity');
  const [toastMsg, setToastMsg] = useState<string | null>(null);
  const [evidenceExcerpt, setEvidenceExcerpt] = useState<string[] | null>(null);
  const [auditEntries, setAuditEntries] = useState<MockActivityEntry[]>([]);

  const showToast = (msg: string) => {
    setToastMsg(msg);
    setTimeout(() => setToastMsg(null), 3500);
  };

  const loadFindings = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchWorkbenchFindings(200);
      setFindings((res.items ?? []).map(mapDetailToReviewFinding));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load workbench findings');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadFindings();
  }, [loadFindings]);

  const currentFinding = findings[currentIndex] ?? null;
  const totalCount = findings.length;

  useEffect(() => {
    if (!currentFinding) return;
    let cancelled = false;
    fetchFindingEvidence(currentFinding.id)
      .then((ev) => {
        if (cancelled) return;
        const lines: string[] = [];
        if (Array.isArray(ev.source_documents)) {
          for (const s of ev.source_documents) {
            lines.push(`${s.file_name} — ${s.reference}`);
          }
        }
        setEvidenceExcerpt(lines.length > 0 ? lines : null);
      })
      .catch(() => {
        if (!cancelled) setEvidenceExcerpt(null);
      });

    fetchFindingAudit(currentFinding.id)
      .then((entries) => {
        if (cancelled) return;
        setAuditEntries(
          entries.map((e, idx) => ({
            id: String(e.audit_id ?? idx),
            event: `${String(e.action ?? 'event')}${e.reason ? ` — ${String(e.reason)}` : ''}`,
            actor: String(e.actor ?? 'Officer'),
            timestamp: String(e.timestamp_utc ?? '—'),
          })),
        );
      })
      .catch(() => {
        if (!cancelled) setAuditEntries([]);
      });

    return () => {
      cancelled = true;
    };
  }, [currentFinding?.id]);

  const handlePrev = () => {
    setCurrentIndex((prev) => (prev > 0 ? prev - 1 : prev));
  };

  const handleNext = () => {
    setCurrentIndex((prev) => (prev < totalCount - 1 ? prev + 1 : prev));
  };

  const handleConfirmDecision = async (decision: ReviewDecisionOption, remarks: string) => {
    if (!currentFinding) return;
    const decisionMap: Record<ReviewDecisionOption, 'accepted' | 'rejected' | 'investigating'> = {
      Accept: 'accepted',
      Reject: 'rejected',
      Investigate: 'investigating',
    };
    try {
      const updated = await submitFindingReview(currentFinding.id, {
        decision: decisionMap[decision],
        reviewer: 'Review Officer',
        reason: remarks,
      });
      const mapped = mapDetailToReviewFinding(updated);
      setFindings((prev) => prev.map((item, idx) => (idx === currentIndex ? mapped : item)));
      showToast(`Persisted "${decision}" for ${currentFinding.id} to SQLite.`);
    } catch (err) {
      showToast(`Review failed: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  const handleSaveCorrection = async (payload: {
    structureType: string;
    span: string;
    remarks: string;
  }) => {
    if (!currentFinding) return;
    try {
      await submitManualCorrection(currentFinding.id, {
        field_name: 'structure_type_and_span',
        original_value: `${currentFinding.structureType} ${currentFinding.span}`.trim() || '—',
        corrected_value: `${payload.structureType} (${payload.span})`,
        reason: payload.remarks || 'Manual officer correction',
        reviewer: 'Review Officer',
        revalidate: true,
      });
      showToast(`Saved manual correction for ${currentFinding.id} to backend.`);
    } catch (err) {
      showToast(`Correction failed: ${err instanceof Error ? err.message : String(err)}`);
    }
  };

  if (loading) {
    return (
      <div className="px-7 py-6 space-y-4 animate-pulse">
        <div className="h-16 rounded-xl bg-[#111317] border border-white/[0.08]" />
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-5">
          <div className="xl:col-span-4 h-96 rounded-xl bg-[#111317] border border-white/[0.08]" />
          <div className="xl:col-span-5 h-96 rounded-xl bg-[#111317] border border-white/[0.08]" />
          <div className="xl:col-span-3 h-96 rounded-xl bg-[#111317] border border-white/[0.08]" />
        </div>
      </div>
    );
  }

  if (error || !currentFinding) {
    return (
      <div className="px-7 py-6">
        <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-6 text-center space-y-3">
          <p className="text-sm text-zinc-200">
            {error ? `Failed to load Review Workbench: ${error}` : 'No findings available for review.'}
          </p>
          <button
            type="button"
            onClick={() => void loadFindings()}
            className="rounded-lg bg-[#E4F222] px-4 py-2 text-xs font-semibold text-black"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  const findingWithEvidence: MockReviewFinding = {
    ...currentFinding,
    mockDocumentExcerpt: evidenceExcerpt ?? currentFinding.mockDocumentExcerpt,
  };
  const decisionRecords: MockDecisionRecord[] = currentFinding.decisionTracking;

  return (
    <div className="px-7 py-6 space-y-5">
      {/* Page Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
            NH-753B &middot; REVIEW WORKBENCH
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white">
            Review Workbench
          </h1>
          <p className="mt-1 text-sm text-zinc-400">
            Inspect evidence, compare extracted values against engineering rules, and record officer decisions.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handlePrev}
            disabled={currentIndex === 0}
            className="inline-flex items-center gap-1 rounded-lg border border-[#22252A] bg-[#14161A] px-3 py-1.5 text-xs font-medium text-zinc-200 transition-colors hover:border-zinc-600 disabled:opacity-40"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            Previous
          </button>

          <span className="rounded-lg border border-[#22252A] bg-[#0F1114] px-3 py-1.5 text-xs font-medium text-zinc-300">
            Finding {currentIndex + 1} of {totalCount}
          </span>

          <button
            type="button"
            onClick={handleNext}
            disabled={currentIndex === totalCount - 1}
            className="inline-flex items-center gap-1 rounded-lg border border-[#22252A] bg-[#14161A] px-3 py-1.5 text-xs font-medium text-zinc-200 transition-colors hover:border-zinc-600 disabled:opacity-40"
          >
            Next
            <ChevronRight className="h-3.5 w-3.5" />
          </button>

          <button
            type="button"
            onClick={() => setAuditTab('tracking')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#22252A] bg-[#14161A] px-3 py-1.5 text-xs font-medium text-zinc-200 transition-colors hover:border-zinc-600"
          >
            <ListChecks className="h-3.5 w-3.5 text-[#E4F222]" />
            Decision Tracking ({decisionRecords.length})
          </button>
        </div>
      </div>

      {toastMsg && (
        <div className="rounded-lg border border-[#E4F222]/30 bg-[#E4F222]/10 px-3 py-2 text-xs text-[#E4F222]">
          {toastMsg}
        </div>
      )}

      {/* 3-Column Workbench Layout */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <div className="xl:col-span-4">
          <EvidencePanel finding={findingWithEvidence} onSimulatedOpen={showToast} />
        </div>

        <div className="space-y-4 xl:col-span-5">
          <FindingSummary finding={currentFinding} />
          <ExtractedExpectedComparison rows={currentFinding.comparisonRows} />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <EngineeringRulePanel finding={currentFinding} />
            <FindingExplanation explanation={currentFinding.findingExplanation} />
          </div>
          <ManualCorrectionPanel
            finding={currentFinding}
            onSaveCorrection={(p) => void handleSaveCorrection(p)}
          />
        </div>

        <div className="space-y-4 xl:col-span-3">
          <DecisionPanel
            key={`dec-${currentFinding.id}`}
            findingId={currentFinding.id}
            currentDecision={
              currentFinding.decisionStatus === 'Pending'
                ? null
                : currentFinding.decisionStatus
            }
            onConfirmDecision={(d, r) => void handleConfirmDecision(d, r)}
          />
          <AuditHistoryPanel
            activityLog={auditEntries}
            decisionRecords={decisionRecords}
            activeTab={auditTab}
            onTabChange={setAuditTab}
          />
        </div>
      </div>
    </div>
  );
}
