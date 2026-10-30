"use client";

import { useState, type FormEvent } from "react";

import { apiClient } from "@/lib/api/client";
import { setAccessToken } from "@/lib/api/auth";

type LoginResult = {
  access_token: string;
  user: { display_name: string; username: string };
};

export function LoginPanel({ onSuccess }: { onSuccess: () => void }) {
  const [username, setUsername] = useState("allen");
  const [password, setPassword] = useState("WorkOS@2026");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const result = await apiClient.post<LoginResult>("/auth/login", {
        username,
        password,
      });
      setAccessToken(result.access_token);
      onSuccess();
    } catch (err) {
      setError(err instanceof Error ? err.message : "登录失败");
    } finally {
      setLoading(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="max-w-md space-y-4 border border-line bg-panel p-5">
      <div>
        <h2 className="text-lg font-semibold">登录 WorkOS</h2>
        <p className="mt-1 text-sm text-muted">默认账号 allen / WorkOS@2026</p>
      </div>
      <label className="block text-sm">
        <span className="text-muted">用户名</span>
        <input
          className="mt-1 w-full rounded border border-line px-3 py-2"
          value={username}
          onChange={(event) => setUsername(event.target.value)}
        />
      </label>
      <label className="block text-sm">
        <span className="text-muted">密码</span>
        <input
          type="password"
          className="mt-1 w-full rounded border border-line px-3 py-2"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
      </label>
      {error ? <p className="text-sm text-danger">{error}</p> : null}
      <button
        type="submit"
        disabled={loading}
        className="rounded bg-primary px-4 py-2 text-sm text-white disabled:opacity-60"
      >
        {loading ? "登录中…" : "登录"}
      </button>
    </form>
  );
}
