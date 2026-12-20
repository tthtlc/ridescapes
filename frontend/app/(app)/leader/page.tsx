"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, CalendarDays, ClipboardCheck, Users } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDate, formatTime } from "@/lib/format";
import type { SocialRide } from "@/lib/types";
import { ButtonLink, Skeleton } from "@/components/ui";

interface MyRidesResponse {
  hosted: SocialRide[];
  joined: SocialRide[];
  leader_console: string;
}

export default function LeaderIndexPage() {
  const { user, status } = useAuth();
  const ridesQuery = useQuery({
    queryKey: ["my-social-rides"],
    queryFn: () => apiFetch<MyRidesResponse>("/api/v1/social/my-rides"),
    enabled: !!user,
  });
  if (status === "loading") return <Skeleton className="h-72 w-full" />;
  if (!user) {
    return (
      <div className="max-w-2xl">
        <h1 className="page-title">Ride leader console</h1>
        <p className="mt-3 text-[14px] text-ink-soft">Sign in with a ride-leader account to prepare a hosted ride.</p>
        <ButtonLink href="/login" className="mt-4">Sign in</ButtonLink>
      </div>
    );
  }
  const isLeader = ["ride_leader", "moderator", "admin"].includes(user.role);
  if (!isLeader) {
    return (
      <div className="max-w-2xl">
        <h1 className="page-title">Ride leader console</h1>
        <p className="mt-3 text-[14px] leading-relaxed text-ink-soft">
          Your account does not have the ride-leader role. Leading is a reviewed role, not a speed badge. Ask the
          RideScapes team to review a leader profile; until then you can join rides as a participant.
        </p>
        <ButtonLink href="/social" className="mt-4" variant="secondary">Find a ride to join</ButtonLink>
      </div>
    );
  }
  const hosted = ridesQuery.data?.hosted ?? [];
  const joined = ridesQuery.data?.joined ?? [];
  return (
    <div>
      <div className="grid gap-6 border-b border-rule pb-7 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <h1 className="page-title">Leader console</h1>
          <p className="mt-3 max-w-[68ch] text-[15px] leading-relaxed text-ink-soft">
            Prepare the route card, check the fallback plan, collect access needs, and run the safety checklist before
            publishing. Participant requests are private to the host and assigned leader.
          </p>
          <ButtonLink href="/social/new" className="mt-4">
            <Users size={15} aria-hidden /> Create a hosted ride
          </ButtonLink>
        </div>
        <div className="border border-rule bg-panel/45 p-4">
          <p className="flex items-center gap-2 text-[12.5px] font-semibold">
            <ClipboardCheck size={15} className="text-ochre" aria-hidden /> Leader checklist
          </p>
          <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
            Route reviewed · participant briefing · fallback route · regroup points · emergency contact policy ·
            consent-based contact collection. Completing it is a planning step, not a safety certification.
          </p>
        </div>
      </div>

      <section className="py-5">
        <h2 className="section-title">Your hosted rides</h2>
        {ridesQuery.isLoading ? <Skeleton className="mt-2 h-24 w-full" /> : null}
        {!ridesQuery.isLoading && !hosted.length ? (
          <div className="mt-2 border border-dashed border-rule-strong p-5">
            <p className="text-[13px] font-semibold text-ink">No hosted rides yet</p>
            <p className="mt-1 text-[12px] text-muted">Create a draft, complete the route review and checklist, then publish the approximate area.</p>
            <ButtonLink href="/social/new" size="sm" className="mt-3">Create a ride</ButtonLink>
          </div>
        ) : null}
        <div className="mt-2 border-t border-rule">
          {hosted.map((ride) => (
            <article key={ride.id} className="grid gap-3 border-b border-rule py-3 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className={`chip ${ride.status === "published" ? "chip-park" : ride.status === "cancelled" ? "chip-ochre" : ""}`}>
                    {ride.status.replaceAll("_", " ")}
                  </span>
                  <span className="text-[10.5px] font-medium text-muted">
                    {formatDate(ride.start_time)} · {formatTime(ride.start_time)}
                  </span>
                  <span className="text-[10.5px] text-muted">{ride.participant_count}/{ride.group_size_max} places</span>
                </div>
                <Link href={`/social/${ride.id}`} className="mt-1 block text-[15px] font-semibold text-ink hover:underline">
                  {ride.title}
                </Link>
                <p className="mt-0.5 flex items-center gap-1 text-[11px] text-muted">
                  <CalendarDays size={11} aria-hidden /> {ride.meet_area_label}
                </p>
              </div>
              <Link href={`/social/${ride.id}/leader`} className="inline-flex min-h-[38px] items-center gap-1 text-[12px] font-semibold text-ink">
                Open leader console <ArrowUpRight size={13} aria-hidden />
              </Link>
            </article>
          ))}
        </div>
      </section>

      {joined.length ? (
        <section className="py-4">
          <h2 className="section-title">Rides you have joined</h2>
          <div className="mt-2 border-t border-rule">
            {joined.map((ride) => (
              <Link key={ride.id} href={`/social/${ride.id}`} className="flex items-center justify-between gap-2 border-b border-rule py-2.5">
                <span>
                  <span className="block text-[13px] font-semibold text-ink">{ride.title}</span>
                  <span className="block text-[10.5px] text-muted">{formatDate(ride.start_time)} · {ride.leader.display_name}</span>
                </span>
                <ArrowUpRight size={14} className="text-muted" aria-hidden />
              </Link>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
