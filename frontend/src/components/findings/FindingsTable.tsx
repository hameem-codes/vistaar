import { ChevronRight } from 'lucide-react'
import { MockFinding } from '../../data/findingsMockData'
import { FindingSeverityBadge, FindingStatusBadge } from './FindingSeverityBadge'

interface FindingsTableProps {
  findings: MockFinding[]
  activeFindingId: string | null
  selectedIds: string[]
  onSelectFinding: (id: string) => void
  onToggleSelect: (id: string) => void
  onToggleSelectAll: () => void
  onClearSelection: () => void
}

export function FindingsTable({
  findings,
  activeFindingId,
  selectedIds,
  onSelectFinding,
  onToggleSelect,
  onToggleSelectAll,
  onClearSelection,
}: FindingsTableProps) {
  const allVisibleSelected =
    findings.length > 0 && findings.every((f) => selectedIds.includes(f.id))

  return (
    <section className="rounded-xl bg-[#111317] border border-white/[0.08] overflow-hidden">
      {selectedIds.length > 0 && (
        <div className="px-4 py-2 bg-[#16181D] border-b border-white/[0.06] flex items-center justify-between text-[12px]">
          <span className="text-[#E4E4E7]">
            {selectedIds.length} finding{selectedIds.length > 1 ? 's' : ''} selected
          </span>
          <button
            type="button"
            onClick={onClearSelection}
            className="text-[#9CA3AF] hover:text-[#F4F4F5] underline cursor-pointer"
          >
            Clear selection
          </button>
        </div>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-white/[0.06] text-[10.5px] font-medium uppercase tracking-wider text-[#6B7280]">
              <th className="py-3 pl-4 pr-2 w-9">
                <input
                  type="checkbox"
                  checked={allVisibleSelected}
                  onChange={onToggleSelectAll}
                  aria-label="Select all visible findings"
                  className="rounded border-white/20 bg-[#0B0C0E] accent-[#E4F222] cursor-pointer"
                />
              </th>
              <th className="py-3 px-2">ID</th>
              <th className="py-3 px-2">Finding</th>
              <th className="py-3 px-2">Severity</th>
              <th className="py-3 px-2">Status</th>
              <th className="py-3 px-2">Source</th>
              <th className="py-3 pl-2 pr-4 w-8"></th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/[0.06] text-[12.5px]">
            {findings.length === 0 ? (
              <tr>
                <td colSpan={7} className="py-12 px-4 text-center text-[#6B7280]">
                  No findings match the current search or filter criteria.
                </td>
              </tr>
            ) : (
              findings.map((f) => {
                const isActive = f.id === activeFindingId
                const isChecked = selectedIds.includes(f.id)
                return (
                  <tr
                    key={f.id}
                    onClick={() => onSelectFinding(f.id)}
                    className={`cursor-pointer transition-colors ${
                      isActive ? 'bg-[#191B20]' : 'hover:bg-white/[0.02]'
                    }`}
                  >
                    <td
                      className="py-3.5 pl-4 pr-2"
                      onClick={(e) => e.stopPropagation()}
                    >
                      <input
                        type="checkbox"
                        checked={isChecked}
                        onChange={() => onToggleSelect(f.id)}
                        aria-label={`Select ${f.id}`}
                        className="rounded border-white/20 bg-[#0B0C0E] accent-[#E4F222] cursor-pointer"
                      />
                    </td>
                    <td className="py-3.5 px-2 font-mono text-[12px] text-[#D1D5DB] whitespace-nowrap">
                      {f.id}
                    </td>
                    <td className="py-3.5 px-2 max-w-[260px]">
                      <div className="text-[#F4F4F5] font-medium truncate">{f.title}</div>
                      <div className="text-[11px] text-[#6B7280] truncate">
                        {f.shortDescription}
                      </div>
                    </td>
                    <td className="py-3.5 px-2 whitespace-nowrap">
                      <FindingSeverityBadge severity={f.severity} />
                    </td>
                    <td className="py-3.5 px-2 whitespace-nowrap">
                      <FindingStatusBadge status={f.status} />
                    </td>
                    <td className="py-3.5 px-2 max-w-[190px]">
                      <div className="text-[#D1D5DB] text-[12px] truncate" title={f.primarySource.documentName}>
                        {f.primarySource.documentName}
                      </div>
                      <div className="text-[11px] text-[#6B7280] truncate">
                        {f.primarySource.location}
                      </div>
                    </td>
                    <td className="py-3.5 pl-2 pr-4 text-right text-[#6B7280]">
                      <ChevronRight className="w-4 h-4 inline" />
                    </td>
                  </tr>
                )
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}
