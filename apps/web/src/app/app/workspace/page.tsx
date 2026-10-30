import { ApiHealthBadge } from "@/components/common/api-health-badge";

export default function WorkspacePage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-ink">工作台</h1>
        <p className="mt-1 text-sm text-muted">
          Enterprise AI WorkOS 工程骨架已就绪。后续阶段将接入 Task / Agent / Approval 执行链。
        </p>
      </div>
      <div className="grid gap-4 md:grid-cols-4">
        {[
          { label: "AI 完成", value: "—" },
          { label: "待审批", value: "—" },
          { label: "执行中", value: "—" },
          { label: "节省人工", value: "—" },
        ].map((metric) => (
          <div key={metric.label} className="border border-line bg-panel p-4">
            <div className="text-xs text-muted">{metric.label}</div>
            <div className="mt-2 text-2xl font-semibold">{metric.value}</div>
          </div>
        ))}
      </div>
      <ApiHealthBadge />
    </div>
  );
}
