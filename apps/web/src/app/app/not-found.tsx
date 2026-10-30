import Link from "next/link";

export default function AppNotFound() {
  return (
    <div className="mx-auto flex min-h-[40vh] max-w-lg flex-col justify-center gap-4 p-6">
      <h1 className="text-xl font-semibold text-ink">页面不存在</h1>
      <p className="text-sm text-muted">当前应用路由未找到。</p>
      <Link href="/app/workspace" className="w-fit border border-ink bg-ink px-4 py-2 text-sm text-white">
        返回工作台
      </Link>
    </div>
  );
}
