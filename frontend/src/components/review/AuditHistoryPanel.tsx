import { useState } from 'react';
import { Clock, CheckSquare } from 'lucide-react';
import type { MockActivityEntry, MockDecisionRecord } from '../../data/reviewMockData';

interface AuditHistoryPanelProps {
  activityLog: MockActivityEntry[];
  decisionRecords: MockDecisionRecord[];
  activeTab?: 'activity' | 'tracking';
  onTabChange?: (tab: 'activity' | 'tracking') => void;
}

export function AuditHistoryPanel({
  activityLog,
  decisionRecords,
  activeTab: controlledTab,
  onTabChange,
}: AuditHistoryPanelProps) {
  const [internalTab, setInternalTab] = useState<'activity' | 'tracking'>('activity');
  const activeTab = controlledTab ?? internalTab;

  const setTab = (tab: 'activity' | 'tracking') => {
    if (onTabChange) onTabChange(tab);
    else setInternalTab(tab);
  };

  return (
    <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-4">
      <div className="mb-3 flex items-center gap-1 border-b border-[#22252A] pb-2">
        <button
          type="button"
          onClick={() => setTab('activity')}
          className={`flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
            activeTab === 'activity'
              ? 'bg-[#22252A] text-white'
              : 'text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <Clock className="h-3.5 w-3.5" />
          Activity ({activityLog.length})
        </button>
        <button
          type="button"
          onClick={() => setTab('tracking')}
          className={`flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
            activeTab === 'tracking'
              ? 'bg-[#22252A] text-white'
              : 'text-zinc-400 hover:text-zinc-200'
          }`}
        >
          <CheckSquare className="h-3.5 w-3.5" />
          Decision Tracking ({decisionRecords.length})
        </button>
      </div>

      {activeTab === 'activity' ? (
        <div className="max-h-64 space-y-2.5 overflow-y-auto pr-1">
          {activityLog.length === 0 ? (
            <p className="py-4 text-center text-xs text-zinc-500">
              No activity recorded for this finding yet.
            </p>
          ) : (
            activityLog.map((entry) => (
              <div
                key={entry.id}
                className="rounded-lg border border-[#22252A] bg-[#0F1114] p-2.5"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-medium text-zinc-200">
                    {entry.event}
                  </span>
                  <span className="text-[10px] text-zinc-500">{entry.timestamp}</span>
                </div>
                <p className="mt-1 text-[10px] text-zinc-500">By {entry.actor}</p>
              </div>
            ))
          )}
        </div>
      ) : (
        <div className="max-h-64 space-y-2 overflow-y-auto pr-1">
          {decisionRecords.length === 0 ? (
            <p className="py-4 text-center text-xs text-zinc-500">
              No decisions recorded in this session yet.
            </p>
          ) : (
            decisionRecords.map((rec) => (
              <div
                key={rec.id}
                className="rounded-lg border border-[#22252A] bg-[#0F1114] p-2.5"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium text-zinc-300">
                    {rec.previousDecision} &rarr; {rec.currentDecision}
                  </span>
                  <span className="text-[10px] text-zinc-500">{rec.timestamp}</span>
                </div>
                {rec.remarks && (
                  <p className="mt-1 text-[11px] text-zinc-400">{rec.remarks}</p>
                )}
                <p className="mt-1 text-[10px] text-zinc-500">By {rec.reviewer}</p>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
