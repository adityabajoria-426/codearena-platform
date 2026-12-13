"use client";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState, FormEvent } from "react";
import {
  ArrowRight,
  Code2,
  LayoutDashboard,
  Terminal,
  Trophy,
  GraduationCap,
  Database,
  History,
  PencilRuler,
  LogOut,
  Search,
  Menu,
  X,
  ChevronRight,
  ShieldCheck,
  Zap,
  BookOpen,
  BriefcaseBusiness,
  Activity,
} from "lucide-react";
import { api, send, User, ApiError } from "@/lib/api";
import { ErrorBox, Spinner } from "./ui";
import {
  DashboardPage,
  ProblemsPage,
  HistoryPage,
  SubmissionPage,
} from "./Practice";
import Workspace from "./Workspace";
import {
  ContestsPage,
  ContestPage,
  ClassroomsPage,
  ClassroomPage,
} from "./Campus";
import Studio from "./Studio";
import Learning from "./Learning";
import { AssessmentsPage, AssessmentPage } from "./Assessments";
import Operations from "./Operations";
import Account from "./Account";
import Notifications, { NotificationBell } from "./Notifications";

const NAV = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/problems", label: "Practice", icon: Code2 },
  { href: "/learn", label: "Learning paths", icon: BookOpen },
  { href: "/contests", label: "Contests", icon: Trophy },
  { href: "/sql", label: "SQL Lab", icon: Database },
  { href: "/classrooms", label: "Classrooms", icon: GraduationCap },
  { href: "/assessments", label: "Assessments", icon: BriefcaseBusiness },
  { href: "/submissions", label: "Submissions", icon: History },
];

