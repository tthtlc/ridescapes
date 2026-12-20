"use client";

import { useMemo } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowUpRight,
  BookOpen,
  Headphones,
  MapPin,
  ShieldQuestion,
  Smartphone,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { ROUTE_KINDS } from "@/lib/evidence";
import { formatDistance, formatDurationRange } from "@/lib/format";
import type { HeritageRouteDetail } from "@/lib/types";
import { MapView, type MapLine, type MapPoint } from "@/components/MapView";
import { RouteRibbon } from "@/components/evidence";
import { MetricPlate } from "@/components/routes";
import { ButtonLink, ErrorNote, Skeleton } from "@/components/ui";

export default function HeritageRoutePage() {
  const params = useParams<{ routeId: string }>();
  const routeId = params.routeId;
  const query = useQuery({
    queryKey: ["heritage-route", routeId],
    queryFn: () => apiFetch<HeritageRouteDetail>(`/api/v1/heritage/routes/${routeId}`, { auth: false }),
    enabled: !!routeId,
  });
  const data = query.data;
  const route = data?.route;
  const mapLines = useMemo<MapLine[]>(() => {
    if (!route?.geometry) return [];
    return [
      {
        id: route.id,
        coords: route.geometry.coordinates,
        colour: ROUTE_KINDS.heritage.mapColour,
        weight: 4.5,
        title: route.title,
      },
    ];
  }, [route]);
  const mapPoints = useMemo<MapPoint[]>(() => {
    if (!data) return [];
    return data.stops
      .filter((stop) => stop.location)
      .map((stop) => ({
        id: stop.id,
        lat: stop.location!.coordinates[1],
        lng: stop.location!.coordinates[0],
        title: `${stop.sequence}. ${stop.title}`,
        colour: ROUTE_KINDS.heritage.mapColour,
        description: stop.short_text,
        href: `/heritage/stops/${stop.id}`,
      }));
  }, [data]);

  if (query.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-4 w-48" />
        <Skeleton className="h-12 w-2/3" />
        <Skeleton className="h-5 w-5/6" />
        <Skeleton className="h-[360px] w-full" />
      </div>
    );
  }
  if (query.isError || !data || !route) {
    return (
      <div>
        <ErrorNote error={query.error} />
        <div className="mt-3">
          <ButtonLink href="/heritage" variant="secondary" size="sm">
            <ArrowLeft size={14} aria-hidden /> All heritage routes
          </ButtonLink>
        </div>
      </div>
    );
  }

  return (
    <div>
      <Link href="/heritage" className="mb-4 inline-flex items-center gap-1 text-[11.5px] text-muted hover:text-ink">
        <ArrowLeft size={13} aria-hidden /> Heritage routes
      </Link>
      <div className="grid gap-6 pb-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0">
          <h1 className="page-title mt-2 max-w-[18ch]">{route.title}</h1>
          <p className="mt-3 max-w-[70ch] text-[15px] leading-relaxed text-ink-soft">{route.summary}</p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {route.themes.map((theme) => (
              <span key={theme} className="chip">
                {theme.replaceAll("-", " ")}
              </span>
            ))}
            {route.is_demo ? <span className="chip chip-ochre">Demo fixture</span> : null}
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <ButtonLink href={`/ride/${route.id}`}>
              <Smartphone size={15} aria-hidden /> Open active ride
            </ButtonLink>
            <ButtonLink href={`/routes/${route.id}`} variant="secondary">
              Route card and evidence
            </ButtonLink>
          </div>
        </div>
        <aside className="border border-rule bg-surface p-4">
          <p className="flex items-center gap-2 text-[12.5px] font-semibold text-ink">
            <Headphones size={15} className="text-path" aria-hidden /> Audio policy
          </p>
          <ul className="mt-2 space-y-1.5 text-[11.5px] leading-snug text-muted">
            <li>Only at a designated stop, within the unlock radius.</li>
            <li>Requires an explicit “I have stopped” confirmation.</li>
            <li>Playback needs an explicit tap; no autoplay.</li>
            <li>Audio and narrative never appear while the ride screen is moving.</li>
          </ul>
          <div className="mt-3 border-t border-rule pt-2">
            <p className="text-[10.5px] leading-snug text-muted">
              This demo uses synthetic narration from the reviewed transcript. It is labelled as generated, not a human
              recording.
            </p>
          </div>
        </aside>
      </div>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_340px]">
        <div className="min-w-0 space-y-5">
          <div className="border border-rule bg-surface p-4">
            <RouteRibbon
              sections={route.sections}
              stops={route.stops}
              geometry={route.geometry}
              colour={ROUTE_KINDS.heritage.colour}
              height={110}
            />
            <div className="mt-2 flex flex-wrap items-center gap-2 border-t border-rule pt-2 text-[11px] text-muted">
              <ShieldQuestion size={13} aria-hidden />
              <span>{route.evidence_summary ?? "No route-level evidence summary is published."}</span>
            </div>
            <MetricPlate
              className="mt-3"
              items={[
                { label: "Distance", value: formatDistance(route.distance_m) },
                { label: "Planning time", value: formatDurationRange(route.estimated_duration_min_low, route.estimated_duration_min_high), note: "Add time for stories" },
                { label: "Stops", value: data.stops.length },
              ]}
            />
          </div>

          <div className="map-shell">
            <MapView
              lines={mapLines}
              points={mapPoints}
              className="h-[330px] w-full"
              fit
              ariaLabel={`Heritage route map for ${route.title}`}
              showScale
            />
          </div>

          <div>
            <div className="mb-2 flex items-end justify-between gap-2 border-t border-rule pt-3">
              <h2 className="section-title">The stop sequence</h2>
              <span className="text-[11px] text-muted">Open a stop to read its sources</span>
            </div>
            <ol className="border-t border-rule">
              {data.stops.map((stop) => (
                <li key={stop.id} className="border-b border-rule">
                  <Link
                    href={`/heritage/stops/${stop.id}`}
                    className="group grid grid-cols-[auto_minmax(0,1fr)_auto] items-start gap-3 py-4 hover:bg-surface/60"
                  >
                    <span className="data-num grid h-8 w-8 place-items-center rounded-full border border-rule-strong bg-surface text-[11px] font-semibold">
                      {stop.sequence}
                    </span>
                    <span className="min-w-0">
                      <span className="flex flex-wrap items-baseline gap-2">
                        <span className="text-[16px] font-semibold leading-snug text-ink">{stop.title}</span>
                        {stop.has_audio ? <span className="chip chip-path">Audio gated</span> : null}
                      </span>
                      <span className="mt-1 block max-w-[72ch] text-[13px] leading-relaxed text-muted">{stop.short_text}</span>
                      <span className="mt-1.5 flex flex-wrap items-center gap-3 text-[10.5px] text-muted">
                        <span className="flex items-center gap-1">
                          <BookOpen size={11} aria-hidden /> Sources on the stop page
                        </span>
                        {stop.accessibility_notes ? <span>{stop.accessibility_notes}</span> : null}
                      </span>
                    </span>
                    <ArrowUpRight size={16} className="mt-1.5 text-muted transition-transform group-hover:-translate-y-0.5 group-hover:text-ink" aria-hidden />
                  </Link>
                </li>
              ))}
            </ol>
          </div>
        </div>

        <aside className="space-y-4">
          <div className="border border-rule bg-surface p-4">
            <p className="text-[12.5px] font-semibold text-ink">Review before departure</p>
            <p className="mt-1 text-[12px] leading-relaxed text-muted">{route.description}</p>
            <div className="mt-3 border-t border-rule pt-2">
              <p className="text-[11px] font-semibold text-ink-soft">Route sources</p>
              <ul className="mt-1 space-y-1 text-[11px] leading-snug">
                {route.evidence.slice(0, 8).map((item) => (
                  <li key={item.id}>
                    {item.source_url ? (
                      <a href={item.source_url} target="_blank" rel="noreferrer" className="link-underline text-ink-soft">
                        {item.title}
                      </a>
                    ) : (
                      <span className="text-muted">{item.title}</span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          </div>
          <div className="border border-rule bg-panel/45 p-4">
            <p className="flex items-center gap-2 text-[12.5px] font-semibold">
              <MapPin size={14} className="text-path" aria-hidden /> Stop-gated audio
            </p>
            <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
              The server records a short unlock at each stop. Leaving the stop or waiting past the unlock window locks
              audio again. No audio is included in offline packages.
            </p>
            <Link href="/profile" className="mt-2 inline-block link-underline text-[11.5px] font-semibold text-ink-soft">
              Privacy and consent settings
            </Link>
          </div>
        </aside>
      </div>
    </div>
  );
}
