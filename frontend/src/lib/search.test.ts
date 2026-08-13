import { describe, expect, it } from "vitest";
import { fuzzyScore, search } from "@/lib/search";

describe("fuzzy search (Part 13)", () => {
  it("scores a contiguous substring highest", () => {
    expect(fuzzyScore("sales", "Sales")).toBeGreaterThan(0);
    expect(fuzzyScore("sal", "Sales")).toBeGreaterThan(fuzzyScore("ses", "Sales"));
  });

  it("matches subsequences and rejects non-subsequences", () => {
    expect(fuzzyScore("exq", "Execution Queue")).toBeGreaterThan(-1); // e-x...q subsequence
    expect(fuzzyScore("zzz", "Sales")).toBe(-1);
  });

  it("empty query keeps results", () => {
    expect(search("").length).toBeGreaterThan(0);
  });

  it("finds a navigation item by fuzzy match", () => {
    const results = search("intel");
    expect(results.some((r) => r.kind === "nav" && r.title === "Intelligence")).toBe(true);
  });

  it("ranks an exact title match first", () => {
    const results = search("dashboard");
    expect(results[0].title).toBe("Dashboard");
  });
});
