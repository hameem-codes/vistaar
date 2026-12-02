import { useState } from 'react';
import { CheckCircle2, AlertCircle, Search } from 'lucide-react';
import type { ReviewDecisionOption } from '../../data/reviewMockData';

interface DecisionPanelProps {
  findingId: string;
  currentDecision?: ReviewDecisionOption | null;
  onConfirmDecision: (decision: ReviewDecisionOption, remarks: string) => void;
}

const DECISION_OPTIONS: {
  value: ReviewDecisionOption;
  label: string;
  description: string;
  icon: typeof CheckCircle2;
  activeBorder: string;
  activeText: string;
}[] = [
  {
    value: 'Accept',
    label: 'Accept',
    description: 'Confirm finding as valid',
    icon: CheckCircle2,
    activeBorder: 'border-emerald-500/40 bg-emerald-500/10',
    activeText: 'text-emerald-300',
  },
  {
    value: 'Reject',
    label: 'Reject',
    description: 'Mark as false positive',
    icon: AlertCircle,
    activeBorder: 'border-rose-500/40 bg-rose-500/10',
    activeText: 'text-rose-300',
  },
  {
    value: 'Investigate',
    label: 'Investigate',
    description: 'Flag for deeper review',
    icon: Search,
    activeBorder: 'border-amber-500/40 bg-amber-500/10',
    activeText: 'text-amber-300',
  },
];

const MAX_REMARKS_LENGTH = 500;

export function DecisionPanel({
  findingId,
  currentDecision,
  onConfirmDecision,
}: DecisionPanelProps) {
  const [selectedDecision, setSelectedDecision] = useState<ReviewDecisionOption | null>(
    currentDecision ?? null,
  );
  const [remarks, setRemarks] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = () => {
    if (isSubmitting) return;
    if (!selectedDecision) {
      setError('Select a decision option (Accept, Reject, or Investigate).');
      return;
    }
    const trimmed = remarks.trim();
    if ((selectedDecision === 'Reject' || selectedDecision === 'Investigate') && !trimmed) {
      setError(`Officer remarks are required when selecting "${selectedDecision}".`);
      return;
    }

    setError(null);
    setIsSubmitting(true);
    onConfirmDecision(selectedDecision, trimmed);
    setRemarks('');
    setIsSubmitting(false);
  };

  return (
    <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-4">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-medium text-white">Decision Panel</h3>
        <span className="font-mono text-xs text-zinc-500">{findingId}</span>
      </div>

      <div className="space-y-2">
        {DECISION_OPTIONS.map((opt) => {
          const Icon = opt.icon;
          const isSelected = selectedDecision === opt.value;
          return (
            <button
              key={opt.value}
              type="button"
              onClick={() => {
                setSelectedDecision(opt.value);
                if (error) setError(null);
              }}
              className={`flex w-full items-center gap-3 rounded-lg border px-3 py-2.5 text-left transition-colors ${
                isSelected
                  ? opt.activeBorder
                  : 'border-[#22252A] bg-[#0F1114] hover:border-zinc-700'
              }`}
            >
              <span
                className={`flex h-4 w-4 shrink-0 items-center justify-center rounded-full border ${
                  isSelected ? 'border-[#E4F222]' : 'border-zinc-600'
                }`}
              >
                {isSelected && <span className="h-2 w-2 rounded-full bg-[#E4F222]" />}
              </span>
              <Icon
                className={`h-4 w-4 shrink-0 ${
                  isSelected ? opt.activeText : 'text-zinc-400'
                }`}
              />
              <div className="min-w-0 flex-1">
                <div
                  className={`text-xs font-medium ${
                    isSelected ? opt.activeText : 'text-zinc-200'
                  }`}
                >
                  {opt.label}
                </div>
                <div className="text-[11px] text-zinc-500">{opt.description}</div>
              </div>
            </button>
          );
        })}
      </div>

      <div className="mt-4">
        <div className="mb-1.5 flex items-center justify-between">
          <label
            htmlFor={`remarks-${findingId}`}
            className="text-xs font-medium text-zinc-300"
          >
            Officer Remarks
            {(selectedDecision === 'Reject' || selectedDecision === 'Investigate') && (
              <span className="ml-1 text-rose-400">*</span>
            )}
          </label>
          <span className="text-[11px] text-zinc-500">
            {remarks.length}/{MAX_REMARKS_LENGTH}
          </span>
        </div>
        <textarea
          id={`remarks-${findingId}`}
          rows={3}
          maxLength={MAX_REMARKS_LENGTH}
          value={remarks}
          onChange={(e) => {
            setRemarks(e.target.value);
            if (error) setError(null);
          }}
          placeholder="Add technical justification or review notes (local mock state)..."
          className="w-full resize-none rounded-lg border border-[#22252A] bg-[#0B0D10] px-3 py-2 text-xs text-zinc-200 placeholder-zinc-600 focus:border-zinc-600 focus:outline-none"
        />
      </div>

      {error && (
        <p className="mt-2 text-xs text-rose-400" role="alert">
          {error}
        </p>
      )}

      <button
        type="button"
        onClick={handleSubmit}
        disabled={!selectedDecision || isSubmitting}
        className="mt-3 w-full rounded-lg bg-[#E4F222] px-4 py-2 text-xs font-semibold text-black transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40"
      >
        Confirm Decision
      </button>

      <p className="mt-2 text-center text-[11px] text-zinc-500">
        Mock session state only — not persisted to backend.
      </p>
    </div>
  );
}
