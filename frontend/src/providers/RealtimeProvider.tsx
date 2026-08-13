"use client";

// Global realtime provider (Part 5). Opens ONE WebSocket for the whole app (via
// the shared `openRealtime` transport), tracks connection status, keeps a rolling
// event log, and lets any component subscribe to live events by type prefix —
// no page opens its own socket, and nothing polls.

import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { openRealtime } from "@/lib/api/ai-services";
import type { RealtimeEvent } from "@/lib/api/ai-types";
import { useAuth } from "@/lib/auth/context";

type ConnectionStatus = "connecting" | "live" | "offline";
type Handler = (event: RealtimeEvent) => void;

interface RealtimeState {
  status: ConnectionStatus;
  events: RealtimeEvent[];
  subscribe: (prefix: string, handler: Handler) => () => void;
}

const RealtimeContext = createContext<RealtimeState | null>(null);

export function RealtimeProvider({ children }: { children: React.ReactNode }) {
  const { me, activeWorkspace } = useAuth();
  const [status, setStatus] = useState<ConnectionStatus>("offline");
  const [events, setEvents] = useState<RealtimeEvent[]>([]);
  const handlers = useRef<Map<string, Set<Handler>>>(new Map());

  const subscribe = useCallback((prefix: string, handler: Handler) => {
    const set = handlers.current.get(prefix) ?? new Set();
    set.add(handler);
    handlers.current.set(prefix, set);
    return () => set.delete(handler);
  }, []);

  useEffect(() => {
    if (!me || !activeWorkspace) {
      setStatus("offline");
      return;
    }
    setStatus("connecting");
    const close = openRealtime((event) => {
      if (event.type === "ai.realtime.connected") {
        setStatus("live");
        return;
      }
      if (event.type === "ai.realtime.heartbeat") return;
      setStatus("live");
      setEvents((prev) => [event, ...prev].slice(0, 200));
      // Fan out to prefix subscribers.
      handlers.current.forEach((set, prefix) => {
        if (event.type.startsWith(prefix)) set.forEach((h) => h(event));
      });
    });
    // Mocks stream emits immediately; live mode flips to "live" on connect frame.
    const t = setTimeout(() => setStatus((s) => (s === "connecting" ? "live" : s)), 1500);
    return () => {
      clearTimeout(t);
      close();
      setStatus("offline");
    };
  }, [me, activeWorkspace]);

  return (
    <RealtimeContext.Provider value={{ status, events, subscribe }}>
      {children}
    </RealtimeContext.Provider>
  );
}

export function useRealtime(): RealtimeState {
  const ctx = useContext(RealtimeContext);
  if (!ctx) throw new Error("useRealtime must be used within RealtimeProvider");
  return ctx;
}

// Convenience hook: run a handler for events whose type starts with `prefix`.
export function useRealtimeEvent(prefix: string, handler: Handler) {
  const { subscribe } = useRealtime();
  useEffect(() => subscribe(prefix, handler), [prefix, handler, subscribe]);
}
