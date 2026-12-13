"use client";
import { FormEvent, useState } from "react";
import Link from "next/link";
import { Plus, Trash2, Check, PencilRuler, Trophy } from "lucide-react";
import { send, User, Problem, Contest } from "@/lib/api";
import { Heading, ErrorBox, useResource, ProblemPicker } from "./ui";

export default function Studio({ user }: { user: User }) {
  const [tab, setTab] = useState("problem");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState<{ text: string; href: string } | null>(
    null,
  );
  const [busy, setBusy] = useState(false);
  const [tests, setTests] = useState([
    { stdin: "", expected: "", sample: true },
    { stdin: "", expected: "", sample: false },
  ]);
  const [selected, setSelected] = useState<number[]>([]);
  const { data: catalog, reload } = useResource<{ items: Problem[] }>(
    "/problems?limit=100",
  );
  if (user.role === "student")
    return (
      <ErrorBox error="Creator studio is available to faculty, recruiters, and admins. Ask the platform administrator to assign your faculty role." />
    );
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const fd = new FormData(form);
    setBusy(true);
    setError("");
    setSuccess(null);
    try {
      if (tab === "problem") {
        const p = await send<Problem>("/admin/problems", {
          visibility:
            user.role === "recruiter"
              ? "private"
              : fd.get("visibility") || "public",
          title: fd.get("title"),
          slug: fd.get("slug"),
          difficulty: fd.get("difficulty"),
          topics: String(fd.get("topics"))
            .split(",")
            .map((x) => x.trim())
            .filter(Boolean),
          statement: fd.get("statement"),
          constraints: fd.get("constraints"),
          starter: {
            python: fd.get("starter"),
            cpp: "#include <bits/stdc++.h>\nusing namespace std;\nint main() {\n    // Your code here\n}\n",
            java: "import java.util.*;\npublic class Main {\n    public static void main(String[] args) {\n        // Your code here\n    }\n}\n",
          },
          hints: String(fd.get("hint")).trim()
            ? [String(fd.get("hint")).trim()]
            : [],
          tests,
        });
        setSuccess({
          text: "Challenge published. Review it in the coding workspace.",
          href: "/problems/" + p.slug,
        });
        reload();
      } else {
        const c = await send<Contest>("/contests", {
          title: fd.get("title"),
          description: fd.get("description"),
          starts_at: new Date(String(fd.get("start"))).toISOString(),
          ends_at: new Date(String(fd.get("end"))).toISOString(),
          problem_ids: selected,
        });
        setSuccess({
          text: "Contest scheduled. Registration is open.",
          href: "/contests/" + c.id,
        });
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Heading eyebrow="CREATE SOMETHING WORTH SOLVING" title="Creator studio.">
        Design a challenge. Bring your campus together.
      </Heading>
      <div className="studio-tabs">
        <button
          disabled={busy}
          onClick={() => {
            setTab("problem");
            setError("");
            setSuccess(null);
          }}
          className={tab === "problem" ? "active" : ""}
        >
          <PencilRuler size={18} />
          Publish a challenge
        </button>
        {user.role !== "recruiter" && (
          <button
            disabled={busy}
            onClick={() => {
              setTab("contest");
              setError("");
              setSuccess(null);
            }}
            className={tab === "contest" ? "active" : ""}
          >
            <Trophy size={18} />
            Schedule a contest
          </button>
        )}
      </div>
      <section className="panel studio-panel">
        {["problem", ...(user.role === "recruiter" ? [] : ["contest"])].map(
          (section) => (
            <form
              className="form-stack"
              onSubmit={submit}
              key={section}
              style={section === tab ? undefined : { display: "none" }}
            >
              {tab === section && (
                <>
                  <ErrorBox error={error} />
                  {success && (
                    <div className="success">
                      <Check size={18} />
                      {success.text}
                      <Link href={success.href}>Open →</Link>
                    </div>
                  )}
                </>
              )}
              <label>
                {section === "problem" ? "Challenge title" : "Contest title"}
                <input
                  name="title"
                  required
                  minLength={3}
                  maxLength={120}
                  placeholder={
                    section === "problem"
                      ? "e.g. Sensor Stream"
                      : "e.g. Campus Code Sprint"
                  }
                />
              </label>
              {section === "problem" ? (
                <>
                  <div className="form-grid">
                    <label>
                      URL slug
                      <input
                        name="slug"
                        required
                        pattern="[a-z0-9]+(-[a-z0-9]+)*"
                        maxLength={80}
                        placeholder="sensor-stream"
                      />
                    </label>
                    <label>
                      Difficulty
                      <select name="difficulty">
                        <option>Easy</option>
                        <option>Medium</option>
                        <option>Hard</option>
                      </select>
                    </label>
                  </div>
                  {user.role === "admin" && (
                    <label>
                      Visibility
                      <select name="visibility">
                        <option value="public">Public practice catalog</option>
                        <option value="private">Private assessment bank</option>
                      </select>
                    </label>
                  )}
                  {user.role === "recruiter" && (
                    <p className="notice">
                      This question is private. It appears only in your
                      assessment bank and in authorized candidate attempts.
                    </p>
                  )}
                  <label>
                    Topics (comma-separated)
                    <input
                      name="topics"
                      required
                      placeholder="Arrays, Hashing"
                    />
                  </label>
                  <label>
                    Problem statement
                    <textarea
                      name="statement"
                      rows={7}
                      minLength={30}
                      maxLength={16000}
                      required
                      placeholder="Explain the task, input format, and expected output format."
                    />
                  </label>
                  <label>
                    Constraints
                    <textarea
                      name="constraints"
                      rows={2}
                      required
                      minLength={3}
                      maxLength={2000}
                      placeholder="Input sizes and value ranges"
                    />
                  </label>
                  <label>
                    Python starter code
                    <textarea
                      className="code-input"
                      name="starter"
                      rows={5}
                      required
                      defaultValue={
                        "import sys\n\ndef solve():\n    # Read input and print your answer.\n    pass\n\nsolve()"
                      }
                    />
                  </label>
                  <label>
                    Optional guided hint
                    <input
                      name="hint"
                      maxLength={1000}
                      placeholder="Help students take the next step without revealing the solution"
                    />
                  </label>
                  <div className="section-title">
                    <h3>Test cases</h3>
                    <button
                      type="button"
                      className="button small"
                      disabled={tests.length >= 20}
                      onClick={() =>
                        setTests([
                          ...tests,
                          { stdin: "", expected: "", sample: false },
                        ])
                      }
                    >
                      <Plus size={14} />
                      Add test
                    </button>
                  </div>
                  <p className="muted">
                    Include at least one sample and one hidden test. Validate
                    the expected outputs before publishing.
                  </p>
                  {tests.map((t, i) => (
                    <div className="test-form" key={i}>
                      <div className="panel-title">
                        <strong>Test {i + 1}</strong>
                        <label className="checkbox-label">
                          <input
                            type="checkbox"
                            checked={t.sample}
                            onChange={(e) =>
                              setTests(
                                tests.map((x, j) =>
                                  j === i
                                    ? { ...x, sample: e.target.checked }
                                    : x,
                                ),
                              )
                            }
                          />
                          Show as sample
                        </label>
                        <button
                          type="button"
                          disabled={tests.length <= 2}
                          className="icon-button"
                          aria-label={"Remove test " + (i + 1)}
                          onClick={() =>
                            setTests(tests.filter((_, j) => i !== j))
                          }
                        >
                          <Trash2 size={15} />
                        </button>
                      </div>
                      <div className="form-grid">
                        <label>
                          Input
                          <textarea
                            value={t.stdin}
                            rows={3}
                            maxLength={16000}
                            onChange={(e) =>
                              setTests(
                                tests.map((x, j) =>
                                  j === i ? { ...x, stdin: e.target.value } : x,
                                ),
                              )
                            }
                          />
                        </label>
                        <label>
                          Expected output
                          <textarea
                            value={t.expected}
                            rows={3}
                            maxLength={16000}
                            onChange={(e) =>
                              setTests(
                                tests.map((x, j) =>
                                  j === i
                                    ? { ...x, expected: e.target.value }
                                    : x,
                                ),
                              )
                            }
                          />
                        </label>
                      </div>
                    </div>
                  ))}
                </>
              ) : (
                <>
                  <label>
                    Description
                    <textarea
                      name="description"
                      rows={3}
                      required
                      minLength={10}
                      maxLength={2000}
                      placeholder="What will participants practice?"
                    />
                  </label>
                  <div className="form-grid">
                    <label>
                      Starts (your local time)
                      <input name="start" type="datetime-local" required />
                    </label>
                    <label>
                      Ends (your local time)
                      <input name="end" type="datetime-local" required />
                    </label>
                  </div>
                  <ProblemPicker
                    problems={catalog?.items || []}
                    selected={selected}
                    onChange={setSelected}
                  />
                  <p className="notice">
                    Contests use the public practice catalog. These events are
                    for learning; public problems are not confidential
                    assessments.
                  </p>
                </>
              )}
              <button
                className="button primary"
                disabled={busy || (section === "contest" && !selected.length)}
              >
                {busy
                  ? "Saving…"
                  : section === "problem"
                    ? "Publish challenge"
                    : "Schedule contest"}
              </button>
            </form>
          ),
        )}
      </section>
    </>
  );
}
