"use client";

import { useEffect, useState } from "react";

import { apiClient } from "@/lib/api/client";

type HealthData = {
  status: string;
  service: string;
  app: string;
  env: string;
};

export function ApiHealthBadge() {
  const [health, setHealth] = useState<HealthData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    apiClient
      .get<HealthData>("/health")
      .then((data) => {
        if (!cancelled) {
          setHealth(data);
          setError(null);
        }
      })
      .catch((err: Error) => {
        if (!cancelled) {
          setError(err.message);
        }
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="border border-line bg-panel p-4 text-sm">
      <div className="font-medium">API 连通性</div>
      {health ? (
        <p className="mt-2 text-success">
          {health.app} · {health.service} · {health.status} · {health.env}
        </p>
      ) : error ? (
        <p className="mt-2 text-danger">{error}</p>
      ) : (
        <p className="mt-2 text-muted">检查中…</p>
      )}
    </div>
  );
}