export default function Arena() {
  const path = usePathname();
  const params = useSearchParams();
  const challenge = params.get("challenge") ?? "";
  const resume = /^[a-z0-9-]+$/.test(challenge) ? challenge : "";
  const language = params.get("language") ?? "";
  const guestLanguage = ["sql", "python", "cpp", "java"].includes(language)
    ? language
    : "";
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [ready, setReady] = useState(false);
  const [authError, setAuthError] = useState("");
  const [menu, setMenu] = useState(false);
  const [search, setSearch] = useState("");
  useEffect(() => {
    api<User>("/me")
      .then(setUser)
      .catch((e) => {
        if (!(e instanceof ApiError) || e.status !== 401)
          setAuthError(e.message);
      })
      .finally(() => setReady(true));
  }, []);
  useEffect(() => setMenu(false), [path, params]);
  useEffect(() => {
    if (!menu) return;
    const close = (e: KeyboardEvent) => {
      if (e.key === "Escape") setMenu(false);
    };
    document.addEventListener("keydown", close);
    return () => document.removeEventListener("keydown", close);
  }, [menu]);
  useEffect(() => {
    const expired = () => {
      setUser(null);
      setAuthError("Your session ended. Sign in to continue.");
    };
    window.addEventListener("arena:session-expired", expired);
    return () => window.removeEventListener("arena:session-expired", expired);
  }, []);
  if (path === "/login" || path === "/register")
    return (
      <Auth
        register={path === "/register"}
        query={resume ? `?challenge=${resume}&language=${guestLanguage}` : ""}
        onUser={(u) => {
          setAuthError("");
          setUser(u);
          setReady(true);
          router.replace(
            resume ? `/problems/${resume}?resume=${guestLanguage}` : "/",
          );
        }}
      />
    );
  if (!ready) return <Spinner />;
  const protectedPage =
    path === "/" ||
    path.startsWith("/contests") ||
    path.startsWith("/classrooms") ||
    path.startsWith("/submissions") ||
    path.startsWith("/assessments") ||
    path.startsWith("/learn") ||
    path === "/account" ||
    path === "/notifications" ||
    path === "/operations" ||
    path === "/studio";
  const segments = path.split("/").filter(Boolean);
  const activeLabel =
    path === "/"
      ? "Overview"
      : NAV.find((n) => n.href !== "/" && path.startsWith(n.href))?.label ||
        (path === "/studio"
          ? "Creator studio"
          : path === "/account"
            ? "Security"
            : path === "/notifications"
              ? "Notifications"
              : path === "/operations"
                ? "Operations"
                : "Practice");
  let content: React.ReactNode;
  if (segments.length > 2) content = <NotFound />;
  else if (!user && protectedPage) content = <Welcome error={authError} />;
  else if (path === "/") content = <DashboardPage user={user!} />;
  else if (path === "/problems" || path === "/sql")
    content = <ProblemsPage user={user} sql={path === "/sql"} />;
  else if (segments[0] === "problems" && segments[1])
    content = (
      <Workspace key={user?.id ?? "guest"} slug={segments[1]} user={user} />
    );
  else if (path === "/contests") content = <ContestsPage />;
  else if (segments[0] === "contests" && segments[1])
    content = <ContestPage id={segments[1]} />;
  else if (path === "/classrooms") content = <ClassroomsPage user={user!} />;
  else if (segments[0] === "classrooms" && segments[1])
    content = <ClassroomPage id={segments[1]} />;
  else if (path === "/submissions") content = <HistoryPage />;
  else if (segments[0] === "submissions" && segments[1])
    content = <SubmissionPage id={segments[1]} />;
  else if (path === "/studio") content = <Studio user={user!} />;
  else if (segments[0] === "learn") content = <Learning slug={segments[1]} />;
  else if (path === "/assessments") content = <AssessmentsPage user={user!} />;
  else if (segments[0] === "assessments" && segments[1])
    content = <AssessmentPage id={segments[1]} />;
  else if (path === "/account") content = <Account user={user!} />;
  else if (path === "/notifications") content = <Notifications />;
  else if (path === "/operations") content = <Operations user={user!} />;
  else content = <NotFound />;
  return (
    <div className="app-shell">
      {menu && (
        <button
          className="menu-shade"
          aria-label="Close navigation"
          onClick={() => setMenu(false)}
        />
      )}
      <aside className={"sidebar " + (menu ? "open" : "")}>
        <Link href="/" className="brand">
          <span className="brand-mark">
            <Code2 size={23} />
          </span>
          <span>
            code<span className="brand-light">arena</span>
            <small>YOUR NEXT BREAKTHROUGH</small>
          </span>
        </Link>
        <div className="nav-caption">WORKSPACE</div>
        <nav onClick={() => setMenu(false)}>
          {NAV.map((n) => (
            <Link
              key={n.href}
              className={
                path === n.href || (n.href !== "/" && path.startsWith(n.href))
                  ? "active"
                  : ""
              }
              href={n.href}
            >
              <n.icon size={19} />
              {n.label}
              {n.href === "/sql" && <span className="new-pill">LAB</span>}
            </Link>
          ))}
        </nav>
        {user && user.role !== "student" && (
          <>
            <div className="nav-caption">MANAGE</div>
            <nav>
              <Link
                href="/studio"
                className={path === "/studio" ? "active" : ""}
              >
                <PencilRuler size={19} />
                Creator studio
              </Link>
              {user.role === "admin" && (
                <Link
                  href="/operations"
                  className={path === "/operations" ? "active" : ""}
                >
                  <Activity size={19} />
                  Operations
                </Link>
              )}
            </nav>
          </>
        )}
        <div className="sidebar-bottom">
          <div className="campus-note">
            <div className="campus-icon">
              <GraduationCap size={22} />
            </div>
            <strong>Better, together.</strong>
            <p>Build skills with your campus community.</p>
            <Link href="/classrooms">
              Open classrooms <ArrowRight size={14} />
            </Link>
          </div>
          <a
            className="repo-link"
            href="https://github.com/adityabajoria-426"
            target="_blank"
            rel="noreferrer"
          >
            <Code2 size={16} /> Author on GitHub <ArrowRight size={14} />
          </a>
          {user && (
            <Link className="repo-link" href="/account">
              <ShieldCheck size={16} />
              Account security
            </Link>
          )}
          <div className="profile-mini">
            <div className="avatar">
              {user ? user.name.slice(0, 2).toUpperCase() : "CA"}
            </div>
            <div>
              <strong>{user?.name || "Welcome, coder"}</strong>
              <small>{user ? "@" + user.handle : "Start your journey"}</small>
            </div>
            {user && (
              <button
                className="icon-button"
                aria-label="Sign out"
                onClick={async () => {
                  try {
                    await send("/auth/logout", {});
                    setAuthError("");
                    setUser(null);
                    router.push("/login");
                  } catch (e) {
                    setAuthError((e as Error).message);
                  }
                }}
              >
                <LogOut size={16} />
              </button>
            )}
          </div>
        </div>
      </aside>
      <div className="main-shell">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="icon-button menu-button"
              aria-label="Open navigation"
              onClick={() => setMenu(!menu)}
            >
              {menu ? <X /> : <Menu />}
            </button>
            <span>Workspace</span>
            <ChevronRight size={14} />
            <strong>{activeLabel}</strong>
          </div>
          <form
            className="global-search"
            onSubmit={(e) => {
              e.preventDefault();
              router.push("/problems?q=" + encodeURIComponent(search));
            }}
          >
            <Search size={16} />
            <input
              aria-label="Search challenges"
              maxLength={100}
              placeholder="Find your next challenge…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <kbd>↵</kbd>
          </form>
          <div className="topbar-right">
            <span className="version-pill">V4.1</span>
            {user && <NotificationBell key={user.id} />}
            {user ? (
              <span className="avatar small">
                {user.name.slice(0, 2).toUpperCase()}
              </span>
            ) : (
              <Link className="button small" href="/login">
                Sign in
              </Link>
            )}
          </div>
        </header>
        <main
          className={
            "page-content " +
            (segments[0] === "problems" && segments[1] ? "workspace-page" : "")
          }
          key={path}
        >
          {user && <ErrorBox error={authError} />}
          {content}
        </main>
        <footer className="footer">
          <span>Code Arena · Built by Aditya Bajoria</span>
          <span>Practice. Compete. Grow.</span>
        </footer>
      </div>
    </div>
  );
}

