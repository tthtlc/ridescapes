"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Shield } from "lucide-react";
import { ADMIN_NAV } from "@/lib/constants";
import { useAuth } from "@/lib/auth";
import { isNavActive } from "@/lib/nav";
import { cn } from "@/lib/cn";
import { ButtonLink, Skeleton } from "@/components/ui";

export function AdminShell({ children }: { children: React.ReactNode }) {
  const { user, status } = useAuth();
  const pathname = usePathname();

  if (status === "loading") return <Skeleton className="h-72 w-full" />;

  if (!user) {
    return (
      <div className="max-w-2xl">
        <h1 className="page-title">Admin dashboard</h1>
        <p className="mt-3 text-[14px] text-ink-soft">Sign in with an administrator account.</p>
        <ButtonLink href={`/login?next=${encodeURIComponent(pathname)}`} className="mt-4">
          Sign in
        </ButtonLink>
      </div>
    );
  }

  if (user.role !== "admin") {
    return (
      <div className="max-w-2xl">
        <h1 className="page-title">Admin dashboard</h1>
        <p className="mt-3 text-[14px] leading-relaxed text-ink-soft">
          This dashboard is restricted to the administrator role. Moderators use the moderation queue and action
          endpoints through their own tools; the API still enforces the role on every request.
        </p>
        <ButtonLink href="/profile" className="mt-4" variant="secondary">
          Profile and privacy
        </ButtonLink>
      </div>
    );
  }

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-3 border-b border-rule pb-4">
        <p className="data-label flex items-center gap-2">
          <Shield size={14} aria-hidden />
          Administrator
        </p>
        <p className="max-w-[60ch] text-[11px] leading-snug text-muted">
          Administrative actions are audited. Users, imports and content shown here are demo fixtures unless the
          provenance says otherwise.
        </p>
      </div>
      <nav aria-label="Admin sections" className="flex flex-wrap gap-1 border-b border-rule py-3">
        {ADMIN_NAV.map((item) => {
          const active = isNavActive(pathname, item.href, item.exact);
          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={active ? "page" : undefined}
              className={cn(
                "min-h-[36px] rounded-[2px] border px-3 py-1.5 text-[12px] font-semibold",
                active
                  ? "border-ink bg-ink text-surface"
                  : "border-transparent text-ink-soft hover:bg-panel",
              )}
            >
              {item.label}
            </Link>
          );
        })}
      </nav>
      <div className="pt-5">{children}</div>
    </div>
  );
}
