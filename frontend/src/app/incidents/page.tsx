"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

type Incident = {
  id: string;
  title: string;
  summary: string;
  service_name: string;
  environment: string;
  detection_type: string;
  severity: "ERROR" | "CRITICAL";
  status: "OPEN" | "ACKNOWLEDGED" | "RESOLVED";
  occurrences: number;
  first_seen: string;
  last_seen: string;
  created_at: string;
  updated_at: string;
  acknowledged_at: string | null;
  resolved_at: string | null;
};

type Evidence = {
  log_id: string;
  service_name: string;
  environment: string;
  severity: string;
  message: string;
  occurred_at: string;
  trace_id: string | null;
  source: string | null;
  attributes: Record<string, unknown>;
};

type IncidentDetail = Incident & {
  correlation_key: string;
  metadata: Record<string, unknown>;
  evidence: Evidence[];
};

type IncidentResponse = {
  items: Incident[];
  total: number;
  limit: number;
  offset: number;
};

type AnalysisItem = {
  id: string;
  incident_id: string;
  provider: string;
  model: string;
  summary: string;
  observed_facts: { description: string; evidence_log_ids: string[] }[];
  hypotheses: { cause: string; explanation: string; confidence: number; evidence_log_ids: string[] }[];
  recommended_actions: { action: string; priority: "HIGH" | "MEDIUM" | "LOW"; evidence_log_ids: string[] }[];
  limitations: string[];
  generated_at: string;
};

const apiBaseUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

function timestamp(value: string) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" }).format(new Date(value));
}

const statusStyle: Record<Incident["status"], string> = {
  OPEN: "border-rose-500/30 bg-rose-500/10 text-rose-300",
  ACKNOWLEDGED: "border-amber-500/30 bg-amber-500/10 text-amber-300",
  RESOLVED: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
};

