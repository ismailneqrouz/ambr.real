// Client-side permission helpers (Part 4).
//
// The backend is the source of truth: `me.permissions` is resolved server-side
// and returned by /me. The frontend only *reflects* it — hiding modules and
// actions the role can't use. This never grants access; the API re-checks every
// call, so a hidden button and a forged request both fail server-side.

export function hasPermission(permissions: string[], required: string | null | undefined): boolean {
  if (!required) return true;
  return permissions.includes(required);
}

export function hasAny(permissions: string[], required: string[]): boolean {
  return required.some((p) => permissions.includes(p));
}

export function hasAll(permissions: string[], required: string[]): boolean {
  return required.every((p) => permissions.includes(p));
}
