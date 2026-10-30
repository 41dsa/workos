"use client";

export default function AppSegmentError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="mx-auto flex min-h-[40vh] max-w-lg flex-col justify-center gap-4 p-6">
      <h1 className="text-xl font-semibold text-ink">应用页面出错</h1>
      <p className="text-sm text-muted">{error.message || "未知错误"}</p>
      <button
        type="button"
        className="w-fit border border-ink bg-ink px-4 py-2 text-sm text-white"
        onClick={() => reset()}
      >
        重试
      </button>
    </div>
  );
}
