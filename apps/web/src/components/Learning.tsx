"use client";
import Link from "next/link";
import { useState } from "react";
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Bookmark,
  Compass,
} from "lucide-react";
import { LearningData, Problem, send } from "@/lib/api";
import {
  Heading,
  ErrorBox,
  Spinner,
  Tag,
  useResource,
  ProblemRows,
  Empty,
} from "./ui";

export default function Learning({ slug }: { slug?: string }) {
  const { data, error, reload } = useResource<LearningData>("/learn");
  const { data: saved } = useResource<{ items: Problem[] }>("/bookmarks");
  const [actionError, setError] = useState("");
  const [busy, setBusy] = useState(false);
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Spinner />;
  const path = slug ? data.paths.find((p) => p.slug === slug) : null;
  if (slug && !path)
    return (
      <Empty>
        Learning path not found. <Link href="/learn">Browse all paths</Link>
      </Empty>
    );
  async function enroll(id: string) {
    setBusy(true);
    setError("");
    try {
      await send("/learn/" + id + "/enroll", {});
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
        eyebrow={path ? "ONE STEP AT A TIME" : "BUILD SKILLS WITH A PLAN"}
        title={path ? path.title : "Find your next level."}
      >
        {path
          ? path.description
          : "Short lessons. Focused challenges. Progress earned through real solutions."}
      </Heading>
      <ErrorBox error={actionError} />
      {path ? (
        <>
          <div className="learning-summary panel v4-panel">
            <Link href="/learn" className="text-link">
              ← All learning paths
            </Link>
            <div className="button-row">
              <Tag>{path.level}</Tag>
              <span>
                {path.completed}/{path.total} completed
              </span>
              <span>About {path.minutes} minutes</span>
            </div>
            <progress
              aria-label="Path progress"
              value={path.completed}
              max={path.total}
            />
            <div className="button-row">
              {!path.enrolled && (
                <button
                  className="button primary"
                  disabled={busy}
                  onClick={() => void enroll(path.slug)}
                >
                  Start learning path
                </button>
              )}
              {path.enrolled && path.next_slug && (
                <Link
                  className="button primary"
                  href={"/problems/" + path.next_slug + "?path=" + path.slug}
                >
                  Continue practice <ArrowRight size={16} />
                </Link>
              )}
              {path.completed === path.total && (
                <span className="green">
                  <CheckCircle2 size={17} /> Path complete. Keep applying what
                  you learned.
                </span>
              )}
            </div>
          </div>
          <div className="learning-steps">
            {path.steps.map((step, i) => (
              <article className="panel learning-step" key={step.problem.id}>
                <span className={"step-index " + (step.solved ? "done" : "")}>
                  {step.solved ? (
                    <CheckCircle2 size={21} />
                  ) : (
                    String(i + 1).padStart(2, "0")
                  )}
                </span>
                <div>
                  <div className="eyebrow">
                    {step.solved ? "COMPLETED" : "LEARN · APPLY · REFLECT"}
                  </div>
                  <h2>{step.title}</h2>
                  <p>{step.lesson}</p>
                  <Link
                    className="button small"
                    href={
                      "/problems/" + step.problem.slug + "?path=" + path.slug
                    }
                  >
                    {step.problem.title}
                    <ArrowRight size={15} />
                  </Link>
                </div>
                <Tag kind={step.problem.difficulty}>
                  {step.problem.difficulty}
                </Tag>
              </article>
            ))}
          </div>
        </>
      ) : (
        <>
          {data.daily && (
            <section className="daily-challenge panel v4-panel">
              <div className="feature-icon">
                <Compass size={29} />
              </div>
              <div>
                <div className="eyebrow">
                  TODAY'S CHALLENGE · {data.daily_date} UTC
                </div>
                <h2>{data.daily.title}</h2>
                <p>
                  {data.daily.solved
                    ? "Already solved. Revisit your approach or try a new path."
                    : "One focused problem to keep your practice moving."}
                </p>
              </div>
              <Link
                className="button primary"
                href={"/problems/" + data.daily.slug}
              >
                Open challenge <ArrowRight size={16} />
              </Link>
            </section>
          )}
          <div className="v4-card-grid">
            {data.paths.map((p) => (
              <Link
                className="panel learning-card"
                href={"/learn/" + p.slug}
                key={p.slug}
              >
                <div className="button-row">
                  <BookOpen className="purple" size={26} />
                  <Tag>{p.enrolled ? "In your plan" : p.level}</Tag>
                </div>
                <h2>{p.title}</h2>
                <p>{p.description}</p>
                <progress
                  aria-label={p.title + " progress"}
                  value={p.completed}
                  max={p.total}
                />
                <div className="card-bottom">
                  <span>
                    {p.completed}/{p.total} completed
                  </span>
                  <ArrowRight size={18} />
                </div>
              </Link>
            ))}
          </div>
          <section className="panel saved-panel">
            <div className="panel-title">
              <h2>
                <Bookmark size={18} /> Saved for later
              </h2>
              <span>{saved?.items.length || 0} saved</span>
            </div>
            {saved?.items.length ? (
              <ProblemRows problems={saved.items} />
            ) : (
              <Empty>
                Save a challenge from its workspace to build your own practice
                list.
              </Empty>
            )}
          </section>
        </>
      )}
    </>
  );
}