function NotFound() {
  return (
    <div className="empty">
      <h1>Page not found</h1>
      <Link href="/">Back to your arena</Link>
    </div>
  );
}

function Welcome({ error }: { error: string }) {
  return (
    <>
      <ErrorBox error={error} />
      <div className="welcome-hero">
        <div className="eyebrow">
          <span className="live-dot" /> YOUR NEXT CHAPTER STARTS HERE
        </div>
        <h1>
          Small challenges.
          <br />
          <span>Serious progress.</span>
        </h1>
        <p>
          Your space to turn concepts into code. Practice algorithms, master
          SQL, and put your skills to the test with your campus.
        </p>
        <div className="button-row">
          <Link className="button primary" href="/register">
            Enter the arena <ArrowRight size={17} />
          </Link>
          <Link className="button" href="/problems">
            Explore challenges
          </Link>
        </div>
        <div className="welcome-code">
          <div className="window-dots">
            <i />
            <i />
            <i />
            <span>your_next_breakthrough.py</span>
          </div>
          <pre>
            <span className="purple">def</span> build_your_future():{"\n"}{" "}
            skills = practice_every_day(){"\n"}{" "}
            <span className="purple">return</span> skills + curiosity{"\n\n"}
            <span className="green"># The best time to start is now.</span>
          </pre>
        </div>
      </div>
      <div className="feature-grid">
        {[
          {
            icon: Terminal,
            title: "A real coding workspace",
            text: "Monaco editor, saved drafts, automatic verdicts, and a history of every attempt.",
          },
          {
            icon: Database,
            title: "SQL with a purpose",
            text: "Work with shipment data and learn filtering, joins, aggregates, and window functions.",
          },
          {
            icon: GraduationCap,
            title: "Built for your campus",
            text: "Practice contests, classroom assignments, and clear progress reports.",
          },
        ].map((f) => (
          <article className="panel feature" key={f.title}>
            <f.icon size={24} />
            <h3>{f.title}</h3>
            <p>{f.text}</p>
          </article>
        ))}
      </div>
    </>
  );
}

function Auth({
  register,
  query,
  onUser,
}: {
  register: boolean;
  query: string;
  onUser: (u: User) => void;
}) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const fd = new FormData(e.currentTarget);
    const body = Object.fromEntries(fd);
    try {
      onUser(
        await send<User>(register ? "/auth/register" : "/auth/login", body),
      );
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <div className="auth-page">
      <div className="auth-story">
        <Link className="brand" href="/">
          <span className="brand-mark">
            <Code2 />
          </span>
          codearena
        </Link>
        <div>
          <div className="eyebrow">ONE SOLUTION AT A TIME</div>
          <h1>
            Your next breakthrough
            <br />
            starts with a challenge.
          </h1>
          <p>A focused space for the developer you’re becoming.</p>
          <div className="auth-points">
            <span>
              <Terminal />
              Code with confidence
            </span>
            <span>
              <Trophy />
              Compete with your campus
            </span>
            <span>
              <Zap />
              See your progress
            </span>
          </div>
        </div>
        <small>Created by Aditya Bajoria · Code Arena 4.1</small>
      </div>
      <div className="auth-card">
        <span className="brand-mark">
          <Code2 />
        </span>
        <h1>{register ? "Join the arena." : "Welcome back."}</h1>
        <p>
          {register
            ? "Build your skills. Make your next move."
            : "Your next solution is waiting for you."}
        </p>
        <form onSubmit={submit} className="form-stack">
          <ErrorBox error={error} />
          {register && (
            <>
              <label>
                Full name
                <input
                  name="name"
                  minLength={2}
                  maxLength={80}
                  required
                  autoComplete="name"
                  placeholder="Aditya Bajoria"
                />
              </label>
              <label>
                Handle
                <input
                  name="handle"
                  pattern="[a-z][a-z0-9_]{2,29}"
                  required
                  placeholder="aditya_codes"
                  autoComplete="username"
                />
                <small>3–30 lowercase letters, numbers or underscores.</small>
              </label>
            </>
          )}
          <label>
            Email address
            <input
              name="email"
              type="email"
              autoComplete="email"
              required
              placeholder="you@example.com"
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              minLength={10}
              maxLength={128}
              autoComplete={register ? "new-password" : "current-password"}
              required
              placeholder="At least 10 characters"
            />
          </label>
          <button disabled={busy} className="button primary">
            {busy ? "Please wait…" : register ? "Create account" : "Sign in"}
            <ArrowRight size={16} />
          </button>
        </form>
        <p className="auth-switch">
          {register ? "Already have an account?" : "New to Code Arena?"}{" "}
          <Link href={(register ? "/login" : "/register") + query}>
            {register ? "Sign in" : "Create an account"}
          </Link>
        </p>
        <div className="auth-secure">
          <ShieldCheck size={15} />
          Your work stays connected to your account.
        </div>
      </div>
    </div>
  );
}
