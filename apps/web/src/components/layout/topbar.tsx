"use client";

import { clearAccessToken, getAccessToken } from "@/lib/api/auth";
import { useEffect, useState } from "react";

export function Topbar() {
  const [signedIn, setSignedIn] = useState(false);

  useEffect(() => {
    setSignedIn(Boolean(getAccessToken()));
  }, []);

  return (
    <header className="flex h-[62px] items-center gap-4 border-b border-line bg-white px-5">
      <div className="max-w-xl flex-1 rounded-lg border border-line bg-surface px-3 py-2 text-sm text-muted">
        全局搜索客户、任务、Agent、知识…
      </div>
      <div className="ml-auto flex items-center gap-3 text-sm text-ink">
        <span>{signedIn ? "已登录" : "未登录"}</span>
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
