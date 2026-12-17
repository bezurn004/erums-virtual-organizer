// WS /live: the API sends a short event whenever ingest stores a docking,
// snapshot, trade or inventory change. Each event refreshes the data on
// screen (TanStack Query keeps the old data until the new arrives).
import { type QueryClient, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

export type LiveStatus = "connecting" | "live" | "offline";

export interface LiveEvent {
  type: string;
  char?: string;
  id?: string;
  ts?: number;
}

export function liveUrl(loc: Location = window.location): string {
  return `${loc.protocol === "https:" ? "wss" : "ws"}://${loc.host}/live`;
}

/** Refetch everything on screen after a live event. A query still on its
 * first load would otherwise hand back that load's answer, which may have
 * been read before the event was stored, so such loads start again. */
export function refreshAll(client: QueryClient): Promise<void> {
  for (const q of client.getQueryCache().findAll({ fetchStatus: "fetching" })) {
    if (q.state.data === undefined) void q.cancel({ silent: true });
  }
  return client.invalidateQueries();
}

export function useLive(onEvent?: (e: LiveEvent) => void): LiveStatus {
  const client = useQueryClient();
  const [status, setStatus] = useState<LiveStatus>("connecting");

  useEffect(() => {
    let ws: WebSocket | null = null;
    let retry = 1000;
    let timer: ReturnType<typeof setTimeout> | undefined;
    let closed = false;

    const connect = () => {
      ws = new WebSocket(liveUrl());
      ws.onopen = () => {
        retry = 1000;
      };
      ws.onmessage = (msg) => {
        let e: LiveEvent;
        try {
          e = JSON.parse(String(msg.data));
        } catch {
          return;
        }
        if (e.type === "hello") return;
        if (e.type === "listening") {
          setStatus("live");
          return;
        }
        void refreshAll(client);
        onEvent?.(e);
      };
      ws.onclose = () => {
        setStatus("offline");
        if (closed) return;
        timer = setTimeout(connect, retry);
        retry = Math.min(retry * 2, 30_000);
      };
    };
    connect();
    return () => {
      closed = true;
      clearTimeout(timer);
      ws?.close();
    };
  }, [client, onEvent]);

  return status;
}
