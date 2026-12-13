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
  TestResult,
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

function updateCatalog(filters: Record<string, string>, page = 1) {
  const url = new URL(window.location.href);
  for (const [name, value] of Object.entries(filters)) {
    if (value) url.searchParams.set(name, value);
    else url.searchParams.delete(name);
  }
  if (page === 1) url.searchParams.delete("page");
  else url.searchParams.set("page", String(page));
  window.history.replaceState(null, "", url);
}

export function ProblemsPage({
  user,
  sql,
}: {
  user: User | null;
  sql: boolean;
}) {
  const params = useSearchParams();
  const query = (params.get("q") ?? "").slice(0, 100);
  const [search, setSearch] = useState(query);
  const difficulty =
    ["Easy", "Medium", "Hard"].find((d) => d === params.get("difficulty")) ??
    "";
  const filter = user
    ? (["solved", "unsolved", "saved"].find(
        (f) => f === params.get("progress"),
      ) ?? "")
    : "";
  const pageNumber = Number(params.get("page"));
  const page =
    Number.isInteger(pageNumber) && pageNumber > 0 && pageNumber < 1000000
      ? pageNumber
      : 1;
  const offset = (page - 1) * 15;
  useEffect(() => setSearch(query), [query]);
  useEffect(() => {
    if (search === query) return;
    const t = setTimeout(() => updateCatalog({ q: search }), 250);
    return () => clearTimeout(t);
  }, [search, query]);
  const { data, error, reload } = useResource<{
    items: Problem[];
    total: number;
  }>(
    `/problems?q=${encodeURIComponent(query)}&difficulty=${difficulty}&kind=${sql ? "sql" : ""}&progress=${filter || "all"}&offset=${offset}&limit=15`,
  );
  useEffect(() => {
    if (data && page > 1 && !data.items.length)
      updateCatalog({}, Math.max(1, Math.ceil(data.total / 15)));
  }, [data, page]);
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
          : "Search by name or topic, then pick a difficulty to practice."}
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
          <Tag kind="live">SQLite</Tag>
        </div>
      )}
      <div className="catalog-toolbar">
        <div className="search-field">
          <Search size={18} />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            maxLength={100}
            placeholder="Search by name or topic…"
            aria-label="Search problem catalog"
          />
        </div>
        <select
          aria-label="Difficulty"
          value={difficulty}
          onChange={(e) => updateCatalog({ difficulty: e.target.value })}
        >
          <option value="">All difficulties</option>
          {["Easy", "Medium", "Hard"].map((d) => (
            <option key={d}>{d}</option>
          ))}
        </select>
        {user && (
          <select
            aria-label="Progress"
            value={filter}
            onChange={(e) => updateCatalog({ progress: e.target.value })}
          >
            <option value="">All progress</option>
            <option value="unsolved">Unsolved</option>
            <option value="solved">Solved</option>
            <option value="saved">Saved</option>
          </select>
        )}
        {(search || difficulty || filter) && (
          <button
            className="icon-link"
            onClick={() => {
              setSearch("");
              updateCatalog({ q: "", progress: "", difficulty: "" });
            }}
          >
            Clear filters
          </button>
        )}
        <div className="catalog-count" aria-live="polite">
          {data?.total ?? "…"} {data?.total === 1 ? "challenge" : "challenges"}
        </div>
      </div>
      <ErrorBox error={error} />
      <section className="panel catalog-panel">
        {error ? (
          <Empty>
            <button className="button small" onClick={reload}>
              Retry loading challenges
            </button>
          </Empty>
        ) : !data ? (
          <Spinner />
        ) : data.items.length ? (
          <ProblemRows
            problems={data.items}
            solved={progress?.solved_ids}
            catalog
          />
        ) : (
          <Empty>
            {filter === "saved" && !difficulty && !search
              ? "No saved challenges here yet. Use Save in a challenge to bookmark it."
              : "No challenges match these filters. Try another topic or difficulty."}
          </Empty>
        )}
      </section>
      {data && data.total > 15 && (
        <div className="pagination">
          <span>
            Showing {data.total ? offset + 1 : 0}–
            {Math.min(offset + 15, data.total)} of {data.total}
          </span>
          <div>
            <button
              className="button small"
              disabled={!offset}
              onClick={() => updateCatalog({}, page - 1)}
            >
              <ChevronLeft size={15} />
              Previous
            </button>
            <button
              className="button small"
              disabled={offset + 15 >= data.total}
              onClick={() => updateCatalog({}, page + 1)}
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
        {data ? <SubmissionRows items={data.items} /> : !error && <Spinner />}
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
  const [copyError, setCopyError] = useState("");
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
                    (s.contest_id
                      ? "&contest=" + encodeURIComponent(s.contest_id)
                      : s.assignment_id
                        ? "&assignment=" + encodeURIComponent(s.assignment_id)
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
          <ResultPanel submission={s} showLink={false} />
          <section className="panel source-panel">
            <div className="panel-title">
              <h2>Submitted code</h2>
              <button
                className="button small"
                onClick={async () => {
                  try {
                    await navigator.clipboard.writeText(s.source || "");
                    setCopied(true);
                    setCopyError("");
                  } catch {
                    setCopied(false);
                    setCopyError(
                      "Clipboard access is unavailable. Select the code below and copy it manually.",
                    );
                  }
                }}
              >
                {copied ? <Check size={14} /> : <Copy size={14} />}{" "}
                {copied ? "Copied" : "Copy"}
              </button>
            </div>
            <ErrorBox error={copyError} />
            <pre>{s.source}</pre>
          </section>
        </>
      ) : error ? (
        <button className="button small" onClick={reload}>
          Try again
        </button>
      ) : (
        <Spinner />
      )}
    </>
  );
}