export default function IncidentsPage() {
  const [items, setItems] = useState<Incident[]>([]);
  const [total, setTotal] = useState(0);
  const [status, setStatus] = useState("");
  const [severity, setSeverity] = useState("");
  const [service, setService] = useState("");
  const [selected, setSelected] = useState<IncidentDetail | null>(null);
  const [analysis, setAnalysis] = useState<AnalysisItem | null>(null);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [refresh, setRefresh] = useState(0);

  const loadIncidents = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    const params = new URLSearchParams({ limit: "100", offset: "0" });
    if (status) params.set("status", status);
    if (severity) params.set("severity", severity);
    if (service.trim()) params.set("service_name", service.trim());
    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/incidents?${params}`, { cache: "no-store", signal });
      if (!response.ok) throw new Error("Could not load incidents. Check the API and retry.");
      const data = (await response.json()) as IncidentResponse;
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      if (!signal?.aborted) {
        setError(err instanceof Error ? err.message : "Unexpected error.");
        setItems([]);
        setTotal(0);
      }
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, [status, severity, service]);

  useEffect(() => {
    const controller = new AbortController();
    void loadIncidents(controller.signal);
    return () => controller.abort();
  }, [loadIncidents, refresh]);

  async function evaluateDetections() {
    setBusy(true);
    setNotice(null);
    setError(null);
    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/incidents/sync`, { method: "POST" });
      if (!response.ok) throw new Error("Detection evaluation failed. Please retry.");
      const result = await response.json();
      setNotice(`Evaluated ${result.evaluated_detections} detections; created ${result.created} new incidents and linked ${result.linked_evidence} evidence records.`);
      setRefresh((value) => value + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unexpected error.");
    } finally {
      setBusy(false);
    }
  }

  async function openIncident(id: string) {
    setSelected(null);
    setAnalysis(null);
    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/incidents/${id}`, { cache: "no-store" });
      if (!response.ok) throw new Error("Could not load incident details.");
      setSelected((await response.json()) as IncidentDetail);
      const analysisResponse = await fetch(`${apiBaseUrl}/api/v1/incidents/${id}/analysis/latest`, { cache: "no-store" });
      if (analysisResponse.ok) setAnalysis((await analysisResponse.json()) as AnalysisItem);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unexpected error.");
    }
  }

  async function generateAnalysis() {
    if (!selected) return;
    setAnalysisLoading(true);
    setError(null);
    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/incidents/${selected.id}/analysis`, { method: "POST" });
      if (!response.ok) throw new Error("Root-cause analysis could not be generated. Please retry.");
      setAnalysis((await response.json()) as AnalysisItem);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unexpected error.");
    } finally {
      setAnalysisLoading(false);
    }
  }

  async function changeStatus(incident: Incident, nextStatus: Incident["status"]) {
    setBusy(true);
    setError(null);
    try {
      const response = await fetch(`${apiBaseUrl}/api/v1/incidents/${incident.id}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: nextStatus }),
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail ?? "Could not update incident status.");
      }
      setSelected(null);
      setRefresh((value) => value + 1);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unexpected error.");
    } finally {
      setBusy(false);
    }
  }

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
          <Link href="/logs" className="text-[var(--muted)] transition hover:text-white">Log Explorer</Link>
          <span className="font-medium text-sky-300">Incidents</span>
        </nav>
      </header>

      <section className="flex flex-wrap items-end justify-between gap-5 py-10 sm:py-12">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.22em] text-sky-400">Operations / Incident management</p>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">Incidents</h1>
          <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--muted)]">
            Review detected issues, inspect their supporting log evidence, and manage their lifecycle.
          </p>
        </div>
        <button
          type="button"
          onClick={evaluateDetections}
          disabled={busy}
          className="h-10 rounded-lg bg-sky-500 px-4 text-sm font-semibold text-slate-950 transition hover:bg-sky-400 disabled:cursor-wait disabled:opacity-60"
        >
          {busy ? "Working…" : "Evaluate recent logs"}
        </button>
      </section>

      {notice && <p role="status" className="mb-4 rounded-lg border border-emerald-500/25 bg-emerald-500/5 px-4 py-3 text-sm text-emerald-300">{notice}</p>}
      {error && <p role="alert" className="mb-4 rounded-lg border border-rose-500/25 bg-rose-500/5 px-4 py-3 text-sm text-rose-300">{error}</p>}

      <section className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-4 sm:p-5">
        <div className="grid gap-3 md:grid-cols-3">
          <label>
            <span className="mb-2 block text-xs font-medium text-[var(--muted)]">Status</span>
            <select value={status} onChange={(event) => setStatus(event.target.value)} className="h-10 w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 text-sm outline-none focus:border-sky-500">
              <option value="">All statuses</option><option value="OPEN">Open</option><option value="ACKNOWLEDGED">Acknowledged</option><option value="RESOLVED">Resolved</option>
            </select>
          </label>
          <label>
            <span className="mb-2 block text-xs font-medium text-[var(--muted)]">Severity</span>
            <select value={severity} onChange={(event) => setSeverity(event.target.value)} className="h-10 w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 text-sm outline-none focus:border-sky-500">
              <option value="">All severities</option><option value="ERROR">Error</option><option value="CRITICAL">Critical</option>
            </select>
          </label>
          <label>
            <span className="mb-2 block text-xs font-medium text-[var(--muted)]">Service</span>
            <input value={service} onChange={(event) => setService(event.target.value)} placeholder="All services" className="h-10 w-full rounded-lg border border-[var(--border)] bg-[var(--background)] px-3 text-sm outline-none placeholder:text-slate-600 focus:border-sky-500" />
          </label>
        </div>
      </section>

      <section className="mt-6 flex-1">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-medium">Incident queue</h2>
          <span className="text-xs text-[var(--muted)]">{loading ? "Loading…" : `${total} incidents`}</span>
        </div>
        {loading && <div className="rounded-xl border border-[var(--border)] bg-[var(--surface)] px-5 py-12 text-center text-sm text-[var(--muted)]">Loading incidents…</div>}
        {!loading && !error && items.length === 0 && (
          <div className="rounded-xl border border-dashed border-[var(--border)] px-5 py-14 text-center">
            <p className="text-sm font-medium">No incidents to display</p>
            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-[var(--muted)]">
              No incident records exist for these filters. Send application logs and evaluate recent logs to create incidents from actual detection evidence.
            </p>
          </div>
        )}
        {!loading && items.length > 0 && (
          <div className="overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--surface)]">
            <div className="hidden grid-cols-[minmax(0,1fr)_130px_130px_120px_150px] gap-4 border-b border-[var(--border)] px-5 py-3 text-[11px] font-semibold uppercase tracking-wider text-[var(--muted)] md:grid">
              <span>Incident</span><span>Service</span><span>Severity</span><span>Status</span><span>Last seen</span>
            </div>
            <div className="divide-y divide-[var(--border)]">
              {items.map((incident) => (
                <button key={incident.id} type="button" onClick={() => void openIncident(incident.id)} className="grid w-full gap-3 px-4 py-4 text-left transition hover:bg-white/[0.025] sm:px-5 md:grid-cols-[minmax(0,1fr)_130px_130px_120px_150px] md:items-center md:gap-4">
                  <span className="min-w-0"><span className="block truncate text-sm font-medium">{incident.title}</span><span className="mt-1 block truncate text-xs text-[var(--muted)]">{incident.summary}</span></span>
                  <span className="text-sm text-[var(--muted)]">{incident.service_name}<span className="mt-1 block text-xs">{incident.environment}</span></span>
                  <span className="text-xs font-semibold">{incident.severity}</span>
                  <span><span className={`inline-flex rounded-md border px-2 py-1 text-[10px] font-semibold tracking-wide ${statusStyle[incident.status]}`}>{incident.status}</span></span>
                  <time className="text-xs text-[var(--muted)]">{timestamp(incident.last_seen)}</time>
                </button>
              ))}
            </div>
          </div>
        )}
      </section>

      {selected && (
        <div className="fixed inset-0 z-50 flex justify-end bg-black/60">
          <section role="dialog" aria-modal="true" aria-labelledby="incident-detail-title" className="h-full w-full max-w-2xl overflow-y-auto border-l border-[var(--border)] bg-[var(--background)] p-5 shadow-2xl sm:p-8">
            <div className="flex items-start justify-between gap-4">
              <div><p className="text-xs font-semibold uppercase tracking-[0.18em] text-sky-400">Incident detail</p><h2 id="incident-detail-title" className="mt-2 text-xl font-semibold">{selected.title}</h2></div>
              <button type="button" onClick={() => { setSelected(null); setAnalysis(null); }} className="rounded-md border border-[var(--border)] px-3 py-2 text-xs text-[var(--muted)] hover:text-white">Close</button>
            </div>
            <p className="mt-4 text-sm leading-6 text-[var(--muted)]">{selected.summary}</p>
            <section className="mt-6 rounded-xl border border-sky-500/20 bg-sky-500/[0.035] p-4 sm:p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.16em] text-sky-300">TRACEPOINT intelligence</p>
                  <h3 className="mt-1 text-base font-semibold">Root-cause analysis</h3>
                </div>
                <button type="button" disabled={analysisLoading || busy} onClick={() => void generateAnalysis()} className="rounded-lg bg-sky-500 px-3 py-2 text-xs font-semibold text-slate-950 transition hover:bg-sky-400 disabled:cursor-wait disabled:opacity-60">
                  {analysisLoading ? "Analyzing…" : analysis ? "Regenerate analysis" : "Analyze incident"}
                </button>
              </div>
              {!analysis && <p className="mt-3 text-sm leading-6 text-[var(--muted)]">Analysis is generated only when requested. TRACEPOINT uses local evidence heuristics by default; an external AI provider can be enabled explicitly in server configuration.</p>}
              {analysis && (
                <div className="mt-5 space-y-5">
                  <div className="flex flex-wrap items-center gap-2 text-[11px] text-[var(--muted)]">
                    <span className="rounded-md border border-[var(--border)] px-2 py-1">{analysis.provider}</span>
                    <span>{analysis.model}</span>
                    <span>·</span>
                    <time>{timestamp(analysis.generated_at)}</time>
                  </div>
                  <p className="text-sm leading-6">{analysis.summary}</p>
                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--muted)]">Observed facts</h4>
                    <div className="mt-2 space-y-2">
                      {analysis.observed_facts.map((fact, index) => <div key={index} className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3"><p className="text-sm leading-6">{fact.description}</p><p className="mt-2 text-[10px] text-[var(--muted)]">{fact.evidence_log_ids.length} evidence reference(s)</p></div>)}
                    </div>
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--muted)]">Possible causes · hypotheses only</h4>
                    <div className="mt-2 space-y-2">
                      {analysis.hypotheses.map((hypothesis, index) => <article key={index} className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3"><div className="flex flex-wrap items-center justify-between gap-2"><h5 className="text-sm font-semibold">{hypothesis.cause}</h5><span className="text-xs text-sky-300">{Math.round(hypothesis.confidence * 100)}% heuristic confidence</span></div><p className="mt-2 text-sm leading-6 text-[var(--muted)]">{hypothesis.explanation}</p><p className="mt-2 text-[10px] text-[var(--muted)]">{hypothesis.evidence_log_ids.length} linked evidence reference(s)</p></article>)}
                      {analysis.hypotheses.length === 0 && <p className="text-sm text-[var(--muted)]">No evidence-backed hypothesis could be produced. More telemetry is needed.</p>}
                    </div>
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-[var(--muted)]">Recommended investigation</h4>
                    <ul className="mt-2 space-y-2">
                      {analysis.recommended_actions.map((item, index) => <li key={index} className="flex gap-3 rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3"><span className="mt-0.5 text-[10px] font-semibold text-sky-300">{item.priority}</span><span className="text-sm leading-6">{item.action}</span></li>)}
                    </ul>
                  </div>
                  {analysis.limitations.length > 0 && <div className="rounded-lg border border-amber-500/20 bg-amber-500/[0.04] p-3"><h4 className="text-xs font-semibold text-amber-300">Limitations</h4><ul className="mt-2 list-disc space-y-1 pl-4 text-xs leading-5 text-[var(--muted)]">{analysis.limitations.map((item, index) => <li key={index}>{item}</li>)}</ul></div>}
                </div>
              )}
            </section>
            <div className="mt-5 grid grid-cols-2 gap-3">
              <div className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3"><p className="text-xs text-[var(--muted)]">Status</p><p className="mt-1 text-sm font-medium">{selected.status}</p></div>
              <div className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3"><p className="text-xs text-[var(--muted)]">Occurrences</p><p className="mt-1 text-sm font-medium tabular-nums">{selected.occurrences}</p></div>
              <div className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3"><p className="text-xs text-[var(--muted)]">Service</p><p className="mt-1 text-sm font-medium">{selected.service_name}</p></div>
              <div className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-3"><p className="text-xs text-[var(--muted)]">Severity</p><p className="mt-1 text-sm font-medium">{selected.severity}</p></div>
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
              {selected.status === "OPEN" && <button disabled={busy} onClick={() => void changeStatus(selected, "ACKNOWLEDGED")} className="rounded-lg border border-amber-500/30 px-3 py-2 text-xs font-medium text-amber-300 disabled:opacity-50">Acknowledge</button>}
              {selected.status !== "RESOLVED" && <button disabled={busy} onClick={() => void changeStatus(selected, "RESOLVED")} className="rounded-lg border border-emerald-500/30 px-3 py-2 text-xs font-medium text-emerald-300 disabled:opacity-50">Resolve incident</button>}
              {selected.status === "ACKNOWLEDGED" && <button disabled={busy} onClick={() => void changeStatus(selected, "OPEN")} className="rounded-lg border border-[var(--border)] px-3 py-2 text-xs text-[var(--muted)] disabled:opacity-50">Reopen</button>}
              {selected.status === "RESOLVED" && <button disabled={busy} onClick={() => void changeStatus(selected, "OPEN")} className="rounded-lg border border-[var(--border)] px-3 py-2 text-xs text-[var(--muted)] disabled:opacity-50">Reopen incident</button>}
            </div>
            <div className="mt-8">
              <h3 className="text-sm font-semibold">Evidence timeline</h3>
              <p className="mt-1 text-xs text-[var(--muted)]">{selected.evidence.length} linked log records · chronological order</p>
              <div className="mt-4 space-y-3">
                {selected.evidence.length === 0 && <p className="rounded-lg border border-dashed border-[var(--border)] p-4 text-sm text-[var(--muted)]">No evidence records are currently linked.</p>}
                {selected.evidence.map((event) => (
                  <article key={event.log_id} className="rounded-lg border border-[var(--border)] bg-[var(--surface)] p-4">
                    <div className="flex flex-wrap items-center justify-between gap-2"><span className="text-[10px] font-semibold tracking-wide text-rose-300">{event.severity}</span><time className="text-[11px] text-[var(--muted)]">{timestamp(event.occurred_at)}</time></div>
                    <p className="mt-2 break-words text-sm leading-6">{event.message}</p>
                    <p className="mt-2 text-[11px] text-[var(--muted)]">{event.service_name} · {event.environment}{event.trace_id ? ` · Trace ${event.trace_id}` : ""}</p>
                  </article>
                ))}
              </div>
            </div>
          </section>
        </div>
      )}
      <footer className="mt-10 border-t border-[var(--border)] py-5 text-xs text-[var(--muted)]">TRACEPOINT / Incident management</footer>
    </main>
  );
}
