"use client";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ArrowRight,
  CheckCheck,
  Flame,
  Target,
  Zap,
  Search,
  Code2,
  TrendingUp,
  Trophy,
  Database,
  ChevronLeft,
  ChevronRight,
  Copy,
  Check,
} from "lucide-react";
import {
  Dashboard,
  User,
  Problem,
  Submission,
  date,
  verdictLabel,
} from "@/lib/api";
import {
  useResource,
  Heading,
  Spinner,
  ErrorBox,
  Tag,
  ProblemRows,
  SubmissionRows,
  Empty,
} from "./ui";

export function DashboardPage({ user }: { user: User }) {
  const { data: d, error } = useResource<Dashboard>("/dashboard");
  if (error) return <ErrorBox error={error} />;
  if (!d) return <Spinner />;
  const metrics = [
    {
      icon: CheckCheck,
      label: "Problems solved",
      value: d.solved,
      foot: "Every solution moves you forward",
      color: "green",
    },
    {
      icon: Zap,
      label: "Arena points",
      value: d.points,
      foot: "Earned from unique solved problems",
      color: "purple",
    },
    {
      icon: Flame,
      label: "Current streak",
      value: d.streak + (d.streak === 1 ? " day" : " days"),
      foot: "Keep showing up for yourself",
      color: "orange",
    },
    {
      icon: Target,
      label: "Acceptance rate",
      value:
        (d.submissions ? Math.round((100 * d.accepted) / d.submissions) : 0) +
        "%",
      foot: d.submissions + " total submissions",
      color: "blue",
    },
  ];
  return (
    <>
      <Heading
        eyebrow="YOUR ARENA, YOUR PROGRESS"
        title={"Welcome back, " + user.name.split(" ")[0] + "."}
        action={
          <Link className="button" href="/submissions">
            <TrendingUp size={16} />
            View activity
          </Link>
        }
      >
        A little practice today. A stronger developer tomorrow.
      </Heading>
      <section className="dashboard-hero">
        <div className="hero-copy">
          <div className="eyebrow">
            <span className="live-dot" />
            MAKE YOUR NEXT MOVE
          </div>
          <h2>
            Great code starts
            <br />
            with a little challenge.
          </h2>
          <p>
            Pick a problem. Find your flow.
            <br />
            Build the skills that open doors.
          </p>
          <Link
            className="button primary"
            href={
              d.recommendations[0]
                ? "/problems/" + d.recommendations[0].slug
                : "/problems"
            }
          >
            Start a challenge <ArrowRight size={17} />
          </Link>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="orbit one" />
          <div className="orbit two" />
          <div className="orbit three" />
          <div className="code-tile">
            <Code2 size={67} strokeWidth={1.4} />
          </div>
          <div className="float-pill pill-one">
            <span className="green">✓</span> Keep building
          </div>
          <div className="float-pill pill-two">
            <Zap size={14} className="purple" /> One step closer
          </div>
          <span className="art-cross c-one">+</span>
          <span className="art-cross c-two">+</span>
        </div>
        <div className="hero-index">01 / PRACTICE MAKES PROGRESS</div>
      </section>
      <section className="metric-grid">
        {metrics.map((m) => (
          <article className="panel metric" key={m.label}>
            <div className="metric-top">
              <span>{m.label}</span>
              <m.icon size={18} className={m.color} />
            </div>
            <strong>{m.value}</strong>
            <small>{m.foot}</small>
          </article>
        ))}
      </section>
      <div className="dashboard-columns">
        <div className="main-column">
          <section className="panel">
            <div className="panel-title">
              <h2>Your next challenges</h2>
              <Link href="/problems">
                Explore all <ArrowRight size={14} />
              </Link>
            </div>
            <p className="panel-subtitle">
              Unsolved problems, starting with the fundamentals.
            </p>
            <div className="recommendations">
              {d.recommendations.map((p, i) => (
                <Link
                  className="recommendation"
                  href={"/problems/" + p.slug}
                  key={p.id}
                >
                  <span className={"challenge-icon tone-" + i}>
                    {p.kind === "sql" ? (
                      <Database size={19} />
                    ) : (
                      <Code2 size={19} />
                    )}
                  </span>
                  <div>
                    <strong>{p.title}</strong>
                    <small>{p.topics.join(" · ")}</small>
                  </div>
                  <Tag kind={p.difficulty}>{p.difficulty}</Tag>
                  <ChevronRight size={17} />
                </Link>
              ))}
              {!d.recommendations.length && (
                <Empty>
                  You have solved the entire catalog. Create a new challenge in
                  the studio.
                </Empty>
              )}
            </div>
          </section>
          <section className="panel">
            <div className="panel-title">
              <h2>Recent submissions</h2>
              <Link href="/submissions">
                View all <ArrowRight size={14} />
              </Link>
            </div>
            <SubmissionRows items={d.recent} />
          </section>
        </div>
        <div className="side-column">
          <section className="panel activity-panel">
            <div className="panel-title">
              <h2>Consistency counts</h2>
              <Flame size={18} className="orange" />
            </div>
            <p className="panel-subtitle">
              Your activity over the last 13 weeks.
            </p>
            <Heatmap activity={d.activity} />
            <div className="heat-legend">
              <span>Less</span>
              {[0, 1, 2, 3].map((n) => (
                <i key={n} className={"heat-cell level-" + n} />
              ))}
              <span>More</span>
            </div>
            <div className="activity-bottom">
              <strong>{Object.keys(d.activity).length}</strong> active{" "}
              {Object.keys(d.activity).length === 1 ? "day" : "days"}{" "}
              <span>Keep the momentum.</span>
            </div>
          </section>
          <section className="panel skills-panel">
            <div className="panel-title">
              <h2>Skills in motion</h2>
              <Target size={18} className="purple" />
            </div>
            {Object.keys(d.topics).length ? (
              Object.entries(d.topics)
                .sort((a, b) => b[1] - a[1])
                .slice(0, 4)
                .map(([t, n]) => (
                  <div className="skill-progress" key={t}>
                    <div>
                      <span>{t}</span>
                      <small>{n} solved</small>
                    </div>
                    <div className="progress-track">
                      <i
                        style={{
                          width:
                            Math.min(100, (n / Math.max(1, d.solved)) * 100) +
                            "%",
                        }}
                      />
                    </div>
                  </div>
                ))
            ) : (
              <p className="panel-subtitle">
                Solve your first challenge to start your topic breakdown.
              </p>
            )}
          </section>
          <Link href="/contests" className="contest-nudge">
            <Trophy size={28} />
            <h3>A little friendly competition.</h3>
            <p>Bring your skills to the campus arena.</p>
            <span>
              Explore contests <ArrowRight size={15} />
            </span>
          </Link>
        </div>
      </div>
    </>
  );
}

