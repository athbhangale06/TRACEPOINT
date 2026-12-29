"use client";

import { useEffect, useState } from "react";

type HealthResponse = {
  status: string;
  service: string;
};

type ConnectionState = "checking" | "online" | "offline";

const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function SystemStatus() {
  const [state, setState] = useState<ConnectionState>("checking");
  const [checkedAt, setCheckedAt] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();

    async function checkApi() {
      try {
        const response = await fetch(`${apiBaseUrl}/api/v1/health`, {
          cache: "no-store",
          signal: controller.signal,
        });
        if (!response.ok) throw new Error("Health check failed");
        const data = (await response.json()) as HealthResponse;
        setState(data.status === "ok" ? "online" : "offline");
        setCheckedAt(new Date().toLocaleTimeString());
      } catch {
        if (!controller.signal.aborted) {
          setState("offline");
          setCheckedAt(new Date().toLocaleTimeString());
        }
      }
    }

    void checkApi();
    const interval = window.setInterval(() => void checkApi(), 30_000);
    return () => {
      controller.abort();
      window.clearInterval(interval);
    };
  }, []);

  const label =
    state === "online" ? "Connected" : state === "offline" ? "Unavailable" : "Checking";

  const dotClass =
    state === "online"
      ? "bg-emerald-400"
      : state === "offline"
        ? "bg-rose-400"
        : "bg-amber-400 animate-pulse";

  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <article className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
        <div className="flex items-center justify-between">
          <p className="text-sm font-medium">TRACEPOINT API</p>
          <span className="flex items-center gap-2 text-xs text-[var(--muted)]">
            <span className={`h-2 w-2 rounded-full ${dotClass}`} />
            {label}
          </span>
        </div>
        <p className="mt-3 text-sm text-[var(--muted)]">
          {state === "online"
            ? "The backend health endpoint is responding."
            : state === "offline"
              ? "The API could not be reached. Check that the backend is running."
              : "Waiting for the backend health response."}
        </p>
        <p className="mt-4 text-xs text-[var(--muted)]">
          {checkedAt ? `Last checked at ${checkedAt}` : "Initial health check"}
        </p>
      </article>
      <article className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
        <p className="text-sm font-medium">API documentation</p>
        <p className="mt-3 text-sm text-[var(--muted)]">
          Explore the available endpoints and request schemas.
        </p>
        <a
          className="mt-4 inline-flex text-xs font-medium text-sky-400 transition hover:text-sky-300"
          href={`${apiBaseUrl}/docs`}
          target="_blank"
          rel="noreferrer"
        >
          Open API reference ↗
        </a>
      </article>
    </div>
  );
}
