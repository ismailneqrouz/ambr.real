"use client";

import { useMemo } from "react";
import { useAuth } from "@/lib/auth/context";
import { hasAll, hasAny, hasPermission } from "@/lib/permissions";

// Permission hook (Part 4). Reflects the backend-resolved permission set.
export function usePermissions() {
  const { me } = useAuth();
  const permissions = useMemo(() => me?.permissions ?? [], [me]);

  return useMemo(
    () => ({
      permissions,
      can: (p: string | null | undefined) => hasPermission(permissions, p),
      canAny: (p: string[]) => hasAny(permissions, p),
      canAll: (p: string[]) => hasAll(permissions, p),
    }),
    [permissions],
  );
}
