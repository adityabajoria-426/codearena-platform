"use client";
import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  BriefcaseBusiness,
  Clock,
  Plus,
  Copy,
  Download,
  ShieldCheck,
} from "lucide-react";
import {
  AssessmentDetail,
  AssessmentSummary,
  Problem,
  Submission,
  User,
  date,
  send,
} from "@/lib/api";
import {
  Heading,
  ErrorBox,
  Spinner,
  Empty,
  Tag,
  Modal,
  ProblemPicker,
  ProblemRows,
  SubmissionRows,
  useResource,
} from "./ui";

const localDate = (date: Date) =>
  new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
export function AssessmentClock({
  expiresAt,
  serverNow,
}: {
  expiresAt: string;
  serverNow: string;
}) {
  const [remaining, setRemaining] = useState(0);
  useEffect(() => {
    const initial =
      new Date(expiresAt).getTime() - new Date(serverNow).getTime();
    const started = Date.now();
    const update = () =>
      setRemaining(
        Math.max(0, Math.ceil((initial - (Date.now() - started)) / 1000)),
      );
    update();
    const timer = setInterval(update, 1000);
    return () => clearInterval(timer);
  }, [expiresAt, serverNow]);
  return (
    <span
      className={"assessment-clock " + (remaining < 120 ? "orange" : "")}
      role="timer"
      aria-label="Assessment time remaining"
    >
      <Clock size={16} />
      {remaining
        ? `${Math.floor(remaining / 60)}:${String(remaining % 60).padStart(2, "0")} remaining`
        : "Time ended"}
    </span>
  );
}

