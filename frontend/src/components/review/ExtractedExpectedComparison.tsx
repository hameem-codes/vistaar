import { ComparisonRow } from '../../data/reviewMockData'

export function ExtractedExpectedComparison({ rows }: { rows: ComparisonRow[] }) {
  return (
    <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-3">
      <h3 className="text-[14px] font-semibold text-[#F4F4F5]">
        Extracted vs Expected
      </h3>

      <div className="overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="border-b border-white/[0.06] text-[10.5px] font-medium uppercase tracking-wider text-[#6B7280]">
              <th className="py-2 pr-2">Field</th>
              <th className="py-2 px-2">Extracted Value</th>
              <th className="py-2 px-2">Expected / Required</th>
              <th className="py-2 pl-2 text-right">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/[0.06] text-[12px]">
            {rows.map((r, idx) => (
              <tr key={idx}>
                <td className="py-2.5 pr-2 text-[#E4E4E7] font-medium">{r.field}</td>
                <td className="py-2.5 px-2 text-[#9CA3AF]">{r.extractedValue}</td>
                <td className="py-2.5 px-2 text-[#D1D5DB]">{r.expectedValue}</td>
                <td className="py-2.5 pl-2 text-right">
                  <span
                    className={`inline-flex px-2 py-0.5 rounded text-[11px] border ${
                      r.status === 'Match'
                        ? 'bg-[#142D20] text-[#4ADE80] border-[#1E4631]'
                        : r.status === 'Missing'
                        ? 'bg-[#35181B] text-[#E57373] border-[#522428]'
                        : 'bg-[#332713] text-[#D8A648] border-[#4C3A1C]'
                    }`}
                  >
                    {r.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
