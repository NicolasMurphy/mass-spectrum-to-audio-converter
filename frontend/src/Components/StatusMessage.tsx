import { type StatusMessageProps } from "../types";

export default function StatusMessage({ status, isLoading }: StatusMessageProps) {
  return (
    <div role="status" className={status ? "text-sm text-center mb-4" : "sr-only"}>
      {isLoading ? (
        <>
          <span className="loading loading-spinner text-primary"></span>
          <span className="sr-only">{status}</span>
        </>
      ) : (
        <span>{status}</span>
      )}
    </div>
  );
}
