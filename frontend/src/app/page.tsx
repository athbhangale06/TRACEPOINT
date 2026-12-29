const services = [
  { name: "API service", status: "Awaiting telemetry" },
  { name: "Detection engine", status: "Not configured" },
  { name: "Database", status: "Integration pending" },
];

export default function Home() {
  return (
    <main className="mx-auto flex min-h-screen w-full max-w-6xl flex-col px-6 py-10 sm:px-10">
      <header className="flex items-center justify-between border-b border-[var(--border)] pb-6">
        <div>
          <p className="text-xs font-semibold tracking-[0.28em] text-sky-400">TRACEPOINT</p>
          <p className="mt-1 text-sm text-[var(--muted)]">Application intelligence</p>
        </div>
        <span className="rounded-full border border-[var(--border)] px-3 py-1 text-xs text-[var(--muted)]">MVP · Development</span>
      </header>
      <section className="py-16">
        <p className="text-sm text-[var(--muted)]">Overview / System status</p>
        <h1 className="mt-3 max-w-2xl text-4xl font-semibold tracking-tight sm:text-5xl">Understand what is happening inside your applications.</h1>
        <p className="mt-5 max-w-2xl text-base leading-7 text-[var(--muted)]">TRACEPOINT will turn application logs into detected incidents, timelines, and evidence-backed root-cause hypotheses.</p>
      </section>
      <section aria-labelledby="services-heading">
        <div className="mb-4 flex items-center justify-between">
          <h2 id="services-heading" className="text-lg font-medium">System components</h2>
          <span className="text-xs text-[var(--muted)]">Foundation setup</span>
        </div>
        <div className="grid gap-3 md:grid-cols-3">
          {services.map((service) => (
            <article key={service.name} className="rounded-xl border border-[var(--border)] bg-[var(--surface)] p-5">
              <div className="mb-5 h-2 w-2 rounded-full bg-slate-500" />
              <h3 className="font-medium">{service.name}</h3>
              <p className="mt-2 text-sm text-[var(--muted)]">{service.status}</p>
            </article>
          ))}
        </div>
      </section>
      <footer className="mt-auto pt-16 text-xs text-[var(--muted)]">TRACEPOINT · Early MVP · Telemetry integration is the next milestone.</footer>
    </main>
  );
}
