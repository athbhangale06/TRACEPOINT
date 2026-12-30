"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import SystemStatus from "@/components/system-status";

type Service = {
  service_name: string;
  environment: string;
  total_logs: number;
  error_logs: number;
  last_seen: string;
};
type TrendPoint = { bucket_start: string; total_logs: number; error_logs: number };
type LogItem = {
  id: string; service_name: string; environment: string; severity: string;
  message: string; occurred_at: string;
};
type IncidentItem = {
  id: string; title: string; service_name: string; environment: string;
  severity: string; status: string; occurrences: number; last_seen: string;
};
type Dashboard = {
  generated_at: string; window_hours: number; total_logs: number; error_logs: number;
  error_rate_percent: number; severity_counts: Record<string, number>;
  incident_counts: Record<string, number>; services: Service[]; trend: TrendPoint[];
  recent_logs: LogItem[]; recent_incidents: IncidentItem[];
};

const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const number = (value: number) => new Intl.NumberFormat().format(value);
const time = (value: string) => new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));

function Metric({ label, value, detail }: { label: string; value: string; detail: string }) {
  return <article className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
    <p className="text-xs text-[var(--muted)]">{label}</p>
    <p className="mt-3 text-3xl font-semibold tracking-tight tabular-nums">{value}</p>
    <p className="mt-2 text-xs text-[var(--muted)]">{detail}</p>
  </article>;
}

