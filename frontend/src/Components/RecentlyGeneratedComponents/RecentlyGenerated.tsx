import BadgeListSkeleton from "../BadgeListSkeleton";
import { type RecentlyGeneratedProps } from "../../types";

export default function RecentlyGenerated({
  searchHistory,
  historyError,
  historyLoading,
  onCompoundClick,
}: RecentlyGeneratedProps) {
  return (
    <>
      <h2 className="font-bold text-lg mb-4">Recently Generated</h2>
      {historyError ? (
        <div className="alert alert-error">
          <p className="text-sm">{historyError}</p>
        </div>
      ) : historyLoading ? (
        <BadgeListSkeleton />
      ) : searchHistory.length === 0 ? (
        <p className="text-sm opacity-60">No compounds generated yet.</p>
      ) : (
        <div
          className="flex flex-wrap gap-2"
          data-testid="recently-generated-list"
        >
          {searchHistory.map((entry) => (
            <button
              type="button"
              key={entry.compound}
              onClick={(e) => {
                onCompoundClick(entry.compound);
                if (e.detail > 0) e.currentTarget.blur();
              }}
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
