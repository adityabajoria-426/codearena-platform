"use client";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import {
  ArrowRight,
  Trophy,
  Users,
  Clock,
  Plus,
  GraduationCap,
  Copy,
  Download,
  FileBarChart,
  CalendarDays,
} from "lucide-react";
import {
  api,
  send,
  Contest,
  ClassSummary,
  Classroom,
  Problem,
  Report,
  User,
  date,
} from "@/lib/api";
import {
  useResource,
  Heading,
  ErrorBox,
  Spinner,
  Tag,
  Empty,
  Modal,
  ProblemPicker,
  ProblemRows,
} from "./ui";

export function ContestsPage() {
  const { data, error } = useResource<Contest[]>("/contests");
  return (
    <>
      <Heading
        eyebrow="PUT YOUR SKILLS IN PLAY"
        title="Step into the competition."
      >
        Practice with a deadline. Learn from every attempt. Celebrate every
        breakthrough.
      </Heading>
      <ErrorBox error={error} />
      <div className="contest-rules">
        <Trophy size={22} />
        <span>
          Practice contests · Unique solves earn points · Ties use elapsed time
          and wrong-attempt penalties
        </span>
      </div>
      {data ? (
        <div className="contest-grid">
          {data.map((c, i) => (
            <Link
              href={"/contests/" + c.id}
              className="panel contest-card"
              key={c.id}
            >
              <div className={"contest-art art-" + (i % 3)}>
                <Trophy size={54} strokeWidth={1.3} />
                <span>
                  {c.status === "Live"
                    ? "THE ARENA IS OPEN"
                    : "YOUR NEXT CHALLENGE"}
                </span>
                <Tag kind={c.status}>{c.status}</Tag>
              </div>
              <div className="contest-copy">
                <div className="eyebrow">CAMPUS PRACTICE SERIES</div>
                <h2>{c.title}</h2>
                <p>{c.description}</p>
                <div className="contest-meta">
                  <span>
                    <CodeCount />
                    {c.problem_count} challenges
                  </span>
                  <span>
                    <Users size={14} />
                    {c.participants} joined
                  </span>
                </div>
                <div className="contest-bottom">
                  <span>
                    <CalendarDays size={15} />
                    {date(c.starts_at)}
                  </span>
                  <span>
                    {c.joined ? "Open contest" : "View contest"}{" "}
                    <ArrowRight size={16} />
                  </span>
                </div>
              </div>
            </Link>
          ))}
          {!data.length && (
            <Empty>
              No contests yet. Faculty can schedule the first one in Creator
              studio.
            </Empty>
          )}
        </div>
      ) : (
        <Spinner />
      )}
    </>
  );
}
const CodeCount = () => <span className="mono">&lt;/&gt;</span>;