function Heatmap({ activity }: { activity: Record<string, number> }) {
  const today = new Date();
  const cells = [];
  for (let i = 90; i >= 0; i--) {
    const day = new Date(today);
    day.setUTCDate(today.getUTCDate() - i);
    const key = day.toISOString().slice(0, 10);
    const n = activity[key] || 0;
    cells.push(
      <i
        className={"heat-cell level-" + Math.min(3, n)}
        title={key + ": " + n + " submissions"}
        key={key}
      />,
    );
  }
  return (
    <div
      className="heatmap"
      aria-label="Submission activity for the past 91 days"
    >
      {cells}
    </div>
  );
}

export function ProblemsPage({
  user,
  sql,
}: {
  user: User | null;
  sql: boolean;
}) {
  const params = useSearchParams();
  const [search, setSearch] = useState(params.get("q") || "");
  const [query, setQuery] = useState(search);
  const [difficulty, setDifficulty] = useState("");
  const [offset, setOffset] = useState(0);
  useEffect(() => {
    setSearch(params.get("q") || "");
  }, [params]);
  useEffect(() => {
    const t = setTimeout(() => {
      setQuery(search);
      setOffset(0);
    }, 250);
    return () => clearTimeout(t);
  }, [search]);
  const { data, error } = useResource<{ items: Problem[]; total: number }>(
    `/problems?q=${encodeURIComponent(query)}&difficulty=${difficulty}&kind=${sql ? "sql" : ""}&offset=${offset}&limit=15`,
  );
  const { data: progress } = useResource<Dashboard>(user ? "/dashboard" : null);
  return (
    <>
      <Heading
        eyebrow={
          sql ? "QUERY. DISCOVER. UNDERSTAND." : "BUILD SKILLS THAT STICK"
        }
        title={sql ? "The SQL lab." : "Find your next challenge."}
      >
        {sql
          ? "Real schemas. Multiple datasets. One query at a time."
          : "A growing collection of challenges, from first principles to deeper thinking."}
      </Heading>
      {sql && (
        <div className="sql-banner">
          <Database size={32} />
          <div>
            <h3>Meet your practice database</h3>
            <p>
              Explore partners and shipments. Master filtering, joins,
              aggregation, and window functions with SQLite.
            </p>
          </div>
          <Tag kind="live">4 challenges</Tag>
        </div>
      )}
      <div className="catalog-toolbar">
        <div className="search-field">
          <Search size={18} />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search challenges by name…"
            aria-label="Search problem catalog"
          />
        </div>
        <select
          aria-label="Difficulty"
          value={difficulty}
          onChange={(e) => {
            setDifficulty(e.target.value);
            setOffset(0);
          }}
        >
          <option value="">All difficulties</option>
          {["Easy", "Medium", "Hard"].map((d) => (
            <option key={d}>{d}</option>
          ))}
        </select>
        <div className="catalog-count">{data?.total ?? "…"} challenges</div>
      </div>
      <ErrorBox error={error} />
      <section className="panel catalog-panel">
        {!data ? (
          <Spinner />
        ) : data.items.length ? (
          <ProblemRows problems={data.items} solved={progress?.solved_ids} />
        ) : (
          <Empty>
            No challenges match this search. Try another name or difficulty.
          </Empty>
        )}
      </section>
      {data && (
        <div className="pagination">
          <span>
            Showing {data.total ? offset + 1 : 0}–
            {Math.min(offset + 15, data.total)} of {data.total}
          </span>
          <div>
            <button
              className="button small"
              disabled={!offset}
              onClick={() => setOffset((n) => n - 15)}
            >
              <ChevronLeft size={15} />
              Previous
            </button>
            <button
              className="button small"
              disabled={offset + 15 >= data.total}
              onClick={() => setOffset((n) => n + 15)}
            >
              Next
              <ChevronRight size={15} />
            </button>
          </div>
        </div>
      )}
    </>
  );
}

