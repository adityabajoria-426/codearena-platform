"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Bell, CheckCheck } from "lucide-react";
import { api, date, send } from "@/lib/api";
import { Heading, ErrorBox, Spinner, Empty, useResource } from "./ui";

type Inbox = {
  unread: number;
  has_more: boolean;
  items: {
    id: string;
    message: string;
    href: string;
    read: boolean;
    created_at: string;
  }[];
};
const changed = () => window.dispatchEvent(new Event("arena:inbox"));

export function NotificationBell() {
  const [unread, setUnread] = useState(0);
  useEffect(() => {
    let alive = true;
    const refresh = () => {
      if (document.visibilityState === "hidden") return;
      api<Inbox>("/notifications?limit=1")
        .then((d) => {
          if (alive) setUnread(d.unread);
        })
        .catch(() => {});
    };
    refresh();
    const timer = setInterval(refresh, 30000);
    window.addEventListener("arena:inbox", refresh);
    document.addEventListener("visibilitychange", refresh);
    return () => {
      alive = false;
      clearInterval(timer);
      window.removeEventListener("arena:inbox", refresh);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, []);
  return (
    <Link
      href="/notifications"
      className="notification-bell icon-button"
      aria-label={`Notifications${unread ? `, ${unread} unread` : ""}`}
    >
      <Bell size={19} />
      {unread > 0 && (
        <span className="notification-count">
          {unread > 99 ? "99+" : unread}
        </span>
      )}
    </Link>
  );
}

export default function Notifications() {
  const [offset, setOffset] = useState(0);
  const [failure, setFailure] = useState("");
  const { data, error, reload } = useResource<Inbox>(
    `/notifications?offset=${offset}`,
  );
  useEffect(() => {
    const timer = setInterval(() => {
      if (document.visibilityState !== "hidden") reload();
    }, 30000);
    return () => clearInterval(timer);
  }, [reload]);
  async function read(id?: string) {
    setFailure("");
    try {
      await send(
        id ? `/notifications/${id}/read` : "/notifications/read-all",
        {},
      );
      changed();
      reload();
    } catch (e) {
      setFailure((e as Error).message);
    }
  }
  return (
    <>
      <Heading
        eyebrow="STAY UP TO DATE"
        title="Notifications."
        action={
          <button
            className="button"
            disabled={!data?.unread}
            onClick={() => void read()}
          >
            <CheckCheck size={16} />
            Mark all read
          </button>
        }
      >
        Your submission results stay here for 90 days. Refreshes every 30
        seconds.
      </Heading>
      <ErrorBox error={failure || error} />
      {!data ? (
        <Spinner />
      ) : (
        <section className="panel">
          {data.items.length ? (
            <ul className="notification-list">
              {data.items.map((n) => (
                <li key={n.id} className={n.read ? "" : "unread"}>
                  <Bell size={18} />
                  <div>
                    <Link
                      href={n.href}
                      onClick={() => {
                        if (!n.read) void read(n.id);
                      }}
                    >
                      {n.message}
                    </Link>
                    <small>
                      {date(n.created_at)}
                      {!n.read && " · Unread"}
                    </small>
                  </div>
                  {!n.read && (
                    <button
                      className="button small"
                      onClick={() => void read(n.id)}
                    >
                      Mark read
                    </button>
                  )}
                </li>
              ))}
            </ul>
          ) : (
            <Empty>New submission results will appear here.</Empty>
          )}
          <div className="inbox-pagination">
            <button
              className="button small"
              disabled={!offset}
              onClick={() => setOffset((n) => Math.max(0, n - 20))}
            >
              Previous
            </button>
            <span>Page {offset / 20 + 1}</span>
            <button
              className="button small"
              disabled={!data.has_more || offset >= 10000}
              onClick={() => setOffset((n) => n + 20)}
            >
              Next
            </button>
          </div>
        </section>
      )}
    </>
  );
}
