import type { ReactNode } from "react";

/** An honest empty state: says what to do in game to get data. */
export function Empty({ children }: { children: ReactNode }) {
  return (
    <div className="empty" role="status">
      {children}
    </div>
  );
}

export function Loading() {
  return <div className="loading">Loading…</div>;
}

export function ErrorBox({ error }: { error: Error | null }) {
  if (!error) return null;
  return (
    <div className="error" role="alert">
      Could not load this from the API: {error.message}. Is the back end running? (
      <code>docker compose up -d</code>)
    </div>
  );
}