export function HistoryPage() {
  const [offset, setOffset] = useState(0);
  const { data, error } = useResource<{ items: Submission[]; total: number }>(
    "/submissions?offset=" + offset,
  );
  return (
    <>
      <Heading eyebrow="EVERY ATTEMPT COUNTS" title="Your submission history.">
        The experiments, the breakthroughs, and everything in between.
      </Heading>
      <ErrorBox error={error} />
      <section className="panel">
        {data ? <SubmissionRows items={data.items} /> : <Spinner />}
      </section>
      {data && (
        <div className="pagination">
          <span>{data.total} attempts</span>
          <div>
            <button
              className="button small"
              disabled={!offset}
              onClick={() => setOffset((n) => n - 20)}
            >
              Previous
            </button>
            <button
              className="button small"
              disabled={offset + 20 >= data.total}
              onClick={() => setOffset((n) => n + 20)}
            >
              Next
            </button>
          </div>
        </div>
      )}
    </>
  );
}

export function SubmissionPage({ id }: { id: string }) {
  const {
    data: s,
    error,
    reload,
  } = useResource<Submission>("/submissions/" + id);
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    if (!s || !["QUEUED", "RUNNING"].includes(s.verdict)) return;
    const t = setInterval(reload, 1500);
    return () => clearInterval(t);
  }, [s, reload]);
  return (
    <>
      <Heading
        eyebrow="A SNAPSHOT OF YOUR THINKING"
        title={s?.problem_title || "Submission"}
        action={
          s && (
            <Link
              className="button"
              href={
                s.assessment_id
                  ? "/assessments/" + s.assessment_id
                  : "/problems/" +
                    s.problem_slug +
                    "?submission=" +
                    s.id +
                    (s.assessment_attempt_id
                      ? "&attempt=" +
                        s.assessment_attempt_id +
                        "&assessment=" +
                        s.assessment_id
                      : "")
              }
            >
              {s.assessment_id ? "Back to assessment" : "Reopen in editor"}{" "}
              <ArrowRight size={16} />
            </Link>
          )
        }
      >
        Every attempt is saved with the problem version it was judged against.
      </Heading>
      <ErrorBox error={error} />
      {s ? (
        <>
          <div className="submission-summary">
            <Tag kind={s.verdict}>{verdictLabel(s.verdict)}</Tag>
            <span>{s.language}</span>
            <span>{date(s.created_at)}</span>
            <span>Version snapshot #{s.version_id}</span>
            <strong>
              {s.earned_points} / {s.max_points} points
            </strong>
          </div>
          <ResultPanel submission={s} />
          <section className="panel source-panel">
            <div className="panel-title">
              <h2>Submitted code</h2>
              <button
                className="button small"
                onClick={async () => {
                  await navigator.clipboard.writeText(s.source || "");
                  setCopied(true);
                }}
              >
                {copied ? <Check size={14} /> : <Copy size={14} />}{" "}
                {copied ? "Copied" : "Copy"}
              </button>
            </div>
            <pre>{s.source}</pre>
          </section>
        </>
      ) : (
        <Spinner />
      )}
    </>
  );
}

