"use client";

import Link from "next/link";
import { useState } from "react";

type EventLog = { id: number; severity: "ERROR" | "CRITICAL"; message: string; time: string };
type Detection = { title: string; summary: string; occurrences: number; severity: "ERROR" | "CRITICAL" };

const scenarios = [
  {
    id: "checkout",
    label: "Checkout failures",
    service: "velora-checkout",
    message: "Payment provider request failed with status 502",
    explanation: "The checkout service repeatedly received gateway errors from an upstream payment provider.",
    recommendation: "Check payment-provider availability, request timeouts and retry handling. Verify with provider status before changing checkout code.",
  },
  {
    id: "auth",
    label: "Authentication failures",
    service: "velora-auth",
    message: "Token validation failed: signing key unavailable",
    explanation: "Repeated token validation failures point to an authentication signing-key or key-discovery dependency.",
    recommendation: "Check the auth provider's key endpoint and server-side key cache. Do not expose tokens or signing keys in logs.",
  },
  {
    id: "latency",
    label: "API failures",
    service: "velora-api",
    message: "Upstream request timed out after 30000ms",
    explanation: "Repeated upstream timeouts suggest a slow or unavailable dependency.",
    recommendation: "Inspect dependency latency, timeout configuration and recent upstream changes.",
  },
] as const;

