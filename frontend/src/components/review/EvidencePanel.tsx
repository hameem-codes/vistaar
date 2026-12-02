import {
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Maximize2,
  Minimize2,
  Scan,
} from 'lucide-react'
import { useEffect, useState } from 'react'
import { MockReviewFinding } from '../../data/reviewMockData'

interface EvidencePanelProps {
  finding: MockReviewFinding
  onSimulatedOpen: (msg: string) => void
}

export function EvidencePanel({ finding, onSimulatedOpen }: EvidencePanelProps) {
  const [tab, setTab] = useState<'pdf' | 'comparison'>('pdf')
  const [page, setPage] = useState(finding.referencedPage)
  const [zoom, setZoom] = useState<'75%' | '100%' | '125%' | 'Fit'>('100%')
  const [isFullscreen, setIsFullscreen] = useState(false)

  useEffect(() => {
    setPage(finding.referencedPage)
  }, [finding])

  const zoomScale =
    zoom === '75%' ? 'text-[11px]' : zoom === '125%' ? 'text-[13.5px]' : 'text-[12px]'

  return (
    <section
      className={`rounded-xl bg-[#111317] border border-white/[0.08] p-4 space-y-3 ${
        isFullscreen ? 'fixed inset-4 z-50 overflow-y-auto shadow-2xl' : ''
      }`}
    >
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-[14px] font-semibold text-[#F4F4F5]">Evidence</h2>
          <div className="text-[11px] text-[#6B7280] truncate max-w-[230px]" title={finding.sourceDocument}>
            {finding.sourceDocument}
          </div>
        </div>
        <button
          type="button"
          title="Simulate opening source externally"
          onClick={() =>
            onSimulatedOpen(
              `Frontend demo: Simulated opening "${finding.sourceDocument}" at page ${page}.`
            )
          }
          className="p-1.5 rounded-md text-[#8A8F98] hover:text-[#F4F4F5] hover:bg-white/[0.04] cursor-pointer"
        >
          <ExternalLink className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-5 border-b border-white/[0.07] text-[12px]">
        <button
          type="button"
          onClick={() => setTab('pdf')}
          className={`pb-2 font-medium border-b-2 cursor-pointer ${
            tab === 'pdf'
              ? 'border-[#F4F4F5] text-[#F4F4F5]'
              : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
          }`}
        >
          PDF Viewer
        </button>
        <button
          type="button"
          onClick={() => setTab('comparison')}
          className={`pb-2 font-medium border-b-2 cursor-pointer ${
            tab === 'comparison'
              ? 'border-[#F4F4F5] text-[#F4F4F5]'
              : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
          }`}
        >
          Comparison
        </button>
      </div>

      {tab === 'pdf' ? (
        <div className="rounded-lg bg-[#0B0C0E] border border-white/[0.07] p-3 space-y-2.5">
          {/* Viewer Toolbar */}
          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[#8A8F98]">
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="p-1 rounded hover:bg-white/[0.05] disabled:opacity-30 cursor-pointer"
              >
                <ChevronLeft className="w-3.5 h-3.5" />
              </button>
              <span className="tabular-nums">
                {page} / {finding.totalPages}
              </span>
              <button
                type="button"
                disabled={page >= finding.totalPages}
                onClick={() => setPage((p) => Math.min(finding.totalPages, p + 1))}
                className="p-1 rounded hover:bg-white/[0.05] disabled:opacity-30 cursor-pointer"
              >
                <ChevronRight className="w-3.5 h-3.5" />
              </button>
            </div>

            <div className="flex items-center gap-1.5">
              <select
                value={zoom}
                onChange={(e) => setZoom(e.target.value as typeof zoom)}
                className="h-6 px-1.5 rounded bg-[#16181D] border border-white/[0.08] text-[11px] text-[#D1D5DB] focus:outline-none"
              >
                <option value="75%">75%</option>
                <option value="100%">100%</option>
                <option value="125%">125%</option>
                <option value="Fit">Fit</option>
              </select>
              <button
                type="button"
                title="Fit to page"
                onClick={() => setZoom('Fit')}
                className="p-1 rounded hover:bg-white/[0.05] cursor-pointer"
              >
                <Scan className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                title="Toggle fullscreen"
                onClick={() => setIsFullscreen((v) => !v)}
                className="p-1 rounded hover:bg-white/[0.05] cursor-pointer"
              >
                {isFullscreen ? (
                  <Minimize2 className="w-3.5 h-3.5" />
                ) : (
                  <Maximize2 className="w-3.5 h-3.5" />
                )}
              </button>
            </div>
          </div>

          {/* Mock Document Canvas */}
          <div className="rounded bg-[#F4F4F5] text-[#111827] p-4 space-y-2.5 min-h-[260px] shadow-inner">
            <div className="flex items-center justify-between border-b border-gray-300 pb-2">
              <span className="text-[10px] font-semibold uppercase tracking-wider text-gray-500">
                NHAI · NH-753B DPR (Demo Preview)
              </span>
              <span className="text-[10px] font-mono text-gray-500">p. {page}</span>
            </div>
            <div className="text-[12px] font-semibold text-gray-900">
              {finding.sourceDocument}
            </div>
            <div className={`space-y-2 font-sans leading-relaxed text-gray-700 ${zoomScale}`}>
              {finding.mockDocumentExcerpt.map((para, idx) => (
                <p key={idx}>{para}</p>
              ))}
            </div>
            <div className="pt-2 border-t border-gray-200 text-[10px] text-gray-400">
              Illustrative frontend document placeholder — real binary PDF not loaded.
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-lg bg-[#0B0C0E] border border-white/[0.07] p-3 space-y-2.5">
          <div className="text-[11px] text-[#8A8F98]">
            Side-by-side Extracted vs Expected Evidence
          </div>
          <div className="space-y-2">
            {finding.comparisonRows.map((row, idx) => (
              <div
                key={idx}
                className="rounded bg-[#14161B] border border-white/[0.06] p-2.5 text-[11.5px] space-y-1"
              >
                <div className="flex items-center justify-between">
                  <span className="font-medium text-[#E4E4E7]">{row.field}</span>
                  <span
                    className={`px-1.5 py-0.5 rounded text-[10px] ${
                      row.status === 'Match'
                        ? 'bg-[#142D20] text-[#4ADE80]'
                        : 'bg-[#35181B] text-[#E57373]'
                    }`}
                  >
                    {row.status}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-[11px]">
                  <div className="text-[#9CA3AF]">
                    <span className="text-[#6B7280]">Ext: </span>
                    {row.extractedValue}
                  </div>
                  <div className="text-[#D1D5DB]">
                    <span className="text-[#6B7280]">Exp: </span>
                    {row.expectedValue}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  )
}
