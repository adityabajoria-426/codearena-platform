export type User = {
  id: string;
  name: string;
  handle: string;
  email: string;
  role: "student" | "faculty" | "recruiter" | "admin";
};
export type Problem = {
  id: number;
  slug: string;
  title: string;
  difficulty: string;
  topics: string[];
  kind: string;
  points: number;
  current_version: number;
  visibility: "public" | "private";
};
export type Sample = {
  stdin?: string;
  expected?: string;
  columns?: string[];
  rows?: unknown[][];
  dataset?: string;
};
export type ProblemDetail = Problem & {
  assessment_id?: string;
  statement: string;
  constraints: string;
  starter: Record<string, string>;
  samples: Sample[];
  time_limit: number;
  memory_limit: number;
  sql_schema?: string;
};
export type TestResult = {
  index?: number;
  sample?: boolean;
  verdict: string;
  stdout?: string;
  error?: string;
  expected?: unknown;
  expected_columns?: string[];
  ordered?: boolean;
  rows?: unknown[][];
  columns?: string[];
  runtime_ms?: number;
  memory_kb?: number;
  message?: string;
};
export type Submission = {
  id: string;
  problem_id: number;
  problem_title: string;
  problem_slug: string;
  language: string;
  mode: string;
  verdict: string;
  earned_points: number;
  max_points: number;
  created_at: string;
  finished_at?: string;
  source?: string;
  results?: TestResult[];
  contest_id?: string;
  assignment_id?: string;
  assessment_attempt_id?: string;
  assessment_id?: string;
  version_id: number;
};
export type Dashboard = {
  solved: number;
  points: number;
  submissions: number;
  accepted: number;
  streak: number;
  activity: Record<string, number>;
  topics: Record<string, number>;
  solved_ids: number[];
  recent: Submission[];
  recommendations: Problem[];
};
export type Contest = {
  id: string;
  title: string;
  description: string;
  starts_at: string;
  ends_at: string;
  status: string;
  problem_count: number;
  joined: boolean;
  participants: number;
  problems?: Problem[];
  standings?: {
    rank: number;
    handle: string;
    name: string;
    score: number;
    solved: number;
    penalty: number;
  }[];
};
export type ClassSummary = {
  id: string;
  title: string;
  owned: boolean;
  members: number;
};
export type Classroom = {
  id: string;
  title: string;
  owned: boolean;
  join_code?: string;
  assignments: {
    id: string;
    title: string;
    due_at: string;
    problems: Problem[];
  }[];
};
export type Report = {
  title: string;
  rows: {
    name: string;
    handle: string;
    solved: number;
    total: number;
    score: number;
    solved_ids: number[];
  }[];
};
export type Health = {
  status: string;
  judge_configured: boolean;
  languages: string[];
  sql_available: boolean;
  ai_configured: boolean;
};

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public requestId?: string,
    public retryAfter?: number,
  ) {
    super(message);
  }
}
export async function api<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch("/api" + path, {
    ...options,
    credentials: "same-origin",
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      "X-Code-Arena": "1",
      ...options.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = body.detail;
    const message = Array.isArray(detail)
      ? detail
          .map(
            (d: { msg: string; loc: string[] }) =>
              `${d.loc?.slice(1).join(" ")}: ${d.msg}`,
          )
          .join("; ")
      : detail;
    const requestId = response.headers.get("X-Request-ID") || undefined;
    if (response.status === 401 && path !== "/auth/login" && path !== "/me")
      window.dispatchEvent(new Event("arena:session-expired"));
    const reference =
      response.status >= 500 && requestId ? ` Reference: ${requestId}.` : "";
    throw new ApiError(
      response.status,
      (message || `Request failed (${response.status})`) + reference,
      requestId,
      Number(response.headers.get("Retry-After")) || undefined,
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
export const send = <T>(
  path: string,
  body: unknown,
  options: RequestInit = {},
) => api<T>(path, { method: "POST", body: JSON.stringify(body), ...options });
export const date = (s: string) =>
  new Date(s).toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
export const verdictLabel = (s: string) =>
  s
    .toLowerCase()
    .replaceAll("_", " ")
    .replace(/^./, (c) => c.toUpperCase());

export type LearningPath = {
  slug: string;
  title: string;
  description: string;
  level: string;
  minutes: number;
  enrolled: boolean;
  completed: number;
  total: number;
  next_slug: string | null;
  steps: { problem: Problem; title: string; lesson: string; solved: boolean }[];
};
export type LearningData = {
  paths: LearningPath[];
  daily_date: string;
  daily: (Problem & { solved: boolean }) | null;
};
export type AssessmentSummary = {
  id: string;
  title: string;
  organization: string;
  description: string;
  duration_minutes: number;
  opens_at: string;
  closes_at: string;
  problem_count: number;
  max_score: number;
};
export type AssessmentRow = {
  id: string;
  name: string;
  handle: string;
  label: string;
  state: string;
  started_at: string | null;
  expires_at: string | null;
  finished_at: string | null;
  solved: number;
  score: number;
  pending: number;
};
export type AssessmentDetail = AssessmentSummary & {
  owned: boolean;
  server_now: string;
  problems: Problem[];
  attempt?: {
    id: string;
    state: string;
    started_at: string | null;
    expires_at: string | null;
  };
  invites?: { id: string; label: string; claimed: boolean; revoked: boolean }[];
  report?: AssessmentRow[];
};
export type Operations = {
  alerts: string[];
  errors_24h: number;
  catalog_cache_seconds: number;
  errors: {
    id: string;
    component: string;
    operation: string;
    error_type: string;
    created_at: string;
  }[];
  queue_mode: string;
  counts: Record<string, number>;
  submissions_24h: number;
  oldest_queued_seconds: number;
  expired_leases: number;
  judge_configured: boolean;
  ai_configured: boolean;
  failures: {
    id: string;
    problem_id: number;
    attempts: number;
    created_at: string;
  }[];
  events: {
    id: number;
    actor: string;
    action: string;
    target: string;
    created_at: string;
  }[];
};
