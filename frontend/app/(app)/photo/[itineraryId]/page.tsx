"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowUpRight,
  Camera,
  CloudSun,
  Lock,
  MapPin,
  ShieldQuestion,
  Sun,
  Unlock,
} from "lucide-react";
import { apiFetch, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatDate, formatLocalDateTime, formatTime } from "@/lib/format";
import type { PhotoItinerary, SunConditions, WeatherPreview } from "@/lib/types";
import { MapView, type MapLine, type MapPoint } from "@/components/MapView";
import { SunTimeline } from "@/components/SunTimeline";
import { Button, ButtonLink, Checkbox, ErrorNote, Field, Notice, Skeleton, Textarea } from "@/components/ui";
import { cn } from "@/lib/cn";

export default function PhotoItineraryPage() {
  const params = useParams<{ itineraryId: string }>();
  const itineraryId = params.itineraryId;
  const { user, status } = useAuth();
  const queryClient = useQueryClient();
  const [permissionConfirmed, setPermissionConfirmed] = useState(false);
  const [permissionNotes, setPermissionNotes] = useState("");
  const itineraryQuery = useQuery({
    queryKey: ["photo-itinerary", itineraryId],
    queryFn: () => apiFetch<PhotoItinerary>(`/api/v1/photo/itineraries/${itineraryId}`),
    enabled: !!user && !!itineraryId,
  });
  const weatherQuery = useQuery({
    queryKey: ["photo-weather", itineraryId],
    queryFn: () => apiFetch<WeatherPreview & { disclaimer: string }>(`/api/v1/photo/itineraries/${itineraryId}/weather-preview`),
    enabled: !!user && !!itineraryId,
  });
  const itinerary = itineraryQuery.data;
  const publishMutation = useMutation({
    mutationFn: async () =>
      apiFetch<{ published_route: { id: string; title: string } }>(`/api/v1/photo/itineraries/${itineraryId}/publish`, {
        method: "POST",
        body: {
          photo_permission_confirmed: true,
          permission_notes: permissionNotes,
          title: itinerary?.title,
        },
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["photo-itinerary", itineraryId] });
      void queryClient.invalidateQueries({ queryKey: ["my-itineraries"] });
    },
  });
  const privacyMutation = useMutation({
    mutationFn: async (isPrivate: boolean) =>
      apiFetch<PhotoItinerary>(`/api/v1/photo/itineraries/${itineraryId}`, {
        method: "PATCH",
        body: { is_private: isPrivate },
      }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ["photo-itinerary", itineraryId] }),
  });

  const mapLines = useMemo<MapLine[]>(() => {
    if (!itinerary?.geometry) return [];
    return [{ id: itinerary.id, coords: itinerary.geometry.coordinates, colour: "#1d4e6b", weight: 4.5, title: itinerary.title }];
  }, [itinerary]);
  const mapPoints = useMemo<MapPoint[]>(() => {
    if (!itinerary) return [];
    return itinerary.stops
      .filter((stop) => stop.viewpoint?.location)
      .map((stop) => ({
        id: stop.viewpoint!.id,
        lat: stop.viewpoint!.location.coordinates[1],
        lng: stop.viewpoint!.location.coordinates[0],
        title: `${stop.sequence}. ${stop.viewpoint!.name}`,
        colour: "#1d4e6b",
        description: stop.photography_instruction ?? undefined,
      }));
  }, [itinerary]);
  const arrivals = useMemo(
    () =>
      (itinerary?.stops ?? []).map((stop) => ({
        time: stop.arrival_at,
        label: stop.viewpoint?.name ?? "Viewpoint",
        sequence: stop.sequence,
      })),
    [itinerary],
  );

  if (status === "loading") return <Skeleton className="h-72 w-full" />;
  if (!user) {
    return (
      <div className="max-w-2xl">
        <h1 className="page-title">Private photo itinerary</h1>
        <p className="mt-3 text-[14px] text-ink-soft">Sign in to view this itinerary. Photo itineraries are private to their owner.</p>
        <ButtonLink href="/login" className="mt-4">
          Sign in
        </ButtonLink>
      </div>
    );
  }
  if (itineraryQuery.isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-4 w-48" />
        <Skeleton className="h-12 w-2/3" />
        <Skeleton className="h-[340px] w-full" />
      </div>
    );
  }
  if (itineraryQuery.isError || !itinerary) {
    return (
      <div>
        <ErrorNote error={itineraryQuery.error} />
        <ButtonLink href="/photo" variant="secondary" size="sm" className="mt-3">
          <ArrowLeft size={14} aria-hidden /> Photo rides
        </ButtonLink>
      </div>
    );
  }
  const warnings = itinerary.arrival_estimates.summary?.warnings ?? [];
  const publishedHref = itinerary.published_route_id ? `/routes/${itinerary.published_route_id}` : null;

  return (
    <div>
      <Link href="/photo" className="mb-4 inline-flex items-center gap-1 text-[11.5px] text-muted hover:text-ink">
        <ArrowLeft size={13} aria-hidden /> Photo rides
      </Link>
      <div className="grid gap-6 pb-6 lg:grid-cols-[minmax(0,1fr)_330px]">
        <div className="min-w-0">
          <h1 className="page-title mt-2 max-w-[20ch]">{itinerary.title}</h1>
          <p className="mt-3 max-w-[70ch] text-[15px] leading-relaxed text-ink-soft">{itinerary.subject}</p>
          <div className="mt-3 flex flex-wrap items-center gap-1.5">
            <span className="chip chip-bay">Photo itinerary</span>
            <span className="chip chip-bay">
              <Sun size={12} aria-hidden /> {formatDate(itinerary.itinerary_date)} · {itinerary.start_time.slice(0, 5)}
            </span>
            <span className="chip">{itinerary.stop_count} viewpoints</span>
            <span className="chip">
              {itinerary.is_private ? <Lock size={11} aria-hidden /> : <Unlock size={11} aria-hidden />} {itinerary.is_private ? "Private" : "Published"}
            </span>
            <span className="chip">{itinerary.theme.replaceAll("-", " ")}</span>
          </div>
        </div>
        <aside className="border border-rule bg-surface p-4">
          <p className="flex items-center gap-2 text-[12.5px] font-semibold">
            <ShieldQuestion size={14} className="text-bay" aria-hidden /> Stop-first workflow
          </p>
          <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
            The riding instruction and photographing instruction are separate. Every stop starts with: clear the path,
            park the bicycle safely, do not trespass.
          </p>
          {publishedHref ? (
            <ButtonLink href={publishedHref} size="sm" variant="secondary" className="mt-2">
              Open published route <ArrowUpRight size={12} aria-hidden />
            </ButtonLink>
          ) : null}
        </aside>
      </div>

      {warnings.length ? (
        <Notice tone="warning" title="Daylight warning" className="mb-4">
          {warnings.join(" ")}
        </Notice>
      ) : null}

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_330px]">
        <div className="min-w-0 space-y-5">
          <div className="map-shell">
            <MapView
              lines={mapLines}
              points={mapPoints}
              className="h-[340px] w-full"
              fit
              ariaLabel={`Photo itinerary map for ${itinerary.title}`}
              showScale
            />
          </div>

          <div className="border border-rule bg-surface p-4">
            <SunTimeline conditions={itinerary.sun_conditions} arrivals={arrivals} />
          </div>

          <div>
            <div className="mb-2 flex items-end justify-between gap-2 border-t border-rule pt-3">
              <h2 className="section-title">The sequence</h2>
              <span className="text-[11px] text-muted">Arrival times are estimates</span>
            </div>
            <ol className="border-t border-rule">
              {itinerary.stops.map((stop) => (
                <li key={`${stop.sequence}-${stop.viewpoint?.id ?? "stop"}`} className="border-b border-rule py-4">
                  <div className="grid gap-3 sm:grid-cols-[auto_minmax(0,1fr)_auto] sm:items-start">
                    <span className="data-num grid h-8 w-8 place-items-center rounded-full border border-rule-strong bg-surface text-[11px] font-semibold">
                      {stop.sequence}
                    </span>
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <h3 className="text-[16px] font-semibold text-ink">{stop.viewpoint?.name ?? "Viewpoint"}</h3>
                        <span className="chip chip-bay">{stop.daylight_phase?.replaceAll("_", " ")}</span>
                        {stop.sun_altitude_deg != null ? (
                          <span className="chip">
                            Sun {stop.sun_altitude_deg.toFixed(0)}°{" "}
                            {stop.sun_azimuth_deg != null ? `· ${stop.sun_azimuth_deg.toFixed(0)}° azimuth` : ""}
                          </span>
                        ) : null}
                      </div>
                      <p className="mt-1 text-[12px] font-semibold text-ink-soft">
                        Arrive {formatTime(stop.arrival_at)} · stay {stop.dwell_minutes} min
                      </p>
                      <div className="mt-2 grid gap-2 sm:grid-cols-2">
                        <div className="border border-rule bg-panel/35 p-2.5">
                          <p className="text-[10px] font-semibold uppercase tracking-[0.07em] text-muted">Ride</p>
                          <p className="mt-0.5 text-[11.5px] leading-relaxed text-ink-soft">{stop.riding_instruction}</p>
                          {stop.viewpoint?.ride_line_point ? (
                            <p className="mt-1 text-[10px] text-muted">
                              Riding point {stop.viewpoint.ride_line_point.coordinates[1].toFixed(5)},{" "}
                              {stop.viewpoint.ride_line_point.coordinates[0].toFixed(5)}
                            </p>
                          ) : null}
                        </div>
                        <div className="border border-rule bg-surface p-2.5">
                          <p className="flex items-center gap-1 text-[10px] font-semibold uppercase tracking-[0.07em] text-muted">
                            <Camera size={10} aria-hidden /> Photograph
                          </p>
                          <p className="mt-0.5 text-[11.5px] leading-relaxed text-ink-soft">{stop.photography_instruction}</p>
                          {stop.viewpoint?.photography_permissions ? (
                            <p className="mt-1 text-[10px] leading-snug text-muted">Permission: {stop.viewpoint.photography_permissions}</p>
                          ) : null}
                        </div>
                      </div>
                      <p className="mt-2 flex items-start gap-1.5 border-t border-rule pt-2 text-[11px] leading-snug text-muted">
                        <ShieldQuestion size={12} className="mt-0.5 flex-none" aria-hidden />
                        {stop.safety_prompt}
                      </p>
                      {stop.viewpoint ? (
                        <div className="mt-1 flex flex-wrap gap-2 text-[10px] text-muted">
                          {stop.viewpoint.drone_notes ? <span>Drone: {stop.viewpoint.drone_notes}</span> : null}
                          {stop.viewpoint.tripod_notes ? <span>Tripod: {stop.viewpoint.tripod_notes}</span> : null}
                          {stop.viewpoint.private_property_notes ? <span>Trespass: {stop.viewpoint.private_property_notes}</span> : null}
                        </div>
                      ) : null}
                    </div>
                    <span className="text-[10.5px] text-muted">
                      {formatLocalDateTime(stop.arrival_at).split(",").slice(1).join(",").trim()}
                    </span>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </div>

        <aside className="space-y-4">
          <div className="border border-rule bg-surface p-4">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <Sun size={15} className="text-ochre" aria-hidden /> Sun summary
            </h2>
            <dl className="mt-2 space-y-1.5 text-[12px]">
              {[
                ["Sunrise", itinerary.sun_conditions?.sunrise],
                ["Sunset", itinerary.sun_conditions?.sunset],
                ["Golden hour evening", itinerary.sun_conditions?.golden_hour_evening?.start],
                ["Blue hour evening", itinerary.sun_conditions?.blue_hour_evening?.start],
              ].map(([label, value]) =>
                value ? (
                  <div key={label} className="flex items-center justify-between gap-2 border-b border-rule pb-1">
                    <dt className="text-muted">{label}</dt>
                    <dd className="data-num font-semibold text-ink">{formatTime(value)}</dd>
                  </div>
                ) : null,
              )}
              <div className="flex items-center justify-between gap-2">
                <dt className="text-muted">Moon</dt>
                <dd className="font-semibold text-ink">{itinerary.sun_conditions?.moon_phase_name?.replaceAll("_", " ") ?? "—"}</dd>
              </div>
            </dl>
            <p className="mt-2 text-[10.5px] leading-snug text-muted">
              Astronomical calculation, not local horizon or weather. Check the venue, forecast and access on the day.
            </p>
          </div>

          <div className="border border-rule bg-surface p-4">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <CloudSun size={15} className="text-ochre" aria-hidden /> Current 2-hour forecast
            </h2>
            {weatherQuery.isLoading ? <Skeleton className="mt-2 h-10 w-full" /> : weatherQuery.data?.available ? (
              <>
                <p className="mt-1 text-[12px] text-ink-soft">{weatherQuery.data.area} · {weatherQuery.data.forecast}</p>
                <p className="mt-1 text-[10.5px] leading-snug text-muted">{weatherQuery.data.disclaimer ?? "Forecast only; not an observation."}</p>
              </>
            ) : (
              <p className="mt-1 text-[11px] text-muted">{weatherQuery.data?.reason ?? "Forecast unavailable."}</p>
            )}
          </div>

          {!publishedHref ? (
            <form
              className="border border-rule bg-surface p-4"
              onSubmit={(event) => {
                event.preventDefault();
                publishMutation.mutate();
              }}
            >
              <h2 className="flex items-center gap-2 text-[14px] font-semibold">
                <Camera size={15} className="text-bay" aria-hidden /> Publish a curated route
              </h2>
              <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
                Publishing turns this private sequence into a public route card. It does not verify venue permission,
                tripod rules, drone rules or the rights to your photographs. The route remains reportable and can be
                hidden by a moderator.
              </p>
              <Checkbox
                className="mt-2"
                label="I have the necessary permissions for published imagery and locations"
                description="Including permission from identifiable people, private venues, and any drone/tripod rules."
                checked={permissionConfirmed}
                onChange={(event) => setPermissionConfirmed(event.target.checked)}
              />
              <Field label="Permission notes" htmlFor="permission-notes" className="mt-2" hint="Record what you checked, and where.">
                <Textarea
                  id="permission-notes"
                  value={permissionNotes}
                  onChange={(event) => setPermissionNotes(event.target.value)}
                  placeholder="e.g. Public outdoor areas; no drone used; no identifiable people in published frames; venue rules checked 5 Dec 2026."
                  maxLength={2000}
                />
              </Field>
              {publishMutation.isError ? (
                <p className="mt-2 text-[11.5px] font-medium text-danger" role="alert">{errorMessage(publishMutation.error)}</p>
              ) : null}
              <Button
                type="submit"
                size="sm"
                className="mt-2 w-full"
                loading={publishMutation.isPending}
                disabled={!permissionConfirmed || permissionNotes.trim().length < 5}
              >
                Publish route with permission confirmation
              </Button>
            </form>
          ) : (
            <div className="border border-rule bg-surface p-4">
              <p className="flex items-center gap-1.5 text-[12px] font-semibold text-park">
                <Unlock size={14} aria-hidden /> Published
              </p>
              <p className="mt-1 text-[11.5px] text-muted">This itinerary has a public route card. Editing this itinerary does not silently update the published version.</p>
              <ButtonLink href={`/routes/${itinerary.published_route_id}`} size="sm" variant="secondary" className="mt-2">
                Open published route
              </ButtonLink>
            </div>
          )}

          <div className="border border-rule bg-panel/45 p-4">
            <h2 className="flex items-center gap-2 text-[13px] font-semibold">
              {itinerary.is_private ? <Lock size={14} aria-hidden /> : <Unlock size={14} aria-hidden />} Itinerary privacy
            </h2>
            <p className="mt-1 text-[11.5px] leading-relaxed text-muted">
              {itinerary.is_private
                ? "Only you and moderators can see this itinerary. You can publish a separate curated route when permissions are confirmed."
                : "This itinerary is not private. Private drafts are safer while permissions are being checked."}
            </p>
            {!publishedHref ? (
              <Button
                size="sm"
                variant="secondary"
                className="mt-2"
                loading={privacyMutation.isPending}
                onClick={() => privacyMutation.mutate(!itinerary.is_private)}
              >
                Make {itinerary.is_private ? "shareable" : "private"}
              </Button>
            ) : null}
          </div>

          <div className="border border-rule bg-panel/35 p-3 text-[10.5px] leading-snug text-muted">
            <p className="flex items-start gap-1.5">
              <MapPin size={12} className="mt-0.5 flex-none" aria-hidden />
              Photography points are not published as precise personal locations; they are curated viewpoints.
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}
