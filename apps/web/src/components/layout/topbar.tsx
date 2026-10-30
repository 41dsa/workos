export function Topbar() {
  return (
    <header className="flex h-[62px] items-center gap-4 border-b border-line bg-white px-5">
      <div className="max-w-xl flex-1 rounded-lg border border-line bg-surface px-3 py-2 text-sm text-muted">
        全局搜索客户、任务、Agent、知识…
      </div>
      <div className="ml-auto text-sm text-ink">Allen</div>
    </header>
  );
}
