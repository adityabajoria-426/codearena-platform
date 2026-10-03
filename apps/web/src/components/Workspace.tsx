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
      key={`${p.id}:${p.current_version}:${attempt || "practice"}`}
    />
  );
}

function WorkspaceBody({ p, user }: { p: ProblemDetail; user: User | null }) {
  const params = useSearchParams();
  const router = useRouter();
  const [lang, setLang] = useState(p.kind === "sql" ? "sql" : "python");
  const [code, setCode] = useState("");
  const [ready, setReady] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<Submission | null>(null);
  const [tab, setTab] = useState("description");
  const [hints, setHints] = useState<string[]>([]);
  const [hintError, setHintError] = useState("");
  const [saved, setSaved] = useState(false);
  const { data: health } = useResource<Health>("/health");
  const { data: bookmarks, reload: reloadBookmarks } = useResource<{
    items: Problem[];
  }>(user && p.visibility === "public" ? "/bookmarks" : null);
  const { data: assessment, reload: reloadAssessment } =
    useResource<AssessmentDetail>(
      params.get("assessment")
        ? "/assessments/" + params.get("assessment")
        : null,
    );
  useEffect(() => {
    if (!params.get("assessment")) return;
    const t = setInterval(reloadAssessment, 5000);
    return () => clearInterval(t);
  }, [params, reloadAssessment]);
  const restored = useRef(false);
  const draftSuffix = params.get("attempt")
    ? ":assessment:" + params.get("attempt")
    : "";
  const draftKey = `arena:draft:${user?.id || "guest"}:${p.id}:${p.current_version}:${lang}${draftSuffix}`;
  useEffect(() => {
    try {
      setCode(localStorage.getItem(draftKey) ?? p.starter[lang] ?? "");
    } catch {
      setCode(p.starter[lang] ?? "");
    }
    setReady(true);
  }, [draftKey, lang, p.starter]);
  useEffect(() => {
    const sid = params.get("submission");
    if (!sid || !user || restored.current) return;
    restored.current = true;
    api<Submission>("/submissions/" + sid)
      .then((s) => {
        if (s.problem_id !== p.id) return;
        setLang(s.language);
        setResult(s);
        try {
          localStorage.setItem(
            `arena:draft:${user.id}:${p.id}:${p.current_version}:${s.language}${draftSuffix}`,
            s.source || "",
          );
        } catch {}
        setCode(s.source || "");
      })
      .catch((e) => setError(e.message));
  }, [params, user, p]);
  useEffect(() => {
    if (!result || !["QUEUED", "RUNNING"].includes(result.verdict)) return;
    let active = true;
    const t = setInterval(
      () =>
        api<Submission>("/submissions/" + result.id)
          .then((s) => {
            if (active) setResult(s);
          })
          .catch((e) => {
            if (active) setError(e.message);
          }),
      1200,
    );
    return () => {
      active = false;
      clearInterval(t);
    };
  }, [result]);
  function edit(s: string) {
    setCode(s);
    setSaved(false);
    try {
      localStorage.setItem(draftKey, s);
      setSaved(true);
    } catch {
      setError(
        "Draft storage is unavailable in this browser. Copy your code before closing the page.",
      );
    }
  }
  async function execute(mode: "run" | "submit") {
    if (!user) {
      router.push("/login");
      return;
    }
    if (busy || (result && ["QUEUED", "RUNNING"].includes(result.verdict)))
      return;
    setBusy(true);
    setError("");
    try {
      const s = await send<Submission>(
        "/submissions",
        {
          problem_id: p.id,
          source: code,
          language: lang,
          mode,
          contest_id: params.get("contest"),
          assignment_id: params.get("assignment"),
          assessment_attempt_id: params.get("attempt"),
        },
        { headers: { "Idempotency-Key": crypto.randomUUID() } },
      );
      setResult(s);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  const judging =
    busy || (!!result && ["QUEUED", "RUNNING"].includes(result.verdict));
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
                  onChange={(e) => setLang(e.target.value)}
                  disabled={judging}
                >
                  {(p.kind === "sql" ? ["sql"] : ["python", "cpp", "java"]).map(
                    (l) => (
                      <option key={l} value={l}>
                        {l === "cpp"
                          ? "C++"
                          : l === "sql"
                            ? "SQLite"
                            : l === "java"
                              ? "Java"
                              : "Python"}
                      </option>
                    ),
                  )}
                </select>
                <button
                  className="icon-button"
                  aria-label="Reset to starter code"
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
              {ready && (
                <CodeEditor
                  value={code}
                  language={lang}
                  onChange={edit}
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
                <kbd>Ctrl ↵</kbd>
              </span>
              <div>
                <button
                  className="button small"
                  disabled={judging || !code.trim()}
                  onClick={() => void execute("run")}
                >
                  <Play size={14} />
                  Run samples
                </button>
                <button
                  className="button primary small"
                  disabled={judging || !code.trim()}
                  onClick={() => void execute("submit")}
                >
                  <Send size={14} />
                  {judging ? "Judging…" : "Submit"}
                </button>
              </div>
            </div>
          </section>
          <ErrorBox error={error} />
          {health && !health.judge_configured && p.kind !== "sql" && (
            <div className="notice">
              Code execution needs a Judge0 connection. Your editor and drafts
              are ready. <Link href="/sql">Try the SQL lab</Link> while the
              administrator configures it.
            </div>
          )}
          <section className="panel results-panel">
            <div className="panel-title">
              <h2>Test results</h2>
              <span className="muted">
                {result ? "Saved to your account" : "Ready when you are"}
              </span>
            </div>
            <ResultPanel submission={result} />
          </section>
        </div>
      </div>
    </>
  );
}
