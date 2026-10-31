"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { getNavSections } from "@/components/navigation/nav-items";

export function Sidebar() {
  const pathname = usePathname();
  const sections = getNavSections();

  return (
    <aside className="flex h-full w-60 flex-none flex-col bg-sidebar px-3 py-4 text-slate-300">
      <div className="px-2.5 pb-5 pt-2">
        <div className="text-lg font-semibold text-white">Enterprise AI WorkOS</div>
        <div className="mt-1 text-[11px] text-slate-400">
          AI Agent · Work Automation · Context
        </div>
      </div>
      <nav className="flex-1 space-y-1 overflow-y-auto">
        {sections.map((section) => (
          <div key={section.title}>
            <div className="px-3 pb-1 pt-3 text-[10px] uppercase tracking-wider text-slate-500">
              {section.title}
            </div>
            {section.items.map((item) => {
              const active =
                pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={`block rounded-lg px-3 py-2.5 text-sm transition ${
                    active
                      ? "bg-slate-800 text-white"
                      : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </div>
        ))}
      </nav>
    </aside>
  );
}
