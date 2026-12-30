import Link from "next/link";
import SystemStatus from "@/components/system-status";

const components = [
  {
    name: "Log pipeline",
    description: "Structured event collection and validation",
    state: "Awaiting configuration",
  },
  {
    name: "Detection engine",
    description: "Rule-based signal evaluation",
    state: "Not configured",
  },
  {
    name: "Incident service",
    description: "Event correlation and incident lifecycle",
    state: "Not configured",
  },
];

export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-7xl flex-col px-5 py-7 sm:px-8 lg:px-10">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border)] pb-6">
        <div className="flex items-center gap-3">
          <div className="grid h-9 w-9 place-items-center rounded-lg border border-sky-400/30 bg-sky-400/10 text-sm font-bold text-sky-300">
            T
          </div>
          <div>
            <p className="text-sm font-semibold tracking-[0.2em] text-[var(--foreground)]">TRACEPOINT</p>
            <p className="mt-0.5 text-xs text-[var(--muted)]">Application intelligence platform</p>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-4"><Link href="/logs" className="text-sm text-sky-300 transition hover:text-sky-200">Log Explorer</Link><Link href="/incidents" className="text-sm text-sky-300 transition hover:text-sky-200">Incidents</Link></div>
          <div className="flex items-center gap-2 rounded-full border border-[var(--border)] bg-[var(--surface)] px-3 py-1.5 text-xs text-[var(--muted)]">
          <span className="h-1.5 w-1.5 rounded-full bg-amber-400" />
          Development environment
          </div>
        </div>
      </header>

      <section className="py-12 sm:py-16">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-sky-400">System overview</p>
        <h1 className="mt-4 max-w-3xl text-3xl font-semibold leading-tight tracking-tight sm:text-5xl">
          Clarity when your applications get complicated.
        </h1>
        <p className="mt-5 max-w-2xl text-sm leading-7 text-[var(--muted)] sm:text-base">
          TRACEPOINT brings application telemetry, incident context, and evidence-backed
          investigation into one operational workspace.
        </p>
      </section>

      <section aria-labelledby="connectivity-heading">
        <div className="mb-4 flex items-end justify-between gap-4">
          <div>
            <p className="text-xs uppercase tracking-[0.16em] text-[var(--muted)]">Infrastructure</p>
            <h2 id="connectivity-heading" className="mt-1 text-lg font-medium">Service connectivity</h2>
          </div>
          <span className="text-xs text-[var(--muted)]">Live API check</span>
        </div>
        <SystemStatus />
      </section>

      <section aria-labelledby="architecture-heading" className="mt-12">
        <div className="mb-4">
          <p className="text-xs uppercase tracking-[0.16em] text-[var(--muted)]">Platform architecture</p>
          <h2 id="architecture-heading" className="mt-1 text-lg font-medium">Core services</h2>
        </div>
        <div className="grid gap-3 md:grid-cols-3">
          {components.map((component, index) => (
            <article key={component.name} className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <div className="mb-6 flex items-center justify-between">
                <span className="text-xs font-medium text-[var(--muted)]">0{index + 1}</span>
                <span className="h-1.5 w-1.5 rounded-full bg-slate-500" />
              </div>
              <h3 className="font-medium">{component.name}</h3>
              <p className="mt-2 min-h-10 text-sm leading-6 text-[var(--muted)]">{component.description}</p>
              <p className="mt-5 border-t border-[var(--border)] pt-3 text-xs text-[var(--muted)]">{component.state}</p>
            </article>
          ))}
        </div>
      </section>

      <footer className="mt-auto pt-16 text-xs text-[var(--muted)]">
        TRACEPOINT <span className="px-2 text-[var(--border)]">/</span> Engineering workspace
      </footer>
    </main>
  );
}
