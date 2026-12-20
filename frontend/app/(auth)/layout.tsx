import Link from "next/link";
import { LogoMark } from "@/components/LogoMark";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-dvh bg-ground lg:grid lg:grid-cols-[minmax(360px,0.8fr)_1.2fr]">
      <aside className="rail-shell hidden min-h-dvh flex-col justify-between p-8 lg:flex">
        <div>
          <Link href="/" className="flex items-center gap-3">
            <LogoMark size={40} />
            <span>
              <span className="block text-[19px] font-bold tracking-[-0.025em] text-[var(--rail-ink)]">RideScapes</span>
              <span className="block text-[11px] text-[var(--rail-muted)]">Singapore cycling, with evidence</span>
            </span>
          </Link>
          <p className="mt-12 max-w-[34ch] text-[30px] font-semibold leading-[1.05] tracking-[-0.04em] text-[var(--rail-ink)]">
            Review the line. See the evidence. Ride after you have decided.
          </p>
          <ul className="mt-8 max-w-[320px] space-y-2 text-[11.5px]">
            {[
              ["Official mapped geometry", "var(--park)"],
              ["Verified access / connector", "var(--bay)"],
              ["User observation", "var(--ochre)"],
              ["Product estimate", "var(--violet)"],
            ].map(([label, colour]) => (
              <li key={label} className="flex items-center gap-2 text-[var(--rail-ink)]">
                <span className="h-2 w-2 rounded-[1px]" style={{ background: colour }} aria-hidden />
                {label}
              </li>
            ))}
          </ul>
        </div>
        <div className="border-t border-[var(--rail-rule)] pt-4 text-[10.5px] leading-relaxed text-[var(--rail-muted)]">
          <p>No screen use while riding.</p>
          <p className="mt-1">Public areas only; precise personal and sensitive wildlife locations stay private.</p>
          <p className="mt-1">Demo environment. Do not treat fixtures as official trail guidance.</p>
        </div>
      </aside>
      <main id="main" className="flex min-h-dvh flex-col">
        <div className="flex items-center justify-between gap-2 border-b border-rule px-4 py-3 lg:hidden">
          <Link href="/" className="flex items-center gap-2">
            <LogoMark size={26} />
            <span className="text-[15px] font-bold">RideScapes</span>
          </Link>
          <Link href="/" className="link-underline text-[11.5px] font-semibold text-ink-soft">Back to app</Link>
        </div>
        <div className="flex flex-1 items-center px-4 py-10 sm:px-8">
          <div className="mx-auto w-full max-w-[420px]">{children}</div>
        </div>
      </main>
    </div>
  );
}
