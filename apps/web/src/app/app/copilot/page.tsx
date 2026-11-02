"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";

import { LoginPanel } from "@/components/common/login-panel";
import { StatusBadge, formatStatusLabel } from "@/components/common/status-badge";
import { ExecutionTimeline } from "@/components/execution/timeline";
import { useAuthSession } from "@/hooks/use-auth-session";
import { useTaskEvents } from "@/hooks/use-task-events";
import { apiClient } from "@/lib/api/client";
import type { Agent, Task } from "@/lib/api/types-domain";
import {
  extractTextFromUploadFile,
  isSupportedMeetingUpload,
  MEETING_UPLOAD_ACCEPT,
} from "@/lib/files/extract-upload-text";
import { formatAgentName, formatBusinessObjectType } from "@/lib/i18n/labels";

type ContextBuild = {
  knowledge: Array<{ space_name: string; hits: Array<{ content: string; score: number }> }>;
  business_objects: Array<{ object_type: string; name?: string | null; source_id?: string | null }>;
  filtered_out: string[];
};

const PRESETS = [
  "帮我处理 CUS10001 订单 SO20261030001 物流滞留投诉",
  "X100 售后政策是什么？",
  "写一篇 X100 智能电热水壶公众号种草文案",
  "请根据附件整理会议纪要并提取行动项",
];

const DEFAULT_MEETING_PROMPT = "请根据上传的会议文档整理纪要并提取行动项";

