import BadgeListSkeleton from "../BadgeListSkeleton";
import { type MostGeneratedProps } from "../../types";

export default function MostGenerated({
  popularCompounds,
  popularError,
  popularLoading,
  onCompoundClick,
}: MostGeneratedProps) {
  return (
    <>
      <h2 className="font-bold text-lg mb-4">Most Generated</h2>
      {popularError ? (
        <div className="alert alert-error">
          <p className="text-sm">{popularError}</p>
        </div>
      ) : popularLoading ? (
        <BadgeListSkeleton />
      ) : popularCompounds.length === 0 ? (
        <p className="text-sm opacity-60">No compounds generated yet.</p>
      ) : (
        <div className="flex flex-wrap gap-2">
          {popularCompounds.map((entry) => (
            <button
              type="button"
              key={entry.compound}
              onClick={(e) => {
                onCompoundClick(entry.compound);
                if (e.detail > 0) e.currentTarget.blur();
              }}
              data-testid="popular-compound"
              className="badge badge-outline badge-sm p-3 cursor-pointer hover:badge-primary transition-colors"
            >
              <span className="truncate max-w-[120px]" title={entry.compound}>
                {entry.compound}
              </span>
            </button>
          ))}
        </div>
      )}
    </>
  );
}
