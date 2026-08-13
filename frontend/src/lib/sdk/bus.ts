// A tiny global event bus so the frontend SDK (`sdk.ui.*`) can trigger UI from
// anywhere — including non-React code — without prop-drilling. Providers
// subscribe; the SDK emits.

type Listener = (payload: unknown) => void;

class UiBus {
  private listeners = new Map<string, Set<Listener>>();

  on(event: string, listener: Listener): () => void {
    const set = this.listeners.get(event) ?? new Set();
    set.add(listener);
    this.listeners.set(event, set);
    return () => set.delete(listener);
  }

  emit(event: string, payload?: unknown): void {
    this.listeners.get(event)?.forEach((l) => l(payload));
  }
}

export const uiBus = new UiBus();

export interface ToastPayload {
  title: string;
  body?: string;
  level?: "info" | "success" | "warning" | "error";
}