export default function Home() {
  const [windowHours, setWindowHours] = useState(24);
  const [data, setData] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    fetch(`${apiBaseUrl}/api/v1/dashboard/overview?window_hours=${windowHours}`, { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error(`Dashboard request failed (HTTP ${response.status}).`);
        return response.json() as Promise<Dashboard>;
      })
      .then(setData)
      .catch((reason: unknown) => {
        if (reason instanceof Error && reason.name === "AbortError") return;
        setError(reason instanceof Error ? reason.message : "Unable to load dashboard data.");
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [windowHours]);

  const peakLogs = useMemo(() => Math.max(1, ...(data?.trend.map((point) => point.total_logs) ?? [])), [data]);
  const hasRecords = Boolean(data && (data.total_logs > 0 || Object.values(data.incident_counts).some((count) => count > 0)));

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-5 py-7 sm:px-8 lg:px-10">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border)] pb-6">
        <Link href="/" className="flex items-center gap-3">
          <div className="grid h-9 w-9 place-items-center rounded-lg border border-sky-400/30 bg-sky-400/10 text-sm font-bold text-sky-300">T</div>
          <div><p className="text-sm font-semibold tracking-[0.2em]">TRACEPOINT</p><p className="mt-0.5 text-xs text-[var(--muted)]">Application intelligence platform</p></div>
        </Link>
        <nav className="flex items-center gap-5 text-sm">
          <Link href="/logs" className="text-[var(--muted)] transition hover:text-sky-300">Log Explorer</Link>
          <Link href="/incidents" className="text-[var(--muted)] transition hover:text-sky-300">Incidents</Link>
          <Link href="/playground" className="text-sky-300 transition hover:text-sky-200">Playground</Link>
        </nav>
      </header>

      <section className="flex flex-wrap items-end justify-between gap-5 py-10">
        <div><p className="text-xs font-semibold uppercase tracking-[0.22em] text-sky-400">Operations</p>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">System overview</h1>
          <p className="mt-3 max-w-xl text-sm leading-6 text-[var(--muted)]">Live telemetry and incident activity reported by connected applications.</p>
        </div>
        <div className="flex items-center gap-2 rounded-lg border border-[var(--border)] bg-[var(--surface)] p-1">
          {[{ label: "24 hours", value: 24 }, { label: "7 days", value: 168 }].map((option) =>
            <button key={option.value} onClick={() => setWindowHours(option.value)}
              className={`rounded-md px-3 py-2 text-xs transition ${windowHours === option.value ? "bg-sky-400/15 text-sky-300" : "text-[var(--muted)] hover:text-[var(--foreground)]"}`}>
              {option.label}
            </button>)}
        </div>
      </section>

      <section aria-label="Backend connectivity" className="mb-7"><SystemStatus /></section>

      {loading && <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-8 text-sm text-[var(--muted)]">Loading operational data…</div>}
      {error && <div role="alert" className="rounded-xl border border-rose-500/30 bg-rose-500/5 p-5">
        <p className="text-sm font-medium text-rose-300">Dashboard data unavailable</p><p className="mt-2 text-sm text-[var(--muted)]">{error}</p>
        <button onClick={() => setWindowHours((value) => value === 24 ? 168 : 24)} className="mt-3 text-xs text-sky-300">Retry by refreshing the selected window</button>
      </div>}

      {!loading && !error && data && <>
        <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <Metric label="Logs received" value={number(data.total_logs)} detail={`Within the last ${windowHours === 24 ? "24 hours" : "7 days"}`} />
          <Metric label="Error records" value={number(data.error_logs)} detail="ERROR and CRITICAL log events" />
          <Metric label="Error rate" value={`${data.error_rate_percent.toFixed(2)}%`} detail="Share of received logs that are errors" />
          <Metric label="Open incidents" value={number(data.incident_counts.OPEN ?? 0)} detail={`${number(data.incident_counts.ACKNOWLEDGED ?? 0)} acknowledged · ${number(data.incident_counts.RESOLVED ?? 0)} resolved`} />
        </section>

        {!hasRecords && <section className="mt-5 rounded-xl border border-dashed border-[var(--border)] px-6 py-12 text-center">
          <h2 className="text-lg font-medium">Waiting for application telemetry</h2>
          <p className="mx-auto mt-2 max-w-lg text-sm leading-6 text-[var(--muted)]">No logs or incidents were recorded in this time window. Connect an application to the ingestion API; dashboard metrics will appear when real events arrive.</p>
          <Link href="/logs" className="mt-5 inline-block text-sm text-sky-300 hover:text-sky-200">Open Log Explorer</Link>
        </section>}

        <section className="mt-5 grid gap-5 xl:grid-cols-[1.4fr_1fr]">
          <article className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
            <div className="flex items-center justify-between gap-3"><div><h2 className="text-sm font-semibold">Log volume</h2><p className="mt-1 text-xs text-[var(--muted)]">Actual received records per time bucket</p></div><span className="text-xs text-[var(--muted)]">{data.total_logs ? number(data.total_logs) + " total" : "No data"}</span></div>
            {data.total_logs === 0 ? <p className="mt-8 text-sm text-[var(--muted)]">No log activity to chart for this period.</p> :
              <div className="mt-7 flex h-40 items-end gap-1.5">
                {data.trend.map((point) => <div key={point.bucket_start} title={`${time(point.bucket_start)} · ${point.total_logs} logs · ${point.error_logs} errors`} className="flex h-full min-w-0 flex-1 flex-col justify-end gap-1">
                  <div className="w-full rounded-t-sm bg-rose-400/80" style={{ height: `${(point.error_logs / peakLogs) * 100}%`, minHeight: point.error_logs ? "2px" : "0" }} />
                  <div className="w-full rounded-t-sm bg-sky-400/70" style={{ height: `${(Math.max(0, point.total_logs - point.error_logs) / peakLogs) * 100}%`, minHeight: point.total_logs > point.error_logs ? "2px" : "0" }} />
                </div>)}
              </div>}
            {data.total_logs > 0 && <div className="mt-4 flex gap-4 text-[11px] text-[var(--muted)]"><span><span className="mr-1.5 inline-block h-2 w-2 rounded-sm bg-sky-400/70" />Non-error logs</span><span><span className="mr-1.5 inline-block h-2 w-2 rounded-sm bg-rose-400/80" />Errors</span></div>}
          </article>

          <article className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-sm font-semibold">Severity distribution</h2><p className="mt-1 text-xs text-[var(--muted)]">Log records in the selected period</p>
            <div className="mt-5 space-y-4">
              {["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"].map((severity) => {
                const count = data.severity_counts[severity] ?? 0;
                const ratio = data.total_logs ? count / data.total_logs * 100 : 0;
                return <div key={severity}><div className="mb-1.5 flex justify-between text-xs"><span className="text-[var(--muted)]">{severity}</span><span className="tabular-nums">{number(count)}</span></div><div className="h-1.5 overflow-hidden rounded-full bg-[var(--border)]"><div className="h-full rounded-full bg-sky-400/80" style={{ width: `${ratio}%` }} /></div></div>;
              })}
            </div>
          </article>
        </section>

        <section className="mt-5 grid gap-5 xl:grid-cols-2">
          <article className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
            <div className="flex items-center justify-between"><h2 className="text-sm font-semibold">Discovered services</h2><span className="text-xs text-[var(--muted)]">{data.services.length} observed</span></div>
            {data.services.length === 0 ? <p className="mt-5 text-sm text-[var(--muted)]">No services have reported logs in this period.</p> :
              <div className="mt-4 divide-y divide-[var(--border)]">{data.services.map((service) => <div key={service.service_name + service.environment} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div><p className="text-sm font-medium">{service.service_name}</p><p className="mt-1 text-xs text-[var(--muted)]">{service.environment} · Last event {time(service.last_seen)}</p></div>
                <div className="text-right"><p className="text-sm tabular-nums">{number(service.total_logs)} logs</p><p className="mt-1 text-xs text-[var(--muted)]">{number(service.error_logs)} errors</p></div>
              </div>)}</div>}
          </article>

          <article className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
            <div className="flex items-center justify-between"><h2 className="text-sm font-semibold">Recent incidents</h2><Link href="/incidents" className="text-xs text-sky-300">View all</Link></div>
            {data.recent_incidents.length === 0 ? <p className="mt-5 text-sm text-[var(--muted)]">No incidents were created in this period.</p> :
              <div className="mt-4 space-y-3">{data.recent_incidents.map((incident) => <Link key={incident.id} href="/incidents" className="block rounded-lg border border-[var(--border)] p-3 transition hover:border-sky-400/30">
                <div className="flex flex-wrap justify-between gap-2"><span className="text-xs font-medium">{incident.title}</span><span className="text-[10px] text-[var(--muted)]">{incident.status}</span></div>
                <p className="mt-2 text-xs text-[var(--muted)]">{incident.service_name} · {incident.severity} · {number(incident.occurrences)} occurrences</p>
              </Link>)}</div>}
          </article>
        </section>

        <section className="mt-5 rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
          <div className="flex items-center justify-between"><h2 className="text-sm font-semibold">Recent log activity</h2><Link href="/logs" className="text-xs text-sky-300">Open Log Explorer</Link></div>
          {data.recent_logs.length === 0 ? <p className="mt-5 text-sm text-[var(--muted)]">No log records in this period.</p> :
            <div className="mt-4 divide-y divide-[var(--border)]">{data.recent_logs.map((log) => <div key={log.id} className="grid gap-2 py-3 sm:grid-cols-[100px_1fr_auto] sm:items-start">
              <span className={`text-[10px] font-semibold ${log.severity === "CRITICAL" || log.severity === "ERROR" ? "text-rose-300" : "text-[var(--muted)]"}`}>{log.severity}</span>
              <div className="min-w-0"><p className="break-words text-xs">{log.message}</p><p className="mt-1 text-[10px] text-[var(--muted)]">{log.service_name} · {log.environment}</p></div>
              <time className="text-[10px] text-[var(--muted)]">{time(log.occurred_at)}</time>
            </div>)}</div>}
        </section>
        <p className="mt-5 text-right text-[10px] text-[var(--muted)]">Data generated {time(data.generated_at)} · Values reflect persisted telemetry only</p>
      </>}
      <footer className="mt-auto border-t border-[var(--border)] pt-8 mt-12 text-xs text-[var(--muted)]">TRACEPOINT / Operational dashboard</footer>
    </main>
  );
}
