import Link from "next/link";

export default function NotFound() {
  return (
    <div className="mx-auto flex min-h-[50vh] max-w-lg flex-col justify-center gap-4 p-8">
      <h1 className="text-2xl font-semibold text-ink">页面不存在</h1>
      <p className="text-sm text-muted">请检查地址，或返回工作台。</p>
      <Link href="/app/workspace" className="w-fit border border-ink bg-ink px-4 py-2 text-sm text-white">
        返回工作台
      </Link>
    </div>
  );
}
