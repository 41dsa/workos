import { isDevToolPlaygroundEnabled } from "@/lib/dev-flags";

export type NavItem = {
  href: string;
  label: string;
};

export type NavSection = {
  title: string;
  items: NavItem[];
};

/** Product sidebar after scenario contraction (knowledge / data / CS). Routes kept; not listed. */
const BASE_NAV_SECTIONS: NavSection[] = [
  {
    title: "工作空间",
    items: [
      { href: "/app/workspace", label: "工作台" },
      { href: "/app/copilot", label: "AI Copilot" },
      { href: "/app/demos", label: "业务演示" },
      { href: "/app/tasks", label: "我的任务" },
      { href: "/app/approvals", label: "审批中心" },
    ],
  },
  {
    title: "AI 员工",
    items: [{ href: "/app/agents", label: "AI 员工" }],
  },
  {
    title: "企业能力",
    items: [
      { href: "/app/knowledge", label: "企业知识" },
      { href: "/app/business", label: "业务中心" },
      { href: "/app/runtimes", label: "运行时" },
    ],
  },
  {
    title: "系统",
    items: [{ href: "/app/settings", label: "系统设置" }],
  },
];

/** Sidebar sections; local-only Tool playground appended when enabled. */
export function getNavSections(): NavSection[] {
  if (!isDevToolPlaygroundEnabled()) {
    return BASE_NAV_SECTIONS;
  }
  return [
    ...BASE_NAV_SECTIONS,
    {
      title: "本地开发",
      items: [{ href: "/app/dev/tools", label: "工具试跑" }],
    },
  ];
}

/** @deprecated Prefer getNavSections() so local-only items stay gated. */
export const NAV_SECTIONS: NavSection[] = getNavSections();
