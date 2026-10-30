"use client";

import { useCallback, useEffect, useState } from "react";

import { clearAccessToken, getAccessToken } from "@/lib/api/auth";
import { apiClient } from "@/lib/api/client";
import { ApiClientError } from "@/lib/api/types";

type MeUser = {
  id: string;
  username: string;
  display_name: string;
};

export function useAuthSession() {
  const [user, setUser] = useState<MeUser | null>(null);
  const [loading, setLoading] = useState(true);

  const refresh = useCallback(async () => {
    const token = getAccessToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await apiClient.get<MeUser>("/auth/me");
      setUser(me);
    } catch (error) {
      if (error instanceof ApiClientError && error.status === 401) {
        clearAccessToken();
      }
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return { user, loading, refresh, logout: () => {
    clearAccessToken();
    setUser(null);
  } };
}
