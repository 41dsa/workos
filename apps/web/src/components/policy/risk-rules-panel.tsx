import Link from "next/link";

const RISK_RULES = [
  { level: "R0", meaning: "公共知识读取", action: "自动执行" },
  { level: "R1", meaning: "内部信息查询", action: "自动执行" },
  { level: "R2", meaning: "内容生成", action: "自动执行" },
  { level: "R3", meaning: "业务数据修改", action: "权限检查后执行" },
  { level: "R4", meaning: "对外发送（邮件/消息等）", action: "默认人工审批" },
  { level: "R5", meaning: "财务 / 合同 / 付款 / 核心数据", action: "强制审批" },
] as const;

type Props = {
  compact?: boolean;
  highlight?: string | null;
};

export function RiskRulesPanel({ compact = false, highlight = null }: Props) {
  return (
    <section className="border border-line bg-panel p-4">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <h2 className="font-medium text-ink">风险规则（R0–R5）</h2>
          {!compact ? (
            <p className="mt-1 text-sm text-muted">
              Agent 每一步动作都会评定风险；达到 R4/R5 时进入审批，而不是直接执行。
            </p>
          ) : null}
        </div>
        <Link href="/app/governance" className="text-xs text-primary">
          治理与策略
        </Link>
      </div>
      <div className={`mt-3 grid gap-2 ${compact ? "md:grid-cols-2 xl:grid-cols-3" : "md:grid-cols-2 xl:grid-cols-3"}`}>
        {RISK_RULES.map((rule) => {
          const active = highlight === rule.level;
          return (
            <div
              key={rule.level}
              className={`border px-3 py-2 text-sm ${
                active ? "border-ink bg-surface" : "border-line bg-white/50"
              }`}
            >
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
