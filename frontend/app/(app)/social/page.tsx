"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, CalendarDays, MapPin, Sparkles, Users } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useLocation } from "@/lib/location";
import { formatDate, formatDistance, formatPace, formatTime, formatExperience } from "@/lib/format";
import type { RideMatch, SocialRide } from "@/lib/types";
import { MapView, type MapPoint } from "@/components/MapView";
import { ButtonLink, Checkbox, ErrorNote, Field, Select, Skeleton } from "@/components/ui";
import { cn } from "@/lib/cn";

interface RidesResponse {
  items: SocialRide[];
  discovery_policy: Record<string, string | boolean>;
}

export default function SocialIndexPage() {
  const { user } = useAuth();
  const { location } = useLocation();
  const [theme, setTheme] = useState("");
  const [beginner, setBeginner] = useState(false);
  const [noDrop, setNoDrop] = useState(false);
  const [accessibility, setAccessibility] = useState(false);
  const [maxDistance, setMaxDistance] = useState("");
  const params = new URLSearchParams();
  if (theme) params.set("theme", theme);
  if (beginner) params.set("beginner_friendly", "true");
  if (noDrop) params.set("no_drop", "true");
  if (accessibility) params.set("accessibility_information", "true");
  if (maxDistance) params.set("max_distance_km", maxDistance);
  if (location) {
    params.set("near_lat", String(location.lat));
    params.set("near_lng", String(location.lng));
  }
  const ridesQuery = useQuery({
    queryKey: ["social-rides", params.toString()],
    queryFn: () => apiFetch<RidesResponse>(`/api/v1/social/rides?${params.toString()}`),
  });
  const matchesQuery = useQuery({
    queryKey: ["social-matches"],
    queryFn: () => apiFetch<{ items: RideMatch[] }>("/api/v1/social/matches"),
    enabled: !!user,
  });
  const rides = ridesQuery.data?.items ?? [];
  const mapPoints = useMemo<MapPoint[]>(
    () =>
      rides
        .filter((ride) => ride.meet_area)
        .map((ride) => ({
          id: ride.id,
          lat: ride.meet_area!.coordinates[1],
          lng: ride.meet_area!.coordinates[0],
          title: ride.title,
          colour: "#7a4d12",
          description: ride.meet_area_label,
          href: `/social/${ride.id}`,
        })),
    [rides],
  );

  return (
    <div>
      <div className="grid gap-6 border-b border-rule pb-7 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <h1 className="page-title max-w-[16ch]">Find a ride that fits</h1>
          <p className="mt-3 max-w-[68ch] text-[15px] leading-relaxed text-ink-soft">
            Match on riding experience, pace preference, distance, breaks, group format, interests and access needs —
            not a public speed ranking. Public discovery shows an approximate meeting area only; the exact point is
            visible after the host approves your place.
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <span className="chip chip-ochre">
              <Users size={12} aria-hidden /> Beginner and no-drop formats
            </span>
            <span className="chip">
              <MapPin size={12} aria-hidden /> Approximate areas only
            </span>
            <span className="chip">
              <Sparkles size={12} aria-hidden /> Match by experience
            </span>
          </div>
        </div>
        <div className="border border-rule bg-panel/45 p-4">
          <p className="text-[12.5px] font-semibold text-ink">Want to host?</p>
          <p className="mt-1 text-[12px] leading-relaxed text-muted">
            Hosted rides need a leader profile, a route card, expectations and a leader checklist. Ride leadership is a
            reviewed role, not a speed badge.
          </p>
          <ButtonLink href="/social/new" size="sm" className="mt-2">
            Create a hosted ride
          </ButtonLink>
        </div>
      </div>

      <div className="grid gap-5 py-5 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0">
          <div className="flex flex-wrap items-end gap-2 border border-rule bg-surface p-3">
            <Field label="Theme" htmlFor="social-theme" className="w-[150px]">
              <Select id="social-theme" value={theme} onChange={(event) => setTheme(event.target.value)} className="min-h-[36px] py-1 text-[12px]">
                <option value="">All themes</option>
                <option value="parks">Parks</option>
                <option value="heritage">Heritage</option>
                <option value="nature">Nature</option>
                <option value="neighbourhood">Neighbourhood</option>
              </Select>
            </Field>
            <Field label="Max distance" htmlFor="social-distance" className="w-[130px]">
              <Select id="social-distance" value={maxDistance} onChange={(event) => setMaxDistance(event.target.value)} className="min-h-[36px] py-1 text-[12px]">
                <option value="">Any</option>
                <option value="10">Up to 10 km</option>
                <option value="20">Up to 20 km</option>
                <option value="35">Up to 35 km</option>
                <option value="60">Up to 60 km</option>
              </Select>
            </Field>
            <div className="flex flex-wrap gap-x-3 gap-y-1 pb-1">
              <Checkbox label="Beginner-friendly" checked={beginner} onChange={(event) => setBeginner(event.target.checked)} className="py-0" />
              <Checkbox label="No-drop" checked={noDrop} onChange={(event) => setNoDrop(event.target.checked)} className="py-0" />
              <Checkbox label="Access notes" checked={accessibility} onChange={(event) => setAccessibility(event.target.checked)} className="py-0" />
            </div>
          </div>

          <div className="mt-3 map-shell">
            <MapView
              points={mapPoints}
              className="h-[250px] w-full"
              fit={mapPoints.length > 0}
              center={mapPoints[0] ? [mapPoints[0].lat, mapPoints[0].lng] : [1.3, 103.9]}
              zoom={12}
              ariaLabel="Map of approximate social ride meeting areas"
            />
          </div>
          <p className="mt-1 text-[10.5px] leading-snug text-muted">
            Approximate meeting areas only. Exact meeting points, participant home areas and live locations are not
            public. Each marker is a curated area label, not a street address.
          </p>

          <div className="mt-4">
            {ridesQuery.isError ? <ErrorNote error={ridesQuery.error} /> : null}
            {ridesQuery.isLoading ? (
              <div className="space-y-2">
                <Skeleton className="h-28 w-full" />
                <Skeleton className="h-28 w-full" />
              </div>
            ) : null}
            {!ridesQuery.isLoading && !rides.length ? (
              <div className="border border-dashed border-rule-strong p-5">
                <h2 className="section-title">No published ride matches these filters</h2>
                <p className="mt-1 text-[13px] text-muted">Clear a filter or check back later. Hosts publish new rides with approximate areas.</p>
              </div>
            ) : null}
            <div className="border-t border-rule">
              {rides.map((ride) => (
                <article key={ride.id} className="grid gap-3 border-b border-rule py-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-start">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="h-[3px] w-8 bg-ochre" aria-hidden />
                      <span className="text-[10.5px] font-semibold uppercase tracking-[0.07em] text-muted">
                        {relativeLabel(ride.start_time)} · {ride.participant_count}/{ride.group_size_max} places
                      </span>
                      {ride.beginner_friendly ? <span className="chip chip-ochre">Beginner</span> : null}
                      {ride.no_drop ? <span className="chip">No-drop</span> : null}
                    </div>
                    <h2 className="mt-1.5 text-[20px] font-semibold leading-tight tracking-[-0.02em]">
                      <Link href={`/social/${ride.id}`} className="hover:underline hover:decoration-rule-strong hover:underline-offset-4">
                        {ride.title}
                      </Link>
                    </h2>
                    <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[12px] text-ink-soft">
                      <span className="flex items-center gap-1">
                        <CalendarDays size={12} aria-hidden /> {formatDate(ride.start_time)} · {formatTime(ride.start_time)}
                      </span>
                      <span className="flex items-center gap-1">
                        <MapPin size={12} aria-hidden /> {ride.meet_area_label}
                      </span>
                    </p>
                    <p className="mt-1 flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-muted">
                      <span>{ride.distance_km ? `${ride.distance_km} km` : "Distance tbc"}</span>
                      <span>{formatPace(ride.pace_preference)}</span>
                      <span>{formatExperience(ride.experience_level)}</span>
                      <span>{ride.leader.display_name ?? "Leader tbc"} · {ride.leader.verified ? "verified leader" : "leader profile"}</span>
                    </p>
                    <p className="mt-1 max-w-[70ch] text-[12px] leading-relaxed text-muted">{ride.description}</p>
                  </div>
                  <div className="flex flex-col items-start gap-2 sm:items-end">
                    <span className="chip">{ride.spots_remaining} place{ride.spots_remaining === 1 ? "" : "s"} left</span>
                    <Link href={`/social/${ride.id}`} className="inline-flex min-h-[36px] items-center gap-1 text-[12px] font-semibold text-ink">
                      Read the route card <ArrowUpRight size={13} aria-hidden />
                    </Link>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </div>

        <aside className="space-y-4">
          <div className="border border-rule bg-surface p-4">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <Sparkles size={15} className="text-ochre" aria-hidden /> Your matches
            </h2>
            {!user ? (
              <>
                <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
                  Sign in to see private, explainable matches based on your preferences. Matches are never a public
                  ranking and never use speed.
                </p>
                <ButtonLink href="/login" size="sm" variant="secondary" className="mt-2">
                  Sign in
                </ButtonLink>
              </>
            ) : matchesQuery.isLoading ? (
              <Skeleton className="mt-2 h-24 w-full" />
            ) : matchesQuery.data?.items.length ? (
              <div className="mt-2 divide-y divide-rule">
                {matchesQuery.data.items.slice(0, 3).map((match) => (
                  <div key={match.ride.id} className="py-2 first:pt-0 last:pb-0">
                    <Link href={`/social/${match.ride.id}`} className="text-[13px] font-semibold text-ink hover:underline">
                      {match.ride.title}
                    </Link>
                    <p className="mt-0.5 text-[10.5px] text-muted">
                      {formatDate(match.ride.start_time)} · {match.ride.meet_area_label}
                    </p>
                    <ul className="mt-1 space-y-0.5 text-[10.5px] leading-snug text-muted">
                      {match.reasons.slice(0, 2).map((reason) => (
                        <li key={reason}>· {reason}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
                No match yet. Set a distance and interests in your preferences, then refresh in the profile area.
              </p>
            )}
          </div>
          <div className="border border-rule bg-panel/45 p-4">
            <h2 className="text-[13px] font-semibold text-ink">Discovery privacy</h2>
            <ul className="mt-1.5 space-y-1 text-[11px] leading-snug text-muted">
              <li>Approximate areas only.</li>
              <li>No participant home or workplace locations.</li>
              <li>Exact meeting point after approval.</li>
              <li>Live location only with explicit consent and a working hide control.</li>
              <li>No speed as a public ranking metric.</li>
            </ul>
          </div>
        </aside>
      </div>
    </div>
  );
}

function relativeLabel(iso: string) {
  const date = new Date(iso);
  const days = Math.round((date.getTime() - Date.now()) / 86_400_000);
  if (days <= 0) return "Soon";
  if (days === 1) return "Tomorrow";
  if (days < 7) return `In ${days} days`;
  return formatDate(iso);
}
