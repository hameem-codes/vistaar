import { useMemo, useState } from 'react';
import {
  CheckCircle2,
  SlidersHorizontal,
  FileText,
  Users,
  Monitor,
  Activity,
  Info,
  ChevronDown,
  ChevronRight,
  RotateCcw,
} from 'lucide-react';

type SettingsSubTab = 'general' | 'validation' | 'roles' | 'system';
type SessionRole = 'Officer' | 'Reviewer';

interface SettingsState {
  projectName: string;
  projectId: string;
  corridor: string;
  dprVersion: string;
  projectDescription: string;
  ruleSet: string;
  standards: string[];
  completenessThreshold: number;
  confidenceThreshold: number;
  ambiguousHandling: 'Flag for Review' | 'Auto-Skip' | 'Require Evidence';
  lowConfidenceHandling: 'Flag as Advisory' | 'Exclude from Summary' | 'Manual Verification';
  requireEvidenceForReject: boolean;
  severityMapping: {
    critical: string;
    major: string;
    minor: string;
  };
  sessionRole: SessionRole;
  demoMode: boolean;
}

const INITIAL_SETTINGS: SettingsState = {
  projectName: 'NH-753B DPR',
  projectId: 'NH-753B',
  corridor: 'GJ/MH Border – Netrang',
  dprVersion: 'Unavailable',
  projectDescription: 'DPR intelligence and validation for the NH-753B project.',
  ruleSet: 'NHAI DPR (Default)',
  standards: ['IRC:SP:73', 'IRC:SP:84'],
  completenessThreshold: 80,
  confidenceThreshold: 75,
  ambiguousHandling: 'Flag for Review',
  lowConfidenceHandling: 'Flag as Advisory',
  requireEvidenceForReject: true,
  severityMapping: {
    critical: 'Blocking',
    major: 'Requires Justification',
    minor: 'Advisory',
  },
  sessionRole: 'Officer',
  demoMode: true,
};

