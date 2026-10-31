"use client";

import { useState } from "react";

import { Sidebar } from "@/components/layout/sidebar";
import { Topbar } from "@/components/layout/topbar";
import { AuthSessionProvider } from "@/hooks/use-auth-session";

export function AppLayout({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <AuthSessionProvider>
      <div className="flex h-screen overflow-hidden bg-canvas text-ink">
        {/* Desktop sidebar */}
        <div className="hidden h-full md:block">
          <Sidebar />
        </div>

        {/* Mobile drawer — keep mounted so auth session is already warm */}
        <div
          className={`fixed inset-0 z-40 md:hidden ${mobileOpen ? "" : "pointer-events-none invisible"}`}
          aria-hidden={!mobileOpen}
        >
          <button
            type="button"
            className="absolute inset-0 bg-black/40"
            aria-label="关闭菜单"
            onClick={() => setMobileOpen(false)}
            tabIndex={mobileOpen ? 0 : -1}
          />
          <div className="absolute left-0 top-0 h-full shadow-xl">
            <Sidebar />
          </div>
        </div>

        <div className="flex min-w-0 flex-1 flex-col">
          <Topbar onOpenMenu={() => setMobileOpen(true)} />
          <main className="flex-1 overflow-y-auto p-4 md:p-6">{children}</main>
        </div>
      </div>
    </AuthSessionProvider>
  );
}
