"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowRight, Check, Circle, LoaderCircle, X } from "lucide-react";
import { api, Problem, Submission, verdictLabel, date } from "@/lib/api";

export function useResource<T>(path: string | null) {
  const [data, setData] = useState<T>();
  const [loadedPath, setLoadedPath] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [version, setVersion] = useState(0);
  const reload = useCallback(() => setVersion((n) => n + 1), []);
  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    if (!path) return;
    setError("");
    api<T>(path, { signal: controller.signal })
      .then((d) => {
        if (active) {
          setData(d);
          setLoadedPath(path);
        }
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
      controller.abort();
    };
  }, [path, version]);
  return {
    data: loadedPath === path ? data : undefined,
    error,
    reload,
    setData,
  };
}
export const Spinner = () => (
  <div className="loading">
    <LoaderCircle className="spin" size={20} /> Loading…
  </div>
);
export const ErrorBox = ({ error }: { error?: string }) =>
  error ? (
    <div className="error" role="alert">
      {error}
    </div>
  ) : null;
export const Empty = ({ children }: { children: React.ReactNode }) => (
  <div className="empty">
    <Circle size={26} />
    <p>{children}</p>
  </div>
);
export const Tag = ({
  children,
  kind = "",
}: {
  children: React.ReactNode;
  kind?: string;
}) => <span className={"tag " + kind.toLowerCase()}>{children}</span>;
export function Heading({
  eyebrow,
  title,
  children,
  action,
}: {
  eyebrow: string;
  title: string;
  children?: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <header className="page-heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        {children && <p>{children}</p>}
      </div>
      {action}
    </header>
  );
}
export function ProblemRows({
  problems,
  solved = [],
  context = "",
  catalog = false,
}: {
  problems: Problem[];
  solved?: number[];
  context?: string;
  catalog?: boolean;
}) {
  return (
    <div className="table-scroll">
      <table className="problem-table">
        <thead>
          <tr>
            <th>Status</th>
            <th>Problem</th>
            <th>Difficulty</th>
            <th>Topics</th>
            <th>Points</th>
            <th>
              <span className="sr-only">Open</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {problems.map((p, i) => (
            <tr key={p.id}>
              <td>
                {solved.includes(p.id) ? (
                  <Check
                    className="green"
                    size={17}
                    aria-label="Solved"
                    role="img"
                  />
                ) : (
                  <Circle
                    size={15}
                    className="muted"
                    aria-label="Unsolved"
                    role="img"
                  />
                )}
              </td>
              <td>
                <Link href={"/problems/" + p.slug + context}>
                  <span className="row-number">
                    {String(catalog ? p.id : i + 1).padStart(2, "0")}
                  </span>
                  {p.title}
                </Link>
              </td>
              <td>
                <Tag kind={p.difficulty}>{p.difficulty}</Tag>
              </td>
              <td>
                <div className="tags">
                  {p.topics.slice(0, 2).map((t) => (
                    <span className="topic" key={t}>
                      {t}
                    </span>
                  ))}
                </div>
              </td>
              <td className="mono">{p.points}</td>
              <td>
                <Link
                  className="icon-link"
                  aria-label={"Solve " + p.title}
                  href={"/problems/" + p.slug + context}
                >
                  <ArrowRight size={16} />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function SubmissionRows({ items }: { items: Submission[] }) {
  if (!items.length)
    return (
      <Empty>
        Your first solution starts here. Pick a challenge and submit your code.
      </Empty>
    );
  return (
    <div className="table-scroll">
      <table>
        <thead>
          <tr>
            <th>Problem</th>
            <th>Verdict</th>
            <th>Language</th>
            <th>Mode</th>
            <th>Submitted</th>
          </tr>
        </thead>
        <tbody>
          {items.map((s) => (
            <tr key={s.id}>
              <td>
                <Link href={"/submissions/" + s.id}>{s.problem_title}</Link>
              </td>
              <td>
                <Tag kind={s.verdict}>{verdictLabel(s.verdict)}</Tag>
              </td>
              <td className="mono">{s.language}</td>
              <td>{s.mode}</td>
              <td className="muted">{date(s.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function Modal({
  title,
  children,
  onClose,
}: {
  title: string;
  children: React.ReactNode;
  onClose: () => void;
}) {
  const panel = useRef<HTMLElement>(null);
  useEffect(() => {
    const previous = document.activeElement;
    const dialog = panel.current;
    if (!dialog) return;
    const controls = () =>
      Array.from(
        dialog.querySelectorAll<HTMLElement>(
          'a[href],button:enabled,input:enabled,textarea:enabled,select:enabled,[tabindex="0"]',
        ),
      ).filter((node) => node.getClientRects().length);
    (
      dialog.querySelector<HTMLElement>("input:enabled") || controls()[0]
    )?.focus();
    const trap = (e: KeyboardEvent) => {
      if (e.key !== "Tab") return;
      const items = controls();
      const first = items[0],
        last = items[items.length - 1];
      if (
        !dialog.contains(document.activeElement) ||
        document.activeElement === (e.shiftKey ? first : last)
      ) {
        e.preventDefault();
        (e.shiftKey ? last : first)?.focus();
      }
    };
    document.addEventListener("keydown", trap);
    return () => {
      document.removeEventListener("keydown", trap);
      if (previous instanceof HTMLElement) previous.focus();
    };
  }, []);
  useEffect(() => {
    const close = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    document.addEventListener("keydown", close);
    return () => document.removeEventListener("keydown", close);
  }, [onClose]);
  return (
    <div className="modal-backdrop">
      <section
        ref={panel}
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={title}
      >
        <div className="panel-title">
          <h2>{title}</h2>
          <button
            className="icon-button"
            onClick={onClose}
            aria-label="Close dialog"
          >
            <X size={20} />
          </button>
        </div>
        {children}
      </section>
    </div>
  );
}
export function ProblemPicker({
  problems,
  selected,
  onChange,
}: {
  problems: Problem[];
  selected: number[];
  onChange: (ids: number[]) => void;
}) {
  return (
    <fieldset className="picker">
      <legend>Choose challenges</legend>
      {problems.map((p) => (
        <label key={p.id}>
          <input
            type="checkbox"
            checked={selected.includes(p.id)}
            onChange={(e) =>
              onChange(
                e.target.checked
                  ? [...selected, p.id]
                  : selected.filter((id) => id !== p.id),
              )
            }
          />
          <span>{p.title}</span>
          <Tag kind={p.difficulty}>{p.difficulty}</Tag>
        </label>
      ))}
    </fieldset>
  );
}
