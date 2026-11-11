import { describe, it, expect } from "vitest";
import { verdictLabel } from "@/lib/api";

describe("verdictLabel helper", () => {
  it("formats WRONG_ANSWER to readable title case", () => {
    expect(verdictLabel("WRONG_ANSWER")).toBe("Wrong answer");
  });

  it("formats TIME_LIMIT_EXCEEDED to readable title case", () => {
    expect(verdictLabel("TIME_LIMIT_EXCEEDED")).toBe("Time limit exceeded");
  });

  it("handles single-word verdicts like ACCEPTED", () => {
    expect(verdictLabel("ACCEPTED")).toBe("Accepted");
  });
});