export function ContestPage({ id }: { id: string }) {
  const { data: c, error, reload } = useResource<Contest>("/contests/" + id);
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!c || c.status === "Ended") return;
    const t = setInterval(reload, 5000);
    return () => clearInterval(t);
  }, [c?.status, reload]);
  if (error) return <ErrorBox error={error} />;
  if (!c) return <Spinner />;
  return (
    <>
      <Heading
        eyebrow="CAMPUS PRACTICE SERIES"
        title={c.title}
        action={<Tag kind={c.status}>{c.status}</Tag>}
      >
        {c.description}
      </Heading>
      <div className="contest-detail-bar">
        <span>
          <Clock size={17} />
          {date(c.starts_at)} → {date(c.ends_at)}
        </span>
        <span>
          <Users size={17} />
          {c.participants} participants
        </span>
        {!c.joined && c.status !== "Ended" ? (
          <button
            className="button primary"
            disabled={busy}
            onClick={async () => {
              setBusy(true);
              try {
                await send("/contests/" + id + "/join", {});
                reload();
              } catch (e) {
                setActionError((e as Error).message);
              } finally {
                setBusy(false);
              }
            }}
          >
            {busy ? "Joining…" : "Join contest"}
            <ArrowRight size={16} />
          </button>
        ) : (
          <Tag>{c.joined ? "You are registered" : "Contest closed"}</Tag>
        )}
      </div>
      <ErrorBox error={actionError} />
      <section className="panel">
        <div className="panel-title">
          <h2>Contest challenges</h2>
          <span className="muted">{c.problem_count} problems</span>
        </div>
        {c.problems?.length ? (
          <>
            {c.status === "Live" && !c.joined && (
              <p className="panel-subtitle">
                These links open in practice mode. Join the contest first to
                count submissions toward the standings.
              </p>
            )}
            {c.status === "Ended" && (
              <p className="panel-subtitle">
                The contest has ended. These challenges open in practice mode.
              </p>
            )}
            <ProblemRows
              problems={c.problems}
              context={c.status === "Live" && c.joined ? "?contest=" + id : ""}
            />
          </>
        ) : (
          <Empty>Challenges unlock when the contest starts.</Empty>
        )}
      </section>
      <section className="panel standings">
        <div className="panel-title">
          <h2>Live standings</h2>
          <span className="muted">
            {c.status === "Live"
              ? "Refreshes every 5 seconds"
              : "Final or scheduled contest"}
          </span>
        </div>
        <p className="panel-subtitle">
          Best accepted result per problem. Penalty = minutes to first
          acceptance + 20 minutes per earlier wrong attempt on solved problems.
        </p>
        {c.standings?.length ? (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Rank</th>
                  <th>Developer</th>
                  <th>Solved</th>
                  <th>Points</th>
                  <th>Penalty</th>
                </tr>
              </thead>
              <tbody>
                {c.standings.map((r) => (
                  <tr key={r.handle}>
                    <td>
                      <span className={"rank rank-" + r.rank}>{r.rank}</span>
                    </td>
                    <td>
                      <strong>{r.name}</strong>
                      <small className="block muted">@{r.handle}</small>
                    </td>
                    <td>
                      {r.solved}/{c.problem_count}
                    </td>
                    <td className="purple mono">{r.score}</td>
                    <td>{r.penalty} min</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty>Join the contest to appear on the leaderboard.</Empty>
        )}
      </section>
    </>
  );
}

export function ClassroomsPage({ user }: { user: User }) {
  const { data, error, reload } = useResource<ClassSummary[]>("/classrooms");
  const [modal, setModal] = useState("");
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setActionError("");
    const fd = new FormData(e.currentTarget);
    try {
      await send(
        modal === "join" ? "/classrooms/join" : "/classrooms",
        Object.fromEntries(fd),
      );
      setModal("");
      reload();
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Heading
        eyebrow="LEARN BETTER, TOGETHER"
        title="Your campus workspace."
        action={
          <div className="button-row">
            <button
              className="button"
              onClick={() => {
                setModal("join");
                setActionError("");
              }}
            >
              Join with code
            </button>
            {["faculty", "admin"].includes(user.role) && (
              <button
                className="button primary"
                onClick={() => {
                  setModal("create");
                  setActionError("");
                }}
              >
                <Plus size={16} />
                New classroom
              </button>
            )}
          </div>
        }
      >
        Shared challenges. Clear deadlines. Progress you can see.
      </Heading>
      <ErrorBox error={error} />
      {data ? (
        <div className="class-grid">
          {data.map((c) => (
            <Link
              className="panel class-card"
              href={"/classrooms/" + c.id}
              key={c.id}
            >
              <div className="class-cover">
                <GraduationCap size={39} />
                <Tag>{c.owned ? "Instructor" : "Member"}</Tag>
              </div>
              <h2>{c.title}</h2>
              <p>
                <Users size={15} />
                {c.members} students
              </p>
              <span>
                Open classroom <ArrowRight size={17} />
              </span>
            </Link>
          ))}
          {!data.length && (
            <Empty>
              Join your faculty’s classroom with an invite code to get started.
            </Empty>
          )}
        </div>
      ) : (
        <Spinner />
      )}
      {modal && (
        <Modal
          title={modal === "join" ? "Join a classroom" : "Create a classroom"}
          onClose={() => setModal("")}
        >
          <form className="form-stack" onSubmit={submit}>
            <ErrorBox error={actionError} />
            {modal === "join" ? (
              <label>
                Invite code
                <input
                  name="code"
                  minLength={8}
                  maxLength={32}
                  required
                  placeholder="Enter the code from your faculty"
                />
              </label>
            ) : (
              <label>
                Classroom name
                <input
                  name="title"
                  minLength={3}
                  maxLength={120}
                  required
                  placeholder="ICT · Data Structures · Semester 5"
                />
              </label>
            )}
            <button disabled={busy} className="button primary">
              {busy
                ? "Saving…"
                : modal === "join"
                  ? "Join classroom"
                  : "Create classroom"}
              <ArrowRight size={16} />
            </button>
          </form>
        </Modal>
      )}
    </>
  );
}

export function ClassroomPage({ id }: { id: string }) {
  const {
    data: c,
    error,
    reload,
  } = useResource<Classroom>("/classrooms/" + id);
  const { data: catalog } = useResource<{ items: Problem[] }>(
    "/problems?limit=100",
  );
  const [creating, setCreating] = useState(false);
  const [selected, setSelected] = useState<number[]>([]);
  const [actionError, setActionError] = useState("");
  const [busy, setBusy] = useState(false);
  const [report, setReport] = useState<Report | null>(null);
  const [copied, setCopied] = useState(false);
  const [now, setNow] = useState(Date.now);
  useEffect(() => {
    const next = Math.min(
      ...(c?.assignments || [])
        .map((a) => Date.parse(a.due_at))
        .filter((due) => due > now),
    );
    if (!Number.isFinite(next)) return;
    const timeout = setTimeout(
      () => setNow(Date.now()),
      Math.min(2147483647, Math.max(1, next - Date.now())),
    );
    return () => clearTimeout(timeout);
  }, [c, now]);
  async function create(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setActionError("");
    const fd = new FormData(e.currentTarget);
    try {
      await send("/classrooms/" + id + "/assignments", {
        title: fd.get("title"),
        due_at: new Date(String(fd.get("due"))).toISOString(),
        problem_ids: selected,
      });
      setCreating(false);
      setSelected([]);
      reload();
    } catch (e) {
      setActionError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  if (error) return <ErrorBox error={error} />;
  if (!c) return <Spinner />;
  return (
    <>
      <Heading
        eyebrow="YOUR LEARNING COMMUNITY"
        title={c.title}
        action={
          c.owned && (
            <button
              className="button primary"
              onClick={() => {
                setCreating(true);
                setActionError("");
              }}
            >
              <Plus size={16} />
              New assignment
            </button>
          )
        }
      >
        A focused space to practice, submit, and grow with your class.
      </Heading>
      {c.owned && (
        <div className="invite-banner">
          <Users size={22} />
          <div>
            <strong>Invite your students</strong>
            <p>
              Share this code with your class: <code>{c.join_code}</code>
            </p>
          </div>
          <button
            className="button small"
            onClick={async () => {
              try {
                await navigator.clipboard.writeText(c.join_code || "");
                setCopied(true);
                setActionError("");
              } catch {
                setCopied(false);
                setActionError(
                  "Clipboard access is unavailable. Select the invite code above and copy it manually.",
                );
              }
            }}
          >
            <Copy size={14} />
            {copied ? "Copied" : "Copy code"}
          </button>
        </div>
      )}
      <ErrorBox error={!creating ? actionError : ""} />
      <div className="section-title">
        <h2>Assignments</h2>
        <span>{c.assignments.length} total</span>
      </div>
      {c.assignments.map((a) => (
        <section className="panel assignment-panel" key={a.id}>
          <div className="panel-title">
            <div>
              <h2>{a.title}</h2>
              <p className="muted">Due {date(a.due_at)}</p>
            </div>
            <div className="button-row">
              <Tag kind={Date.parse(a.due_at) > now ? "live" : "ended"}>
                {Date.parse(a.due_at) > now ? "Open" : "Closed · Practice only"}
              </Tag>
              {c.owned && (
                <>
                  <button
                    className="button small"
                    onClick={async () => {
                      try {
                        setReport(
                          await api<Report>("/assignments/" + a.id + "/report"),
                        );
                      } catch (e) {
                        setActionError((e as Error).message);
                      }
                    }}
                  >
                    <FileBarChart size={14} />
                    Report
                  </button>
                  <a
                    className="button small"
                    href={"/api/assignments/" + a.id + "/report.csv"}
                  >
                    <Download size={14} />
                    CSV
                  </a>
                </>
              )}
            </div>
          </div>
          <ProblemRows
            problems={a.problems}
            context={Date.parse(a.due_at) > now ? "?assignment=" + a.id : ""}
          />
        </section>
      ))}
      {!c.assignments.length && (
        <Empty>
          Your assignments will appear here when your faculty publishes them.
        </Empty>
      )}
      {creating && (
        <Modal title="Create an assignment" onClose={() => setCreating(false)}>
          <form className="form-stack" onSubmit={create}>
            <ErrorBox error={actionError} />
            <label>
              Assignment title
              <input
                name="title"
                required
                minLength={3}
                maxLength={120}
                placeholder="Week 1 · Array fundamentals"
              />
            </label>
            <label>
              Deadline (your local time)
              <input name="due" type="datetime-local" required />
            </label>
            <ProblemPicker
              problems={catalog?.items || []}
              selected={selected}
              onChange={setSelected}
            />
            <button
              className="button primary"
              disabled={busy || !selected.length}
            >
              {busy ? "Publishing…" : "Publish assignment"}
            </button>
          </form>
        </Modal>
      )}
      {report && (
        <Modal
          title={report.title + " · Progress report"}
          onClose={() => setReport(null)}
        >
          {report.rows.length ? (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Student</th>
                    <th>Solved</th>
                    <th>Points</th>
                  </tr>
                </thead>
                <tbody>
                  {report.rows.map((r) => (
                    <tr key={r.handle}>
                      <td>
                        {r.name}
                        <small className="block muted">@{r.handle}</small>
                      </td>
                      <td>
                        {r.solved}/{r.total}
                      </td>
                      <td>{r.score}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <Empty>No students have joined this classroom yet.</Empty>
          )}
        </Modal>
      )}
    </>
  );
}
