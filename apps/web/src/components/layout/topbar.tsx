"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";

import { clearAccessToken, getAccessToken } from "@/lib/api/auth";

export function Topbar({ onOpenMenu }: { onOpenMenu?: () => void }) {
  const router = useRouter();
  const [signedIn, setSignedIn] = useState(false);
  const [query, setQuery] = useState("");

  useEffect(() => {
    setSignedIn(Boolean(getAccessToken()));
  }, []);

  function onSearch(event: FormEvent) {
    event.preventDefault();
    const value = query.trim().toLowerCase();
    if (!value) return;
    if (value.includes("approval") || value.includes("审批")) {
      router.push("/app/approvals");
      return;
    }
    if (value.includes("agent") || value.includes("员工")) {
      router.push("/app/agents");
      return;
    }
    if (value.includes("knowledge") || value.includes("知识") || value.includes("售后")) {
      router.push("/app/knowledge");
      return;
    }
    if (value.includes("customer") || value.includes("acme") || value.includes("业务")) {
      router.push("/app/business");
      return;
    }
    if (value.includes("runtime") || value.includes("运行时") || value.includes("dify")) {
      router.push("/app/runtimes");
      return;
    }
    router.push(`/app/copilot`);
  }

  return (
    <header className="flex h-[62px] items-center gap-3 border-b border-line bg-white px-4 md:gap-4 md:px-5">
      <button
        type="button"
        className="rounded-lg border border-line px-2.5 py-1.5 text-sm text-ink md:hidden"
        onClick={onOpenMenu}
        aria-label="打开菜单"
      >
        菜单
      </button>
      <form onSubmit={onSearch} className="max-w-xl flex-1">
        <input
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="全局搜索客户、任务、Agent、知识…"
          className="w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink outline-none"
        />
      </form>
      <div className="ml-auto flex items-center gap-3 text-sm text-ink">
        <Link href="/app/copilot" className="hidden text-muted hover:text-ink sm:inline">
          Copilot
        </Link>
        <Link href="/app/approvals" className="text-muted hover:text-ink">
          通知
        </Link>
        <span className="hidden sm:inline">{signedIn ? "已登录" : "未登录"}</span>
        {signedIn ? (
          <button
            type="button"
            className="text-muted hover:text-ink"
            onClick={() => {
              clearAccessToken();
              window.location.href = "/app/workspace";
            }}
          >
            退出
          </button>
        ) : null}
      </div>
    </header>
  );
}
