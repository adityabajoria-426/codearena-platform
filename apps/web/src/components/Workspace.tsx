"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useSearchParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import {
  ChevronLeft,
  Play,
  Send,
  RotateCcw,
  Lightbulb,
  Check,
  Clock,
  Cpu,
  BookOpen,
  Code2,
  Bookmark,
} from "lucide-react";
import {
  api,
  send,
  ProblemDetail,
  Submission,
  User,
  Health,
  Problem,
  AssessmentDetail,
} from "@/lib/api";
import { readDraft } from "@/lib/drafts";
import { useResource, ErrorBox, Spinner, Tag } from "./ui";
import { ResultPanel } from "./Practice";
import Coach from "./Coach";
import { AssessmentClock } from "./Assessments";
const CodeEditor = dynamic(() => import("./CodeEditor"), {
  ssr: false,
  loading: () => <Spinner />,
});

export default function Workspace({
  slug,
  user,
}: {
  slug: string;
  user: User | null;
}) {
  const params = useSearchParams();
  const attempt = params.get("attempt");
  const { data: p, error } = useResource<ProblemDetail>(
    "/problems/" +
      slug +
      (attempt ? "?attempt=" + encodeURIComponent(attempt) : ""),
  );
  if (error) return <ErrorBox error={error} />;
  if (!p) return <Spinner />;
  return (
    <WorkspaceBody
      p={p}
      user={user}
      key={JSON.stringify([
        user?.id,
        p.id,
        p.current_version,
        attempt,
        params.get("contest"),
        params.get("assignment"),
      ])}
    />
  );
}

