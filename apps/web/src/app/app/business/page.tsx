"use client";

import { useEffect, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { useAuthSession } from "@/hooks/use-auth-session";
import { apiClient } from "@/lib/api/client";
import type { BusinessObject } from "@/lib/api/types-domain";
import { formatBusinessObjectType } from "@/lib/i18n/labels";

const TABS = [
  { key: "analytics", label: "运营分析" },
  { key: "customers", label: "客户" },
  { key: "products", label: "产品" },
  { key: "orders", label: "订单" },
  { key: "suppliers", label: "供应商" },
] as const;

type AnalyticsOverview = {
  orders?: {
    total_orders?: number;
    by_status?: Array<{ status: string; count: number }>;
    by_product?: Array<{ product_name: string; count: number }>;
  };
  sales?: {
    total_amount?: number;
    currency?: string;
    order_count?: number;
    by_product?: Array<{ product_name: string; amount: number; qty: number }>;
  };
  tickets?: {
    total_tickets?: number;
    open_like?: number;
    by_category?: Array<{ category: string; count: number }>;
  };
  logistics?: {
    total_shipments?: number;
    stalled_count?: number;
    avg_stalled_days?: number;
    by_status?: Array<{ status: string; count: number }>;
  };
  customers?: {
    total_customers?: number;
    by_tier?: Array<{ tier: string; count: number }>;
  };
  source?: string;
};

function money(amount: number | undefined, currency = "CNY"): string {
  const value = Number(amount || 0);
  try {
    return new Intl.NumberFormat("zh-CN", {
      style: "currency",
      currency,
      maximumFractionDigits: 0,
    }).format(value);
  } catch {
    return `${currency} ${value}`;
  }
}

export default function BusinessPage() {
  const { user, loading, refresh } = useAuthSession();
  const [tab, setTab] = useState<(typeof TABS)[number]["key"]>("analytics");
  const [items, setItems] = useState<BusinessObject[]>([]);
  const [analytics, setAnalytics] = useState<AnalyticsOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    if (tab === "analytics") {
      apiClient
        .get<AnalyticsOverview>("/business/analytics/overview")
        .then((data) => {
          if (!cancelled) {
            setAnalytics(data);
            setError(null);
          }
        })
        .catch((err: Error) => {
          if (!cancelled) setError(err.message);
        });
      return () => {
        cancelled = true;
      };
    }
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
          运营分析来自客服订单/工单/物流表；对象列表仍来自 Business Object / Integration Sync。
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

      {tab === "analytics" ? (
        <div className="space-y-4">
          <div className="grid gap-4 md:grid-cols-4">
            {[
              { label: "订单数", value: String(analytics?.orders?.total_orders ?? "—") },
              {
                label: "销售额",
                value: money(analytics?.sales?.total_amount, analytics?.sales?.currency || "CNY"),
              },
              {
                label: "待处理工单",
                value: String(analytics?.tickets?.open_like ?? "—"),
              },
              {
                label: "物流滞留",
                value: String(analytics?.logistics?.stalled_count ?? "—"),
              },
            ].map((metric) => (
              <div key={metric.label} className="border border-line bg-panel p-4">
                <div className="text-xs text-muted">{metric.label}</div>
                <div className="mt-2 text-2xl font-semibold text-ink">{metric.value}</div>
              </div>
            ))}
          </div>

          <div className="grid gap-4 lg:grid-cols-3">
            <section className="border border-line bg-panel p-4">
              <h2 className="text-sm font-semibold text-ink">热销产品</h2>
              <ul className="mt-3 space-y-2 text-sm text-muted">
                {(analytics?.sales?.by_product || []).slice(0, 5).map((item) => (
                  <li key={item.product_name} className="flex justify-between gap-3">
                    <span>{item.product_name}</span>
                    <span className="text-ink">
                      {money(item.amount, analytics?.sales?.currency || "CNY")}
                    </span>
                  </li>
                ))}
                {!analytics?.sales?.by_product?.length ? <li>暂无销售数据</li> : null}
              </ul>
            </section>
            <section className="border border-line bg-panel p-4">
              <h2 className="text-sm font-semibold text-ink">工单品类</h2>
              <ul className="mt-3 space-y-2 text-sm text-muted">
                {(analytics?.tickets?.by_category || []).map((item) => (
                  <li key={item.category} className="flex justify-between gap-3">
                    <span>{item.category}</span>
                    <span className="text-ink">{item.count}</span>
                  </li>
                ))}
                {!analytics?.tickets?.by_category?.length ? <li>暂无工单</li> : null}
              </ul>
            </section>
            <section className="border border-line bg-panel p-4">
              <h2 className="text-sm font-semibold text-ink">物流状态</h2>
              <p className="mt-2 text-xs text-muted">
                平均滞留 {analytics?.logistics?.avg_stalled_days ?? 0} 天 · 运单{" "}
                {analytics?.logistics?.total_shipments ?? 0}
              </p>
              <ul className="mt-3 space-y-2 text-sm text-muted">
                {(analytics?.logistics?.by_status || []).map((item) => (
                  <li key={item.status} className="flex justify-between gap-3">
                    <span>{item.status}</span>
                    <span className="text-ink">{item.count}</span>
                  </li>
                ))}
                {!analytics?.logistics?.by_status?.length ? <li>暂无物流</li> : null}
              </ul>
            </section>
          </div>
          {analytics?.source ? (
            <p className="text-xs text-muted">数据源：{analytics.source}</p>
          ) : null}
        </div>
      ) : (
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
      )}
    </div>
  );
}