export default function CopilotPage() {
  const { user, loading, refresh } = useAuthSession();
  const [agents, setAgents] = useState<Agent[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [prompt, setPrompt] = useState("");
  const [agentId, setAgentId] = useState<string>("");
  const [activeTaskId, setActiveTaskId] = useState<string | null>(null);
  const [context, setContext] = useState<ContextBuild | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [meetingFile, setMeetingFile] = useState<File | null>(null);
  const [meetingTranscript, setMeetingTranscript] = useState("");
  const [meetingFileBusy, setMeetingFileBusy] = useState(false);
  const promptRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { timeline, status, connected, setTimeline, setStatus } = useTaskEvents(
    activeTaskId,
    Boolean(activeTaskId),
  );

  useEffect(() => {
    if (!user) return;
    let cancelled = false;
    Promise.all([apiClient.get<Agent[]>("/agents"), apiClient.get<Task[]>("/tasks")])
      .then(([agentData, taskData]) => {
        if (cancelled) return;
        setAgents(agentData);
        setTasks(taskData);
        const preferred =
          agentData.find((item) => item.code === "customer-service-agent")
          ?? agentData.find((item) => item.code === "knowledge-agent")
          ?? agentData[0];
        setAgentId(preferred?.id ?? "");
        setError(null);
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message);
      });
    return () => {
      cancelled = true;
    };
  }, [user]);

  const conversations = useMemo(() => tasks.slice(0, 12), [tasks]);
  const activeTask = tasks.find((task) => task.id === activeTaskId) ?? null;
  const selectedAgent = agents.find((item) => item.id === agentId);
  const isMeetingAgentSelected = selectedAgent?.code === "meeting-agent";
  const canSubmit =
    Boolean(agentId) && (Boolean(prompt.trim()) || Boolean(meetingTranscript.trim()));

  function clearMeetingAttachment() {
    setMeetingFile(null);
    setMeetingTranscript("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  }

  function startNewSession() {
    setActiveTaskId(null);
    setTimeline([]);
    setStatus(null);
    setContext(null);
    setPrompt("");
    clearMeetingAttachment();
    setError(null);
    window.requestAnimationFrame(() => {
      promptRef.current?.focus();
      promptRef.current?.scrollIntoView({ behavior: "smooth", block: "center" });
    });
  }

  async function onPickMeetingFile(file: File | null) {
    if (!file) {
      clearMeetingAttachment();
      return;
    }
    if (!isSupportedMeetingUpload(file)) {
      setError("仅支持 .txt / .md / .docx 会议文档");
      clearMeetingAttachment();
      return;
    }
    setMeetingFileBusy(true);
    setError(null);
    try {
      const text = await extractTextFromUploadFile(file);
      if (!text.trim()) {
        throw new Error("未能从文件中提取到文本");
      }
      setMeetingFile(file);
      setMeetingTranscript(text);
      if (!prompt.trim()) {
        setPrompt(DEFAULT_MEETING_PROMPT);
      }
      const meetingAgent = agents.find((item) => item.code === "meeting-agent");
      if (meetingAgent) {
        setAgentId(meetingAgent.id);
      }
    } catch (err) {
      clearMeetingAttachment();
      setError(err instanceof Error ? err.message : "读取文件失败");
    } finally {
      setMeetingFileBusy(false);
    }
  }

  async function runPrompt() {
    if (!agentId || !canSubmit) return;
    setBusy(true);
    try {
      const selected = agents.find((item) => item.id === agentId);
      const effectivePrompt = prompt.trim() || DEFAULT_MEETING_PROMPT;
      const hasMeetingUpload = Boolean(meetingTranscript.trim());
      const isKnowledge = /售后政策|知识库|是什么/.test(effectivePrompt);
      const isCs = /投诉|客诉|滞留|运单|工单|CUS\d+|SO20/.test(effectivePrompt);
      const isData = /统计|销售额|订单量|数据分析|汇总/.test(effectivePrompt);
      // 竞品/调研优先于「数据分析」，避免「冰丝短袖竞品分析」误走内部订单统计
      const isResearch = /竞品|市场研究|调研|对比.*市场|web.?search|品类分析|品牌对比/i.test(
        effectivePrompt,
      );
      const isContent = /文案|种草|公众号|小红书|内容运营|写一篇/.test(effectivePrompt);
      const isMeeting =
        hasMeetingUpload ||
        selected?.code === "meeting-agent" ||
        /会议|纪要|周会|行动项|待办/.test(effectivePrompt);
      const resolvedAgent =
        agents.find((item) =>
          isCs && !hasMeetingUpload
            ? item.code === "customer-service-agent"
            : isMeeting
              ? item.code === "meeting-agent"
              : isContent
                ? item.code === "content-agent"
                : isKnowledge
                  ? item.code === "knowledge-agent"
                  : isResearch
                    ? item.code === "research-agent"
                    : isData
                      ? item.code === "data-agent"
                      : item.code === selected?.code,
        ) ?? selected;
      if (resolvedAgent && selected && resolvedAgent.id !== selected.id) {
        setStatus(`已按提问改派：${resolvedAgent.name || resolvedAgent.code}`);
      }

      const contextQuery = hasMeetingUpload
        ? `${effectivePrompt}\n\n${meetingTranscript.slice(0, 800)}`
        : effectivePrompt;
      const contextData = await apiClient.post<ContextBuild>("/context/build", {
        query: contextQuery,
        agent_id: resolvedAgent?.id,
      });
      setContext(contextData);

      const customerNo = effectivePrompt.match(/CUS\d+/i)?.[0]?.toUpperCase();
      const orderNo = effectivePrompt.match(/SO\d+/i)?.[0]?.toUpperCase();
      const trackingNo = effectivePrompt.match(/(?:SF|YT|JD)\d+/i)?.[0]?.toUpperCase();
      const needsCsDemo =
        resolvedAgent?.code === "customer-service-agent" &&
        /投诉|客诉|滞留|物流|包裹|运单|查一下订单|查订单/.test(effectivePrompt) &&
        !customerNo &&
        !orderNo &&
        !trackingNo;
      const meetingTitle =
        meetingFile?.name.replace(/\.(txt|md|markdown|docx)$/i, "") ||
        effectivePrompt.slice(0, 80);
      const taskTitle = hasMeetingUpload
        ? `会议纪要：${meetingTitle}`.slice(0, 120)
        : effectivePrompt.slice(0, 120);
      const task = await apiClient.post<Task>("/tasks", {
        title: taskTitle,
        description: "由 Copilot 发起",
        agent_id: resolvedAgent?.id,
        risk_level: resolvedAgent?.risk_level ?? "R2",
        input: {
          query: effectivePrompt,
          customer: effectivePrompt.includes("ACME") ? "ACME" : undefined,
          product: effectivePrompt.includes("X100") ? "X100" : undefined,
          quantity: effectivePrompt.includes("500") ? 500 : undefined,
          customer_no: customerNo || (needsCsDemo ? "CUS10001" : undefined),
          order_no: orderNo || (needsCsDemo ? "SO20261030001" : undefined),
          tracking_no: trackingNo || (needsCsDemo ? "SF123456789" : undefined),
          ...(hasMeetingUpload
            ? {
                transcript: meetingTranscript,
                notes: meetingTranscript,
                text: meetingTranscript,
                title: meetingTitle,
                meeting_title: meetingTitle,
                source_file: meetingFile?.name,
              }
            : {}),
        },
        auto_start: true,
      });
      setActiveTaskId(task.id);
      setStatus(task.status);
      const timelineData = await apiClient.get(`/tasks/${task.id}/timeline`);
      setTimeline(timelineData as never);
      const refreshed = await apiClient.get<Task[]>("/tasks");
      setTasks(refreshed);
      setError(null);
      clearMeetingAttachment();
    } catch (err) {
      const message = err instanceof Error ? err.message : "发起失败";
      // Safari / some browsers surface network abort as "Load failed"
      setError(
        message === "Load failed" || message === "Failed to fetch"
          ? "请求失败：请确认 API 已启动（默认 http://localhost:8002），或查看任务是否因检索内容写入失败"
          : message,
      );
    } finally {
      setBusy(false);
    }
  }

  async function openConversation(taskId: string) {
    setActiveTaskId(taskId);
    try {
      const [task, timelineData] = await Promise.all([
        apiClient.get<Task>(`/tasks/${taskId}`),
        apiClient.get(`/tasks/${taskId}/timeline`),
      ]);
      setStatus(task.status);
      setTimeline(timelineData as never);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    }
  }

  if (loading) return <p className="text-sm text-muted">加载中…</p>;
  if (!user) {
    return (
      <div className="space-y-4">
        <h1 className="text-2xl font-semibold">AI Copilot</h1>
        <LoginPanel onSuccess={() => void refresh()} />
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold text-ink">AI Copilot</h1>
          <p className="mt-1 text-sm text-muted">
            在下方输入需求并发起任务；左侧为历史任务会话。实时推送{" "}
            {connected ? "已连接" : "轮询中"}。
          </p>
        </div>
        <button
          type="button"
          className="border border-ink bg-ink px-4 py-2 text-sm text-white"
          onClick={startNewSession}
        >
          新建会话
        </button>
      </div>
      {error ? <p className="text-sm text-danger">{error}</p> : null}

      {/* Composer first — always above the fold */}
      <section className="space-y-3 border border-line bg-panel p-4">
        <div className="text-sm font-medium text-ink">新建任务</div>
        <div className="flex flex-wrap gap-2">
          {PRESETS.map((item) => (
            <button
              key={item}
              type="button"
              className="border border-line px-2 py-1 text-xs hover:border-ink"
              onClick={() => {
                setPrompt(item);
                promptRef.current?.focus();
              }}
            >
              {item}
            </button>
          ))}
        </div>
        <textarea
          ref={promptRef}
          className="min-h-24 w-full border border-line bg-white p-3 text-sm"
          placeholder={
            isMeetingAgentSelected
              ? "可粘贴会议原文，或上传 .txt / .md / .docx…"
              : "描述要交给 AI 员工处理的事情，例如：帮我处理 CUS10001 物流投诉…"
          }
          value={prompt}
          onChange={(event) => setPrompt(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
              event.preventDefault();
              void runPrompt();
            }
          }}
        />
        <div
          className={`rounded border border-dashed p-3 ${
            isMeetingAgentSelected ? "border-ink/40 bg-surface/40" : "border-line"
          }`}
        >
          <div className="flex flex-wrap items-center gap-3">
            <input
              ref={fileInputRef}
              type="file"
              accept={MEETING_UPLOAD_ACCEPT}
              className="hidden"
              onChange={(event) => {
                const file = event.target.files?.[0] ?? null;
                void onPickMeetingFile(file);
              }}
            />
            <button
              type="button"
              className="border border-line bg-white px-3 py-1.5 text-sm disabled:opacity-60"
              disabled={busy || meetingFileBusy}
              onClick={() => fileInputRef.current?.click()}
            >
              {meetingFileBusy ? "读取中…" : "上传会议文档"}
            </button>
            <span className="text-xs text-muted">支持 .txt / .md / .docx（会议文档 Agent）</span>
            {meetingFile ? (
              <button
                type="button"
                className="text-xs text-primary"
                onClick={clearMeetingAttachment}
              >
                移除附件
              </button>
            ) : null}
          </div>
          {meetingFile ? (
            <div className="mt-2 text-sm text-ink">
              已附加：{meetingFile.name}
              <span className="text-muted">
                {" "}
                · 已提取 {meetingTranscript.length.toLocaleString("zh-CN")} 字
              </span>
              <pre className="mt-2 max-h-28 overflow-auto whitespace-pre-wrap rounded border border-line bg-white p-2 text-xs text-muted">
                {meetingTranscript.slice(0, 600)}
                {meetingTranscript.length > 600 ? "…" : ""}
              </pre>
            </div>
          ) : null}
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <select
            className="border border-line bg-white px-3 py-2 text-sm"
            value={agentId}
            onChange={(event) => setAgentId(event.target.value)}
            aria-label="选择 AI 员工"
          >
            {agents.map((agent) => (
              <option key={agent.id} value={agent.id}>
                {formatAgentName(agent)}
              </option>
            ))}
          </select>
          <button
            type="button"
            className="border border-ink bg-ink px-4 py-2 text-sm text-white disabled:opacity-60"
            disabled={busy || meetingFileBusy || !canSubmit}
            onClick={() => void runPrompt()}
          >
            {busy ? "执行中…" : "发起任务"}
          </button>
          <span className="text-xs text-muted">⌘/Ctrl + Enter 发送</span>
          {activeTaskId ? (
            <Link href={`/app/tasks/${activeTaskId}`} className="text-sm text-primary">
              打开任务控制台
            </Link>
          ) : null}
        </div>
      </section>

      <div className="grid gap-4 xl:grid-cols-[240px_minmax(0,1fr)_280px]">
        <aside className="border border-line bg-panel p-3">
          <div className="mb-3 flex items-center justify-between gap-2">
            <div className="text-sm font-medium">历史会话</div>
            <button
              type="button"
              className="text-xs text-primary"
              onClick={startNewSession}
            >
              + 新建
            </button>
          </div>
          <div className="space-y-2">
            {conversations.map((task) => (
              <button
                key={task.id}
                type="button"
                className={`w-full border px-3 py-2 text-left text-sm ${
                  activeTaskId === task.id ? "border-ink bg-surface" : "border-line"
                }`}
                onClick={() => void openConversation(task.id)}
              >
                <div className="line-clamp-2 font-medium text-ink">{task.title}</div>
                <div className="mt-1 flex items-center justify-between gap-2">
                  <span className="text-xs text-muted">
                    {formatStatusLabel(task.current_step ?? "—")}
                  </span>
                  <StatusBadge status={task.status} />
                </div>
              </button>
            ))}
            {!conversations.length ? (
              <p className="text-xs text-muted">暂无历史，在上方输入后发起任务。</p>
            ) : null}
          </div>
        </aside>

        <section className="space-y-4 border border-line bg-panel p-4">
          <div className="flex items-center justify-between">
            <h2 className="font-medium">执行时间线</h2>
            {status ? <StatusBadge status={status} /> : null}
          </div>
          {activeTaskId ? (
            <ExecutionTimeline events={timeline} />
          ) : (
            <p className="text-sm text-muted">发起任务或点选历史会话后，这里展示执行过程。</p>
          )}
        </section>

        <aside className="space-y-4 border border-line bg-panel p-4">
          <h2 className="font-medium">上下文面板</h2>
          {activeTask ? (
            <div className="text-xs text-muted">
              任务 {activeTask.id.slice(0, 8)} · {formatStatusLabel(activeTask.status)}
            </div>
          ) : null}
          <div>
            <div className="text-xs text-muted">知识命中</div>
            <div className="mt-2 space-y-2 text-sm">
              {(context?.knowledge || []).flatMap((space) =>
                space.hits.slice(0, 2).map((hit, index) => (
                  <div key={`${space.space_name}-${index}`} className="border border-line p-2">
                    <div className="text-xs text-muted">
                      {space.space_name} · {hit.score}
                    </div>
                    <div className="mt-1 line-clamp-4">{hit.content}</div>
                  </div>
                )),
              )}
              {!context?.knowledge?.length ? <p className="text-sm text-muted">暂无知识命中</p> : null}
            </div>
          </div>
          <div>
            <div className="text-xs text-muted">业务对象</div>
            <div className="mt-2 space-y-2 text-sm">
              {(context?.business_objects || []).map((item) => (
                <div key={`${item.object_type}-${item.source_id}`} className="border border-line p-2">
                  {formatBusinessObjectType(item.object_type)} · {item.name || item.source_id}
                </div>
              ))}
              {!context?.business_objects?.length ? (
                <p className="text-sm text-muted">暂无业务对象</p>
              ) : null}
            </div>
          </div>
        </aside>
      </div>
    </div>
  );
}
