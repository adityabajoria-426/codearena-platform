"use client";
export default function ErrorBoundary({ reset }: { reset: () => void }) {
  return (
    <main className="boot">
      <h1>Something went wrong.</h1>
      <p>Your saved submissions are still available.</p>
      <button onClick={reset}>Try again</button>
    </main>
  );
}
