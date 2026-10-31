"use client";

import {
  createContext,
  createElement,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

import {
  AUTH_CHANGED_EVENT,
  clearAccessToken,
  getAccessToken,
} from "@/lib/api/auth";
import { apiClient } from "@/lib/api/client";
import { ApiClientError } from "@/lib/api/types";
import {
  permissionKeysFromProfile,
  type AuthProfile,
  type RoleLike,
} from "@/lib/auth/permissions";

export type MeUser = AuthProfile & {
  organization_id?: string | null;
  roles?: RoleLike[];
};

type AuthSessionValue = {
  user: MeUser | null;
  loading: boolean;
  refresh: () => Promise<void>;
  permissionKeys: Set<string>;
  logout: () => void;
};

const AuthSessionContext = createContext<AuthSessionValue | null>(null);

export function AuthSessionProvider({ children }: { children: ReactNode }) {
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
    const onAuthChanged = () => {
      setLoading(true);
      void refresh();
    };
    window.addEventListener(AUTH_CHANGED_EVENT, onAuthChanged);
    window.addEventListener("storage", onAuthChanged);
    return () => {
      window.removeEventListener(AUTH_CHANGED_EVENT, onAuthChanged);
      window.removeEventListener("storage", onAuthChanged);
    };
  }, [refresh]);

  const permissionKeys = useMemo(() => permissionKeysFromProfile(user), [user]);

  const value = useMemo<AuthSessionValue>(
    () => ({
      user,
      loading,
      refresh,
      permissionKeys,
      logout: () => {
        clearAccessToken();
        setUser(null);
      },
    }),
    [user, loading, refresh, permissionKeys],
  );

  return createElement(AuthSessionContext.Provider, { value }, children);
}

export function useAuthSession(): AuthSessionValue {
  const context = useContext(AuthSessionContext);
  if (!context) {
    throw new Error("useAuthSession must be used within AuthSessionProvider");
  }
  return context;
}
