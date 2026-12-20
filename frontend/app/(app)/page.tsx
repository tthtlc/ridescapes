"use client";

import Link from "next/link";
import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  ArrowUpRight,
  CalendarDays,
  CloudSun,
  Compass,
  MapPin,
  PenLine,
  Users,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { EVIDENCE, ROUTE_KINDS } from "@/lib/evidence";
import { formatDate, formatTime, relativeDay } from "@/lib/format";
import { latLngFromPoint } from "@/lib/format";
import { useLocation } from "@/lib/location";
import type { RouteDetail, RouteSummary, SocialRide, WeatherPreview } from "@/lib/types";
import { MapView, type MapLine, type MapPoint } from "@/components/MapView";
import { RoutePlate, RouteRow, RouteKindChip } from "@/components/routes";
import { RouteRibbon } from "@/components/evidence";
import { ButtonLink, EmptyState, ErrorNote, Notice, SectionHeading, Skeleton } from "@/components/ui";
import { cn } from "@/lib/cn";

interface RoutesResponse {
  items: RouteSummary[];
}

export default function HomePage() {
  const { location } = useLocation();
  const near = location ? `&near_lat=${location.lat}&near_lng=${location.lng}&radius_m=15000` : "";
  const routesQuery = useQuery({
    queryKey: ["home-routes", location?.lat ?? "all", location?.lng ?? "all"],
    queryFn: () => apiFetch<RoutesResponse>(`/api/v1/routes?limit=12${near}`, { auth: false }),
  });
  const routes = routesQuery.data?.items ?? [];
  const featured = routes.find((route) => route.kind === "heritage") ?? routes[0];
  const featuredQuery = useQuery({
    queryKey: ["home-featured", featured?.id],
    queryFn: () => apiFetch<RouteDetail>(`/api/v1/routes/${featured!.id}`, { auth: false }),
    enabled: !!featured,
  });
  const socialQuery = useQuery({
    queryKey: ["home-social"],
    queryFn: () => apiFetch<{ items: SocialRide[] }>("/api/v1/social/rides?limit=1", { auth: false }),
  });
  const weatherQuery = useQuery({
    queryKey: ["home-weather", location?.lat ?? 1.29, location?.lng ?? 103.851],
    queryFn: () =>
      apiFetch<WeatherPreview>(
        `/api/v1/weather/preview?lat=${location?.lat ?? 1.29}&lng=${location?.lng ?? 103.851}`,
        { auth: false },
      ),
    staleTime: 10 * 60_000,
  });

  const detail = featuredQuery.data;
  const mapLines = useMemo<MapLine[]>(() => {
    if (!detail?.geometry) return [];
    return [
      {
        id: detail.id,
        coords: detail.geometry.coordinates,
        colour: ROUTE_KINDS[detail.kind].mapColour,
        weight: 4,
        title: detail.title,
        popup: "Curated demo route. Open the evidence panel before departure.",
      },
    ];
  }, [detail]);
  const mapPoints = useMemo<MapPoint[]>(() => {
    if (!detail) return [];
    return detail.stops
      .filter((stop) => stop.location)
      .map((stop) => ({
        id: stop.id,
        lat: stop.location!.coordinates[1],
        lng: stop.location!.coordinates[0],
        title: `${stop.sequence}. ${stop.title}`,
        colour: ROUTE_KINDS[detail.kind].mapColour,
        description: stop.stopping_guidance ?? undefined,
        href: `/routes/${detail.id}`,
      }));
  }, [detail]);

  const socialRide = socialQuery.data?.items?.[0];
  const routeCounts = useMemo(() => {
    const counts: Record<string, number> = { heritage: 0, nature: 0, photo: 0, social: 0 };
    for (const route of routes) {
      if (route.kind in counts) counts[route.kind] += 1;
    }
    return counts;
  }, [routes]);

  return (
    <div>
      <section className="grid gap-8 pb-8 lg:grid-cols-12 lg:gap-7">
        <div className="min-w-0 lg:col-span-7">
          <h1 className="display-title max-w-[12ch]">Review a ride.</h1>
          <p className="mt-5 max-w-[62ch] text-[16px] leading-relaxed text-ink-soft sm:text-[17px]">
            Heritage, nature, photography and social rides on Singapore&apos;s mapped cycling network. Every line
            separates what is official, what is verified, what riders observed and what RideScapes estimated.
          </p>
          <div className="mt-5 flex flex-wrap items-center gap-2">
            <ButtonLink href="/planner">
              <PenLine size={16} aria-hidden />
              Plan a route
            </ButtonLink>
            <ButtonLink href="/explore" variant="secondary">
              <Compass size={16} aria-hidden />
              Open map explorer
            </ButtonLink>
          </div>
          <div className="mt-8 border-y border-rule py-3">
            <p className="text-[11.5px] leading-relaxed text-ink-soft">
              The line is an argument, not a safety claim. Every route separates official mapped geometry, rider
              observations and RideScapes estimates.
            </p>
            <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1.5">
              {["official_mapped", "verified_connector", "user_observation", "product_estimate"].map((key) => (
                <span key={key} className="flex items-center gap-1.5 text-[10.5px] font-medium text-muted">
                  <span
                    className="h-2 w-2 rounded-[1px]"
                    style={{
                      background: EVIDENCE[key].colour,
                      backgroundImage:
                        EVIDENCE[key].pattern === "hatch"
                          ? "repeating-linear-gradient(-45deg, var(--violet) 0 1.5px, transparent 1.5px 5px)"
                          : EVIDENCE[key].pattern === "dots"
                            ? "radial-gradient(var(--ochre) 1px, transparent 1px)"
                            : undefined,
                      backgroundSize: EVIDENCE[key].pattern === "dots" ? "4px 4px" : undefined,
                    }}
                    aria-hidden
                  />
                  {EVIDENCE[key].shortLabel}
                </span>
              ))}
            </div>
          </div>
        </div>
        <div className="lg:col-span-5">
          <MapPanel
            lines={mapLines}
            points={mapPoints}
            title={detail?.title ?? "Mapped routes near you"}
            subtitle={
              detail
                ? `${detail.stops.length} designated stops · ${detail.distance_m ? `${(detail.distance_m / 1000).toFixed(1)} km` : "distance unknown"}`
                : "Loading the route geometry…"
            }
            loading={routesQuery.isLoading || featuredQuery.isLoading}
          />
        </div>
      </section>

      <section aria-labelledby="featured-route-heading" className="pb-9">
        <div className="mb-3 flex flex-wrap items-end justify-between gap-2">
          <h2 id="featured-route-heading" className="section-title">
            Start with a curated neighbourhood
          </h2>
          <span className="text-[11.5px] text-muted">Demo fixture · sources linked per stop</span>
        </div>
        {routesQuery.isError ? <ErrorNote error={routesQuery.error} /> : null}
        {routesQuery.isLoading ? <RoutePlateSkeleton /> : null}
        {!routesQuery.isLoading && featured && detail ? (
          <RoutePlate route={detail} sections={detail.sections} stops={detail.stops} featured />
        ) : null}
        {!routesQuery.isLoading && !featured ? (
          <EmptyState
            title="No published routes yet"
            description="The API is reachable but has no published routes. Seed the demo fixtures or publish a curated route."
            action={<ButtonLink href="/admin">Open admin</ButtonLink>}
          />
        ) : null}
      </section>

      <section aria-labelledby="experiences-heading" className="pb-9">
        <SectionHeading
          title="Four ways to move, one evidence model"
          description="Choose the experience first. Each one shares the same route network, source model and privacy controls."
          action={
            <Link href="/explore" className="link-underline text-[12.5px] font-semibold">
              See everything on the map
            </Link>
          }
        />
        <div id="experiences-heading" className="grid gap-0 border-y border-rule sm:grid-cols-2 lg:grid-cols-4">
          {(Object.keys(ROUTE_KINDS) as Array<keyof typeof ROUTE_KINDS>)
            .filter((kind) => kind !== "general")
            .map((kind, index) => {
              const meta = ROUTE_KINDS[kind];
              const counts = routeCounts[kind] ?? 0;
              return (
                <Link
                  key={kind}
                  href={kind === "social" ? "/social" : `/${kind}`}
                  className={cn(
                    "group relative flex min-h-[178px] flex-col justify-between gap-4 px-4 py-4 transition-colors hover:bg-surface",
                    index > 0 && "border-t border-rule sm:border-t-0",
                    index % 2 === 1 && "sm:border-l sm:border-rule",
                    index > 1 && "sm:border-t lg:border-t-0",
                    index % 4 !== 0 && "lg:border-l lg:border-rule",
                  )}
                >
                  <span className="h-[4px] w-10 rounded-[1px]" style={{ background: meta.colour }} aria-hidden />
                  <span>
                    <span className="flex items-start justify-between gap-2">
                      <span className="text-[16px] font-semibold leading-tight text-ink">{meta.short}</span>
                      <ArrowUpRight size={15} className="mt-1 text-muted transition-transform group-hover:-translate-y-0.5 group-hover:text-ink" aria-hidden />
                    </span>
                    <span className="mt-1.5 block text-[12.5px] leading-relaxed text-muted">{meta.description}</span>
                  </span>
                  <span className="flex items-center justify-between text-[11px] font-medium text-muted">
                    <span>{counts ? `${counts} published route${counts === 1 ? "" : "s"}` : "Explore the experience"}</span>
                    <span className="h-1.5 w-1.5 rounded-full" style={{ background: meta.colour }} aria-hidden />
                  </span>
                </Link>
              );
            })}
        </div>
      </section>

      <section className="grid gap-8 pb-10 lg:grid-cols-12 lg:gap-7">
        <div className="min-w-0 lg:col-span-7">
          <SectionHeading
            title={location ? "Near your area" : "Routes to review"}
            description={
              location
                ? "Approximate distance from the area you selected. Public route lists use an area, not a precise position."
                : "Location is off, so these are all published routes rather than a nearby list."
            }
            action={<Link href="/planner" className="link-underline text-[12.5px] font-semibold">Build your own</Link>}
          />
          {routesQuery.isLoading ? (
            <div className="space-y-2">
              {[1, 2, 3].map((item) => (
                <Skeleton key={item} className="h-16 w-full" />
              ))}
            </div>
          ) : (
            <div>
              {routes
                .filter((route) => route.id !== featured?.id)
                .slice(0, 5)
                .map((route) => (
                  <RouteRow key={route.id} route={route} />
                ))}
              {routes.length <= 1 ? (
                <p className="border-t border-rule py-4 text-[13px] text-muted">
                  More published routes will appear here as editors publish them.
                </p>
              ) : null}
            </div>
          )}
        </div>
        <aside className="min-w-0 lg:col-span-5">
          <SectionHeading title="This week" description="A hosted ride and the conditions worth reviewing before you leave." />
          <WeatherPlate data={weatherQuery.data} loading={weatherQuery.isLoading} area={location?.label} />
          {socialRide ? (
            <div className="mt-4 border border-rule bg-surface p-4">
              <div className="flex items-center justify-between gap-2">
                <span className="chip chip-ochre">
                  <Users size={12} aria-hidden /> Hosted ride
                </span>
                <span className="text-[11px] font-medium text-muted">{relativeDay(socialRide.start_time)}</span>
              </div>
              <h3 className="mt-2 text-[18px] font-semibold leading-tight tracking-[-0.02em]">
                <Link href={`/social/${socialRide.id}`} className="hover:underline hover:underline-offset-4">
                  {socialRide.title}
                </Link>
              </h3>
              <p className="mt-1 flex items-center gap-1.5 text-[12.5px] text-ink-soft">
                <CalendarDays size={13} aria-hidden />
                {formatDate(socialRide.start_time)} · {formatTime(socialRide.start_time)}
              </p>
              <p className="mt-1 flex items-center gap-1.5 text-[12.5px] text-muted">
                <MapPin size={13} aria-hidden />
                {socialRide.meet_area_label} · {socialRide.spots_remaining} places left
              </p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                <span className="chip">{socialRide.beginner_friendly ? "Beginner-friendly" : "Experienced"}</span>
                <span className="chip">{socialRide.no_drop ? "No-drop" : "Regrouped"}</span>
                <span className="chip">{socialRide.distance_km ? `${socialRide.distance_km} km` : "Distance tbc"}</span>
              </div>
              <p className="mt-2 line-clamp-3 text-[12.5px] leading-relaxed text-muted">{socialRide.description}</p>
              <Link href={`/social/${socialRide.id}`} className="mt-3 inline-flex items-center gap-1 text-[12.5px] font-semibold text-ink">
                Read the expectations and route card <ArrowRight size={14} aria-hidden />
              </Link>
            </div>
          ) : null}
          <div className="mt-4 border border-rule bg-surface p-4">
            <p className="text-[13px] font-semibold text-ink">Photo rides need light, not luck</p>
            <p className="mt-1 text-[12.5px] leading-relaxed text-muted">
              The photo planner separates the riding line from the photographing point, then shows sun altitude and
              arrival windows. No venue permission is assumed.
            </p>
            <div className="mt-3 flex items-center gap-2">
              <ButtonLink href="/photo/new" variant="secondary" size="sm">
                Plan a photo itinerary
              </ButtonLink>
              <Link href="/photo" className="link-underline text-[12px] font-semibold text-ink-soft">
                View routes
              </Link>
            </div>
          </div>
        </aside>
      </section>
    </div>
  );
}

