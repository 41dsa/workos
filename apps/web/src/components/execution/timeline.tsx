import { StatusBadge } from "@/components/common/status-badge";

export type TimelineEvent = {
  kind: string;
  title?: string;
  status?: string;
  tool_code?: string;
  step_id?: string;
  type?: string;
  risk_level?: string;
  output?: unknown;
};

const STAGE_LABEL: Record<string, string> = {
  plan_step: "计划步骤",
  tool_call: "工具调用",
  reasoning: "推理",
  retrieval: "知识检索",
  skill: "技能",
  tool: "工具",
  approval: "审批",
};

export function ExecutionTimeline({ events }: { events: TimelineEvent[] }) {
  return (
    <div className="space-y-3">
      {events.map((event, index) => {
        const stage =
          event.kind === "tool_call"
            ? "工具"
            : STAGE_LABEL[event.type || event.kind] || event.kind;
        const detail =
          event.kind === "tool_call"
            ? event.tool_code || event.title || ""
            : event.title || event.step_id || "";
        const label = detail ? `${stage} · ${detail}` : stage;
        return (
          <div
            key={`${event.kind}-${event.step_id ?? event.tool_code ?? index}`}
            className="border-l-2 border-line pl-3 text-sm"
          >
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-medium text-ink">{label}</span>
              {event.status ? <StatusBadge status={event.status} /> : null}
              {event.risk_level ? (
                <span className="text-xs text-muted">风险 {event.risk_level}</span>
              ) : null}
            </div>
            {event.output ? (
              <pre className="mt-2 overflow-auto text-xs text-muted">
                {JSON.stringify(event.output, null, 2)}
              </pre>
            ) : null}
          </div>
        );
      })}
      {!events.length ? <p className="text-sm text-muted">等待执行事件…</p> : null}
    </div>
  );
}
