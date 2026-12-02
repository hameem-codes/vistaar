export function FindingExplanation({ explanation }: { explanation: string }) {
  return (
    <section className="rounded-xl bg-[#111317] border border-white/[0.08] p-5 space-y-2">
      <h3 className="text-[14px] font-semibold text-[#F4F4F5]">
        Finding Explanation
      </h3>
      <p className="text-[12.5px] text-[#9CA3AF] leading-relaxed">{explanation}</p>
    </section>
  )
}
