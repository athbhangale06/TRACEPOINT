"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

type LogEntry = {
  id: string;
  service_name: string;
  environment: string;
  severity: "DEBUG" | "INFO" | "WARNING" | "ERROR" | "CRITICAL";
  message: string;
  occurred_at: string;
  received_at: string;
  source: string | null;
  trace_id: string | null;
  span_id: string | null;
  attributes: Record<string, unknown>;
};

type LogResponse = {
  items: LogEntry[];
  total: number;
  limit: number;
  offset: number;
};

const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const pageSize = 25;

const severityStyles: Record<LogEntry["severity"], string> = {
  DEBUG: "border-slate-500/30 bg-slate-500/10 text-slate-300",
  INFO: "border-sky-500/30 bg-sky-500/10 text-sky-300",
  WARNING: "border-amber-500/30 bg-amber-500/10 text-amber-300",
  ERROR: "border-rose-500/30 bg-rose-500/10 text-rose-300",
  CRITICAL: "border-fuchsia-500/30 bg-fuchsia-500/10 text-fuchsia-300",
};

function formatTimestamp(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "medium",
  }).format(new Date(value));
}

export default function LogsPage() {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [total, setTotal] = useState(0);
  const [query, setQuery] = useState("");
  const [serviceName, setServiceName] = useState("");
  const [environment, setEnvironment] = useState("");
  const [severity, setSeverity] = useState("");
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshToken, setRefreshToken] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const timer = window.setTimeout(async () => {
      setLoading(true);
      setError(null);
      const params = new URLSearchParams({
        limit: String(pageSize),
        offset: String(offset),
      });
      if (query.trim()) params.set("q", query.trim());
      if (serviceName.trim()) params.set("service_name", serviceName.trim());
      if (environment) params.set("environment", environment);
      if (severity) params.set("severity", severity);

      try {
        const response = await fetch(
          `${apiBaseUrl}/api/v1/logs?${params.toString()}`,
          { cache: "no-store", signal: controller.signal },
        );
        if (!response.ok) {
          throw new Error(response.status === 503
            ? "The log database is currently unavailable."
            : "Could not retrieve logs. Check the API and try again.");
        }
        const data = (await response.json()) as LogResponse;
        setLogs(data.items);
        setTotal(data.total);
      } catch (fetchError) {
        if (!controller.signal.aborted) {
          setError(fetchError instanceof Error ? fetchError.message : "Unexpected error.");
          setLogs([]);
          setTotal(0);
        }
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    }, 250);

    return () => {
      controller.abort();
      window.clearTimeout(timer);
    };
  }, [query, serviceName, environment, severity, offset, refreshToken]);

  function clearFilters() {
    setQuery("");
    setServiceName("");
    setEnvironment("");
    setSeverity("");
    setOffset(0);
  }

  const hasFilters = Boolean(query || serviceName || environment || severity);
  const pageNumber = Math.floor(offset / pageSize) + 1;
  const pageCount = Math.max(1, Math.ceil(total / pageSize));

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-5 py-7 sm:px-8 lg:px-10">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border)] pb-6">
        <Link href="/" className="flex items-center gap-3">
          <div className="grid h-9 w-9 place-items-center rounded-lg border border-sky-400/30 bg-sky-400/10 text-sm font-bold text-sky-300">T</div>
          <div>
            <p className="text-sm font-semibold tracking-[0.2em]">TRACEPOINT</p>
            <p className="mt-0.5 text-xs text-[var(--muted)]">Application intelligence platform</p>
          </div>
        </Link>
        <nav className="flex items-center gap-5 text-sm">
          <Link href="/" className="text-[var(--muted)] transition hover:text-white">Overview</Link>
          <span className="font-medium text-sky-300">Log Explorer</span>
        </nav>
      </header>

      <section className="py-10 sm:py-12">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-sky-400">Observability / Logs</p>
        <div className="mt-3 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">Log Explorer</h1>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--muted)]">
              Search application events, narrow results by service and severity, and inspect the context behind each log.
            </p>
          </div>
          <div className="rounded-lg border border-[var(--border)] bg-[var(--surface)] px-4 py-3">
            <p className="text-xs text-[var(--muted)]">Matching events</p>
            <p className="mt-1 text-2xl font-semibold tabular-nums">{loading ? "—" : total.toLocaleString()}</p>
          </div>
        </div>
      </section>

      <section aria-label="Log filters" className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4 sm:p-5">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          <label className="xl:col-span-2">
            <span className="mb-2 block text-xs font-medium text-[var(--muted)]">Search logs</span>
            <input
              value={query}
              onChange={(event) => { setQuery(event.target.value); setOffset(0); }}
              placeholder="Search message, service, trace ID or source"
              className="h-10 w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 text-sm outline-none transition placeholder:text-slate-600 focus:border-sky-500"
            />
          </label>
          <label>
            <span className="mb-2 block text-xs font-medium text-[var(--muted)]">Service</span>
            <input
              value={serviceName}
              onChange={(event) => { setServiceName(event.target.value); setOffset(0); }}
              placeholder="All services"
              className="h-10 w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 text-sm outline-none transition placeholder:text-slate-600 focus:border-sky-500"
            />
          </label>
          <label>
            <span className="mb-2 block text-xs font-medium text-[var(--muted)]">Severity</span>
            <select
              value={severity}
              onChange={(event) => { setSeverity(event.target.value); setOffset(0); }}
              className="h-10 w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 text-sm outline-none focus:border-sky-500"
            >
              <option value="">All severities</option>
              <option value="DEBUG">Debug</option>
              <option value="INFO">Info</option>
              <option value="WARNING">Warning</option>
              <option value="ERROR">Error</option>
              <option value="CRITICAL">Critical</option>
            </select>
          </label>
          <label>
            <span className="mb-2 block text-xs font-medium text-[var(--muted)]">Environment</span>
            <select
              value={environment}
              onChange={(event) => { setEnvironment(event.target.value); setOffset(0); }}
              className="h-10 w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 text-sm outline-none focus:border-sky-500"
            >
              <option value="">All environments</option>
              <option value="production">Production</option>
              <option value="staging">Staging</option>
              <option value="development">Development</option>
              <option value="test">Test</option>
            </select>
          </label>
          <div className="flex items-end">
            <button
              type="button"
              onClick={clearFilters}
              disabled={!hasFilters}
              className="h-10 rounded-lg border border-[var(--border)] px-4 text-sm text-[var(--muted)] transition hover:border-slate-500 hover:text-white disabled:cursor-not-allowed disabled:opacity-40"
            >
              Clear filters
            </button>
          </div>
        </div>
      </section>

      <section aria-label="Log results" className="mt-6 flex-1">
        <div className="mb-3 flex items-center justify-between gap-3">
          <p className="text-sm font-medium">Events</p>
          <p className="text-xs text-[var(--muted)]">Newest first · {pageSize} per page</p>
        </div>

        {loading && (
          <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] px-5 py-12 text-center text-sm text-[var(--muted)]">
            Loading application logs…
          </div>
        )}
        {!loading && error && (
          <div role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/5 px-5 py-8 text-center">
            <p className="text-sm font-medium text-rose-300">Unable to load logs</p>
            <p className="mt-2 text-sm text-[var(--muted)]">{error}</p>
            <button onClick={() => setRefreshToken((current) => current + 1)} className="mt-4 text-xs font-medium text-sky-300 hover:text-sky-200">
              Retry request
            </button>
          </div>
        )}
        {!loading && !error && logs.length === 0 && (
          <div className="rounded-xl border border-dashed border-[var(--border)] px-5 py-14 text-center">
            <p className="text-sm font-medium">No matching log events</p>
            <p className="mt-2 text-sm text-[var(--muted)]">
              {hasFilters ? "Try clearing or adjusting your filters." : "Logs will appear here when applications send events to TRACEPOINT."}
            </p>
          </div>
        )}
        {!loading && !error && logs.length > 0 && (
          <div className="overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)]">
            <div className="hidden grid-cols-[150px_130px_minmax(0,1fr)_190px] gap-4 border-b border-[var(--border)] px-5 py-3 text-[11px] font-semibold uppercase tracking-wider text-[var(--muted)] md:grid">
              <span>Severity</span><span>Service</span><span>Message</span><span>Occurred at</span>
            </div>
            <div className="divide-y divide-[var(--border)]">
              {logs.map((log) => (
                <article key={log.id} className="grid gap-3 px-4 py-4 sm:px-5 md:grid-cols-[150px_130px_minmax(0,1fr)_190px] md:items-start md:gap-4">
                  <div className="flex items-center gap-2">
                    <span className={`inline-flex rounded-md border px-2 py-1 text-[10px] font-semibold tracking-wide ${severityStyles[log.severity]}`}>{log.severity}</span>
                    <span className="text-xs text-[var(--muted)] md:hidden">{log.environment}</span>
                  </div>
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{log.service_name}</p>
                    <p className="mt-1 text-xs text-[var(--muted)]">{log.environment}</p>
                  </div>
                  <div className="min-w-0">
                    <p className="break-words text-sm leading-6">{log.message}</p>
                    <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-[var(--muted)]">
                      {log.trace_id && <span>Trace: <code className="text-slate-300">{log.trace_id}</code></span>}
                      {log.source && <span>Source: {log.source}</span>}
                    </div>
                    {Object.keys(log.attributes).length > 0 && (
                      <details className="mt-2 text-xs">
                        <summary className="cursor-pointer text-sky-300 hover:text-sky-200">View attributes</summary>
                        <pre className="mt-2 overflow-x-auto rounded-lg bg-[var(--background)] p-3 text-[11px] leading-5 text-slate-300">{JSON.stringify(log.attributes, null, 2)}</pre>
                      </details>
                    )}
                  </div>
                  <time className="text-xs text-[var(--muted)] md:pt-1">{formatTimestamp(log.occurred_at)}</time>
                </article>
              ))}
            </div>
          </div>
        )}
      </section>

      <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--border)] py-5 text-xs text-[var(--muted)]">
        <span>{total === 0 ? "No events" : `Showing ${offset + 1}–${Math.min(offset + logs.length, total)} of ${total.toLocaleString()}`}</span>
        <div className="flex items-center gap-3">
          <span>Page {pageNumber} of {pageCount}</span>
          <button
            type="button"
            disabled={offset === 0 || loading}
            onClick={() => setOffset((current) => Math.max(0, current - pageSize))}
            className="rounded-md border border-[var(--border)] px-3 py-2 transition hover:border-slate-500 disabled:cursor-not-allowed disabled:opacity-40"
          >
            Previous
          </button>
          <button
            type="button"
            disabled={offset + pageSize >= total || loading}
            onClick={() => setOffset((current) => current + pageSize)}
            className="rounded-md border border-[var(--border)] px-3 py-2 transition hover:border-slate-500 disabled:cursor-not-allowed disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </footer>
    </main>
  );
}
