import { useState } from 'react';
import { ChevronLeft, ChevronRight, ListChecks } from 'lucide-react';
import {
  INITIAL_REVIEW_FINDINGS,
  type MockReviewFinding,
  type ReviewDecisionOption,
} from '../data/reviewMockData';
import { EvidencePanel } from '../components/review/EvidencePanel';
import { FindingSummary } from '../components/review/FindingSummary';
import { ExtractedExpectedComparison } from '../components/review/ExtractedExpectedComparison';
import { EngineeringRulePanel } from '../components/review/EngineeringRulePanel';
import { FindingExplanation } from '../components/review/FindingExplanation';
import { ManualCorrectionPanel } from '../components/review/ManualCorrectionPanel';
import { DecisionPanel } from '../components/review/DecisionPanel';
import { AuditHistoryPanel } from '../components/review/AuditHistoryPanel';

export function ReviewWorkbenchPage() {
  const [findings, setFindings] = useState<MockReviewFinding[]>(INITIAL_REVIEW_FINDINGS);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [auditTab, setAuditTab] = useState<'activity' | 'tracking'>('activity');
  const [toastMsg, setToastMsg] = useState<string | null>(null);

  const currentFinding = findings[currentIndex];
  const totalCount = findings.length;

  const showToast = (msg: string) => {
    setToastMsg(msg);
    setTimeout(() => setToastMsg(null), 3000);
  };

  const handlePrev = () => {
    setCurrentIndex((prev) => (prev > 0 ? prev - 1 : prev));
  };

  const handleNext = () => {
    setCurrentIndex((prev) => (prev < totalCount - 1 ? prev + 1 : prev));
  };

  const handleConfirmDecision = (decision: ReviewDecisionOption, remarks: string) => {
    const timestamp = new Date().toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
    });

    setFindings((prev) =>
      prev.map((item, idx) => {
        if (idx !== currentIndex) return item;
        const previousDecision = item.decisionStatus;
        return {
          ...item,
          decisionStatus: decision,
          activity: [
            {
              id: `act-${Date.now()}`,
              event: `Decision: ${decision}${remarks ? ` — ${remarks}` : ''}`,
              actor: 'Review Officer (Mock)',
              timestamp,
            },
            ...item.activity,
          ],
          decisionTracking: [
            {
              id: `dec-${Date.now()}`,
              previousDecision,
              currentDecision: decision,
              reviewer: 'Review Officer (Mock)',
              timestamp,
              remarks,
            },
            ...item.decisionTracking,
          ],
        };
      }),
    );
    showToast(`Recorded "${decision}" for ${currentFinding.id} (mock state).`);
  };

  const handleSaveCorrection = (payload: {
    structureType: string;
    span: string;
    remarks: string;
  }) => {
    const timestamp = new Date().toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
    });

    setFindings((prev) =>
      prev.map((item, idx) => {
        if (idx !== currentIndex) return item;
        return {
          ...item,
          structureType: payload.structureType,
          span: payload.span,
          activity: [
            {
              id: `corr-${Date.now()}`,
              event: `Manual correction saved (Type: ${payload.structureType || '—'}, Span: ${payload.span || '—'})`,
              actor: 'Review Officer (Mock)',
              timestamp,
            },
            ...item.activity,
          ],
        };
      }),
    );
    showToast(`Saved mock correction for ${currentFinding.id}.`);
  };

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
            Decision Tracking ({currentFinding.decisionTracking.length})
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
        {/* Left Column: Evidence */}
        <div className="xl:col-span-4">
          <EvidencePanel finding={currentFinding} onSimulatedOpen={showToast} />
        </div>

        {/* Centre Column: Finding Analysis & Manual Correction */}
        <div className="space-y-4 xl:col-span-5">
          <FindingSummary finding={currentFinding} />
          <ExtractedExpectedComparison rows={currentFinding.comparisonRows} />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <EngineeringRulePanel finding={currentFinding} />
            <FindingExplanation explanation={currentFinding.findingExplanation} />
          </div>
          <ManualCorrectionPanel
            finding={currentFinding}
            onSaveCorrection={handleSaveCorrection}
          />
        </div>

        {/* Right Column: Decision & Audit History */}
        <div className="space-y-4 xl:col-span-3">
          <DecisionPanel
            key={`dec-${currentFinding.id}`}
            findingId={currentFinding.id}
            currentDecision={
              currentFinding.decisionStatus === 'Pending'
                ? null
                : currentFinding.decisionStatus
            }
            onConfirmDecision={handleConfirmDecision}
          />
          <AuditHistoryPanel
            activityLog={currentFinding.activity}
            decisionRecords={currentFinding.decisionTracking}
            activeTab={auditTab}
            onTabChange={setAuditTab}
          />
        </div>
      </div>
    </div>
  );
}
