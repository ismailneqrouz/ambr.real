import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { Can } from "@/components/Can";

// Mock the auth context so <Can> reflects a fixed permission set.
vi.mock("@/lib/auth/context", () => ({
  useAuth: () => ({ me: { permissions: ["can_view_leads", "can_view_intelligence"] } }),
}));

describe("<Can> permission gate (Part 4)", () => {
  it("renders children when the permission is held", () => {
    render(
      <Can permission="can_view_leads">
        <span>visible</span>
      </Can>,
    );
    expect(screen.getByText("visible")).toBeInTheDocument();
  });

  it("renders fallback (nothing) when the permission is missing", () => {
    render(
      <Can permission="can_manage_users" fallback={<span>denied</span>}>
        <span>secret</span>
      </Can>,
    );
    expect(screen.queryByText("secret")).not.toBeInTheDocument();
    expect(screen.getByText("denied")).toBeInTheDocument();
  });

  it("supports anyOf", () => {
    render(
      <Can anyOf={["can_manage_users", "can_view_intelligence"]}>
        <span>any-visible</span>
      </Can>,
    );
    expect(screen.getByText("any-visible")).toBeInTheDocument();
  });
});
