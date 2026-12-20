"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Camera, MapPin, Sun } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDate, formatDistance, formatTime } from "@/lib/format";
import type { PhotoItinerary, Viewpoint } from "@/lib/types";
import { ButtonLink, ErrorNote, Skeleton } from "@/components/ui";

interface PhotoRoute {
  id: string;
  slug: string | null;
  title: string;
  summary: string;
  description: string | null;
  themes: string[];
  distance_m: number | null;
  duration_min_low: number | null;
  duration_min_high: number | null;
  geometry: { type: "LineString"; coordinates: [number, number][] } | null;
  evidence_summary: string | null;
  route_version_id: string;
  is_demo: boolean;
  data_status: string;
}

export default function PhotoIndexPage() {
  const { user } = useAuth();
  const routesQuery = useQuery({
    queryKey: ["photo-routes"],
    queryFn: () => apiFetch<{ items: PhotoRoute[] }>("/api/v1/photo/routes", { auth: false }),
  });
  const itinerariesQuery = useQuery({
    queryKey: ["my-itineraries"],
    queryFn: () => apiFetch<{ items: PhotoItinerary[] }>("/api/v1/photo/itineraries"),
    enabled: !!user,
  });
  const viewpointsQuery = useQuery({
    queryKey: ["photo-viewpoints-preview"],
    queryFn: () => apiFetch<{ items: Viewpoint[] }>("/api/v1/photo/viewpoints?limit=6", { auth: false }),
  });
  const routes = routesQuery.data?.items ?? [];

  return (
    <div>
      <div className="grid gap-6 border-b border-rule pb-7 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <h1 className="page-title max-w-[14ch]">Photo rides, stop first</h1>
          <p className="mt-3 max-w-[68ch] text-[15px] leading-relaxed text-ink-soft">
            Build a ride around a sequence of viewpoints, not a list of pins. The planner keeps the riding line and
            the photography stopping point separate, estimates arrival windows and sun positions, and puts a
            do-not-block-path/park/do-not-trespass prompt at every stop.
          </p>
          <div className="mt-4 flex flex-wrap gap-2">
            <span className="chip chip-bay">
              <Camera size={12} aria-hidden /> Stop first, then photograph
            </span>
            <span className="chip">
              <Sun size={12} aria-hidden /> Sun and daylight estimates
            </span>
          </div>
        </div>
        <div className="border border-rule bg-panel/45 p-4">
          <p className="text-[12.5px] font-semibold text-ink">Permissions are not assumed</p>
          <p className="mt-1 text-[12px] leading-relaxed text-muted">
            Every viewpoint carries photography, drone, tripod, private-property and safety notes. Publishing a photo
            itinerary requires an explicit confirmation that you have the right to share the imagery.
          </p>
          <ButtonLink href="/photo/new" size="sm" className="mt-3">
            Plan an itinerary
          </ButtonLink>
        </div>
      </div>

      <div className="grid gap-6 py-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0">
          <h2 className="section-title">Photo routes</h2>
          {routesQuery.isError ? <ErrorNote error={routesQuery.error} /> : null}
          {routesQuery.isLoading ? <Skeleton className="mt-2 h-40 w-full" /> : null}
          <div className="mt-2 border-t border-rule">
            {routes.map((route) => (
              <article key={route.id} className="grid gap-3 border-b border-rule py-4 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-start">
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="h-[3px] w-8 bg-bay" aria-hidden />
                    <span className="text-[10.5px] font-semibold uppercase tracking-[0.08em] text-muted">
                      {formatDistance(route.distance_m)} · {route.duration_min_low}–{route.duration_min_high} min
                    </span>
                    {route.is_demo ? <span className="chip chip-ochre">Demo fixture</span> : null}
                  </div>
                  <h3 className="mt-1.5 text-[19px] font-semibold leading-tight text-ink">{route.title}</h3>
                  <p className="mt-1 max-w-[68ch] text-[12.5px] leading-relaxed text-ink-soft">{route.summary}</p>
                  {route.evidence_summary ? <p className="mt-1 text-[11px] leading-snug text-muted">{route.evidence_summary}</p> : null}
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {route.themes.map((theme) => (
                      <span key={theme} className="chip chip-bay">
                        {theme.replaceAll("-", " ")}
                      </span>
                    ))}
                  </div>
                </div>
                <ButtonLink href={`/photo/new?route=${route.id}`} size="sm" variant="secondary">
                  Use this route
                </ButtonLink>
              </article>
            ))}
          </div>

          {user ? (
            <section className="mt-6">
              <h2 className="section-title">Your private itineraries</h2>
              <p className="mt-1 text-[12px] text-muted">Only you and moderators can see these until you publish a route.</p>
              <div className="mt-2 border-t border-rule">
                {itinerariesQuery.isLoading ? <Skeleton className="mt-2 h-20 w-full" /> : null}
                {itinerariesQuery.data?.items.map((itinerary) => (
                  <Link
                    key={itinerary.id}
                    href={`/photo/${itinerary.id}`}
                    className="group flex items-start justify-between gap-3 border-b border-rule py-3"
                  >
                    <span>
                      <span className="block text-[14px] font-semibold text-ink">{itinerary.title}</span>
                      <span className="mt-0.5 block text-[11.5px] text-muted">
                        {formatDate(itinerary.itinerary_date)} · {itinerary.stop_count} stops ·{" "}
                        {itinerary.status.replaceAll("_", " ")}
                      </span>
                    </span>
                    <ArrowUpRight size={15} className="mt-1 text-muted group-hover:text-ink" aria-hidden />
                  </Link>
                ))}
                {!itinerariesQuery.isLoading && !itinerariesQuery.data?.items.length ? (
                  <p className="py-3 text-[12px] text-muted">
                    No itineraries yet.{" "}
                    <Link href="/photo/new" className="link-underline font-semibold text-ink">
                      Plan one
                    </Link>
                    .
                  </p>
                ) : null}
              </div>
            </section>
          ) : (
            <div className="mt-6 border border-rule bg-panel/45 p-4">
              <p className="text-[13px] font-semibold text-ink">Sign in to save a private itinerary</p>
              <p className="mt-1 text-[12px] text-muted">Viewpoint browsing stays public; your date, subject and sequence stay private.</p>
              <ButtonLink href="/login" size="sm" variant="secondary" className="mt-2">
                Sign in
              </ButtonLink>
            </div>
          )}
        </div>

        <aside>
          <h2 className="section-title">Viewpoints</h2>
          <p className="mt-1 text-[12px] leading-relaxed text-muted">
            Curated stopping points. Access, hours and photography permissions must be checked on the day.
          </p>
          <div className="mt-2 border-t border-rule">
            {viewpointsQuery.isLoading ? <Skeleton className="mt-2 h-32 w-full" /> : null}
            {viewpointsQuery.data?.items.map((viewpoint) => (
              <div key={viewpoint.id} className="border-b border-rule py-3">
                <p className="text-[13px] font-semibold text-ink">{viewpoint.name}</p>
                <p className="mt-0.5 flex items-center gap-1 text-[10.5px] text-muted">
                  <MapPin size={10} aria-hidden /> {viewpoint.subject_tags.slice(0, 3).join(" · ")}
                </p>
                <p className="mt-1 line-clamp-2 text-[11.5px] leading-snug text-muted">{viewpoint.description}</p>
                <p className="mt-1 text-[10px] text-muted">
                  Best light: {viewpoint.best_light_notes ? viewpoint.best_light_notes.slice(0, 110) : "check on site"}
                </p>
              </div>
            ))}
          </div>
          <p className="mt-3 text-[10.5px] leading-snug text-muted">
            Drone and tripod notes are guidance, not legal advice. Check CAAS and venue rules before travelling.
          </p>
        </aside>
      </div>
    </div>
  );
}
