"use client";
import { useState } from "react";
import { Sparkles } from "lucide-react";
import { send } from "@/lib/api";
import { ErrorBox } from "./ui";

export default function Coach({
  slug,
  source,
  language,
  configured,
}: {
  slug: string;
  source: string;
  language: string;
  configured: boolean;
}) {
  const [goal, setGoal] = useState("next-step");
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [hint, setHint] = useState("");
  const [error, setError] = useState("");
  async function ask() {
    setBusy(true);
    setError("");
    setHint("");
    try {
      const r = await send<{ hint: string }>("/problems/" + slug + "/coach", {
        source,
        language,
        goal,
        consent,
      });
      setHint(r.hint);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="coach-panel">
      <h3>
        <Sparkles size={17} />
        AI practice coach
      </h3>
      {configured ? (
        <>
          <p>
            Get a conceptual hint based on your current draft. AI suggestions
            can be wrong; check them against the problem and sample results.
          </p>
          <label>
            Help me with
            <select value={goal} onChange={(e) => setGoal(e.target.value)}>
              <option value="next-step">My next step</option>
              <option value="concept">Understanding the concept</option>
              <option value="debug">Debugging my approach</option>
            </select>
          </label>
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
            />
            Send this problem and my current code to OpenAI for a hint.
          </label>
          {source.length > 16000 && (
            <p className="orange">
              AI coaching accepts drafts up to 16,000 characters.
            </p>
          )}
          <button
            className="button primary small"
            disabled={busy || !consent || source.length > 16000}
            onClick={() => void ask()}
          >
            <Sparkles size={14} />
            {busy ? "Thinking…" : "Ask for a hint"}
          </button>
        </>
      ) : (
        <p>
          AI coaching is not connected yet. The guided hints above work without
          an AI account.
        </p>
      )}
      <ErrorBox error={error} />
      {hint && (
        <div className="coach-answer" aria-live="polite">
          <span className="eyebrow">AI SUGGESTION</span>
          <p>{hint}</p>
        </div>
      )}
    </section>
  );
}
