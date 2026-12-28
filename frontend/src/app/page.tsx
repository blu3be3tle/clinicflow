export default function Home() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 px-6 py-16 text-slate-900">
      <section className="w-full max-w-2xl rounded-2xl border border-slate-200 bg-white p-10 shadow-sm">
        <div className="mb-8 flex items-center gap-3">
          <div className="flex size-10 items-center justify-center rounded-xl bg-teal-700 text-lg font-semibold text-white">C</div>
          <span className="text-lg font-semibold tracking-tight">ClinicFlow</span>
        </div>
        <p className="mb-3 text-sm font-medium uppercase tracking-[0.16em] text-teal-700">Healthcare operations</p>
        <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">A clear foundation for care teams.</h1>
        <p className="mt-4 max-w-xl text-base leading-7 text-slate-600">
          ClinicFlow is ready for its next steps. The application shell is in place while the operations workflows are being defined.
        </p>
        <div className="mt-8 inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1.5 text-sm font-medium text-emerald-800">
          <span className="size-2 rounded-full bg-emerald-500" aria-hidden="true" />
          Foundation ready
        </div>
      </section>
    </main>
  );
}
