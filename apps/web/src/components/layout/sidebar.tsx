"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import { getNavSectionsForUser } from "@/components/navigation/nav-items";
import { useAuthSession } from "@/hooks/use-auth-session";

const COLLAPSE_KEY = "workos.sidebar.collapsed";

export function Sidebar() {
  const pathname = usePathname();
  const { user } = useAuthSession();
  const sections = getNavSectionsForUser(user);
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    try {
      setCollapsed(window.localStorage.getItem(COLLAPSE_KEY) === "1");
    } catch {
      setCollapsed(false);
    }
  }, []);

  function toggleCollapsed() {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        window.localStorage.setItem(COLLAPSE_KEY, next ? "1" : "0");
      } catch {
        /* ignore */
      }
      return next;
    });
  }

  return (
    <aside
      className={`flex h-full flex-none flex-col bg-sidebar text-slate-300 transition-[width] ${
        collapsed ? "w-16" : "w-60"
      }`}
    >
      <div className={`px-3 pb-4 pt-4 ${collapsed ? "px-2" : "px-3"}`}>
        {collapsed ? (
          <div className="px-1 text-center text-sm font-semibold text-white">AI</div>
        ) : (
          <>
            <div className="px-2.5 text-lg font-semibold text-white">Enterprise AI WorkOS</div>
            <div className="mt-1 px-2.5 text-[11px] text-slate-400">
              AI Agent · Work Automation
            </div>
          </>
        )}
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-2 pb-2">
        {sections.map((section) => (
          <div key={section.title} className="pt-1">
            {!collapsed ? (
              <div className="px-3 pb-1 pt-2 text-[10px] uppercase tracking-wider text-slate-500">
                {section.title}
              </div>
            ) : (
              <div className="mx-2 my-2 border-t border-slate-700/80" />
            )}
            {section.items.map((item) => {
              const active =
                pathname === item.href || pathname.startsWith(`${item.href}/`);
              const short = item.label.slice(0, 1);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  title={item.label}
                  className={`block rounded-lg text-sm transition ${
                    collapsed ? "px-0 py-2.5 text-center" : "px-3 py-2.5"
                  } ${
                    active
                      ? "bg-slate-800 text-white"
                      : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                  }`}
                >
                  {collapsed ? short : item.label}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>

      <div className="border-t border-slate-800 p-2">
        <button
          type="button"
          onClick={toggleCollapsed}
          className="w-full rounded-lg px-3 py-2 text-left text-xs text-slate-400 hover:bg-slate-800/80 hover:text-white"
          aria-label={collapsed ? "展开菜单" : "折叠菜单"}
        >
          {collapsed ? "»" : "« 折叠"}
        </button>
      </div>
    </aside>
  );
}
