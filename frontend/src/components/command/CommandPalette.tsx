"use client";

// Universal command palette (Part 14) — the ⌘K surface. Fuzzy-searches commands,
// navigation, and entities; hides anything the role can't access; fully keyboard
// driven (↑/↓/↵/Esc). Opened via ⌘K, the header button, or `sdk.ui.command()`.

import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { COMMANDS, type Command } from "@/lib/commands";
import { fuzzyScore, search, type SearchResult } from "@/lib/search";
import { usePermissions } from "@/hooks/usePermissions";
import { uiBus } from "@/lib/sdk/bus";

type Row =
  | { kind: "command"; command: Command }
  | { kind: "result"; result: SearchResult };

export function CommandPalette() {
  const router = useRouter();
  const { can } = usePermissions();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  // Open via ⌘K / Ctrl-K and via the UI bus (header button, sdk.ui.command()).
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setOpen((v) => !v);
      }
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    const off = uiBus.on("command:open", (q) => {
      setQuery(typeof q === "string" ? q : "");
      setOpen(true);
    });
    return () => {
      window.removeEventListener("keydown", onKey);
      off();
    };
  }, []);

  useEffect(() => {
    if (open) setTimeout(() => inputRef.current?.focus(), 10);
    else {
      setQuery("");
      setActive(0);
    }
  }, [open]);

  const rows: Row[] = useMemo(() => {
    const commandRows: Row[] = COMMANDS.filter((c) => can(c.permission))
      .map((c) => ({ c, s: Math.max(fuzzyScore(query, c.title), fuzzyScore(query, c.keywords) * 0.6) }))
      .filter((x) => x.s > -1)
      .sort((a, b) => b.s - a.s)
      .slice(0, 6)
      .map((x) => ({ kind: "command", command: x.c }));
    const resultRows: Row[] = search(query)
      .filter((r) => can(r.permission))
      .slice(0, 8)
      .map((r) => ({ kind: "result", result: r }));
    return [...commandRows, ...resultRows];
  }, [query, can]);

  useEffect(() => setActive(0), [query]);

  function run(row: Row) {
    setOpen(false);
    if (row.kind === "command") {
      const a = row.command.action;
      if (a.type === "navigate") router.push(a.href);
      else uiBus.emit(a.event);
    } else if (row.result.href) {
      router.push(row.result.href);
    }
  }

  function onKeyDown(e: React.KeyboardEvent) {
    if (e.key === "ArrowDown") { e.preventDefault(); setActive((a) => Math.min(a + 1, rows.length - 1)); }
    if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    if (e.key === "Enter" && rows[active]) { e.preventDefault(); run(rows[active]); }
  }

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/50 pt-[12vh]" onClick={() => setOpen(false)}>
      <div className="w-full max-w-xl overflow-hidden rounded-2xl border border-surface-border bg-surface-soft shadow-2xl" onClick={(e) => e.stopPropagation()}>
        <input
          ref={inputRef}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={onKeyDown}
          placeholder="Search or run a command…"
          className="w-full border-b border-surface-border bg-transparent px-4 py-3.5 text-sm text-white outline-none placeholder:text-slate-500"
        />
        <div className="max-h-80 overflow-y-auto p-2">
          {rows.length === 0 && <div className="px-3 py-6 text-center text-sm text-slate-500">No matches</div>}
          {rows.map((row, i) => {
            const isActive = i === active;
            const icon = row.kind === "command" ? row.command.icon : row.result.icon;
            const title = row.kind === "command" ? row.command.title : row.result.title;
            const subtitle = row.kind === "command" ? "Command" : row.result.subtitle;
            return (
              <button
                key={i}
                onMouseEnter={() => setActive(i)}
                onClick={() => run(row)}
                className={`flex w-full items-center gap-3 rounded-lg px-3 py-2 text-left text-sm ${isActive ? "bg-brand-600/20 text-white" : "text-slate-300"}`}
              >
                <span className="text-base">{icon}</span>
                <span className="flex-1">
                  <span className="block">{title}</span>
                  <span className="block text-xs text-slate-500">{subtitle}</span>
                </span>
                {row.kind === "command" && <span className="text-[10px] uppercase tracking-wide text-slate-600">run</span>}
              </button>
            );
          })}
        </div>
        <div className="flex items-center justify-between border-t border-surface-border px-3 py-2 text-[10px] text-slate-600">
          <span>↑↓ navigate · ↵ open · esc close</span>
          <span>⌘K</span>
        </div>
      </div>
    </div>
  );
}