function MapPanel({
  lines,
  points,
  title,
  subtitle,
  loading,
}: {
  lines: MapLine[];
  points: MapPoint[];
  title: string;
  subtitle: string;
  loading: boolean;
}) {
  return (
    <div className="min-w-0">
      <div className="flex items-end justify-between gap-3 pb-2">
        <div>
          <p className="data-label">Live map</p>
          <p className="mt-1 max-w-[30ch] text-[14px] font-semibold leading-tight text-ink">{title}</p>
        </div>
        <Link href="/explore" className="link-underline flex items-center gap-1 text-[11.5px] font-semibold text-ink-soft">
          Expand <ArrowUpRight size={13} aria-hidden />
        </Link>
      </div>
      {loading ? (
        <Skeleton className="aspect-[4/5] w-full" />
      ) : (
        <MapView
          lines={lines}
          points={points}
          fit
          className="aspect-[4/5] w-full"
          ariaLabel="Map of the featured curated route and its designated stops"
          showScale
        />
      )}
      <p className="mt-1 text-[10.5px] leading-snug text-muted">
        {subtitle} · Basemap © OpenStreetMap contributors. Mapped geometry is not a safety or access assessment.
      </p>
    </div>
  );
}

function WeatherPlate({
  data,
  loading,
  area,
}: {
  data: WeatherPreview | undefined;
  loading: boolean;
  area?: string;
}) {
  return (
    <div className="border border-rule bg-surface p-4">
      <div className="flex items-center justify-between gap-2">
        <span className="chip">
          <CloudSun size={12} aria-hidden /> Forecast
        </span>
        <span className="text-[11px] font-medium text-muted">{area ? "Your selected area" : "Central Singapore"}</span>
      </div>
      {loading ? (
        <Skeleton className="mt-3 h-12 w-3/4" />
      ) : data?.available ? (
        <>
          <p className="mt-2 text-[24px] font-semibold leading-tight tracking-[-0.03em] text-ink">{data.forecast}</p>
          <p className="mt-1 text-[12px] text-ink-soft">
            {data.area} · issued for {data.valid_period?.start ? formatTime(data.valid_period.start) : "the current window"}
            {data.distance_to_area_centre_km != null ? ` · area centre ${data.distance_to_area_centre_km} km away` : ""}
          </p>
          <p className="mt-2 text-[11px] leading-snug text-muted">
            A 2-hour area forecast, not an observation and not a street-level prediction. Check the sky and path
            conditions before departure.
          </p>
        </>
      ) : (
        <p className="mt-2 text-[13px] leading-relaxed text-muted">
          {data?.reason ?? "Forecast unavailable. RideScapes does not invent weather."}
        </p>
      )}
    </div>
  );
}

function RoutePlateSkeleton() {
  return (
    <div className="border-t-2 border-rule bg-surface px-5 py-5">
      <Skeleton className="h-4 w-24" />
      <Skeleton className="mt-3 h-8 w-2/3" />
      <Skeleton className="mt-3 h-4 w-5/6" />
      <Skeleton className="mt-5 h-20 w-full" />
      <Skeleton className="mt-5 h-4 w-32" />
    </div>
  );
}
