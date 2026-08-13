"use client";

import { usePermissions } from "@/hooks/usePermissions";

// Declarative permission gate (Part 4). Renders children only if the current
// role holds the permission; otherwise renders `fallback` (default nothing).
export function Can({
  permission,
  anyOf,
  fallback = null,
  children,
}: {
  permission?: string;
  anyOf?: string[];
  fallback?: React.ReactNode;
  children: React.ReactNode;
}) {
  const { can, canAny } = usePermissions();
  const allowed = anyOf ? canAny(anyOf) : can(permission);
  return <>{allowed ? children : fallback}</>;
}