function WorkspaceBody({ p, user }: { p: ProblemDetail; user: User | null }) {
  const params = useSearchParams();
  const router = useRouter();
  const owner = user?.id ?? "guest";
  const attempt = params.get("attempt");
  const contest = params.get("contest");
  const assignment = params.get("assignment");
  const sid = user ? params.get("submission") : null;
  const resume =
    user && !attempt && !contest && !assignment && !sid
      ? params.get("resume")
      : null;
  const languages = p.kind === "sql" ? ["sql"] : ["python", "cpp", "java"];
  const initialLanguage =
    resume && languages.includes(resume) ? resume : languages[0];
  const [guest, setGuest] = useState(() =>
    resume ? readDraft("guest", p, initialLanguage, null) : null,
  );
  const [draft, setDraft] = useState(() =>
    readDraft(owner, p, initialLanguage, attempt),
  );
  const { language: lang, code, saved } = draft;
  const login = `/login?challenge=${encodeURIComponent(p.slug)}&language=${lang}`;
  const [restoring, setRestoring] = useState(!!sid);
  const [busy, setBusy] = useState<"run" | "submit" | null>(null);
  const request = useRef<AbortController | null>(null);
  const [pollError, setPollError] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState<Submission | null>(null);
  const [tab, setTab] = useState("description");
  const [hints, setHints] = useState<string[]>([]);
  const [hintError, setHintError] = useState("");
  const { data: health } = useResource<Health>("/health");
  const { data: bookmarks, reload: reloadBookmarks } = useResource<{
    items: Problem[];
  }>(user && p.visibility === "public" ? "/bookmarks" : null);
  const {
    data: assessment,
    error: assessmentError,
    reload: reloadAssessment,
  } = useResource<AssessmentDetail>(
    attempt && p.assessment_id ? "/assessments/" + p.assessment_id : null,
  );
  useEffect(() => {
    if (!attempt || !p.assessment_id) return;
    const t = setInterval(reloadAssessment, 5000);
    return () => clearInterval(t);
  }, [attempt, p.assessment_id, reloadAssessment]);
  const [expired, setExpired] = useState(false);
  useEffect(() => {
    const end = assessment?.attempt?.expires_at;
    if (!end || !assessment) return;
    const delay = Date.parse(end) - Date.parse(assessment.server_now);
    const t = setTimeout(() => setExpired(true), Math.max(0, delay));
    return () => clearTimeout(t);
  }, [assessment]);
  const assessmentClosed =
    !!attempt &&
    (expired ||
      !!assessmentError ||
      assessment?.attempt?.id !== attempt ||
      assessment.attempt.state !== "In progress");
  const resultsPanel = useRef<HTMLElement>(null);
  useEffect(() => () => request.current?.abort(), []);

  useEffect(() => {
    if (!sid || sid === result?.id) {
      setRestoring(false);
      return;
    }
    const controller = new AbortController();
    setRestoring(true);
    setError("");
    api<Submission>("/submissions/" + encodeURIComponent(sid), {
      signal: controller.signal,
    })
      .then((s) => {
        if (controller.signal.aborted) return;
        if (
          s.problem_id !== p.id ||
          (s.assessment_attempt_id ?? null) !== attempt ||
          (s.contest_id ?? null) !== contest ||
          (s.assignment_id ?? null) !== assignment
        ) {
          setError("This attempt belongs to a different workspace.");
          return;
        }
        // Viewing history must never overwrite a newer draft, even an empty one.
        setDraft(readDraft(owner, p, s.language, attempt, s.source));
        setResult(s);
      })
      .catch((e) => {
        if (!controller.signal.aborted) setError(e.message);
      })
      .finally(() => {
        if (!controller.signal.aborted) setRestoring(false);
      });
    return () => controller.abort();
  }, [sid, result?.id, p, owner, attempt, contest, assignment]);

  const pending = !!result && ["QUEUED", "RUNNING"].includes(result.verdict);
  useEffect(() => {
    if (!result || !pending || pollError) return;
    const controller = new AbortController();
    const timer = setTimeout(() => {
      api<Submission>("/submissions/" + result.id, {
        signal: controller.signal,
      })
        .then((s) => {
          if (controller.signal.aborted) return;
          setResult(s);
          if (s.mode === "submit" && s.finished_at)
            window.dispatchEvent(new Event("arena:inbox"));
        })
        .catch((e) => {
          if (!controller.signal.aborted) setPollError(e.message);
        });
    }, 1200);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [result, pending, pollError]);

  function edit(value: string) {
    let saved = false;
    try {
      localStorage.setItem(draft.key, value);
      saved = true;
    } catch {
      setError(
        "Draft storage is unavailable. Copy your code before leaving this page.",
      );
    }
    setDraft({ ...draft, code: value, saved });
  }

  function rememberSubmission(id: string | null) {
    const url = new URL(window.location.href);
    if (id) url.searchParams.set("submission", id);
    else url.searchParams.delete("submission");
    window.history.replaceState(null, "", url);
  }

  const judging = !!busy || pending;
  const unavailable = !!health && !health.languages.includes(lang);
  const blocked =
    judging || restoring || unavailable || assessmentClosed || !code.trim();
  const changed = result?.source !== undefined && result.source !== code;

  async function execute(mode: "run" | "submit") {
    if (blocked || request.current) return;
    if (!user) {
      router.push(login);
      return;
    }
    const controller = new AbortController();
    request.current = controller;
    setBusy(mode);
    setError("");
    try {
      const s = await send<Submission>(
        "/submissions",
        {
          problem_id: p.id,
          source: code,
          language: lang,
          mode,
          contest_id: contest,
          assignment_id: assignment,
          assessment_attempt_id: attempt,
        },
        {
          signal: controller.signal,
          headers: { "Idempotency-Key": crypto.randomUUID() },
        },
      );
      if (controller.signal.aborted) return;
      setResult(s);
      rememberSubmission(s.id);
      resultsPanel.current?.scrollIntoView({ block: "nearest" });
    } catch (e) {
      if (!controller.signal.aborted) setError((e as Error).message);
    } finally {
      request.current = null;
      setBusy(null);
    }
  }
  if (assessmentClosed) {
    if (!assessment && !assessmentError && p.assessment_id) return <Spinner />;
    return (
      <section className="panel v4-panel">
        <h1>
          {assessment?.attempt?.state === "Revoked"
            ? "Invitation revoked"
            : assessmentError
              ? "Unable to verify assessment access"
              : "Assessment closed"}
        </h1>
        <ErrorBox error={assessmentError} />
        <Link
          className="button"
          href={
            p.assessment_id ? "/assessments/" + p.assessment_id : "/assessments"
          }
        >
          Back to assessment
        </Link>
      </section>
    );
  }
  return (
    <>
      {assessment?.attempt && (
        <div className="assessment-workspace-banner">
          <Link href={"/assessments/" + assessment.id}>
            ← {assessment.title}
          </Link>
          {assessment.attempt.state === "In progress" &&
          assessment.attempt.expires_at ? (
            <AssessmentClock
              expiresAt={assessment.attempt.expires_at}
              serverNow={assessment.server_now}
            />
          ) : (
            <Tag>{assessment.attempt.state}</Tag>
          )}
        </div>
      )}
      {params.get("path") && (
        <div className="learning-return">
          <Link href={"/learn/" + params.get("path")}>
            ← Back to learning path
          </Link>
        </div>
      )}
      <div className="workspace-heading">
        <Link href={p.kind === "sql" ? "/sql" : "/problems"}>
          <ChevronLeft size={16} />
          All challenges
        </Link>
        <div>
          {params.get("contest") && (
            <Link href={"/contests/" + params.get("contest")}>
              <Tag kind="live">Contest attempt</Tag>
            </Link>
          )}
          {params.get("assignment") && (
            <Tag kind="live">Assignment attempt</Tag>
          )}
          <span>{p.kind === "sql" ? "SQL Lab" : "Practice workspace"}</span>
        </div>
      </div>
      <div className="workspace-grid">
        <section className="panel problem-description">
          <div className="workspace-tabs">
            <button
              className={tab === "description" ? "active" : ""}
              onClick={() => setTab("description")}
            >
              <BookOpen size={15} />
              Description
            </button>
            {!params.get("attempt") && (
              <button
                className={tab === "hints" ? "active" : ""}
                onClick={async () => {
                  if (!user) {
                    router.push(login);
                    return;
                  }
                  setTab("hints");
                  setHintError("");
                  try {
                    const d = await api<{ hints: string[] }>(
                      "/problems/" + p.slug + "/hints",
                    );
                    setHints(d.hints);
                  } catch (e) {
                    setHintError((e as Error).message);
                  }
                }}
              >
                <Lightbulb size={15} />
                Hints
              </button>
            )}
            {user && p.visibility === "public" && !params.get("attempt") && (
              <button
                aria-label={
                  bookmarks?.items.some((b) => b.id === p.id)
                    ? "Remove saved challenge"
                    : "Save challenge"
                }
                onClick={async () => {
                  try {
                    await send(
                      "/bookmarks/" + p.id,
                      {},
                      {
                        method: bookmarks?.items.some((b) => b.id === p.id)
                          ? "DELETE"
                          : "PUT",
                      },
                    );
                    reloadBookmarks();
                  } catch (e) {
                    setError((e as Error).message);
                  }
                }}
              >
                <Bookmark
                  size={15}
                  fill={
                    bookmarks?.items.some((b) => b.id === p.id)
                      ? "currentColor"
                      : "none"
                  }
                />
                Save
              </button>
            )}
          </div>
          <div className="statement">
            <div className="eyebrow">
              CHALLENGE {String(p.id).padStart(2, "0")}
            </div>
            <h1>{p.title}</h1>
            <div className="tags">
              <Tag kind={p.difficulty}>{p.difficulty}</Tag>
              <span className="points">{p.points} points</span>
              {p.topics.map((t) => (
                <span className="topic" key={t}>
                  {t}
                </span>
              ))}
            </div>
            {tab === "description" ? (
              <>
                <p className="statement-text">{p.statement}</p>
                <h3>Constraints</h3>
                <p className="constraints">{p.constraints}</p>
                {p.sql_schema && (
                  <>
                    <h3>Schema</h3>
                    <pre>{p.sql_schema}</pre>
                  </>
                )}
                {p.samples.map((s, i) => (
                  <section className="sample" key={i}>
                    <h3>
                      {p.kind === "sql"
                        ? "Sample dataset & expected result"
                        : "Example " + (i + 1)}
                    </h3>
                    {p.kind === "sql" ? (
                      <>
                        <details>
                          <summary>View sample rows</summary>
                          <pre>{s.dataset}</pre>
                        </details>
                        <div className="table-scroll">
                          <table>
                            <thead>
                              <tr>
                                {s.columns?.map((c) => (
                                  <th key={c}>{c}</th>
                                ))}
                              </tr>
                            </thead>
                            <tbody>
                              {s.rows?.map((r, j) => (
                                <tr key={j}>
                                  {r.map((v, k) => (
                                    <td key={k}>{String(v)}</td>
                                  ))}
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      </>
                    ) : (
                      <>
                        <label>
                          Input<pre>{s.stdin}</pre>
                        </label>
                        <label>
                          Output<pre>{s.expected}</pre>
                        </label>
                      </>
                    )}
                  </section>
                ))}
                <div className="resource-limits">
                  <span>
                    <Clock size={14} />
                    {p.time_limit}s limit
                  </span>
                  <span>
                    <Cpu size={14} />
                    {Math.round(p.memory_limit / 1024)} MB
                  </span>
                </div>
              </>
            ) : (
              <>
                <ErrorBox error={hintError} />
                <p className="muted">
                  Try your approach first. Open a hint when you need a nudge.
                </p>
                {hints.map((h, i) => (
                  <details className="hint" key={i}>
                    <summary>Hint {i + 1}</summary>
                    <p>{h}</p>
                  </details>
                ))}
                {!hintError && user && p.visibility === "public" && (
                  <Coach
                    slug={p.slug}
                    source={code}
                    language={lang}
                    configured={!!health?.ai_configured}
                  />
                )}
              </>
            )}
          </div>
        </section>
        <div className="editor-column">
          {guest?.saved && guest.language === lang && guest.code !== code && (
            <div className="notice result-notice">
              <span>This browser has a guest draft for this problem.</span>
              <button
                className="button small"
                onClick={() => {
                  if (
                    !saved ||
                    confirm("Replace your current draft with the guest draft?")
                  ) {
                    edit(guest.code);
                    setGuest(null);
                  }
                }}
              >
                Use guest draft
              </button>
              <button className="button small" onClick={() => setGuest(null)}>
                Dismiss
              </button>
            </div>
          )}
          <section className="panel editor-panel">
            <div className="editor-toolbar">
              <span>
                <Code2 size={17} />
                Code
              </span>
              <div>
                <select
                  aria-label="Programming language"
                  value={lang}
                  onChange={(e) => {
                    setDraft(readDraft(owner, p, e.target.value, attempt));
                    setResult(null);
                    if (sid) rememberSubmission(null);
                    setError("");
                  }}
                  disabled={judging || restoring}
                >
                  {languages.map((l) => (
                    <option key={l} value={l}>
                      {l === "cpp"
                        ? "C++"
                        : l === "sql"
                          ? "SQLite"
                          : l === "java"
                            ? "Java"
                            : "Python"}
                    </option>
                  ))}
                </select>
                <button
                  className="icon-button"
                  aria-label="Reset to starter code"
                  disabled={restoring}
                  onClick={() => {
                    if (confirm("Replace this draft with the starter code?"))
                      edit(p.starter[lang] || "");
                  }}
                >
                  <RotateCcw size={15} />
                </button>
              </div>
            </div>
            <div className="editor-surface">
              {restoring ? (
                <Spinner />
              ) : (
                <CodeEditor
                  key={draft.key}
                  value={code}
                  language={lang}
                  onChange={edit}
                  onRun={() => void execute("run")}
                  onSubmit={() => void execute("submit")}
                />
              )}
            </div>
            <div className="editor-actions">
              <span>
                {saved ? (
                  <>
                    <Check size={13} />
                    Draft saved
                  </>
                ) : (
                  "Drafts stay in this browser"
                )}
              </span>
              <div>
                <button
                  className="button small"
                  disabled={blocked}
                  title="Run samples (Ctrl / ⌘ + Shift + Enter)"
                  onClick={() => void execute("run")}
                >
                  <Play size={14} />
                  {busy === "run" || (pending && result?.mode === "run")
                    ? "Running…"
                    : "Run samples"}
                </button>
                <button
                  className="button primary small"
                  disabled={blocked}
                  title="Submit (Ctrl / ⌘ + Enter)"
                  onClick={() => void execute("submit")}
                >
                  <Send size={14} />
                  {busy === "submit" || (pending && result?.mode === "submit")
                    ? "Judging…"
                    : "Submit"}
                </button>
              </div>
            </div>
          </section>
          <ErrorBox error={error} />
          {unavailable && (
            <div className="notice">
              {health.judge_configured
                ? "Execution is unavailable for this language. Try another language."
                : "Code execution is offline. For local practice, start scripts/dev.py with --local-judge and Docker, or configure Judge0. You can still edit and save drafts."}{" "}
              <Link href="/sql">Practice in SQL Lab</Link>
            </div>
          )}
          {!user && !unavailable && (
            <div className="notice">
              <Link href={login}>Sign in</Link> to run samples and submit your
              solution.
            </div>
          )}
          <section
            ref={resultsPanel}
            className="panel results-panel"
            aria-label="Test results"
          >
            <div className="panel-title">
              <h2>Test results</h2>
              <span className="muted">
                {result ? "Saved to your account" : "Ready when you are"}
              </span>
            </div>
            {changed && (
              <div className="notice result-notice">
                <span>
                  These results are for different code. Your draft is unchanged.
                </span>
                <button
                  className="button small"
                  onClick={() => {
                    if (
                      confirm(
                        "Replace your current draft with the code from this attempt?",
                      )
                    )
                      edit(result.source!);
                  }}
                >
                  Load saved code
                </button>
              </div>
            )}
            {pollError && (
              <div className="error result-notice" role="alert">
                <span>Couldn’t refresh the verdict. {pollError}</span>
                <button
                  className="button small"
                  onClick={() => setPollError("")}
                >
                  Check again
                </button>
              </div>
            )}
            {busy || restoring ? (
              <Spinner />
            ) : (
              <ResultPanel submission={result} />
            )}
          </section>
        </div>
      </div>
    </>
  );
}
