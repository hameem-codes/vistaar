import { useEffect, useMemo, useState } from 'react'
import {
  Activity,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  FileText,
  Info,
  Monitor,
  RotateCcw,
  SlidersHorizontal,
  Users,
} from 'lucide-react'
import {
  DemoStatusResponse,
  fetchLatestValidation,
  fetchSystemHealth,
  SystemHealthResponse,
  withActiveProject,
} from '../api/vistaar'

type SettingsSubTab = 'general' | 'validation' | 'roles' | 'system'
type SessionRole = 'Officer' | 'Reviewer'
type ServiceState = 'Healthy' | 'Degraded' | 'Unavailable' | 'Unknown'

interface SettingsState {
  projectName: string
  projectId: string
  corridor: string
  dprVersion: string
  projectDescription: string
  ruleSet: string
  standards: string[]
  completenessThreshold: number
  confidenceThreshold: number
  ambiguousHandling: 'Flag for Review' | 'Auto-Skip' | 'Require Evidence'
  lowConfidenceHandling: 'Flag as Advisory' | 'Exclude from Summary' | 'Manual Verification'
  requireEvidenceForReject: boolean
  sessionRole: SessionRole
}

const STORAGE_KEY = 'vistaar_settings_v1'

const INITIAL_SETTINGS: SettingsState = {
  projectName: 'NH-753B DPR',
  projectId: 'NH-753B',
  corridor: 'GJ/MH Border–Sagbara–Dediapada–Netrang',
  dprVersion: 'Not recorded',
  projectDescription:
    'DPR intelligence and validation for NH-753B (GJ/MH Border–Sagbara–Dediapada–Netrang).',
  ruleSet: 'NHAI DPR (Default)',
  standards: ['IRC:SP:73', 'IRC:SP:84'],
  completenessThreshold: 80,
  confidenceThreshold: 75,
  ambiguousHandling: 'Flag for Review',
  lowConfidenceHandling: 'Flag as Advisory',
  requireEvidenceForReject: true,
  sessionRole: 'Officer',
}

function loadSavedSettings(): SettingsState {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return INITIAL_SETTINGS
    const parsed = JSON.parse(raw) as Partial<SettingsState>
    return { ...INITIAL_SETTINGS, ...parsed, projectId: 'NH-753B', dprVersion: 'Not recorded' }
  } catch {
    return INITIAL_SETTINGS
  }
}

