const WIDTHS = ["w-20", "w-28", "w-16", "w-24", "w-20", "w-32", "w-16", "w-24"];

export default function BadgeListSkeleton() {
  return (
    <div className="flex flex-wrap gap-2" aria-busy="true">
      <span className="sr-only">Loading…</span>
      {WIDTHS.map((width, i) => (
        <div key={i} className={`skeleton h-6 rounded-full ${width}`}></div>
      ))}
    </div>
  );
}
