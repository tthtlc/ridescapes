"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  BookOpen,
  CloudRain,
  CloudSun,
  Compass,
  Leaf,
  LogIn,
  LogOut,
  Menu,
  UserRound,
  PenLine,
  Sun,
  Users,
  X,
} from "lucide-react";
import { useEffect, useState } from "react";
import { ADMIN_NAV, APP_NAME, MOBILE_NAV, NAV_SECTIONS } from "@/lib/constants";
import { useAuth } from "@/lib/auth";
import { useLocation, SINGAPORE_CENTER } from "@/lib/location";
import { apiFetch } from "@/lib/api";
import { formatTime } from "@/lib/format";
import { isNavActive } from "@/lib/nav";
import type { WeatherPreview } from "@/lib/types";
import { cn } from "@/lib/cn";
import { LogoMark } from "@/components/LogoMark";
import { LocationControl } from "@/components/LocationControl";
import { EvidenceKey } from "@/components/evidence";
import { buttonClass } from "@/components/ui";

const ROLE_LABEL: Record<string, string> = {
  rider: "Rider",
  ride_leader: "Ride leader",
  content_editor: "Content editor",
  moderator: "Moderator",
  admin: "Administrator",
};

function WeatherLine() {
  const { location } = useLocation();
  const lat = location?.lat ?? SINGAPORE_CENTER.lat;
  const lng = location?.lng ?? SINGAPORE_CENTER.lng;
  const { data, isLoading } = useQuery({
    queryKey: ["weather-preview", lat.toFixed(3), lng.toFixed(3)],
    queryFn: () =>
      apiFetch<WeatherPreview>(
        `/api/v1/weather/preview?lat=${lat.toFixed(5)}&lng=${lng.toFixed(5)}`,
        { auth: false },
      ),
    staleTime: 10 * 60_000,
  });

  if (isLoading) {
    return <span className="text-[11.5px] text-muted">Reading forecast…</span>;
  }
  if (!data?.available) {
    return (
      <span className="flex items-center gap-1.5 text-[11.5px] text-muted" title={data?.reason}>
        <CloudSun size={14} aria-hidden />
        Forecast unavailable
      </span>
    );
  }
  const forecast = data.forecast ?? "";
  const Icon = /rain|thunder|shower/i.test(forecast)
    ? CloudRain
    : /cloudy|overcast/i.test(forecast)
      ? CloudSun
      : Sun;
  return (
    <span
      className="flex min-w-0 items-center gap-1.5 text-[11.5px] font-medium text-ink-soft"
      title={`NEA 2-hour forecast for ${data.area}; a forecast is not an observation and not street-level prediction.`}
    >
      <Icon size={14} className="flex-none text-ochre" aria-hidden />
      <span className="truncate">
        {data.area} · {forecast}
      </span>
      {data.valid_period?.end ? (
        <span className="hidden whitespace-nowrap text-muted sm:inline">
          until {formatTime(data.valid_period.end)}
        </span>
      ) : null}
    </span>
  );
}

