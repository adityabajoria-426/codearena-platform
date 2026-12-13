"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  RefreshCw,
  Server,
  Timer,
  AlertTriangle,
} from "lucide-react";
import { Operations as OperationsData, User, date, send } from "@/lib/api";
import { Heading, ErrorBox, Empty, Spinner, Tag, useResource } from "./ui";

export default function Operations({ user }: { user: User }) {
  const { data, error, reload } = useResource<OperationsData>(
    user.role === "admin" ? "/admin/operations" : null,
  );
  const [actionError, setError] = useState("");
  const [busy, setBusy] = useState("");
  useEffect(() => {
    const t = setInterval(reload, 10000);
    return () => clearInterval(t);
  }, [reload]);
  if (user.role !== "admin")
    return <ErrorBox error="Operations is available to administrators." />;
  if (error) return <ErrorBox error={error} />;
  if (!data) return <Spinner />;
  async function retry(id: string) {
    setBusy(id);
    setError("");
    try {
      await send("/admin/jobs/" + id + "/retry", {});
      reload();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy("");
    }
  }
  const metrics = [
    { label: "Queued", value: data.counts.QUEUED || 0, icon: Server },
    { label: "Running", value: data.counts.RUNNING || 0, icon: Activity },
    {
      label: "Oldest queued",
      value: data.oldest_queued_seconds + "s",
      icon: Timer,
    },
    {
      label: "Expired leases",
      value: data.expired_leases,
      icon: AlertTriangle,
    },
  ];
  return (
    <>
      <Heading
        eyebrow="KEEP THE ARENA RUNNING"
        title="Operations."
        action={
          <button className="button" onClick={reload}>
            <RefreshCw size={15} />
            Refresh
          </button>
        }
      >
        Live database job state. Refreshes every 10 seconds.
      </Heading>
      <ErrorBox error={actionError} />
      {data.alerts.length > 0 && (
        <section
          className="panel operations-alerts"
          aria-label="Operational alerts"
        >
          <h2>Needs attention</h2>
          <ul>
            {data.alerts.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </section>
      )}
      <div className="metric-grid">
        {metrics.map((m) => (
          <div className="panel metric" key={m.label}>
            <span>
              {m.label}
              <m.icon size={19} />
            </span>
            <strong>{m.value}</strong>
          </div>
        ))}
      </div>
      <div className="panel v4-panel operations-status">
        <Tag>{data.queue_mode} queue</Tag>
        <span>{data.submissions_24h} submissions in 24 hours</span>
        <span>
          Public catalog cache:{" "}
          {data.catalog_cache_seconds
            ? `${data.catalog_cache_seconds}s`
            : "Disabled"}
        </span>
        <span>
          Code execution:{" "}
          {data.judge_configured ? "Configured" : "Not configured"}
        </span>
        <span>
          AI coaching: {data.ai_configured ? "Configured" : "Not configured"}
        </span>
      </div>
      <section className="panel">
        <div className="panel-title">
          <h2>Execution service failures</h2>
          <span>Latest 20</span>
        </div>
        <p className="panel-subtitle">
          Fix the provider or worker issue first, then retry. This reuses the
          saved source and frozen problem version; audit history records the
          action.
        </p>
        {data.failures.length ? (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Submission</th>
                  <th>Attempts</th>
                  <th>Created</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {data.failures.map((f) => (
                  <tr key={f.id}>
                    <td>
                      <Link href={"/submissions/" + f.id}>
                        {f.id.slice(0, 8)} · problem {f.problem_id}
                      </Link>
                    </td>
                    <td>{f.attempts}</td>
                    <td>{date(f.created_at)}</td>
                    <td>
                      <button
                        className="button small"
                        disabled={!!busy}
                        onClick={() => void retry(f.id)}
                      >
                        {busy === f.id ? "Requeuing…" : "Retry failed job"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty>No execution service failures.</Empty>
        )}
      </section>
      <section className="panel operations-errors">
        <div className="panel-title">
          <h2>Unexpected errors</h2>
          <span>{data.errors_24h} in 24 hours</span>
        </div>
        <p className="panel-subtitle">
          Match the reference from a failed request to the server log. Error
          messages, passwords, and source code are excluded.
        </p>
        {data.errors.length ? (
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Reference</th>
                  <th>Component</th>
                  <th>Operation</th>
                  <th>Type</th>
                  <th>Time</th>
                </tr>
              </thead>
              <tbody>
                {data.errors.map((e) => (
                  <tr key={e.id}>
                    <td>
                      <code>{e.id}</code>
                    </td>
                    <td>{e.component}</td>
                    <td>{e.operation}</td>
                    <td>{e.error_type}</td>
                    <td>{date(e.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty>No unexpected errors recorded.</Empty>
        )}
      </section>
      <section className="panel operations-audit">
        <div className="panel-title">
          <h2>Audit trail</h2>
          <span>Latest 30 events</span>
        </div>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Actor</th>
                <th>Action</th>
                <th>Target</th>
                <th>Time</th>
              </tr>
            </thead>
            <tbody>
              {data.events.map((e) => (
                <tr key={e.id}>
                  <td>@{e.actor}</td>
                  <td>{e.action}</td>
                  <td className="mono">{e.target.slice(0, 12)}</td>
                  <td>{date(e.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
