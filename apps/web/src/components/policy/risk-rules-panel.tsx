"use client";

import Link from "next/link";

export const RISK_RULES = [
  { level: "R0", meaning: "公共知识读取", action: "自动执行", reviewable: false },
  { level: "R1", meaning: "内部信息查询", action: "自动执行", reviewable: false },
  { level: "R2", meaning: "内容生成", action: "自动执行", reviewable: false },
  { level: "R3", meaning: "业务数据修改", action: "权限检查后执行", reviewable: true },
  { level: "R4", meaning: "对外发送（邮件/消息等）", action: "默认人工审批", reviewable: true },
  { level: "R5", meaning: "财务 / 合同 / 付款 / 核心数据", action: "强制审批", reviewable: true },
] as const;

export type RiskLevelCode = (typeof RISK_RULES)[number]["level"];

type Props = {
  compact?: boolean;
  /** 当前选中的风险等级（用于筛选审批） */
  selected?: string | null;
  /** 详情页只高亮、不可点选时使用 */
  highlight?: string | null;
  /** 点击风险卡片；自动执行等级也会回调，由调用方决定是否筛选 */
  onSelect?: (level: RiskLevelCode, reviewable: boolean) => void;
};

export function RiskRulesPanel({
  compact = false,
  selected = null,
  highlight = null,
  onSelect,
}: Props) {
  const activeLevel = selected ?? highlight;

  return (
    <section className="border border-line bg-panel p-4">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h2 className="font-medium text-ink">风险规则（R0–R5）</h2>
          {!compact ? (
            <p className="mt-1 text-sm text-muted">
              Agent 每一步动作都会评定风险；达到需审批等级时进入审批，而不是直接执行。
            </p>
          ) : (
            <p className="mt-1 text-xs text-muted">
              点击 R3–R5 可筛选对应待审任务；R0–R2 为自动执行，不进入审批队列。
            </p>
          )}
        </div>
        <Link href="/app/governance" className="text-xs text-primary">
          治理与策略
        </Link>
      </div>
      <div
        className={`mt-3 grid gap-2 ${
          compact ? "md:grid-cols-2 xl:grid-cols-3" : "md:grid-cols-2 xl:grid-cols-3"
        }`}
      >
        {RISK_RULES.map((rule) => {
          const active = activeLevel === rule.level;
          const interactive = Boolean(onSelect);
          const className = `border px-3 py-2 text-left text-sm transition-colors ${
            active ? "border-ink bg-surface" : "border-line bg-white/50"
          } ${
            interactive
              ? rule.reviewable
                ? "cursor-pointer hover:border-ink/60"
                : "cursor-pointer hover:border-line"
              : ""
          }`;

          if (interactive) {
            return (
              <button
                key={rule.level}
                type="button"
                className={className}
                aria-pressed={active}
                onClick={() => onSelect?.(rule.level, rule.reviewable)}
              >
                <div className="font-semibold text-ink">
                  {rule.level} · {rule.meaning}
                </div>
                <div className="mt-1 text-xs text-muted">执行策略：{rule.action}</div>
                {rule.reviewable ? (
                  <div className="mt-1 text-[11px] text-primary">可筛选待审任务</div>
                ) : (
                  <div className="mt-1 text-[11px] text-muted">不进入审批队列</div>
                )}
              </button>
            );
          }

          return (
            <div key={rule.level} className={className}>
              <div className="font-semibold text-ink">
                {rule.level} · {rule.meaning}
              </div>
              <div className="mt-1 text-xs text-muted">执行策略：{rule.action}</div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
