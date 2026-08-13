"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth/context";
import { Sidebar } from "@/components/Sidebar";
import { Header } from "@/components/Header";
import { CommandPalette } from "@/components/command/CommandPalette";
import { Toaster } from "@/components/Toaster";
import { RealtimeProvider } from "@/providers/RealtimeProvider";
import { uiBus } from "@/lib/sdk/bus";

// The main application shell (Part 1, 2). Guards authentication, opens a single
// realtime connection for the whole app, and mounts the global command palette
// and toaster. The persistent sidebar + header wrap the routed page content.
export default function AppLayout({ children }: { children: React.ReactNode }) {
  const { me, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !me) router.replace("/login");
  }, [loading, me, router]);

  // sdk.ui.workspace() / the "Switch Workspace" command route to the selector.
  useEffect(() => uiBus.on("workspace:switch", () => router.push("/workspaces")), [router]);

  if (loading || !me) {
    return <div className="flex h-screen items-center justify-center text-slate-400">Loading AMBR…</div>;
  }

  return (
    <RealtimeProvider>
      <div className="flex h-screen overflow-hidden">
        <Sidebar />
        <div className="flex flex-1 flex-col overflow-hidden">
          <Header />
          <main className="flex-1 overflow-y-auto p-6">{children}</main>
        </div>
      </div>
      <CommandPalette />
      <Toaster />
    </RealtimeProvider>
  );
}
