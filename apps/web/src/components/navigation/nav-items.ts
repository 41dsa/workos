import { isDevToolPlaygroundEnabled } from "@/lib/dev-flags";

export type NavItem = {
  href: string;
  label: string;
};

export type NavSection = {
  title: string;
  items: NavItem[];
};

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
    items: [
      { href: "/app/agents", label: "AI 员工" },
      { href: "/app/studio/skills", label: "Agent Studio" },
    ],
  },
  {
    title: "企业能力",
    items: [
      { href: "/app/knowledge", label: "企业知识" },
      { href: "/app/business", label: "业务中心" },
      { href: "/app/automation/workflows", label: "自动化" },
      { href: "/app/integrations", label: "企业连接" },
      { href: "/app/runtimes", label: "运行时" },
    ],
  },
  {
    title: "治理",
    items: [
      { href: "/app/observability", label: "监控与 Trace" },
      { href: "/app/governance", label: "AI 治理" },
      { href: "/app/settings", label: "系统设置" },
    ],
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
