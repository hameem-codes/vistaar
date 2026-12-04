import { MockSeverity, MockStatus } from '../../data/findingsMockData'

export function FindingSeverityBadge({ severity }: { severity: MockSeverity }) {
  const styles: Record<MockSeverity, { box: string; dot: string }> = {
    Critical: {
      box: 'bg-[#35181B] text-[#E57373] border-[#522428]',
      dot: 'bg-[#EF4444]',
    },
    Major: {
      box: 'bg-[#332713] text-[#D8A648] border-[#4C3A1C]',
      dot: 'bg-[#F59E0B]',
    },
    Minor: {
      box: 'bg-[#1E2026] text-[#9CA3AF] border-[#2D3039]',
      dot: 'bg-[#9CA3AF]',
    },
    Advisory: {
      box: 'bg-[#17191E] text-[#8A8F98] border-white/[0.08]',
      dot: 'bg-[#6B7280]',
    },
  }

  const s = styles[severity] ?? styles.Advisory
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-medium border whitespace-nowrap ${s.box}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${s.dot}`} />
      {severity}
    </span>
  )
}

export function FindingStatusBadge({ status }: { status: MockStatus }) {
  const isConfirmed = status === 'Confirmed'
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-medium border whitespace-nowrap ${
        isConfirmed
          ? 'bg-[#142D20] text-[#4ADE80] border-[#1E4631]'
          : 'bg-[#1E2026] text-[#9CA3AF] border-[#2D3039]'
      }`}
    >
      <span
        className={`w-1.5 h-1.5 rounded-full ${
          isConfirmed ? 'bg-[#4ADE80]' : 'bg-[#9CA3AF]'
        }`}
      />
      {status}
    </span>
  )
}
