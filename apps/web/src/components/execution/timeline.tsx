"use client";

import { useState } from "react";

import { StatusBadge } from "@/components/common/status-badge";
import {
  summarizeExecutionOutput,
  toolDisplayTitle,
} from "@/lib/execution/summarize-output";

export type TimelineEvent = {
  kind: string;
  title?: string;
  status?: string;
  tool_code?: string;
  step_id?: string;
  type?: string;
  risk_level?: string;
  output?: unknown;
  duration_ms?: number;
  error?: unknown;
};

const STAGE_LABEL: Record<string, string> = {
  plan_step: "计划步骤",
  tool_call: "工具调用",
  reasoning: "推理",
  retrieval: "知识检索",
  skill: "技能",
  tool: "工具",
  approval: "审批",
  runtime_draft: "起草回复",
  runtime_rag: "知识问答",
};

type Props = {
  events: TimelineEvent[];
  /** business=业务摘要（默认）；debug=默认展开原始输出 */
  mode?: "business" | "debug";
};

function EventBody({
  event,
  mode,
}: {
  event: TimelineEvent;
  mode: "business" | "debug";
}) {
  const [openRaw, setOpenRaw] = useState(mode === "debug");
  const summarized = summarizeExecutionOutput(event);
  const hasOutput = event.output != null;
  const hasError = event.error != null;

  if (!hasOutput && !hasError) return null;

  return (
    <div className="mt-2 space-y-2">
      {summarized ? (
        <div className="max-h-[28rem] overflow-auto rounded border border-line bg-surface/60 px-3 py-2 text-sm text-ink">
          <div>{summarized.summary}</div>
          {summarized.lines.length > 1 ? (
            <ul className="mt-2 space-y-2 text-xs text-muted">
              {summarized.lines.slice(1).map((line, index) => {
                const multiline = line.includes("\n") || line.length > 120;
                return (
                  <li
                    key={`${index}-${line.slice(0, 48)}`}
                    className={multiline ? "whitespace-pre-wrap text-ink leading-relaxed" : undefined}
                  >
                    {line}
                  </li>
                );
              })}
            </ul>
          ) : null}
        </div>
      ) : hasOutput && mode === "business" ? (
        <p className="text-xs text-muted">已完成，可展开查看技术明细。</p>
      ) : null}

      {hasError ? (
        <p className="text-xs text-danger">
          错误：{typeof event.error === "string" ? event.error : JSON.stringify(event.error)}
        </p>
      ) : null}

      {hasOutput ? (
        <div>
          <button
            type="button"
            className="text-xs text-primary"
            onClick={() => setOpenRaw((value) => !value)}
          >
            {openRaw ? "收起原始输出" : "查看原始输出（调试）"}
          </button>
          {openRaw ? (
            <pre className="mt-2 max-h-64 overflow-auto rounded border border-line bg-white p-2 text-xs text-muted">
              {JSON.stringify(event.output, null, 2)}
            </pre>
          ) : null}
        </div>
      ) : null}
    </div>
  );
}

export function ExecutionTimeline({ events, mode = "business" }: Props) {
  const hasPlanSteps = events.some((event) => event.kind === "plan_step");
  // 业务视图以计划步骤为主叙事，避免与 tool_call 重复刷屏；调试视图保留全量。
  const visibleEvents =
    mode === "business" && hasPlanSteps
      ? events.filter((event) => event.kind === "plan_step")
      : events;

  return (
    <div className="space-y-3">
      {visibleEvents.map((event, index) => {
        const stage =
          event.kind === "tool_call"
            ? "工具"
            : STAGE_LABEL[event.type || ""] ||
              STAGE_LABEL[event.kind] ||
              event.type ||
              event.kind;
        const detail =
          event.kind === "tool_call"
            ? toolDisplayTitle(event.tool_code, event.title)
            : event.title || toolDisplayTitle(event.tool_code) || event.step_id || "";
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
              {typeof event.duration_ms === "number" ? (
                <span className="text-xs text-muted">{event.duration_ms} ms</span>
              ) : null}
            </div>
            <EventBody event={event} mode={mode} />
          </div>
        );
      })}
      {!events.length ? <p className="text-sm text-muted">等待执行事件…</p> : null}
    </div>
  );
}