export function ResultPanel({
  submission: s,
}: {
  submission: Submission | null;
}) {
  if (!s)
    return (
      <div className="result-empty">
        <TerminalIcon />
        <strong>Make your first move.</strong>
        <p>
          Run the samples to check your approach, then submit against all tests.
        </p>
      </div>
    );
  const waiting = ["QUEUED", "RUNNING"].includes(s.verdict);
  return (
    <div className="results" aria-live="polite">
      <div className="result-heading">
        <Tag kind={s.verdict}>{verdictLabel(s.verdict)}</Tag>
        <span>
          {s.mode === "run"
            ? "Sample run · no points awarded"
            : s.earned_points + " points"}
        </span>
        <Link href={"/submissions/" + s.id}>
          View saved attempt <ArrowRight size={13} />
        </Link>
      </div>
      {waiting ? (
        <Spinner />
      ) : (
        <div className="test-results">
          {s.results?.map((r, i) => (
            <details key={i} open={i === 0 && r.sample}>
              <summary>
                <span className={r.verdict === "ACCEPTED" ? "green" : "orange"}>
                  {r.verdict === "ACCEPTED" ? "✓" : "·"}
                </span>
                <strong>{r.index ? `Test ${r.index}` : "Evaluation"}</strong>
                <span>{r.sample ? "Sample" : "Hidden"}</span>
                <Tag kind={r.verdict}>{verdictLabel(r.verdict)}</Tag>
                <small>{r.runtime_ms ?? 0} ms</small>
              </summary>
              {r.message && <p>{r.message}</p>}
              {r.sample ? (
                <div className="test-output">
                  {r.error && <pre className="error">{r.error}</pre>}
                  {r.rows ? (
                    <div className="table-scroll">
                      <table>
                        <thead>
                          <tr>
                            {r.columns?.map((c) => (
                              <th key={c}>{c}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {r.rows.map((row, j) => (
                            <tr key={j}>
                              {row.map((value, k) => (
                                <td key={k}>{String(value ?? "NULL")}</td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ) : (
                    <>
                      <label>
                        Your output<pre>{r.stdout || "(empty output)"}</pre>
                      </label>
                      <label>
                        Expected
                        <pre>
                          {typeof r.expected === "string"
                            ? r.expected
                            : JSON.stringify(r.expected)}
                        </pre>
                      </label>
                    </>
                  )}
                </div>
              ) : (
                <p className="muted">
                  Hidden test inputs and outputs are kept private.
                </p>
              )}
            </details>
          ))}
        </div>
      )}
    </div>
  );
}
const TerminalIcon = () => <Code2 size={25} className="muted" />;
