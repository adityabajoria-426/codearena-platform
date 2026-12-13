import { afterEach, describe, expect, it, vi } from "vitest";
import { draftKey, readDraft } from "@/lib/drafts";

const problem = {
  id: 7,
  current_version: 2,
  starter: { python: "# Start", cpp: "// Start" },
};

afterEach(() => {
  vi.restoreAllMocks();
  localStorage.clear();
});

describe("Workspace drafts", () => {
  it("preserves an intentionally cleared draft when viewing a saved submission", () => {
    localStorage.setItem("arena:draft:alice:7:2:python", "");
    const draft = readDraft("alice", problem, "python", null, "print(11)");
    expect(draft).toMatchObject({ code: "", saved: true });
    expect(localStorage.getItem(draft.key)).toBe("");
  });

  it("keeps accounts, versions, languages and timed attempts separate", () => {
    localStorage.setItem(
      draftKey("alice", problem, "python", "a"),
      "my answer",
    );
    expect(readDraft("alice", problem, "python", "a").code).toBe("my answer");
    expect(readDraft("alice", problem, "python", null).code).toBe("# Start");
    expect(readDraft("alice", problem, "python", "b").code).toBe("# Start");
    expect(readDraft("bob", problem, "python", "a").code).toBe("# Start");
    expect(readDraft("alice", problem, "cpp", "a").code).toBe("// Start");
    expect(
      readDraft("alice", { ...problem, current_version: 3 }, "python", "a")
        .code,
    ).toBe("# Start");
  });

  it("opens saved code without writing to storage", () => {
    const draft = readDraft("alice", problem, "python", null, "print(11)");
    expect(draft).toMatchObject({ code: "print(11)", saved: false });
    expect(localStorage.getItem(draft.key)).toBeNull();
  });

  it("still displays the starter when browser storage is blocked", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new Error("blocked");
    });
    expect(readDraft("alice", problem, "python", null)).toMatchObject({
      code: "# Start",
      saved: false,
    });
  });
});