export function SettingsPage() {
  const [subTab, setSubTab] = useState<SettingsSubTab>('general')
  const [savedState, setSavedState] = useState<SettingsState>(loadSavedSettings)
  const [draft, setDraft] = useState<SettingsState>(loadSavedSettings)
  const [advancedOpen, setAdvancedOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [saveFeedback, setSaveFeedback] = useState<{
    type: 'success' | 'error'
    text: string
  } | null>(null)

  const [health, setHealth] = useState<SystemHealthResponse | null>(null)
  const [apiStatus, setApiStatus] = useState<ServiceState>('Unknown')
  const [extractionStatus, setExtractionStatus] = useState<ServiceState>('Unknown')
  const [validationStatus, setValidationStatus] = useState<ServiceState>('Unknown')
  const [demoStatus, setDemoStatus] = useState<DemoStatusResponse | null>(null)

  useEffect(() => {
    let cancelled = false

    fetchSystemHealth()
      .then((res) => {
        if (!cancelled) {
          setHealth(res)
          setApiStatus(res.status === 'healthy' ? 'Healthy' : 'Degraded')
        }
      })
      .catch(() => {
        if (!cancelled) {
          setHealth(null)
          setApiStatus('Unavailable')
        }
      })

    fetch(withActiveProject('/api/v1/extraction/status'))
      .then((r) => {
        if (!cancelled) setExtractionStatus(r.ok ? 'Healthy' : 'Degraded')
      })
      .catch(() => {
        if (!cancelled) setExtractionStatus('Unavailable')
      })

    fetchLatestValidation()
      .then(() => {
        if (!cancelled) setValidationStatus('Healthy')
      })
      .catch(() => {
        if (!cancelled) setValidationStatus('Unavailable')
      })

    fetch('/api/v1/demo/status')
      .then((r) => (r.ok ? r.json() : null))
      .then((d: DemoStatusResponse | null) => {
        if (!cancelled && d) setDemoStatus(d)
      })
      .catch(() => {
        if (!cancelled) setDemoStatus(null)
      })

    return () => {
      cancelled = true
    }
  }, [])

  const hasUnsavedChanges = useMemo(
    () => JSON.stringify(draft) !== JSON.stringify(savedState),
    [draft, savedState]
  )

  const handleSave = () => {
    if (!draft.projectName.trim()) {
      setSaveFeedback({ type: 'error', text: 'Project Name cannot be empty.' })
      return
    }
    if (draft.completenessThreshold < 0 || draft.completenessThreshold > 100) {
      setSaveFeedback({
        type: 'error',
        text: 'Completeness Threshold must be between 0% and 100%.',
      })
      return
    }
    setSaving(true)
    setSaveFeedback(null)
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(draft))
      setSavedState(draft)
      setSaveFeedback({
        type: 'success',
        text: 'Supported session settings saved.',
      })
    } catch {
      setSaveFeedback({
        type: 'error',
        text: 'Failed to persist settings in browser storage.',
      })
    } finally {
      setSaving(false)
    }
  }

  const handleReset = () => {
    setDraft(savedState)
    setSaveFeedback(null)
  }

  const overallHealth: ServiceState =
    apiStatus === 'Unavailable'
      ? 'Unavailable'
      : apiStatus === 'Degraded' || extractionStatus === 'Unavailable' || validationStatus === 'Unavailable'
      ? 'Degraded'
      : apiStatus === 'Healthy'
      ? 'Healthy'
      : 'Unknown'

  const statusDot = (st: ServiceState) =>
    st === 'Healthy'
      ? 'bg-[#4ADE80]'
      : st === 'Degraded'
      ? 'bg-[#D8A648]'
      : st === 'Unavailable'
      ? 'bg-[#F87171]'
      : 'bg-[#9CA3AF]'

  const frontendEnv = import.meta.env.MODE === 'production' ? 'Production' : 'Development'

  return (
    <div className="px-7 py-6 space-y-5">
      {/* Page Header */}
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p className="text-[11px] font-medium uppercase tracking-wider text-[#8A8F98]">
            NH-753B &middot; SETTINGS
          </p>
          <h1 className="mt-1 text-[28px] font-semibold tracking-tight text-[#F4F4F5] leading-tight">
            Settings
          </h1>
          <p className="mt-1 text-[13px] text-[#8A8F98]">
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
                className="inline-flex items-center gap-1.5 rounded-lg border border-white/[0.08] bg-[#14161A] px-3 py-2 text-xs font-medium text-[#D1D5DB] hover:bg-white/[0.04] cursor-pointer"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Reset
              </button>
            </>
          )}
          <button
            type="button"
            disabled={saving}
            onClick={handleSave}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#E4F222] hover:bg-[#d8e61e] px-4 py-2 text-xs font-semibold text-[#0A0B0D] transition-colors disabled:opacity-60 cursor-pointer"
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            {saving ? 'Saving...' : 'Save Changes'}
          </button>
        </div>
      </div>

      {saveFeedback && (
        <div
          className={`rounded-lg border px-4 py-2.5 text-xs ${
            saveFeedback.type === 'error'
              ? 'border-[#522428] bg-[#2A1416] text-[#FCA5A5]'
              : 'border-[#1E4631] bg-[#142D20] text-[#4ADE80]'
          }`}
        >
          {saveFeedback.text}
        </div>
      )}

      {/* Subtabs */}
      <div className="border-b border-white/[0.08] flex items-center gap-6 text-[13px]">
        {([
          { id: 'general', label: 'General' },
          { id: 'validation', label: 'Validation' },
          { id: 'roles', label: 'Access & Roles' },
          { id: 'system', label: 'System' },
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

      {subTab === 'general' && (
        <div className="space-y-4">
          {/* Top Row: Project Information (7 cols) + Validation Configuration (5 cols) */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            {/* 1. Project Information */}
            <section className="lg:col-span-7 rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-4">
              <div className="flex items-start gap-2.5">
                <FileText className="w-4 h-4 text-[#8A8F98] mt-0.5" />
                <div>
                  <h2 className="text-[14.5px] font-semibold text-[#F4F4F5]">Project Information</h2>
                  <p className="text-[12px] text-[#8A8F98]">Core details for the current DPR project.</p>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-[11.5px] text-[#8A8F98] mb-1">Project Name</label>
                  <input
                    type="text"
                    value={draft.projectName}
                    onChange={(e) => setDraft({ ...draft, projectName: e.target.value })}
                    className="w-full h-9 px-3 rounded-lg bg-[#0B0C0E] border border-white/[0.08] text-[12.5px] text-[#E4E4E7]"
                  />
                </div>
                <div>
                  <label className="block text-[11.5px] text-[#8A8F98] mb-1">Project ID</label>
                  <input
                    type="text"
                    readOnly
                    value={draft.projectId}
                    className="w-full h-9 px-3 rounded-lg bg-[#0B0C0E]/60 border border-white/[0.06] text-[12.5px] text-[#8A8F98] cursor-not-allowed"
                  />
                </div>
                <div>
                  <label className="block text-[11.5px] text-[#8A8F98] mb-1">Corridor / Stretch</label>
                  <input
                    type="text"
                    readOnly
                    value={draft.corridor}
                    className="w-full h-9 px-3 rounded-lg bg-[#0B0C0E]/60 border border-white/[0.06] text-[12.5px] text-[#8A8F98] cursor-not-allowed"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-[11.5px] text-[#8A8F98] mb-1">DPR Version</label>
                  <input
                    type="text"
                    readOnly
                    value={draft.dprVersion}
                    className="w-full h-9 px-3 rounded-lg bg-[#0B0C0E]/60 border border-white/[0.06] text-[12.5px] text-[#8A8F98] cursor-not-allowed"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-[11.5px] text-[#8A8F98] mb-1">Project Description</label>
                  <textarea
                    rows={2}
                    value={draft.projectDescription}
                    onChange={(e) => setDraft({ ...draft, projectDescription: e.target.value })}
                    className="w-full p-2.5 rounded-lg bg-[#0B0C0E] border border-white/[0.08] text-[12.5px] text-[#E4E4E7]"
                  />
                </div>
              </div>
            </section>

            {/* 2. Validation Configuration */}
            <section className="lg:col-span-5 rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-4">
              <div className="flex items-start gap-2.5">
                <SlidersHorizontal className="w-4 h-4 text-[#8A8F98] mt-0.5" />
                <div>
                  <h2 className="text-[14.5px] font-semibold text-[#F4F4F5]">Validation Configuration</h2>
                  <p className="text-[12px] text-[#8A8F98]">
                    Configured rule sets, thresholds and applicable standards.
                  </p>
                </div>
              </div>

              <div className="space-y-3 text-[12.5px]">
                <div className="flex items-center justify-between gap-3">
                  <span className="text-[#8A8F98]">Rule Set</span>
                  <span className="px-3 py-1.5 rounded-lg bg-[#0B0C0E] border border-white/[0.08] text-[#E4E4E7]">
                    {draft.ruleSet}
                  </span>
                </div>
                <div className="flex items-center justify-between gap-3">
                  <span className="text-[#8A8F98]">Standards</span>
                  <div className="flex flex-wrap gap-1.5">
                    {draft.standards.map((s) => (
                      <span
                        key={s}
                        className="px-2 py-0.5 rounded bg-[#181A20] border border-white/[0.08] text-[11.5px] text-[#D1D5DB]"
                      >
                        {s}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="flex items-center justify-between gap-3">
                  <span className="text-[#8A8F98]">Completeness Threshold</span>
                  <div className="flex items-center gap-1.5">
                    <input
                      type="number"
                      min={0}
                      max={100}
                      value={draft.completenessThreshold}
                      onChange={(e) =>
                        setDraft({ ...draft, completenessThreshold: Number(e.target.value) })
                      }
                      className="w-20 h-8 px-2.5 rounded-lg bg-[#0B0C0E] border border-white/[0.08] text-right text-[#E4E4E7] tabular-nums"
                    />
                    <span className="text-[#8A8F98]">%</span>
                  </div>
                </div>
              </div>

              <div className="pt-2 border-t border-white/[0.07]">
                <button
                  type="button"
                  onClick={() => setAdvancedOpen((v) => !v)}
                  className="flex items-center gap-1.5 text-[12px] font-medium text-[#D1D5DB] hover:text-white cursor-pointer"
                >
                  {advancedOpen ? (
                    <ChevronDown className="w-3.5 h-3.5" />
                  ) : (
                    <ChevronRight className="w-3.5 h-3.5" />
                  )}
                  Advanced Configuration
                </button>
                {advancedOpen && (
                  <div className="mt-3 space-y-2.5 text-[12px] rounded-lg bg-[#0B0C0E] border border-white/[0.06] p-3">
                    <div className="flex items-center justify-between">
                      <span className="text-[#8A8F98]">Ambiguous Match Handling</span>
                      <span className="text-[#D1D5DB]">{draft.ambiguousHandling}</span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-[#8A8F98]">Low Confidence Handling</span>
                      <span className="text-[#D1D5DB]">{draft.lowConfidenceHandling}</span>
                    </div>
                    <div className="text-[11px] text-[#6B7280]">
                      Backend rule registry settings are read-only in this view.
                    </div>
                  </div>
                )}
              </div>
            </section>
          </div>

          {/* Bottom Row: Officer/Reviewer Role (4) + Demo Mode & System Health (4) + Application Info (4) */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 items-stretch">
            {/* 3. Officer / Reviewer Role */}
            <section className="lg:col-span-4 rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-3">
              <div className="flex items-start gap-2.5">
                <Users className="w-4 h-4 text-[#8A8F98] mt-0.5" />
                <div>
                  <h2 className="text-[14.5px] font-semibold text-[#F4F4F5]">
                    Officer / Reviewer Role
                  </h2>
                  <p className="text-[12px] text-[#8A8F98]">Select the role for this session.</p>
                </div>
              </div>

              <div className="space-y-2.5">
                {([
                  {
                    id: 'Officer',
                    desc: 'Review findings, take decisions and add remarks.',
                  },
                  {
                    id: 'Reviewer',
                    desc: 'Verify extractions, validate checks and flag issues.',
                  },
                ] as const).map((r) => {
                  const selected = draft.sessionRole === r.id
                  return (
                    <button
                      key={r.id}
                      type="button"
                      onClick={() => setDraft({ ...draft, sessionRole: r.id })}
                      className={`w-full text-left rounded-lg border p-3.5 transition-colors cursor-pointer ${
                        selected
                          ? 'bg-[#1B1D22] border-white/[0.25]'
                          : 'bg-[#0B0C0E] border-white/[0.07] hover:border-white/[0.15]'
                      }`}
                    >
                      <div className="flex items-center gap-2.5">
                        <span
                          className={`w-3.5 h-3.5 rounded-full border flex items-center justify-center ${
                            selected ? 'border-[#F4F4F5]' : 'border-[#6B7280]'
                          }`}
                        >
                          {selected && <span className="w-1.5 h-1.5 rounded-full bg-[#F4F4F5]" />}
                        </span>
                        <span className="text-[13px] font-medium text-[#F4F4F5]">{r.id}</span>
                      </div>
                      <p className="text-[11.5px] text-[#8A8F98] mt-1 pl-6">{r.desc}</p>
                    </button>
                  )
                })}
              </div>
            </section>

            {/* 4. Demo Mode & 5. System Health */}
            <div className="lg:col-span-4 space-y-4">
              <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5">
                <div className="flex items-center justify-between gap-3">
                  <div className="flex items-start gap-2.5">
                    <Monitor className="w-4 h-4 text-[#8A8F98] mt-0.5" />
                    <div>
                      <h2 className="text-[14.5px] font-semibold text-[#F4F4F5]">Demo Mode</h2>
                      <p className="text-[12px] text-[#8A8F98]">
                        {demoStatus?.demo_mode
                          ? 'Cached/sample outputs active on backend.'
                          : 'Live backend dataset mode active.'}
                      </p>
                    </div>
                  </div>
                  <span
                    className={`px-2.5 py-1 rounded-full text-[11px] font-medium border ${
                      demoStatus?.demo_mode
                        ? 'bg-[#332713] text-[#D8A648] border-[#4C3A1C]'
                        : 'bg-[#181A20] text-[#D1D5DB] border-white/[0.08]'
                    }`}
                  >
                    {demoStatus === null ? 'Unknown' : demoStatus.demo_mode ? 'Enabled' : 'Disabled'}
                  </span>
                </div>
              </section>

              <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-start gap-2.5">
                    <Activity className="w-4 h-4 text-[#8A8F98] mt-0.5" />
                    <div>
                      <h2 className="text-[14.5px] font-semibold text-[#F4F4F5]">System Health</h2>
                      <p className="text-[12px] text-[#8A8F98]">
                        Live status of backend services.
                      </p>
                    </div>
                  </div>
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-[#181A20] border border-white/[0.08] text-[11px] text-[#E4E4E7]">
                    <span className={`w-1.5 h-1.5 rounded-full ${statusDot(overallHealth)}`} />
                    {overallHealth}
                  </span>
                </div>

                <div className="space-y-2 text-[12px]">
                  {[
                    { label: 'API Service', state: apiStatus },
                    { label: 'Extraction Service', state: extractionStatus },
                    { label: 'Validation Service', state: validationStatus },
                  ].map((svc) => (
                    <div
                      key={svc.label}
                      className="flex items-center justify-between px-3 py-2 rounded-lg bg-[#0B0C0E] border border-white/[0.06]"
                    >
                      <span className="text-[#D1D5DB]">{svc.label}</span>
                      <span className="inline-flex items-center gap-1.5 text-[#E4E4E7]">
                        <span className={`w-1.5 h-1.5 rounded-full ${statusDot(svc.state)}`} />
                        {svc.state}
                      </span>
                    </div>
                  ))}
                </div>
              </section>
            </div>

            {/* 6. Application Information */}
            <section className="lg:col-span-4 rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-4">
              <div className="flex items-start gap-2.5">
                <Info className="w-4 h-4 text-[#8A8F98] mt-0.5" />
                <div>
                  <h2 className="text-[14.5px] font-semibold text-[#F4F4F5]">
                    Application Information
                  </h2>
                  <p className="text-[12px] text-[#8A8F98]">Version and build details.</p>
                </div>
              </div>

              <div className="space-y-3 pt-1 text-[12.5px]">
                <div className="flex justify-between gap-2">
                  <span className="text-[#8A8F98]">Application</span>
                  <span className="text-[#F4F4F5] font-medium">
                    {health?.app_name || 'Vistaar'}
                  </span>
                </div>
                <div className="flex justify-between gap-2">
                  <span className="text-[#8A8F98]">Backend Version</span>
                  <span className="text-[#D1D5DB] font-mono">
                    {health?.version || 'Unavailable'}
                  </span>
                </div>
                <div className="flex justify-between gap-2">
                  <span className="text-[#8A8F98]">Frontend Mode</span>
                  <span className="text-[#D1D5DB]">{frontendEnv}</span>
                </div>
                <div className="flex justify-between gap-2">
                  <span className="text-[#8A8F98]">Backend Environment</span>
                  <span className="text-[#D1D5DB] capitalize">
                    {health?.environment || 'Unavailable'}
                  </span>
                </div>
              </div>
            </section>
          </div>
        </div>
      )}

      {subTab === 'validation' && (
        <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-3 text-[13px]">
          <h2 className="text-[15px] font-semibold text-[#F4F4F5]">Validation Policy</h2>
          <p className="text-[#8A8F98] text-[12.5px]">
            Active rule set: <span className="text-[#E4E4E7]">{draft.ruleSet}</span> · Completeness threshold:{' '}
            <span className="text-[#E4E4E7]">{draft.completenessThreshold}%</span>.
          </p>
        </section>
      )}

      {subTab === 'roles' && (
        <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-3 text-[13px]">
          <h2 className="text-[15px] font-semibold text-[#F4F4F5]">Access &amp; Roles</h2>
          <p className="text-[#8A8F98] text-[12.5px]">
            Current session role: <span className="text-[#E4E4E7] font-medium">{draft.sessionRole}</span>.
          </p>
        </section>
      )}

      {subTab === 'system' && (
        <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-3 text-[13px]">
          <h2 className="text-[15px] font-semibold text-[#F4F4F5]">System Diagnostics</h2>
          <div className="text-[12.5px] text-[#8A8F98] space-y-1">
            <div>API Status: {apiStatus}</div>
            <div>Datasets Accessible: {health ? (health.datasets_accessible ? 'Yes' : 'No') : 'Unknown'}</div>
            <div>Last Health Check: {health?.timestamp_utc || '—'}</div>
          </div>
        </section>
      )}
    </div>
  )
}