export function AssessmentsPage({ user }: { user: User }) {
  const router = useRouter();
  const { data, error, reload } = useResource<{
    owned: AssessmentSummary[];
    invitations: (AssessmentSummary & { state: string })[];
  }>("/assessments");
  const [create, setCreate] = useState(false);
  const [actionError, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const canCreate = ["recruiter", "admin"].includes(user.role);
  async function join(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setBusy(true);
    const fd = new FormData(e.currentTarget);
    try {
      const r = await send<{ id: string }>("/assessments/join", {
        token: String(fd.get("token")).trim(),
      });
      router.push("/assessments/" + r.id);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Heading
        eyebrow="SKILLS YOU CAN DEMONSTRATE"
        title="Your next opportunity."
        action={
          canCreate ? (
            <button className="button primary" onClick={() => setCreate(true)}>
              <Plus size={16} />
              New assessment
            </button>
          ) : undefined
        }
      >
        A focused workspace for timed, invite-only coding assessments.
      </Heading>
      <ErrorBox error={error || actionError} />
      <section className="panel invite-entry">
        <div>
          <ShieldCheck size={25} />
          <h2>Have an invitation?</h2>
          <p>
            Claim your personal invitation. The timer begins only when you
            choose Start assessment.
          </p>
        </div>
        <form onSubmit={join}>
          <label>
            Invitation code
            <input
              name="token"
              required
              minLength={40}
              maxLength={100}
              autoComplete="off"
              placeholder="Paste the code your recruiter shared"
            />
          </label>
          <button className="button" disabled={busy}>
            {busy ? "Opening…" : "Open invitation"}
            <ArrowRight size={15} />
          </button>
        </form>
      </section>
      {canCreate && (
        <>
          <div className="section-title">
            <h2>Assessments you manage</h2>
            <Link className="text-link" href="/studio">
              Create a private question →
            </Link>
          </div>
          <AssessmentCards items={data?.owned} owner />
        </>
      )}
      <div className="section-title">
        <h2>Your invitations</h2>
        <span>One attempt per assessment</span>
      </div>
      <AssessmentCards items={data?.invitations} />
      {create && (
        <CreateAssessment
          onClose={() => setCreate(false)}
          onCreated={(id) => {
            setCreate(false);
            reload();
            router.push("/assessments/" + id);
          }}
        />
      )}
    </>
  );
}
function AssessmentCards({
  items,
  owner = false,
}: {
  items?: (AssessmentSummary & { state?: string })[];
  owner?: boolean;
}) {
  if (!items) return <Spinner />;
  if (!items.length)
    return (
      <Empty>
        {owner
          ? "Create an assessment, choose questions, then share individual invitations."
          : "Your claimed invitations will appear here."}
      </Empty>
    );
  return (
    <div className="v4-card-grid">
      {items.map((a) => (
        <Link
          className="panel assessment-card"
          key={a.id}
          href={"/assessments/" + a.id}
        >
          <div className="button-row">
            <BriefcaseBusiness size={26} className="purple" />
            <Tag>{a.state || "Recruiter workspace"}</Tag>
          </div>
          <div className="eyebrow">{a.organization}</div>
          <h2>{a.title}</h2>
          <p>{a.description}</p>
          <div className="card-bottom">
            <span>
              {a.duration_minutes} min · {a.problem_count} challenges
            </span>
            <ArrowRight size={17} />
          </div>
          <small>Closes {date(a.closes_at)}</small>
        </Link>
      ))}
    </div>
  );
}
function CreateAssessment({
  onClose,
  onCreated,
}: {
  onClose: () => void;
  onCreated: (id: string) => void;
}) {
  const [selected, setSelected] = useState<number[]>([]);
  const [query, setQuery] = useState("");
  const { data: bank, error: bankError } = useResource<{
    items: Problem[];
    total: number;
  }>("/assessment-bank?q=" + encodeURIComponent(query));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const fd = new FormData(e.currentTarget);
    try {
      const r = await send<AssessmentSummary>("/assessments", {
        title: fd.get("title"),
        organization: fd.get("organization"),
        description: fd.get("description"),
        duration_minutes: Number(fd.get("duration")),
        opens_at: new Date(String(fd.get("open"))).toISOString(),
        closes_at: new Date(String(fd.get("close"))).toISOString(),
        problem_ids: selected,
      });
      onCreated(r.id);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal title="Create assessment" onClose={onClose}>
      <form className="form-stack modal-form" onSubmit={submit}>
        <ErrorBox error={error || bankError} />
        <label>
          Assessment title
          <input name="title" required minLength={3} maxLength={120} />
        </label>
        <label>
          Organization
          <input name="organization" required minLength={2} maxLength={100} />
        </label>
        <label>
          Candidate instructions
          <textarea
            name="description"
            required
            minLength={10}
            maxLength={2000}
            rows={3}
          />
        </label>
        <div className="form-grid">
          <label>
            Opens (local time)
            <input
              type="datetime-local"
              name="open"
              required
              defaultValue={localDate(new Date())}
            />
          </label>
          <label>
            Closes (local time)
            <input
              type="datetime-local"
              name="close"
              required
              defaultValue={localDate(new Date(Date.now() + 7 * 86400000))}
            />
          </label>
        </div>
        <label>
          Duration in minutes
          <input
            type="number"
            name="duration"
            min={5}
            max={240}
            defaultValue={45}
            required
          />
        </label>
        <label>
          Search question bank
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Public challenges and your private questions"
          />
        </label>
        <ProblemPicker
          problems={bank?.items || []}
          selected={selected}
          onChange={setSelected}
        />
        <small>{selected.length} selected · Showing up to 100 matches</small>
        <p className="notice">
          Question versions and points are frozen when you create this
          assessment. Public catalog questions remain public. Use private
          questions for an unpublished assessment.
        </p>
        <button className="button primary" disabled={busy || !selected.length}>
          {busy ? "Creating…" : "Create assessment"}
        </button>
      </form>
    </Modal>
  );
}

export function AssessmentPage({ id }: { id: string }) {
  const {
    data: a,
    error,
    reload,
  } = useResource<AssessmentDetail>("/assessments/" + id);
  const [actionError, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [invitation, setInvitation] = useState<{
    id: string;
    token: string;
  } | null>(null);
  const token =
    invitation &&
    !a?.invites?.some((i) => i.id === invitation.id && (i.revoked || i.claimed))
      ? invitation.token
      : "";
  const [copied, setCopied] = useState(false);
  const [review, setReview] = useState<string | null>(null);
  useEffect(() => {
    const t = setInterval(reload, 5000);
    return () => clearInterval(t);
  }, [reload]);
  if (error) return <ErrorBox error={error} />;
  if (!a) return <Spinner />;
  async function action(path: string) {
    setBusy(true);
    setError("");
    try {
      await send(path, {});
      reload();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function invite(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const form = e.currentTarget;
    try {
      const r = await send<{ id: string; token: string }>(
        "/assessments/" + id + "/invites",
        { label: new FormData(form).get("label") },
      );
      setInvitation(r);
      setCopied(false);
      form.reset();
      reload();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Heading
        eyebrow={a.organization}
        title={a.title}
        action={<Tag>{a.owned ? "Recruiter workspace" : a.attempt?.state}</Tag>}
      >
        {a.description}
      </Heading>
      <ErrorBox error={actionError} />
      <div className="assessment-meta panel v4-panel">
        <span>
          <Clock size={17} />
          {a.duration_minutes} minutes
        </span>
        <span>
          {a.problem_count} challenges · {a.max_score} possible points
        </span>
        <span>
          Open {date(a.opens_at)} → {date(a.closes_at)}
        </span>
      </div>
      {!a.owned && a.attempt && (
        <section className="panel v4-panel candidate-controls">
          {a.attempt.state === "Ready" ? (
            <>
              <h2>Ready when you are.</h2>
              <p>
                Your timer starts on the server when you press Start. Refreshing
                or signing in again will not reset it. The assessment ends at
                your deadline or the closing time, whichever comes first.
                Built-in hints and AI coaching are disabled for these questions
                during your attempt.
              </p>
              <button
                className="button primary"
                disabled={busy || new Date(a.server_now) < new Date(a.opens_at)}
                onClick={() =>
                  void action(
                    "/assessment-attempts/" + a.attempt!.id + "/start",
                  )
                }
              >
                Start assessment <ArrowRight size={16} />
              </button>
            </>
          ) : a.attempt.state === "In progress" ? (
            <>
              <AssessmentClock
                expiresAt={a.attempt.expires_at!}
                serverNow={a.server_now}
              />
              <p>
                Submit each solution before finishing. Saved submissions
                received on time can finish judging after the deadline.
              </p>
              <button
                className="button"
                disabled={busy}
                onClick={() => {
                  if (
                    confirm(
                      "Finish this assessment? You will not be able to submit more solutions.",
                    )
                  )
                    void action(
                      "/assessment-attempts/" + a.attempt!.id + "/finish",
                    );
                }}
              >
                Finish assessment
              </button>
            </>
          ) : (
            <>
              <h2>
                {a.attempt.state === "Revoked"
                  ? "Invitation revoked"
                  : a.attempt.state === "Closed"
                    ? "Assessment closed"
                    : "Assessment complete"}
              </h2>
              <p>
                Further submissions are closed. Your recruiter can review saved
                attempts and scores.
              </p>
            </>
          )}
          <button
            className="text-link"
            onClick={() => setReview(a.attempt!.id)}
          >
            Review my submissions
          </button>
        </section>
      )}
      {a.problems.length > 0 && (
        <section className="panel">
          <div className="panel-title">
            <h2>{a.owned ? "Frozen question set" : "Your challenges"}</h2>
            <span>Versions fixed at creation</span>
          </div>
          {a.owned ? (
            <div className="assessment-question-list">
              {a.problems.map((p) => (
                <div key={p.id}>
                  <strong>{p.title}</strong>
                  <Tag>{p.visibility}</Tag>
                  <span>
                    v{p.current_version} · {p.points} points
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <ProblemRows
              problems={a.problems}
              context={"?attempt=" + a.attempt!.id + "&assessment=" + a.id}
            />
          )}
        </section>
      )}
      {a.owned && (
        <>
          <section className="panel v4-panel invite-manager">
            <h2>Invite a candidate</h2>
            <p>
              Each code is valid for one account. Share it directly with its
              intended candidate; it is shown only once.
            </p>
            <form onSubmit={invite} className="inline-form">
              <label>
                Invitation label
                <input
                  name="label"
                  required
                  minLength={2}
                  maxLength={80}
                  placeholder="e.g. Campus candidate 01"
                />
              </label>
              <button className="button primary" disabled={busy}>
                Create invitation
              </button>
            </form>
            {token && (
              <div className="invite-token">
                <label>
                  New invitation code
                  <input value={token} readOnly />
                </label>
                <button
                  className="button small"
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(token);
                      setCopied(true);
                    } catch {
                      setError("Copy the code from the field above.");
                    }
                  }}
                >
                  <Copy size={15} />
                  {copied ? "Copied" : "Copy code"}
                </button>
              </div>
            )}
            {!!a.invites?.length && (
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Label</th>
                      <th>Status</th>
                      <th>Access</th>
                    </tr>
                  </thead>
                  <tbody>
                    {a.invites.map((i) => (
                      <tr key={i.id}>
                        <td>{i.label}</td>
                        <td>
                          {i.revoked
                            ? "Revoked"
                            : i.claimed
                              ? "Claimed"
                              : "Available"}
                        </td>
                        <td>
                          <button
                            className="button small"
                            disabled={busy || i.revoked}
                            onClick={() => {
                              if (
                                confirm(
                                  "Revoke this invitation and block further assessment access?",
                                )
                              )
                                void action(
                                  "/assessments/" +
                                    id +
                                    "/invites/" +
                                    i.id +
                                    "/revoke",
                                );
                            }}
                          >
                            Revoke
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
          <section className="panel assessment-report">
            <div className="panel-title">
              <h2>Candidate results</h2>
              <a
                className="button small"
                href={"/api/assessments/" + id + "/report.csv"}
              >
                <Download size={15} />
                Export CSV
              </a>
            </div>
            <p className="panel-subtitle">
              Technical results only. Pending jobs may still change scores.
              Refreshes every 5 seconds.
            </p>
            {a.report?.length ? (
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Candidate</th>
                      <th>Status</th>
                      <th>Solved</th>
                      <th>Score</th>
                      <th>Pending</th>
                      <th>Review</th>
                    </tr>
                  </thead>
                  <tbody>
                    {a.report.map((r) => (
                      <tr key={r.id}>
                        <td>
                          <strong>{r.name}</strong>
                          <small className="block muted">
                            {r.label} · @{r.handle}
                          </small>
                        </td>
                        <td>{r.state}</td>
                        <td>
                          {r.solved}/{a.problem_count}
                        </td>
                        <td className="purple mono">
                          {r.score}/{a.max_score}
                        </td>
                        <td>{r.pending}</td>
                        <td>
                          <button
                            className="button small"
                            onClick={() => setReview(r.id)}
                          >
                            Review code
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <Empty>
                Results appear when a candidate claims an invitation.
              </Empty>
            )}
          </section>
        </>
      )}
      {review && <AttemptReview id={review} onClose={() => setReview(null)} />}
    </>
  );
}
function AttemptReview({ id, onClose }: { id: string; onClose: () => void }) {
  const { data, error } = useResource<{ items: Submission[] }>(
    "/assessment-attempts/" + id + "/submissions",
  );
  return (
    <Modal title="Saved assessment submissions" onClose={onClose}>
      <ErrorBox error={error} />
      {data ? (
        <>
          <p className="panel-subtitle">
            Most recent 100 attempts. Open a submission to review its code.
          </p>
          <SubmissionRows items={data.items} />
        </>
      ) : (
        <Spinner />
      )}
    </Modal>
  );
}