export default function PlaygroundPage() {
  const [selected, setSelected] = useState<(typeof scenarios)[number]["id"]>("checkout");
  const [events, setEvents] = useState<EventLog[]>([]);
  const [detection, setDetection] = useState<Detection | null>(null);
  const [stage, setStage] = useState<"idle" | "received" | "detected">("idle");
  const [runs, setRuns] = useState(0);
  const scenario = scenarios.find((item) => item.id === selected)!;

  function runSimulation() {
    const now = Date.now();
    const generated = [0, 1, 2].map((index) => ({
      id: index + 1,
      severity: "ERROR" as const,
      message: scenario.message,
      time: new Date(now - (2 - index) * 1500).toLocaleTimeString(),
    }));
    setEvents(generated);
    setStage("received");
    setDetection(null);
    window.setTimeout(() => {
      setDetection({
        title: `Recurring error in ${scenario.service}`,
        summary: `The same error pattern occurred ${generated.length} times in this test run. TRACEPOINT's recurrence rule threshold is 3.`,
        occurrences: generated.length,
        severity: "ERROR",
      });
      setStage("detected");
      setRuns((value) => value + 1);
    }, 650);
  }

  function reset() {
    setEvents([]);
    setDetection(null);
    setStage("idle");
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-5xl flex-col px-5 py-7 sm:px-8">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border)] pb-6">
        <Link href="/" className="flex items-center gap-3">
          <div className="grid h-9 w-9 place-items-center rounded-lg border border-sky-400/30 bg-sky-400/10 text-sm font-bold text-sky-300">T</div>
          <div><p className="text-sm font-semibold tracking-[0.2em]">TRACEPOINT</p><p className="mt-0.5 text-xs text-[var(--muted)]">Application intelligence platform</p></div>
        </Link>
        <nav className="flex gap-5 text-sm"><Link href="/" className="text-[var(--muted)] hover:text-white">Overview</Link><Link href="/logs" className="text-[var(--muted)] hover:text-white">Logs</Link><Link href="/incidents" className="text-[var(--muted)] hover:text-white">Incidents</Link></nav>
      </header>

      <section className="py-10">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-sky-400">Interactive sandbox</p>
        <h1 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">See detection in action</h1>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--muted)]">Trigger a controlled example and watch the event-to-detection flow. This sandbox runs locally in your browser and never writes test records to the production database.</p>
      </section>

      <section className="grid gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <article className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
          <h2 className="text-sm font-semibold">1. Choose a failure scenario</h2>
          <p className="mt-2 text-xs text-[var(--muted)]">Application: VELORA · Environment: isolated sandbox</p>
          <div className="mt-5 space-y-2">
            {scenarios.map((item) => <button key={item.id} onClick={() => { setSelected(item.id); reset(); }} className={`w-full rounded-lg border p-3 text-left text-sm transition ${selected === item.id ? "border-sky-400/50 bg-sky-400/10 text-sky-200" : "border-[var(--border)] hover:border-slate-500"}`}>{item.label}<span className="mt-1 block text-xs text-[var(--muted)]">{item.service}</span></button>)}
          </div>
          <div className="mt-5 rounded-lg border border-[var(--border)] bg-[var(--background)] p-3">
            <p className="text-xs text-[var(--muted)]">Error message to simulate</p>
            <p className="mt-2 break-words font-mono text-xs leading-5">{scenario.message}</p>
          </div>
          <div className="mt-5 flex flex-wrap gap-2">
            <button onClick={runSimulation} className="rounded-lg bg-sky-500 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-sky-400">Run detection test</button>
            <button onClick={reset} className="rounded-lg border border-[var(--border)] px-4 py-2.5 text-sm text-[var(--muted)] hover:text-white">Reset</button>
          </div>
          <p className="mt-4 text-[11px] text-[var(--muted)]">Test runs this session: {runs}</p>
        </article>

        <div className="space-y-4">
          <article className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-sm font-semibold">2. Incoming application events</h2>
            <div className="mt-4 space-y-2">
              {events.length === 0 ? <p className="rounded-lg border border-dashed border-[var(--border)] p-6 text-center text-xs text-[var(--muted)]">Waiting for a test run…</p> : events.map((event) => <div key={event.id} className="flex items-start gap-3 rounded-lg border border-[var(--border)] p-3"><span className="rounded border border-rose-500/30 bg-rose-500/10 px-2 py-1 text-[10px] font-semibold text-rose-300">{event.severity}</span><div className="min-w-0 flex-1"><p className="break-words text-xs">{event.message}</p><p className="mt-1 text-[10px] text-[var(--muted)]">{scenario.service} · {event.time}</p></div></div>)}
            </div>
            {stage !== "idle" && <p className="mt-3 text-xs text-emerald-400">3 structured events generated in the isolated sandbox.</p>}
          </article>

          <article className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
            <h2 className="text-sm font-semibold">3. Detection engine</h2>
            {stage === "idle" ? <p className="mt-4 rounded-lg border border-dashed border-[var(--border)] p-6 text-center text-xs text-[var(--muted)]">The detection result will appear here.</p> : stage === "received" ? <p className="mt-4 text-sm text-sky-300">Evaluating event fingerprints and recurrence threshold…</p> : detection && <div className="mt-4 rounded-lg border border-rose-500/30 bg-rose-500/5 p-4"><div className="flex flex-wrap items-center justify-between gap-2"><span className="text-sm font-semibold">{detection.title}</span><span className="rounded border border-rose-500/30 px-2 py-1 text-[10px] font-semibold text-rose-300">{detection.severity}</span></div><p className="mt-3 text-xs leading-5 text-[var(--muted)]">{detection.summary}</p><p className="mt-3 text-xs">Occurrences: <strong>{detection.occurrences}</strong> · Rule: <strong>recurrence_count</strong></p></div>}
          </article>

          {detection && <article className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-5">
            <h2 className="text-sm font-semibold text-emerald-300">4. Incident preview</h2>
            <p className="mt-3 text-sm font-semibold">Recurring error in {scenario.service}</p>
            <p className="mt-2 text-xs leading-5 text-[var(--muted)]">{scenario.explanation}</p>
            <div className="mt-4 border-t border-[var(--border)] pt-4"><p className="text-xs font-semibold">Suggested investigation</p><p className="mt-2 text-xs leading-5 text-[var(--muted)]">{scenario.recommendation}</p></div>
            <p className="mt-4 text-[10px] text-[var(--muted)]">Illustrative hypothesis based on the selected scenario. No real incident or database record was created.</p>
          </article>}
        </div>
      </section>
      <footer className="mt-10 border-t border-[var(--border)] py-5 text-xs text-[var(--muted)]">TRACEPOINT / Isolated interactive sandbox</footer>
    </main>
  );
}
