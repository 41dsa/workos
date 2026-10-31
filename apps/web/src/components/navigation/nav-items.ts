import {
  hasAnyPermission,
  type AuthProfile,
  permissionKeysFromProfile,
} from "@/lib/auth/permissions";

export type NavItem = {
  href: string;
  label: string;
  /** Any matching permission shows the item. Empty = visible to all signed-in users. */
  anyOf?: Array<{ resource: string; action: string }>;
};

export type NavSection = {
  title: string;
  items: NavItem[];
};

/**
 * Product nav (IA target).
 * Demos / studio / observability / integrations / etc. stay as deep links; not listed.
 */
const NAV_SECTIONS_DEF: NavSection[] = [
  {
    title: "工作空间",
    items: [
      { href: "/app/workspace", label: "工作台" },
      {
        href: "/app/copilot",
        label: "AI Copilot",
        anyOf: [
          { resource: "task", action: "write" },
          { resource: "agent", action: "read" },
        ],
      },
      { href: "/app/tasks", label: "我的任务", anyOf: [{ resource: "task", action: "read" }] },
      {
        href: "/app/approvals",
        label: "审批中心",
        anyOf: [
          { resource: "approval", action: "read" },
          { resource: "approval", action: "decide" },
        ],
      },
    ],
  },
  {
    title: "AI 能力",
    items: [
      { href: "/app/agents", label: "AI 员工", anyOf: [{ resource: "agent", action: "read" }] },
      {
        href: "/app/knowledge",
        label: "企业知识",
        anyOf: [{ resource: "knowledge", action: "read" }],
      },
      {
        href: "/app/business",
        label: "业务中心",
        anyOf: [{ resource: "business_object", action: "read" }],
      },
    ],
  },
  {
    title: "平台管理",
    items: [
      {
        href: "/app/settings",
        label: "系统设置",
        anyOf: [
          { resource: "user", action: "read" },
          { resource: "role", action: "read" },
          { resource: "organization", action: "write" },
        ],
      },
      {
        href: "/app/runtimes",
        label: "运行时",
        // Align with API: runtime mutate uses agent:write; list uses agent:read for admins/operators.
        anyOf: [{ resource: "agent", action: "write" }],
      },
    ],
  },
];

function canSeeItem(item: NavItem, profile: AuthProfile | null): boolean {
  if (!item.anyOf?.length) return true;
  const keys = permissionKeysFromProfile(profile);
  return hasAnyPermission(keys, item.anyOf);
}

/** Filter sections by the signed-in user's RBAC keys (API still enforces). */
export function getNavSectionsForUser(profile: AuthProfile | null): NavSection[] {
  return NAV_SECTIONS_DEF.map((section) => ({
    title: section.title,
    items: section.items.filter((item) => canSeeItem(item, profile)),
  })).filter((section) => section.items.length > 0);
}

/** Unauthenticated / loading: show workspace shell only (pages still gate themselves). */
export function getNavSections(): NavSection[] {
  return getNavSectionsForUser(null).map((section) => ({
    ...section,
    items: section.items.filter((item) => !item.anyOf?.length),
  }));
}

export const NAV_SECTIONS: NavSection[] = NAV_SECTIONS_DEF;

export function navItemVisibleForTest(item: NavItem, profile: AuthProfile | null): boolean {
  return canSeeItem(item, profile);
}
