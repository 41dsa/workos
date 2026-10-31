"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";

type Me = {
  id: string;
  username: string;
  display_name: string;
  email?: string | null;
  organization_id?: string | null;
  roles?: Array<{ code: string; name: string }>;
};

export default function SettingsPage() {
  const { user, loading, refresh } = useAuthSession();
  const [me, setMe] = useState<Me | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    apiClient
      .get<Me>("/auth/me")
      .then((data) => {
        if (!cancelled) {
          setMe(data);
          setError(null);
        }
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">系统设置</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">系统设置</h1>
        <p className="mt-1 text-sm text-muted">
          用户身份、组织角色与系统基线配置。用户/组织/权限管理 API 仍走后端鉴权。
        </p>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="border border-line bg-panel p-4 text-sm">
          <h2 className="font-medium">当前用户</h2>
          <div className="mt-3 space-y-2 text-muted">
            <div>显示名：{me?.display_name || user.display_name}</div>
            <div>用户名：{me?.username || user.username}</div>
            <div>邮箱：{me?.email || "—"}</div>
            <div>组织：{me?.organization_id || "—"}</div>
          </div>
        </div>
        <div className="border border-line bg-panel p-4 text-sm">
          <h2 className="font-medium">角色</h2>
          <div className="mt-3 flex flex-wrap gap-2">
            {(me?.roles || []).map((role) => (
              <span key={role.code} className="border border-line px-2 py-1 text-xs">
                {role.name || role.code}
              </span>
            ))}
            {!me?.roles?.length ? <span className="text-muted">无角色信息</span> : null}
          </div>
        </div>
        <div className="border border-line bg-panel p-4 text-sm md:col-span-2">
          <h2 className="font-medium">环境</h2>
          <div className="mt-3 text-muted">
            API Base：{process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8002/api/v1"}
          </div>
        </div>
      </div>
    </div>
  );
}