const printExamples: Record<string, string> = {
  python: "print(answer)",
  cpp: "std::cout << answer;",
  java: "System.out.println(answer);",
};

export function ResultPanel({
  submission: s,
  showLink = true,
}: {
  submission: Submission | null;
  showLink?: boolean;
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
  const tests = s.results?.filter((r) => r.index) ?? [];
  const passed = tests.filter((r) => r.verdict === "ACCEPTED").length;
  return (
    <div className="results" aria-live="polite">
      <div className="result-heading">
        <Tag kind={s.verdict}>{verdictLabel(s.verdict)}</Tag>
        {!waiting && tests.length > 0 && (
          <strong>
            {passed}/{tests.length} passed
          </strong>
        )}
        <span>
          {s.mode === "run"
            ? "Sample run · no points awarded"
            : s.earned_points + " points"}
        </span>
        {showLink && (
          <Link href={"/submissions/" + s.id}>
            View saved attempt <ArrowRight size={13} />
          </Link>
        )}
      </div>
      {waiting ? (
        <Spinner />
      ) : (
        <div className="test-results">
          {s.results?.map((r, i) => (
            <details
              key={i}
              open={
                !!r.message ||
                (r.sample && r === tests.find((test) => test.sample))
              }
            >
              <summary>
                <span className={r.verdict === "ACCEPTED" ? "green" : "orange"}>
                  {r.verdict === "ACCEPTED" ? "✓" : "·"}
                </span>
                <strong>{r.index ? `Test ${r.index}` : "Evaluation"}</strong>
                {r.index && <span>{r.sample ? "Sample" : "Hidden"}</span>}
                <Tag kind={r.verdict}>{verdictLabel(r.verdict)}</Tag>
                {r.runtime_ms !== undefined && <small>{r.runtime_ms} ms</small>}
              </summary>
              {r.message && <p>{r.message}</p>}
              {r.sample ? (
                <div className="test-output">
                  {r.error && <pre className="error">{r.error}</pre>}
                  {Array.isArray(r.expected) ? (
                    <SqlOutput test={r} expected={r.expected} />
                  ) : (
                    <>
                      <label>
                        Your output<pre>{r.stdout || "(empty output)"}</pre>
                      </label>
                      {r.verdict === "WRONG_ANSWER" &&
                        !r.stdout?.trim() &&
                        printExamples[s.language] && (
                          <p className="sql-feedback">
                            Your program printed no answer. Write the result to
                            standard output, for example{" "}
                            <code>{printExamples[s.language]}</code>
                          </p>
                        )}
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
                r.index && (
                  <p className="muted">
                    Hidden test inputs and outputs are kept private.
                  </p>
                )
              )}
            </details>
          ))}
        </div>
      )}
    </div>
  );
}
const TerminalIcon = () => <Code2 size={25} className="muted" />;

function SqlOutput({
  test,
  expected,
}: {
  test: TestResult;
  expected: unknown[][];
}) {
  const { rows, columns = [], expected_columns: headers, ordered } = test;
  const correct = test.verdict === "ACCEPTED";
  const mismatch =
    rows && !correct && ordered
      ? rows.findIndex(
          (row, i) =>
            !expected[i] ||
            row.length !== expected[i].length ||
            row.some((value, j) => value !== expected[i][j]),
        )
      : -1;

  function table(label: string, values: unknown[][], names: string[]) {
    return (
      <div className="sql-output">
        <h4>
          {label}{" "}
          <span>
            {values.length} {values.length === 1 ? "row" : "rows"}
          </span>
        </h4>
        {values.length ? (
          <div className="table-scroll">
            <table aria-label={label}>
              <thead>
                <tr>
                  {names.map((name, i) => (
                    <th key={i}>{name}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {values.map((row, i) => (
                  <tr key={i} className={i === mismatch ? "mismatch" : ""}>
                    {row.map((value, j) => (
                      <td key={j}>
                        {value === null ? <em>NULL</em> : String(value)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p>The query returned no rows.</p>
        )}
      </div>
    );
  }

  return (
    <>
      {rows && !correct && (
        <p className="sql-feedback">
          {headers && columns.length !== headers.length
            ? `Expected ${headers.length} columns. Your query returned ${columns.length}.`
            : mismatch >= 0 && mismatch < expected.length
              ? `First difference at row ${mismatch + 1}. Check the values and row order.`
              : rows.length !== expected.length
                ? `Expected ${expected.length} rows. Your query returned ${rows.length}.`
                : "Check the values and column order."}
        </p>
      )}
      <div className="sql-comparison">
        {rows && table("Your output", rows, columns)}
        {!correct &&
          table(
            "Expected output",
            expected,
            headers ?? expected[0]?.map((_, i) => "Column " + (i + 1)) ?? [],
          )}
      </div>
    </>
  );
}
