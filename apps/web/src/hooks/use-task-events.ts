"use client";

import { useEffect, useRef, useState } from "react";

import { getAccessToken } from "@/lib/api/auth";
import type { TimelineEvent } from "@/components/execution/timeline";

const DEFAULT_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8002/api/v1";

type TaskEventPayload = {
  status?: string;
  current_step?: string | null;
  timeline?: TimelineEvent[];
};

export function useTaskEvents(taskId: string | null, enabled = true) {
  const [timeline, setTimeline] = useState<TimelineEvent[]>([]);
  const [status, setStatus] = useState<string | null>(null);
  const [connected, setConnected] = useState(false);
  const sourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    if (!taskId || !enabled) return;
    const token = getAccessToken();
    // EventSource cannot set Authorization header; use token query for SSE only.
    const url = `${DEFAULT_BASE_URL}/tasks/${taskId}/events${token ? `?access_token=${encodeURIComponent(token)}` : ""}`;
    const source = new EventSource(url);
    sourceRef.current = source;
    source.addEventListener("open", () => setConnected(true));
    source.addEventListener("task.updated", (event) => {
      try {
        const data = JSON.parse((event as MessageEvent).data) as {
          payload?: TaskEventPayload;
        };
        if (data.payload?.timeline) setTimeline(data.payload.timeline);
        if (data.payload?.status) setStatus(data.payload.status);
      } catch {
        // ignore malformed frames
      }
    });
    source.addEventListener("error", () => setConnected(false));
    return () => {
      source.close();
      sourceRef.current = null;
      setConnected(false);
    };
  }, [taskId, enabled]);

  return { timeline, status, connected, setTimeline, setStatus };
}
