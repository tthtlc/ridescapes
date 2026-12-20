import Link from "next/link";
import { LogoMark } from "@/components/LogoMark";

export default function FocusLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-dvh bg-ground">
      <header className="border-b border-rule bg-surface">
        <div className="mx-auto flex min-h-[56px] max-w-4xl items-center justify-between gap-3 px-4 py-2">
          <Link href="/" className="flex items-center gap-2" aria-label="RideScapes home">
            <LogoMark size={28} />
            <span className="text-[15px] font-bold tracking-[-0.025em]">RideScapes</span>
          </Link>
          <span className="hidden items-center gap-2 text-[11px] font-medium text-muted sm:flex">
            <span className="h-1.5 w-1.5 rounded-full bg-warning" aria-hidden />
            Stop before using this screen
          </span>
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-4xl px-4 pb-16 pt-5 sm:px-6">
        {children}
      </main>
      <footer className="mx-auto max-w-4xl px-4 pb-8 text-[10.5px] leading-relaxed text-muted sm:px-6">
        RideScapes demo · no phone use while riding · audio only after an explicit stop · sources are listed with every
        heritage stop.
      </footer>
    </div>
  );
}
