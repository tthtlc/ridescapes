"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowUpRight,
  Check,
  CirclePause,
  LocateFixed,
  MapPin,
  Navigation,
  Play,
  ShieldQuestion,
  Square,
} from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useLocation } from "@/lib/location";
import { formatDistance, formatTime } from "@/lib/format";
import { haversineM, projectFraction, routeLengthM } from "@/lib/geo";
import { ROUTE_KINDS } from "@/lib/evidence";
import type { HeritageRouteDetail, NatureRouteDetail, RouteDetail } from "@/lib/types";
import { Button, ButtonLink, ErrorNote, Notice, Skeleton } from "@/components/ui";
import { cn } from "@/lib/cn";

export default function ActiveRidePage() {
  const params = useParams<{ routeId: string }>();
  const routeId = params.routeId;
  const { user } = useAuth();
  const { location, requestCoarse } = useLocation();
  const routeQuery = useQuery({
    queryKey: ["active-ride-route", routeId],
    queryFn: () => apiFetch<RouteDetail>(`/api/v1/routes/${routeId}`, { auth: false }),
    enabled: !!routeId,
  });
  const heritageStopsQuery = useQuery({
    queryKey: ["active-ride-heritage-stops", routeId],
    queryFn: () => apiFetch<HeritageRouteDetail>(`/api/v1/heritage/routes/${routeId}`, { auth: false }),
    enabled: !!routeId && routeQuery.data?.kind === "heritage",
  });
  const natureStopsQuery = useQuery({
    queryKey: ["active-ride-nature-stops", routeId],
    queryFn: () => apiFetch<NatureRouteDetail>(`/api/v1/nature/routes/${routeId}`, { auth: false }),
    enabled: !!routeId && routeQuery.data?.kind === "nature",
  });
  const [index, setIndex] = useState(0);
  const [arrived, setArrived] = useState(false);
  const [finished, setFinished] = useState(false);
  const [checking, setChecking] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [manualConfirm, setManualConfirm] = useState(false);

  const route = routeQuery.data;
  const stops = useMemo(() => route?.stops ?? [], [route]);
  const geometry = route?.geometry?.coordinates ?? [];
  const totalM = useMemo(() => routeLengthM(geometry), [geometry]);
  const stopFractions = useMemo(
    () =>
      stops.map((stop) =>
        stop.location && geometry.length
          ? projectFraction(geometry, stop.location.coordinates)
          : 0,
      ),
    [stops, geometry],
  );
  const nextStop = stops[index];
  const nextFraction = stopFractions[index] ?? 1;
  const previousFraction = index === 0 ? 0 : stopFractions[index - 1] ?? 0;
  const legDistance = Math.max(0, (nextFraction - previousFraction) * totalM);
  const remainingM = Math.max(0, (1 - nextFraction) * totalM);
  const kind = route ? ROUTE_KINDS[route.kind] : ROUTE_KINDS.general;
  const heritageStopId =
    heritageStopsQuery.data?.stops.find((stop) => stop.sequence === nextStop?.sequence)?.id ?? null;
  const natureStop = natureStopsQuery.data?.stops.find((stop) => stop.sequence === nextStop?.sequence) ?? null;

  const checkArrival = async () => {
    setChecking(true);
    setMessage(null);
    try {
      const position = await requestCoarse();
      if (!position) {
        setMessage("Location is unavailable or was denied. You can confirm arrival manually below.");
        setManualConfirm(true);
        return;
      }
      if (!nextStop?.location) {
        setArrived(true);
        return;
      }
      const distance = haversineM(
        position.lat,
        position.lng,
        nextStop.location.coordinates[1],
        nextStop.location.coordinates[0],
      );
      if (distance <= 100) {
        setArrived(true);
        setManualConfirm(false);
        setMessage(`You are about ${Math.round(distance)} m from the stop. Navigation paused.`);
      } else {
        setMessage(
          `You are about ${formatDistance(distance)} from the stop in a straight line. Ride on, or confirm arrival manually if the GPS is inaccurate.`,
        );
        setManualConfirm(true);
      }
    } finally {
      setChecking(false);
    }
  };

  if (routeQuery.isLoading) return <Skeleton className="h-72 w-full" />;
  if (routeQuery.isError || !route) {
    return (
      <div>
        <ErrorNote error={routeQuery.error} />
        <ButtonLink href="/" variant="secondary" size="sm" className="mt-3">
          <ArrowLeft size={14} aria-hidden /> Back home
        </ButtonLink>
      </div>
    );
  }

  if (finished) {
    return (
      <div className="mx-auto max-w-xl py-8">
        <p className="data-label">Ride complete</p>
        <h1 className="mt-2 text-[38px] font-bold leading-[0.95] tracking-[-0.04em]">{route.title}</h1>
        <p className="mt-3 text-[15px] leading-relaxed text-ink-soft">
          You have marked the final stop complete. Nothing is being tracked. Review the stops, sources or your ride
          notes after you have stopped in a safe place.
        </p>
        <div className="mt-5 flex flex-wrap gap-2">
          <ButtonLink href={`/routes/${route.id}`}>Review route and evidence</ButtonLink>
          <ButtonLink href="/" variant="secondary">Back home</ButtonLink>
        </div>
      </div>
    );
  }

  if (!nextStop) {
    return (
      <div className="mx-auto max-w-xl py-8">
        <h1 className="text-[34px] font-bold leading-[0.95] tracking-[-0.04em]">No stops on this route yet</h1>
        <p className="mt-3 text-[14px] text-muted">Use the route detail page to review the line and evidence.</p>
        <ButtonLink href={`/routes/${route.id}`} className="mt-4">Open route detail</ButtonLink>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-xl">
      <div className="flex items-center justify-between gap-2">
        <Link href={`/routes/${route.id}`} className="inline-flex min-h-[36px] items-center gap-1 text-[11.5px] text-muted hover:text-ink">
          <ArrowLeft size={13} aria-hidden /> Exit ride mode
        </Link>
        <span className="chip">
          <span className="h-[7px] w-[16px] rounded-[1px]" style={{ background: kind.colour }} aria-hidden />
          {kind.short}
        </span>
      </div>

      <div className="mt-4 border-y border-rule py-3">
        <div className="flex items-center justify-between gap-2 text-[11px] font-medium text-muted">
          <span>
            Stop {index + 1} of {stops.length}
          </span>
          <span>Navigation {arrived ? "paused" : "ready"}</span>
        </div>
        <div className="mt-2 h-[6px] w-full overflow-hidden rounded-[2px] bg-rule" aria-hidden>
          <div
            className="h-full rounded-[2px] transition-[width] duration-300"
            style={{ width: `${Math.max(2, Math.round(((index + (arrived ? 1 : 0)) / Math.max(1, stops.length)) * 100))}%`, background: kind.colour }}
          />
        </div>
      </div>

      {!arrived ? (
        <section className="pt-6">
          <h1 className="mt-2 text-[40px] font-bold leading-[0.94] tracking-[-0.045em] sm:text-[52px]">{nextStop.title}</h1>
          <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[15px] text-ink-soft">
            {legDistance < 30 ? (
              <span className="flex items-center gap-1.5">
                <Navigation size={16} className="text-muted" aria-hidden /> At the start of this leg
              </span>
            ) : (
              <>
                <span className="flex items-center gap-1.5">
                  <Navigation size={16} className="text-muted" aria-hidden /> On route · approx. {formatDistance(legDistance)} to go
                </span>
                <span className="text-muted">Ride time est. {Math.max(1, Math.round(legDistance / 1000 / 12 * 60))} min</span>
              </>
            )}
          </div>
          {nextStop.stopping_guidance ? (
            <p className="mt-3 max-w-[52ch] text-[12.5px] leading-relaxed text-muted">{nextStop.stopping_guidance}</p>
          ) : null}
          <div className="mt-6 border border-rule bg-surface p-4">
            <div className="flex items-start gap-2">
              <MapPin size={18} className="mt-0.5 flex-none" style={{ color: kind.colour }} aria-hidden />
              <div>
                <p className="text-[13px] font-semibold text-ink">Approaching the stop</p>
                <p className="mt-0.5 text-[12px] leading-relaxed text-muted">
                  Slow down, keep clear of the path, and stop before touching the screen. If you are not at the stop,
                  keep riding; you do not need to interact with the phone.
                </p>
              </div>
            </div>
            <div className="mt-4 grid gap-2">
              <Button className="min-h-[64px] text-[18px]" loading={checking} onClick={() => void checkArrival()}>
                <Check size={22} aria-hidden /> I have arrived
              </Button>
              {!location ? (
                <Button
                  variant="ghost"
                  className="min-h-[44px] text-[12px]"
                  onClick={async () => {
                    await requestCoarse();
                  }}
                >
                  <LocateFixed size={14} aria-hidden /> Check my location first
                </Button>
              ) : null}
            </div>
            {message ? <p className="mt-3 text-[12px] leading-relaxed text-ink-soft" role="status">{message}</p> : null}
            {manualConfirm ? (
              <div className="mt-3 border-t border-rule pt-2">
                <p className="text-[11px] leading-snug text-muted">GPS can be inaccurate near bridges and dense blocks. Confirm only if you are actually stopped at the designated place.</p>
                <Button
                  variant="secondary"
                  className="mt-2 min-h-[44px]"
                  onClick={() => {
                    setArrived(true);
                    setMessage("Arrival confirmed manually. Navigation paused.");
                  }}
                >
                  Confirm I am at this stop
                </Button>
              </div>
            ) : null}
          </div>
          <div className="mt-4 flex items-start gap-2 text-[11px] leading-snug text-muted">
            <ShieldQuestion size={13} className="mt-0.5 flex-none" aria-hidden />
            No turn-by-turn guidance is provided while moving. This screen is designed for review before departure and
            brief, stopped checks only.
          </div>
        </section>
      ) : (
        <section className="pt-6">
          <div className="flex items-center gap-2 text-[11px] font-semibold uppercase tracking-[0.09em] text-park">
            <CirclePause size={15} aria-hidden /> Navigation paused
          </div>
          <h1 className="mt-2 text-[40px] font-bold leading-[0.94] tracking-[-0.045em] sm:text-[50px]">You are at {nextStop.title}</h1>
          <p className="mt-3 max-w-[52ch] text-[14px] leading-relaxed text-ink-soft">
            {nextStop.stopping_guidance ??
              "Stop fully clear of the path and park the bicycle safely before using the phone. This is not a field-verified safe stopping place."}
          </p>
          <div className={cn("mt-6 border p-4", "border-rule bg-surface")}>
            <p className="text-[13px] font-semibold text-ink">Stop actions</p>
            <div className="mt-3 grid gap-2">
              {route.kind === "heritage" && heritageStopId ? (
                <ButtonLink href={`/heritage/stops/${heritageStopId}`} className="min-h-[56px] text-[16px]">
                  Open the story and sources <ArrowUpRight size={18} aria-hidden />
                </ButtonLink>
              ) : route.kind === "nature" && natureStop ? (
                <ButtonLink href={`/nature/${route.id}#stop-${natureStop.id}`} className="min-h-[56px] text-[16px]">
                  Record an observation <ArrowUpRight size={18} aria-hidden />
                </ButtonLink>
              ) : (
                <ButtonLink href={`/routes/${route.id}`} className="min-h-[56px] text-[16px]">
                  Review this stop and evidence <ArrowUpRight size={18} aria-hidden />
                </ButtonLink>
              )}
              <Button
                variant="secondary"
                className="min-h-[52px] text-[15px]"
                onClick={() => {
                  setArrived(false);
                  setManualConfirm(false);
                  setMessage(null);
                  if (index >= stops.length - 1) setFinished(true);
                  else setIndex((current) => current + 1);
                }}
              >
                <Play size={17} aria-hidden /> {index >= stops.length - 1 ? "Finish ride" : "Continue to next stop"}
              </Button>
            </div>
            <p className="mt-3 text-[10.5px] leading-snug text-muted">
              Do not operate the phone while moving. If you are not ready to continue, leave the screen on this paused
              card and ride on only when you have checked the path.
            </p>
          </div>
        </section>
      )}

      <div className="mt-8 flex flex-wrap items-center justify-between gap-2 border-t border-rule pt-3">
        <span className="text-[11px] text-muted">
          {route.distance_m ? `${formatDistance(route.distance_m)} route` : "Route distance unavailable"} · remaining to finish approx. {formatDistance(remainingM)}
        </span>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => setFinished(true)}
          className="text-[11px]"
        >
          <Square size={12} aria-hidden /> End ride
        </Button>
      </div>
      {!user ? (
        <Notice tone="info" className="mt-3">
          Ride mode works without an account. Sign in only if you need to unlock heritage audio or save an observation.
        </Notice>
      ) : null}
    </div>
  );
}
