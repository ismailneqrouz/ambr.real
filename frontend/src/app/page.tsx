"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth/context";

// Entry router: send authenticated users into the app, others to login.
export default function Home() {
  const { me, loading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (loading) return;
    router.replace(me ? "/dashboard" : "/login");
  }, [me, loading, router]);

  return (
    <div className="flex h-screen items-center justify-center text-slate-400">
      Loading AMBR…
    </div>
  );
}
