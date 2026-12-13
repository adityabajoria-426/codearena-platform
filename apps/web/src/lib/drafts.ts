import type { ProblemDetail } from "./api";

type DraftProblem = Pick<ProblemDetail, "id" | "current_version" | "starter">;

export function draftKey(
  user: string,
  problem: DraftProblem,
  language: string,
  attempt: string | null,
) {
  const context = attempt ? ":assessment:" + attempt : "";
  return `arena:draft:${user}:${problem.id}:${problem.current_version}:${language}${context}`;
}

export function readDraft(
  user: string,
  problem: DraftProblem,
  language: string,
  attempt: string | null,
  submittedCode?: string,
) {
  const key = draftKey(user, problem, language, attempt);
  const fallback = submittedCode ?? problem.starter[language] ?? "";
  try {
    const stored = localStorage.getItem(key);
    return { key, language, code: stored ?? fallback, saved: stored !== null };
  } catch {
    return { key, language, code: fallback, saved: false };
  }
}
