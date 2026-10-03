"use client";
import { FormEvent, useState } from "react";
import { ShieldCheck } from "lucide-react";
import { User, date, send } from "@/lib/api";
import { Heading, ErrorBox, Spinner, useResource } from "./ui";

export default function Account({ user }: { user: User }) {
  const { data, error, reload } = useResource<{
    active_sessions: number;
    current_expires_at: string;
  }>("/account/security");
  const [current, setCurrent] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState("");
  const [notice, setNotice] = useState("");
  async function change(e: FormEvent) {
    e.preventDefault();
    setFailure("");
    setNotice("");
    if (password !== confirm) {
      setFailure("The new passwords do not match.");
      return;
    }
    setBusy(true);
    try {
      await send("/account/password", {
        current_password: current,
        new_password: password,
      });
      setCurrent("");
      setPassword("");
      setConfirm("");
      reload();
      setNotice("Password changed. All other sessions have been signed out.");
    } catch (e) {
      setFailure((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function revoke() {
    setBusy(true);
    setFailure("");
    setNotice("");
    try {
      await send("/account/logout-others", {});
      reload();
      setNotice(
        "Other sessions have been signed out. You are still signed in here.",
      );
    } catch (e) {
      setFailure((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Heading eyebrow="YOUR ACCOUNT" title="Security.">
        Manage your password and sign-in sessions.
      </Heading>
      <ErrorBox error={failure || error} />
      {notice && (
        <div className="success-notice" role="status">
          <ShieldCheck size={18} />
          {notice}
        </div>
      )}
      <div className="account-grid">
        <section className="panel v4-panel">
          <h2>Change password</h2>
          <p className="muted">
            Choose a unique password with at least 10 characters.
          </p>
          <form className="stack-form" onSubmit={change}>
            <label>
              Current password
              <input
                type="password"
                autoComplete="current-password"
                required
                maxLength={128}
                value={current}
                onChange={(e) => setCurrent(e.target.value)}
              />
            </label>
            <label>
              New password
              <input
                type="password"
                autoComplete="new-password"
                required
                minLength={10}
                maxLength={128}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
              />
            </label>
            <label>
              Confirm new password
              <input
                type="password"
                autoComplete="new-password"
                required
                minLength={10}
                maxLength={128}
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
              />
            </label>
            <button className="button primary" disabled={busy}>
              {busy ? "Saving…" : "Change password"}
            </button>
          </form>
        </section>
        <section className="panel v4-panel">
          <h2>Signed in as @{user.handle}</h2>
          <p className="muted">
            {user.email} · {user.role}
          </p>
          {data ? (
            <>
              <p>
                <strong>{data.active_sessions}</strong> active{" "}
                {data.active_sessions === 1 ? "session" : "sessions"}
              </p>
              <p className="muted">
                This session expires {date(data.current_expires_at)}.
              </p>
              <button
                className="button"
                disabled={busy || data.active_sessions < 2}
                onClick={() => void revoke()}
              >
                Sign out other sessions
              </button>
              <p className="muted">
                Use this after signing in on a shared device. Changing your
                password also signs out every other session.
              </p>
            </>
          ) : (
            <Spinner />
          )}
        </section>
      </div>
    </>
  );
}