function RailNav({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const { user, status, logout } = useAuth();
  return (
    <div className="flex h-full min-h-0 flex-col">
      <Link href="/" className="flex items-center gap-3 px-3 py-4" onClick={onNavigate}>
        <LogoMark size={36} />
        <span>
          <span className="block text-[17px] font-bold tracking-[-0.025em] text-[var(--rail-ink)]">{APP_NAME}</span>
          <span className="block text-[10.5px] font-medium leading-tight text-[var(--rail-muted)]">
            Singapore cycling, with evidence
          </span>
        </span>
      </Link>
      <div className="mx-3 mb-4 h-px bg-[var(--rail-rule)]" />
      <nav aria-label="Primary" className="min-h-0 flex-1 overflow-y-auto px-2 pb-4">
        {NAV_SECTIONS.map((section) => (
          <div key={section.label} className="mb-4">
            <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-[0.13em] text-[var(--rail-muted)]">
              {section.label}
            </p>
            <ul className="space-y-0.5">
              {section.items.map((item) => {
                if (item.href === "/leader" && status !== "authenticated") return null;
                return (
                  <li key={item.href}>
                    <Link
                      href={item.href}
                      className="nav-item"
                      aria-current={isNavActive(pathname, item.href, item.exact) ? "page" : undefined}
                      onClick={onNavigate}
                    >
                      <span className="nav-swatch" style={{ background: item.swatch }} aria-hidden />
                      {item.label}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
        {user?.role === "admin" ? (
          <div className="mb-4">
            <p className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-[0.13em] text-[var(--rail-muted)]">
              Admin
            </p>
            <ul className="space-y-0.5">
              {ADMIN_NAV.map((item) => (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    className="nav-item"
                    aria-current={isNavActive(pathname, item.href, item.exact) ? "page" : undefined}
                    onClick={onNavigate}
                  >
                    <span className="nav-swatch" style={{ background: item.swatch }} aria-hidden />
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </nav>
      <div className="mt-auto border-t border-[var(--rail-rule)] p-3">
        {status === "loading" ? (
          <div className="h-12 animate-pulse rounded-[2px] bg-white/5" />
        ) : user ? (
          <div>
            <Link href="/profile" className="group flex items-center gap-2.5 px-1 py-1" onClick={onNavigate}>
              <span className="grid h-8 w-8 place-items-center rounded-full bg-[var(--rail-ink)] text-[11px] font-bold text-[var(--rail)]">
                {user.display_name
                  .split(" ")
                  .slice(0, 2)
                  .map((part) => part[0])
                  .join("")}
              </span>
              <span className="min-w-0">
                <span className="block truncate text-[12.5px] font-semibold text-[var(--rail-ink)]">
                  {user.display_name}
                </span>
                <span className="block text-[10.5px] text-[var(--rail-muted)]">
                  {ROLE_LABEL[user.role] ?? user.role}
                </span>
              </span>
            </Link>
            <button
              type="button"
              className="mt-1 flex w-full items-center gap-2 rounded-[2px] px-2 py-1.5 text-left text-[11.5px] text-[var(--rail-muted)] hover:bg-white/5 hover:text-[var(--rail-ink)]"
              onClick={() => void logout()}
            >
              <LogOut size={13} aria-hidden />
              Sign out
            </button>
          </div>
        ) : (
          <Link
            href="/login"
            className={cn(
              buttonClass("secondary", "sm"),
              "w-full justify-start border-[var(--rail-rule)] bg-transparent text-[var(--rail-ink)] hover:bg-white/10",
            )}
            onClick={onNavigate}
          >
            <LogIn size={14} aria-hidden />
            Sign in
          </Link>
        )}
        <p className="mt-3 hidden px-1 text-[9.5px] leading-snug text-[var(--rail-muted)] xl:block">
          Demo fixture data. Mapped lines are not safety, access or lighting assessments.
        </p>
      </div>
    </div>
  );
}

function MobileDrawer({ open, onClose }: { open: boolean; onClose: () => void }) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[1200] lg:hidden">
      <button className="absolute inset-0 bg-black/40" aria-label="Close menu" onClick={onClose} />
      <div className="absolute bottom-0 left-0 top-0 w-[290px] max-w-[86vw] bg-[var(--rail)] shadow-2xl">
        <div className="flex justify-end p-2">
          <button
            className="grid h-10 w-10 place-items-center text-[var(--rail-ink)]"
            onClick={onClose}
            aria-label="Close menu"
          >
            <X size={20} />
          </button>
        </div>
        <div className="h-[calc(100%-3.5rem)]">
          <RailNav onNavigate={onClose} />
        </div>
      </div>
    </div>
  );
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [drawerOpen, setDrawerOpen] = useState(false);

  // Header popovers ("Location", "What the line means") should behave like a
  // popup menu: only one open at a time, and clicking outside closes them.
  useEffect(() => {
    const closeOtherPopovers = (event: Event) => {
      const detail = event.target;
      if (!(detail instanceof HTMLDetailsElement) || !detail.open) return;
      detail.closest("header")?.querySelectorAll("details[open]").forEach((other) => {
        if (other !== detail) other.removeAttribute("open");
      });
    };
    const closeOnOutsideClick = (event: MouseEvent) => {
      const target = event.target;
      if (!(target instanceof Element)) return;
      if (target.closest("header details[open]")) return;
      document.querySelectorAll("header details[open]").forEach((detail) => detail.removeAttribute("open"));
    };
    document.addEventListener("toggle", closeOtherPopovers, true);
    document.addEventListener("click", closeOnOutsideClick);
    return () => {
      document.removeEventListener("toggle", closeOtherPopovers, true);
      document.removeEventListener("click", closeOnOutsideClick);
    };
  }, []);

  return (
    <div className="app-frame">
      <aside className="rail-shell fixed inset-y-0 left-0 z-40 hidden w-[236px] lg:block">
        <RailNav />
      </aside>
      <MobileDrawer open={drawerOpen} onClose={() => setDrawerOpen(false)} />
      <div className="flex min-h-screen flex-col lg:pl-[236px]">
        {/* Above Leaflet's controls (z-index up to 1000) so header dropdowns
            are never painted underneath a map. */}
        <header className="no-print sticky top-0 z-[1100]">
          <div className="flex h-[54px] items-center justify-between gap-3 border-b border-rule bg-ground px-4 lg:hidden">
            <button
              type="button"
              className="grid h-10 w-10 place-items-center rounded-[2px] hover:bg-panel"
              onClick={() => setDrawerOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu size={20} />
            </button>
            <Link href="/" className="flex items-center gap-2">
              <LogoMark size={26} />
              <span className="text-[15px] font-bold tracking-[-0.025em]">{APP_NAME}</span>
            </Link>
            <LocationControl compact />
          </div>
          <div className="service-strip">
            <div className="mx-auto flex min-h-[38px] max-w-app flex-wrap items-center justify-between gap-x-4 gap-y-1 px-4 py-1 sm:px-6 lg:px-8">
              <div className="flex min-w-0 items-center gap-2">
                <span className="text-[11.5px] font-semibold text-ink">Singapore</span>
                <span className="hidden text-[11px] text-muted sm:inline">·</span>
                <span className="hidden text-[11px] text-muted sm:inline">
                  <span suppressHydrationWarning>
                    {new Date().toLocaleDateString("en-SG", {
                      timeZone: "Asia/Singapore",
                      weekday: "short",
                      day: "numeric",
                      month: "short",
                    })}
                  </span>
                </span>
                <span className="hidden text-rule-strong md:inline" aria-hidden>
                  |
                </span>
                <span className="hidden min-w-0 md:block">
                  <WeatherLine />
                </span>
              </div>
              <div className="flex items-center gap-1">
                <span className="hidden md:block">
                  <LocationControl compact />
                </span>
                <EvidenceKey />
              </div>
            </div>
            <div className="px-4 pb-1.5 md:hidden">
              <WeatherLine />
            </div>
          </div>
        </header>
        <main id="main" className="mx-auto w-full max-w-app flex-1 px-4 pb-28 pt-6 sm:px-6 lg:px-8 lg:pb-16">
          {children}
        </main>
        <footer className="mx-auto hidden w-full max-w-app border-t border-rule px-8 py-5 text-[11px] leading-relaxed text-muted lg:block">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p>
              RideScapes demo · OpenStreetMap-compatible tiles · official data attributed per layer.
            </p>
            <p className="flex items-center gap-4">
              <span className="flex items-center gap-1.5">
                <BookOpen size={12} aria-hidden /> Sources shown per stop
              </span>
              <span className="flex items-center gap-1.5">
                <Leaf size={12} aria-hidden /> Sensitive locations never published
              </span>
              <span className="flex items-center gap-1.5">
                <Compass size={12} aria-hidden /> Review before departure
              </span>
            </p>
          </div>
        </footer>
      </div>
      <nav
        className="fixed bottom-0 left-0 right-0 z-40 grid grid-cols-5 border-t border-rule bg-surface/95 backdrop-blur lg:hidden"
        aria-label="Primary mobile"
      >
        {MOBILE_NAV.map((item) => {
          const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href));
          const Icon =
            item.href === "/"
              ? Compass
              : item.href === "/explore"
                ? MapIcon
                : item.href === "/planner"
                  ? PenLine
                  : item.href === "/social"
                    ? Users
                    : UserRound;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex min-h-[56px] flex-col items-center justify-center gap-1 text-[10px] font-semibold",
                active ? "text-ink" : "text-muted",
              )}
              aria-current={active ? "page" : undefined}
            >
              <Icon size={18} strokeWidth={active ? 2.4 : 1.8} aria-hidden />
              {item.label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}

function MapIcon({ size = 18, strokeWidth = 1.8, ...props }: React.ComponentProps<typeof Compass>) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden
      {...props}
    >
      <path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3V6Z" />
      <path d="M9 3v15M15 6v15" />
    </svg>
  );
}
