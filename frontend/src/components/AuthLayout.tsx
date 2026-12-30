import type { ReactNode } from "react";
import { Sparkles } from "lucide-react";

interface AuthLayoutProps {
  title: string;
  subtitle: string;
  children: ReactNode;
  footer?: ReactNode;
}

export function AuthLayout({ title, subtitle, children, footer }: AuthLayoutProps) {
  return (
    <main className="relative flex min-h-screen flex-col items-center justify-center overflow-hidden bg-[#090b12] px-4 py-10 text-slate-100">
      {/* Subtle layered ambient lighting */}
      <div
        aria-hidden="true"
        className="pointer-events-none fixed inset-0 overflow-hidden"
      >
        <div className="absolute -top-32 left-1/2 h-96 w-[38rem] -translate-x-1/2 rounded-full bg-indigo-600/20 blur-[120px]" />
        <div className="absolute -right-24 bottom-0 h-80 w-80 rounded-full bg-violet-600/15 blur-[110px]" />
        <div className="absolute bottom-1/4 -left-24 h-72 w-72 rounded-full bg-sky-600/10 blur-[100px]" />
        <div
          className="absolute inset-0 opacity-[0.04]"
          style={{
            backgroundImage:
              "linear-gradient(to right, #94a3b8 1px, transparent 1px), linear-gradient(to bottom, #94a3b8 1px, transparent 1px)",
            backgroundSize: "40px 40px",
          }}
        />
      </div>

      <div className="ll-slide-up relative z-10 w-full max-w-md rounded-3xl border border-white/10 bg-slate-900/65 p-8 shadow-[0_24px_80px_-20px_rgba(0,0,0,0.75)] backdrop-blur-xl sm:p-9">
        <div className="mb-7 text-center">
          <div className="mx-auto mb-3 inline-flex items-center gap-2 rounded-full border border-indigo-400/25 bg-indigo-500/10 px-3.5 py-1 text-[11px] font-semibold tracking-[0.18em] text-indigo-300 uppercase">
            <Sparkles className="h-3.5 w-3.5" />
            LogicLens
          </div>
          <h1 className="text-2xl font-bold tracking-tight text-white sm:text-[26px]">{title}</h1>
          <p className="mt-1.5 text-sm leading-relaxed text-slate-400">{subtitle}</p>
        </div>

        {children}

        {footer && (
          <div className="mt-7 border-t border-white/10 pt-5 text-center text-sm">
            {footer}
          </div>
        )}
      </div>

      <p className="relative z-10 mt-6 text-center text-[11px] tracking-wide text-slate-500">
        Think Before You Code · Pattern-First Coding Intelligence
      </p>
    </main>
  );
}
