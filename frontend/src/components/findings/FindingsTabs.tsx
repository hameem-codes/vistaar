export type FindingsTabFilter = 'all' | 'confirmed' | 'unverified'

interface FindingsTabsProps {
  activeTab: FindingsTabFilter
  onChangeTab: (tab: FindingsTabFilter) => void
  totalCount: number
  confirmedCount: number
  unverifiedCount: number
}

export function FindingsTabs({
  activeTab,
  onChangeTab,
  totalCount,
  confirmedCount,
  unverifiedCount,
}: FindingsTabsProps) {
  const tabs: { id: FindingsTabFilter; label: string; count: number }[] = [
    { id: 'all', label: 'All Findings', count: totalCount },
    { id: 'confirmed', label: 'Confirmed', count: confirmedCount },
    { id: 'unverified', label: 'Unverified', count: unverifiedCount },
  ]

  return (
    <div className="border-b border-white/[0.08] flex items-center gap-6 text-[13px]">
      {tabs.map((t) => {
        const isActive = activeTab === t.id
        return (
          <button
            key={t.id}
            type="button"
            onClick={() => onChangeTab(t.id)}
            className={`pb-2.5 font-medium border-b-2 inline-flex items-center gap-2 transition-colors cursor-pointer ${
              isActive
                ? 'border-[#F4F4F5] text-[#F4F4F5]'
                : 'border-transparent text-[#8A8F98] hover:text-[#E4E4E7]'
            }`}
          >
            <span>{t.label}</span>
            <span className="px-2 py-0.5 rounded-full bg-[#181A20] border border-white/[0.07] text-[11px] text-[#9CA3AF] tabular-nums">
              {t.count}
            </span>
          </button>
        )
      })}
    </div>
  )
}
