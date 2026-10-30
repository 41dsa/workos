"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { BusinessObject } from "@/lib/api/types-domain";
import { formatBusinessObjectType } from "@/lib/i18n/labels";

const TABS = [
  { key: "customers", label: "客户" },
  { key: "products", label: "产品" },
  { key: "orders", label: "订单" },
  { key: "suppliers", label: "供应商" },
] as const;

export default function BusinessPage() {
  const { user, loading, refresh } = useAuthSession();
  const [tab, setTab] = useState<(typeof TABS)[number]["key"]>("customers");
  const [items, setItems] = useState<BusinessObject[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    apiClient
      .get<BusinessObject[]>(`/${tab}`)
      .then((data) => {
        if (!cancelled) {
          setItems(data);
          setError(null);
        }
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user, tab]);

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">业务中心</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">业务中心</h1>
        <p className="mt-1 text-sm text-muted">
          Business Object 统一抽象；数据来自 Mock ERP/CRM/OA Integration Sync。
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        {TABS.map((item) => (
          <button
            key={item.key}
            type="button"
            className={`border px-3 py-1.5 text-sm ${
              tab === item.key ? "border-ink bg-ink text-white" : "border-line bg-panel"
            }`}
            onClick={() => setTab(item.key)}
          >
            {item.label}
          </button>
        ))}
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {items.map((item) => (
          <div key={item.id} className="border border-line bg-panel p-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="font-semibold text-ink">{item.name || item.source_id}</div>
                <div className="mt-1 text-xs text-muted">
                  {formatBusinessObjectType(item.object_type)} · {item.source_system}/
                  {item.source_id}
                </div>
              </div>
              <span className="inline-flex rounded bg-slate-100 px-2 py-0.5 text-xs text-muted">
                {formatBusinessObjectType(item.object_type)}
              </span>
            </div>
            <pre className="mt-3 overflow-auto text-xs text-muted">
              {JSON.stringify(item.data, null, 2)}
            </pre>
          </div>
        ))}
      </div>
    </div>
  );
}