export function SettingsPage() {
  const [subTab, setSubTab] = useState<SettingsSubTab>('general');
  const [savedState, setSavedState] = useState<SettingsState>(INITIAL_SETTINGS);
  const [draft, setDraft] = useState<SettingsState>(INITIAL_SETTINGS);
  const [advancedOpen, setAdvancedOpen] = useState(false);
  const [saveFeedback, setSaveFeedback] = useState<{
    type: 'success' | 'error';
    text: string;
  } | null>(null);

  const hasUnsavedChanges = useMemo(
    () => JSON.stringify(draft) !== JSON.stringify(savedState),
    [draft, savedState],
  );

  const handleSave = () => {
    if (!draft.projectName.trim()) {
      setSaveFeedback({
        type: 'error',
        text: 'Project Name cannot be empty.',
      });
      return;
    }
    if (draft.completenessThreshold < 0 || draft.completenessThreshold > 100) {
      setSaveFeedback({
        type: 'error',
        text: 'Completeness Threshold must be between 0% and 100%.',
      });
      return;
    }

    setSavedState(draft);
    setSaveFeedback({
      type: 'success',
      text: 'Settings saved to local frontend session state (not persisted to backend).',
    });
  };

  const handleReset = () => {
    setDraft(savedState);
    setSaveFeedback(null);
  };

  return (
    <div className="px-7 py-6 space-y-5">
      {/* Page Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-wider text-zinc-500">
            NH-753B &middot; SETTINGS
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white">
            Settings
          </h1>
          <p className="mt-1 text-sm text-zinc-400">
            Manage project information, system configuration and access.
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          {hasUnsavedChanges && (
            <>
              <span className="rounded border border-amber-500/30 bg-amber-500/10 px-2.5 py-1 text-[11px] font-medium text-amber-300">
                Unsaved changes
              </span>
              <button
                type="button"
                onClick={handleReset}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#22252A] bg-[#14161A] px-3 py-2 text-xs font-medium text-zinc-300 hover:border-zinc-600"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Reset
              </button>
            </>
          )}
          <button
            type="button"
            onClick={handleSave}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#E4F222] px-4 py-2 text-xs font-semibold text-black transition-opacity hover:opacity-90"
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            Save Changes
          </button>
        </div>
      </div>

      {saveFeedback && (
        <div
          className={`rounded-lg border px-4 py-2.5 text-xs ${
            saveFeedback.type === 'error'
              ? 'border-rose-500/30 bg-rose-500/10 text-rose-300'
              : 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
          }`}
        >
          {saveFeedback.text}
        </div>
      )}

      {/* Internal Subtabs */}
      <div className="flex items-center gap-6 border-b border-[#22252A]">
        {(
          [
            { id: 'general', label: 'General' },
            { id: 'validation', label: 'Validation' },
            { id: 'roles', label: 'Access & Roles' },
            { id: 'system', label: 'System' },
          ] as { id: SettingsSubTab; label: string }[]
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

      {/* GENERAL TAB */}
      {subTab === 'general' && (
        <div className="space-y-5">
          {/* Row 1: 2 Columns */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
            {/* Project Information */}
            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5 lg:col-span-7">
              <div className="mb-4 flex items-start gap-2.5">
                <FileText className="mt-0.5 h-4 w-4 text-zinc-400" />
                <div>
                  <h2 className="text-sm font-medium text-white">
                    Project Information
                  </h2>
                  <p className="mt-0.5 text-xs text-zinc-400">
                    Core details for the current DPR project.
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div>
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    Project Name
                  </label>
                  <input
                    type="text"
                    value={draft.projectName}
                    onChange={(e) => {
                      setSaveFeedback(null);
                      setDraft({ ...draft, projectName: e.target.value });
                    }}
                    className="h-9 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-3 text-xs text-zinc-200 focus:border-zinc-600 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    Project ID
                  </label>
                  <input
                    type="text"
                    value={draft.projectId}
                    readOnly
                    className="h-9 w-full cursor-not-allowed rounded-lg border border-[#22252A] bg-[#0F1114] px-3 text-xs text-zinc-500 focus:outline-none"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    Corridor / Stretch
                  </label>
                  <input
                    type="text"
                    value={draft.corridor}
                    onChange={(e) => {
                      setSaveFeedback(null);
                      setDraft({ ...draft, corridor: e.target.value });
                    }}
                    className="h-9 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-3 text-xs text-zinc-200 focus:border-zinc-600 focus:outline-none"
                  />
                </div>
              </div>

              <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div>
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    DPR Version
                  </label>
                  <input
                    type="text"
                    value={draft.dprVersion}
                    onChange={(e) => {
                      setSaveFeedback(null);
                      setDraft({ ...draft, dprVersion: e.target.value });
                    }}
                    className="h-9 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-3 text-xs text-zinc-200 focus:border-zinc-600 focus:outline-none"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="mb-1 block text-[11px] text-zinc-400">
                    Project Description
                  </label>
                  <textarea
                    rows={2}
                    value={draft.projectDescription}
                    onChange={(e) => {
                      setSaveFeedback(null);
                      setDraft({ ...draft, projectDescription: e.target.value });
                    }}
                    className="w-full resize-none rounded-lg border border-[#22252A] bg-[#0B0D10] px-3 py-2 text-xs text-zinc-200 focus:border-zinc-600 focus:outline-none"
                  />
                </div>
              </div>
            </div>

            {/* Validation Configuration */}
            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5 lg:col-span-5">
              <div className="mb-4 flex items-start gap-2.5">
                <SlidersHorizontal className="mt-0.5 h-4 w-4 text-zinc-400" />
                <div>
                  <h2 className="text-sm font-medium text-white">
                    Validation Configuration
                  </h2>
                  <p className="mt-0.5 text-xs text-zinc-400">
                    Configure rule sets, thresholds and applicable standards.
                  </p>
                </div>
              </div>

              <div className="space-y-3 text-xs">
                <div className="grid grid-cols-3 items-center gap-2">
                  <span className="text-zinc-400">Rule Set</span>
                  <select
                    value={draft.ruleSet}
                    onChange={(e) => setDraft({ ...draft, ruleSet: e.target.value })}
                    className="col-span-2 h-9 rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 text-xs text-zinc-200 focus:border-zinc-600 focus:outline-none"
                  >
                    <option value="NHAI DPR (Default)">NHAI DPR (Default)</option>
                  </select>
                </div>

                <div className="grid grid-cols-3 items-center gap-2">
                  <span className="text-zinc-400">Standards</span>
                  <div className="col-span-2 flex flex-wrap gap-1.5 rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 py-1.5">
                    {draft.standards.map((std) => (
                      <span
                        key={std}
                        className="rounded border border-[#22252A] bg-[#14161A] px-2 py-0.5 text-[11px] text-zinc-200"
                      >
                        {std}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="grid grid-cols-3 items-center gap-2">
                  <span className="text-zinc-400">Completeness Threshold</span>
                  <div className="col-span-2 flex items-center rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5">
                    <input
                      type="number"
                      min={0}
                      max={100}
                      value={draft.completenessThreshold}
                      onChange={(e) =>
                        setDraft({
                          ...draft,
                          completenessThreshold: Number(e.target.value),
                        })
                      }
                      className="h-9 w-full bg-transparent text-xs text-zinc-200 focus:outline-none"
                    />
                    <span className="text-zinc-500">%</span>
                  </div>
                </div>

                <div className="border-t border-[#22252A] pt-2.5">
                  <button
                    type="button"
                    onClick={() => setAdvancedOpen((prev) => !prev)}
                    className="flex w-full items-center justify-between text-xs font-medium text-zinc-300 hover:text-white"
                  >
                    <span>Advanced Configuration</span>
                    {advancedOpen ? (
                      <ChevronDown className="h-3.5 w-3.5" />
                    ) : (
                      <ChevronRight className="h-3.5 w-3.5" />
                    )}
                  </button>

                  {advancedOpen && (
                    <div className="mt-3 space-y-2.5 rounded-lg border border-[#22252A] bg-[#0F1114] p-3 text-[11px]">
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-zinc-400">Confidence Threshold</span>
                        <span className="font-mono text-zinc-200">
                          {draft.confidenceThreshold}%
                        </span>
                      </div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-zinc-400">Ambiguous Match</span>
                        <span className="text-zinc-200">{draft.ambiguousHandling}</span>
                      </div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-zinc-400">Low-Confidence Extraction</span>
                        <span className="text-zinc-200">{draft.lowConfidenceHandling}</span>
                      </div>
                      <label className="flex cursor-pointer items-center justify-between gap-2 pt-1">
                        <span className="text-zinc-400">Require Evidence on Reject</span>
                        <input
                          type="checkbox"
                          checked={draft.requireEvidenceForReject}
                          onChange={(e) =>
                            setDraft({
                              ...draft,
                              requireEvidenceForReject: e.target.checked,
                            })
                          }
                          className="h-3.5 w-3.5 accent-white"
                        />
                      </label>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* Row 2: 3 Columns */}
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
            {/* Officer / Reviewer Role */}
            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5">
              <div className="mb-3 flex items-start gap-2.5">
                <Users className="mt-0.5 h-4 w-4 text-zinc-400" />
                <div>
                  <h2 className="text-sm font-medium text-white">
                    Officer / Reviewer Role
                  </h2>
                  <p className="mt-0.5 text-xs text-zinc-400">
                    Select the role for this session (frontend preview only).
                  </p>
                </div>
              </div>

              <div className="space-y-2.5">
                {(
                  [
                    {
                      role: 'Officer' as SessionRole,
                      desc: 'Review findings, take decisions and add remarks.',
                    },
                    {
                      role: 'Reviewer' as SessionRole,
                      desc: 'Verify extractions, validate checks and flag issues.',
                    },
                  ]
                ).map((item) => {
                  const selected = draft.sessionRole === item.role;
                  return (
                    <button
                      key={item.role}
                      type="button"
                      onClick={() => setDraft({ ...draft, sessionRole: item.role })}
                      className={`flex w-full items-start gap-3 rounded-lg border p-3 text-left transition-colors ${
                        selected
                          ? 'border-zinc-500 bg-[#1B1E24]'
                          : 'border-[#22252A] bg-[#0F1114] hover:border-zinc-700'
                      }`}
                    >
                      <span
                        className={`mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-full border ${
                          selected ? 'border-white' : 'border-zinc-600'
                        }`}
                      >
                        {selected && <span className="h-2 w-2 rounded-full bg-white" />}
                      </span>
                      <div>
                        <div className="text-xs font-medium text-white">
                          {item.role}
                        </div>
                        <div className="mt-0.5 text-[11px] text-zinc-400">
                          {item.desc}
                        </div>
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>

            {/* Demo Mode + System Health */}
            <div className="space-y-4">
              <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-4">
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-start gap-2.5">
                    <Monitor className="mt-0.5 h-4 w-4 text-zinc-400" />
                    <div>
                      <h2 className="text-sm font-medium text-white">Demo Mode</h2>
                      <p className="mt-0.5 text-xs text-zinc-400">
                        Use sample data to explore the workbench.
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={draft.demoMode}
                    onClick={() => setDraft({ ...draft, demoMode: !draft.demoMode })}
                    className={`relative inline-flex h-5 w-9 shrink-0 cursor-pointer items-center rounded-full border transition-colors ${
                      draft.demoMode
                        ? 'border-zinc-400 bg-zinc-200'
                        : 'border-[#22252A] bg-[#0B0D10]'
                    }`}
                  >
                    <span
                      className={`inline-block h-3.5 w-3.5 transform rounded-full transition-transform ${
                        draft.demoMode
                          ? 'translate-x-4 bg-black'
                          : 'translate-x-1 bg-zinc-500'
                      }`}
                    />
                  </button>
                </div>
              </div>

              <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-4">
                <div className="mb-3 flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Activity className="h-4 w-4 text-zinc-400" />
                    <h2 className="text-sm font-medium text-white">System Health</h2>
                  </div>
                  <span className="rounded border border-[#22252A] bg-[#0F1114] px-2 py-0.5 text-[10px] text-zinc-400">
                    Frontend Only
                  </span>
                </div>

                <div className="divide-y divide-[#22252A] text-xs">
                  {['API Service', 'Extraction Service', 'Validation Service'].map(
                    (svc) => (
                      <div
                        key={svc}
                        className="flex items-center justify-between py-2"
                      >
                        <span className="text-zinc-300">{svc}</span>
                        <span className="flex items-center gap-1.5 text-[11px] text-zinc-500">
                          <span className="h-1.5 w-1.5 rounded-full bg-zinc-500" />
                          Not connected
                        </span>
                      </div>
                    ),
                  )}
                </div>
              </div>
            </div>

            {/* Application Information */}
            <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5">
              <div className="mb-3 flex items-start gap-2.5">
                <Info className="mt-0.5 h-4 w-4 text-zinc-400" />
                <div>
                  <h2 className="text-sm font-medium text-white">
                    Application Information
                  </h2>
                  <p className="mt-0.5 text-xs text-zinc-400">
                    Frontend build and environment details.
                  </p>
                </div>
              </div>

              <div className="divide-y divide-[#22252A] text-xs">
                <div className="flex items-center justify-between py-2.5">
                  <span className="text-zinc-400">Application</span>
                  <span className="font-medium text-zinc-200">Vistaar</span>
                </div>
                <div className="flex items-center justify-between py-2.5">
                  <span className="text-zinc-400">Version</span>
                  <span className="font-mono text-zinc-200">0.1.0</span>
                </div>
                <div className="flex items-center justify-between py-2.5">
                  <span className="text-zinc-400">Build</span>
                  <span className="font-mono text-zinc-400">Local Vite Build</span>
                </div>
                <div className="flex items-center justify-between py-2.5">
                  <span className="text-zinc-400">Environment</span>
                  <span className="text-zinc-300">Development (Frontend)</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* VALIDATION TAB */}
      {subTab === 'validation' && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5 space-y-4">
            <h2 className="text-sm font-medium text-white">
              Rule Set & Thresholds
            </h2>
            <div className="space-y-3 text-xs">
              <div>
                <label className="mb-1 block text-[11px] text-zinc-400">
                  Default Rule Set
                </label>
                <input
                  type="text"
                  value={draft.ruleSet}
                  readOnly
                  className="h-9 w-full rounded-lg border border-[#22252A] bg-[#0F1114] px-3 text-xs text-zinc-400"
                />
              </div>
              <div>
                <label className="mb-1 block text-[11px] text-zinc-400">
                  Completeness Threshold ({draft.completenessThreshold}%)
                </label>
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={draft.completenessThreshold}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      completenessThreshold: Number(e.target.value),
                    })
                  }
                  className="w-full accent-white"
                />
              </div>
              <div>
                <label className="mb-1 block text-[11px] text-zinc-400">
                  Confidence Threshold ({draft.confidenceThreshold}%)
                </label>
                <input
                  type="range"
                  min={0}
                  max={100}
                  value={draft.confidenceThreshold}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      confidenceThreshold: Number(e.target.value),
                    })
                  }
                  className="w-full accent-white"
                />
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5 space-y-4">
            <h2 className="text-sm font-medium text-white">
              Matching & Extraction Handling
            </h2>
            <div className="space-y-3 text-xs">
              <div>
                <label className="mb-1 block text-[11px] text-zinc-400">
                  Ambiguous Matching Behaviour
                </label>
                <select
                  value={draft.ambiguousHandling}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      ambiguousHandling: e.target.value as SettingsState['ambiguousHandling'],
                    })
                  }
                  className="h-9 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 text-xs text-zinc-200"
                >
                  <option value="Flag for Review">Flag for Review</option>
                  <option value="Auto-Skip">Auto-Skip</option>
                  <option value="Require Evidence">Require Evidence</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-[11px] text-zinc-400">
                  Low-Confidence Extraction Handling
                </label>
                <select
                  value={draft.lowConfidenceHandling}
                  onChange={(e) =>
                    setDraft({
                      ...draft,
                      lowConfidenceHandling: e.target.value as SettingsState['lowConfidenceHandling'],
                    })
                  }
                  className="h-9 w-full rounded-lg border border-[#22252A] bg-[#0B0D10] px-2.5 text-xs text-zinc-200"
                >
                  <option value="Flag as Advisory">Flag as Advisory</option>
                  <option value="Exclude from Summary">Exclude from Summary</option>
                  <option value="Manual Verification">Manual Verification</option>
                </select>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ACCESS & ROLES TAB */}
      {subTab === 'roles' && (
        <div className="space-y-4">
          <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-sm font-medium text-white">
                  Role Permission Matrix (Frontend Preview)
                </h2>
                <p className="mt-0.5 text-xs text-zinc-400">
                  Current session role: <span className="text-white font-medium">{draft.sessionRole}</span>. Authentication and backend permission enforcement are not active yet.
                </p>
              </div>
            </div>

            <div className="mt-4 overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#22252A] text-[11px] uppercase tracking-wider text-zinc-500">
                  <tr>
                    <th className="py-2.5 pr-4 font-medium">Capability</th>
                    <th className="py-2.5 px-4 font-medium">Officer</th>
                    <th className="py-2.5 pl-4 font-medium">Reviewer</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#22252A] text-zinc-300">
                  {[
                    ['View Documents & Extractions', 'Yes', 'Yes'],
                    ['Run Validation Checks', 'Yes', 'Yes'],
                    ['Take Final Finding Decisions', 'Yes', 'Preview Only'],
                    ['Add Officer Remarks', 'Yes', 'Yes'],
                    ['Export Audit Reports', 'Yes', 'Read-only'],
                  ].map(([cap, off, rev]) => (
                    <tr key={cap}>
                      <td className="py-2.5 pr-4">{cap}</td>
                      <td className="py-2.5 px-4 text-zinc-200">{off}</td>
                      <td className="py-2.5 pl-4 text-zinc-400">{rev}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* SYSTEM TAB */}
      {subTab === 'system' && (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5">
            <h2 className="mb-3 text-sm font-medium text-white">
              Service Connection Status
            </h2>
            <div className="divide-y divide-[#22252A] text-xs">
              {['API Service', 'Extraction Service', 'Validation Service'].map(
                (svc) => (
                  <div key={svc} className="flex items-center justify-between py-2.5">
                    <span className="text-zinc-300">{svc}</span>
                    <span className="text-zinc-500">
                      Not connected — awaiting backend integration
                    </span>
                  </div>
                ),
              )}
            </div>
          </div>

          <div className="rounded-xl border border-[#22252A] bg-[#14161A] p-5">
            <h2 className="mb-3 text-sm font-medium text-white">
              System Configuration Summary
            </h2>
            <div className="divide-y divide-[#22252A] text-xs">
              <div className="flex items-center justify-between py-2.5">
                <span className="text-zinc-400">Demo Mode</span>
                <span className="text-zinc-200">
                  {draft.demoMode ? 'Enabled (Frontend)' : 'Disabled'}
                </span>
              </div>
              <div className="flex items-center justify-between py-2.5">
                <span className="text-zinc-400">Active Session Role</span>
                <span className="text-zinc-200">{draft.sessionRole}</span>
              </div>
              <div className="flex items-center justify-between py-2.5">
                <span className="text-zinc-400">Environment</span>
                <span className="text-zinc-200">Development (Frontend Only)</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
