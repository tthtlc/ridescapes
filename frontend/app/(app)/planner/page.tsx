"use client";

import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  ArrowRight,
  BookmarkPlus,
  Check,
  CloudSun,
  Compass,
  Crosshair,
  Lamp,
  Loader2,
  MapPin,
  Mountain,
  Route as RouteIcon,
  Search,
  ShieldQuestion,
} from "lucide-react";
import { apiFetch, ApiError, errorMessage } from "@/lib/api";
import { DEMO_PLANNER } from "@/lib/constants";
import { EVIDENCE, evidenceMeta, statusLabel } from "@/lib/evidence";
import { formatDistance, formatDurationRange, formatTime } from "@/lib/format";
import { useLocation } from "@/lib/location";
import type {
  ElevationResult,
  LightingEvidence,
  RouteAlternative,
  RoutePreviewResponse,
  RouteSection,
  SavedPlace,
  WeatherPreview,
} from "@/lib/types";
import { MapView, type MapLine, type MapPoint } from "@/components/MapView";
import { PreviewReviewDialog } from "@/components/PreviewReviewDialog";
import { ElevationChart } from "@/components/ElevationChart";
import { EvidenceBadge, EvidenceLegend } from "@/components/evidence";
import { SavePlaceForm, SavedPlaceSelect, useSavedPlaces } from "@/components/saved-places";
import { MetricPlate } from "@/components/routes";
import { Button, Checkbox, ErrorNote, Field, Input, Notice, Select, Skeleton } from "@/components/ui";
import { cn } from "@/lib/cn";

interface PlaceResult {
  name: string;
  address: string;
  lat: number;
  lng: number;
}

interface ReverseGeocodeResponse {
  available: boolean;
  result: {
    address?: string | null;
    road_name?: string | null;
    block?: string | null;
    postal_code?: string | null;
  } | null;
  reason?: string;
}

type Endpoint = { lat: number; lng: number; label: string };

const DEFAULT_START: Endpoint = { ...DEMO_PLANNER.start };
const DEFAULT_END: Endpoint = { ...DEMO_PLANNER.end };

function endpointFromParams(
  params: { get(key: string): string | null },
  prefix: "start" | "end",
): Endpoint | null {
  const rawLat = params.get(`${prefix}_lat`);
  const rawLng = params.get(`${prefix}_lng`);
  if (rawLat == null || rawLng == null) return null;
  const lat = Number(rawLat);
  const lng = Number(rawLng);
  if (
    !Number.isFinite(lat) ||
    !Number.isFinite(lng) ||
    lat < -90 ||
    lat > 90 ||
    lng < -180 ||
    lng > 180
  ) {
    return null;
  }
  const label = params.get(`${prefix}_label`)?.trim();
  return {
    lat,
    lng,
    label: label || `${prefix === "start" ? "Start" : "Destination"} point`,
  };
}

export default function PlannerPage() {
  return (
    <Suspense fallback={<Skeleton className="h-72 w-full" />}>
      <PlannerForm />
    </Suspense>
  );
}

function PlannerForm() {
  const { location, requestCoarse } = useLocation();
  const searchParams = useSearchParams();
  const savedQuery = useSavedPlaces();
  const savedPlaces = savedQuery.data?.items ?? [];
  const [start, setStart] = useState<Endpoint>(DEFAULT_START);
  const [end, setEnd] = useState<Endpoint>(DEFAULT_END);
  const [saveTarget, setSaveTarget] = useState<"start" | "end" | null>(null);
  const [pickTarget, setPickTarget] = useState<"start" | "end" | null>(null);
  const reverseRequests = useRef({ start: 0, end: 0 });
  const deepLinkApplied = useRef(false);
  useEffect(() => {
    if (deepLinkApplied.current) return;
    const nextStart = endpointFromParams(searchParams, "start");
    const nextEnd = endpointFromParams(searchParams, "end");
    if (nextStart) setStart(nextStart);
    if (nextEnd) setEnd(nextEnd);
    if (nextStart || nextEnd) deepLinkApplied.current = true;
  }, [searchParams]);
  const saveEndpoint = saveTarget ? (saveTarget === "start" ? start : end) : null;
  const [loop, setLoop] = useState(false);
  const [loopKm, setLoopKm] = useState(10);
  const [pace, setPace] = useState("conversational");
  const [avoidSteep, setAvoidSteep] = useState(false);
  const [maxGradient, setMaxGradient] = useState(6);
  const [avoidUnverified, setAvoidUnverified] = useState(false);
  const [accessNeeds, setAccessNeeds] = useState("");
  const [selectedAlt, setSelectedAlt] = useState(0);
  const [reviewSection, setReviewSection] = useState<RouteSection | null>(null);
  const [reviewSuccess, setReviewSuccess] = useState<string | null>(null);

  const preview = useMutation({
    mutationFn: async () => {
      const body = {
        start: { lat: start.lat, lng: start.lng },
        ...(loop ? { is_loop: true, loop_distance_km: loopKm } : { end: { lat: end.lat, lng: end.lng } }),
        preferences: {
          pace,
          avoid_steep_climbs: avoidSteep,
          max_gradient_pct: maxGradient,
          avoid_unverified_connectors: avoidUnverified,
          accessibility_needs: accessNeeds
            .split(",")
            .map((item) => item.trim())
            .filter(Boolean),
          prefer_quiet_paths: true,
        },
      };
      return apiFetch<RoutePreviewResponse>("/api/v1/routes/preview", { method: "POST", body, auth: false });
    },
    onSuccess: () => setSelectedAlt(0),
  });

  // A failed preview must not stick while the user edits the request. Track the
  // request signature so the error clears only when an input actually changes
  // (not the moment the error itself arrives).
  const requestSignature = JSON.stringify({
    start,
    end,
    loop,
    loopKm,
    pace,
    avoidSteep,
    maxGradient,
    avoidUnverified,
    accessNeeds,
  });
  const lastRequestSignature = useRef(requestSignature);
  useEffect(() => {
    if (lastRequestSignature.current === requestSignature) return;
    lastRequestSignature.current = requestSignature;
    if (preview.isError) preview.reset();
  }, [requestSignature, preview.isError, preview.reset]);

  const handleMapClick = (lat: number, lng: number) => {
    if (!pickTarget) return;
    const target = pickTarget;
    setPickTarget(null);
    preview.reset();
    setSelectedAlt(0);
    // The clicked coordinate is the source of truth; the OneMap label is only
    // address context and never blocks manual selection.
    const fallback: Endpoint = {
      lat,
      lng,
      label: `Map point · ${lat.toFixed(5)}, ${lng.toFixed(5)}`,
    };
    if (target === "start") setStart(fallback);
    else setEnd(fallback);
    const requestId = ++reverseRequests.current[target];
    void apiFetch<ReverseGeocodeResponse>(
      `/api/v1/geocode/reverse?lat=${lat}&lng=${lng}`,
      { auth: false },
    )
      .then((data) => {
        if (reverseRequests.current[target] !== requestId) return;
        const label = data.result?.address ?? data.result?.road_name;
        if (!label) return;
        const labelled: Endpoint = { lat, lng, label: String(label) };
        if (target === "start") {
          setStart((current) =>
            current.lat === lat && current.lng === lng ? labelled : current,
          );
        } else {
          setEnd((current) =>
            current.lat === lat && current.lng === lng ? labelled : current,
          );
        }
      })
      .catch(() => {
        // Reverse geocoding is optional context; the chosen point stays usable.
      });
  };

  const alternative = preview.data?.alternatives[selectedAlt] ?? null;
  const mapLines = useMemo<MapLine[]>(() => {
    if (!alternative) return [];
    return alternative.sections.map((section, index) => ({
      id: `${section.sequence}-${index}`,
      coords: section.geometry?.coordinates ?? alternative.geometry.coordinates,
      colour: evidenceMeta(section.source_category).mapColour,
      weight: 5,
      dashArray: section.source_category === "product_estimate" ? "7 5" : undefined,
      title: `${section.sequence}. ${section.name}`,
      popup: `${evidenceMeta(section.source_category).label} · ${statusLabel(section.evidence_status)}${section.notes ? ` — ${section.notes}` : ""}`,
    }));
  }, [alternative]);

  const endpointPoints = useMemo<MapPoint[]>(
    () => [
      { id: "start", lat: start.lat, lng: start.lng, title: `Start · ${start.label}`, colour: "var(--ink)" },
      ...(loop
        ? []
        : [
            {
              id: "end",
              lat: end.lat,
              lng: end.lng,
              title: `Destination · ${end.label}`,
              colour: "var(--bay)",
            },
          ]),
    ],
    [start.lat, start.lng, start.label, end.lat, end.lng, end.label, loop],
  );

  const primaryReviewSection = useMemo<RouteSection | null>(() => {
    if (!alternative) return null;
    return (
      alternative.sections.find((section) => section.section_kind === "unverified_connector") ??
      alternative.sections.find((section) => section.source_category === "product_estimate") ??
      alternative.sections[0] ??
      null
    );
  }, [alternative]);

  const unverifiedLinkCount = alternative
    ? (alternative.unverified_sections?.length ?? alternative.unverified_connector_count)
    : 0;

  const signInHref = useMemo(() => {
    const params = new URLSearchParams({
      start_lat: String(start.lat),
      start_lng: String(start.lng),
      start_label: start.label,
    });
    if (!loop) {
      params.set("end_lat", String(end.lat));
      params.set("end_lng", String(end.lng));
      params.set("end_label", end.label);
    }
    return `/login?next=${encodeURIComponent(`/planner?${params.toString()}`)}`;
  }, [start, end, loop]);

  const openReview = (section: RouteSection) => {
    setReviewSuccess(null);
    setReviewSection(section);
  };

  return (
    <div>
      <div className="pb-5">
        <h1 className="page-title">Route planner</h1>
        <p className="mt-2 max-w-[70ch] text-[14px] leading-relaxed text-ink-soft">
          Assemble a line from mapped cycling-path geometry and explicitly-labelled connectors. When the mapped
          network cannot connect two points, RideScapes labels a general road-router fallback instead of presenting it
          as an official cycling route.
        </p>
      </div>
      <div className="grid gap-5 lg:grid-cols-[360px_minmax(0,1fr)]">
        <aside className="min-w-0">
          <form
            className="border border-rule bg-surface p-4"
            onSubmit={(event) => {
              event.preventDefault();
              preview.mutate();
            }}
          >
            <h2 className="text-[15px] font-semibold text-ink">Plan the riding line</h2>
            <div className="mt-3 space-y-3">
              <EndpointField
                label="Start"
                value={start}
                onChange={setStart}
                savedPlaces={savedPlaces}
                onSave={() => setSaveTarget("start")}
                onPick={() => setPickTarget(pickTarget === "start" ? null : "start")}
                picking={pickTarget === "start"}
                onUseLocation={async () => {
                  const next = await requestCoarse();
                  if (next) setStart({ lat: next.lat, lng: next.lng, label: "My approximate area" });
                }}
              />
              {!loop ? (
                <EndpointField
                  label="Destination"
                  value={end}
                  onChange={setEnd}
                  savedPlaces={savedPlaces}
                  onSave={() => setSaveTarget("end")}
                  onPick={() => setPickTarget(pickTarget === "end" ? null : "end")}
                  picking={pickTarget === "end"}
                />
              ) : (
                <Field label="Loop distance" hint="A loop is assembled from mapped geometry around the start; it is not a guarantee of a circular path." htmlFor="loop-km">
                  <div className="flex items-center gap-2">
                    <Input
                      id="loop-km"
                      type="number"
                      min={3}
                      max={80}
                      value={loopKm}
                      onChange={(event) => setLoopKm(Number(event.target.value))}
                    />
                    <span className="text-[12px] text-muted">km</span>
                  </div>
                </Field>
              )}
              <Checkbox
                label="Make it a loop"
                description="RideScapes will try to find a different return path; it labels any out-and-back honestly."
                checked={loop}
                onChange={(event) => setLoop(event.target.checked)}
              />
              <div className="grid grid-cols-2 gap-2">
                <Field label="Pace preference" htmlFor="pace">
                  <Select id="pace" value={pace} onChange={(event) => setPace(event.target.value)}>
                    <option value="relaxed">Relaxed</option>
                    <option value="conversational">Conversational</option>
                    <option value="steady">Steady</option>
                  </Select>
                </Field>
                <Field label="Max gradient %" htmlFor="gradient" hint="Applied when a local DEM is configured.">
                  <Input
                    id="gradient"
                    type="number"
                    min={1}
                    max={25}
                    value={maxGradient}
                    onChange={(event) => setMaxGradient(Number(event.target.value))}
                  />
                </Field>
              </div>
              <Checkbox
                label="Avoid steep climbs"
                description="Only applied when a local DEM is available; otherwise the response tells you it was not applied."
                checked={avoidSteep}
                onChange={(event) => setAvoidSteep(event.target.checked)}
              />
              <Checkbox
                label="Avoid unverified connectors"
                description="Heavily penalises inferred links. They may still be unavoidable; read the evidence panel."
                checked={avoidUnverified}
                onChange={(event) => setAvoidUnverified(event.target.checked)}
              />
              <Field label="Accessibility needs" htmlFor="access" hint="Separate with commas. These are planning notes, not a claim that a route is accessible.">
                <Input
                  id="access"
                  value={accessNeeds}
                  onChange={(event) => setAccessNeeds(event.target.value)}
                  placeholder="e.g. cargo bike, trike, needs frequent rest"
                />
              </Field>
            </div>
            <div className="mt-4 border-t border-rule pt-3">
              <Button type="submit" className="w-full" loading={preview.isPending}>
                <RouteIcon size={16} aria-hidden />
                Build alternatives
              </Button>
              <button
                type="button"
                className="mt-2 w-full text-left text-[11.5px] leading-snug text-muted underline decoration-rule-strong underline-offset-2 hover:text-ink"
                onClick={() => {
                  setStart(DEFAULT_START);
                  setEnd(DEFAULT_END);
                  setLoop(false);
                  setAvoidSteep(false);
                  setAvoidUnverified(false);
                  setAccessNeeds("");
                }}
              >
                Use the demo mapped-network pair (Marina Bay → Outram)
              </button>
            </div>
          </form>
          {saveTarget && saveEndpoint ? (
            <div className="mt-3">
              <SavePlaceForm
                key={`${saveTarget}-${saveEndpoint.lat}-${saveEndpoint.lng}-${saveEndpoint.label}`}
                lat={saveEndpoint.lat}
                lng={saveEndpoint.lng}
                defaultName={saveEndpoint.label}
                onSaved={(place) => {
                  const next = { lat: place.lat, lng: place.lng, label: place.name };
                  if (saveTarget === "start") setStart(next);
                  else setEnd(next);
                  setSaveTarget(null);
                }}
                onCancel={() => setSaveTarget(null)}
              />
            </div>
          ) : null}
          <div className="mt-3 border border-rule bg-panel/40 p-3">
            <p className="text-[12px] font-semibold text-ink">What this planner will not do</p>
            <ul className="mt-1.5 space-y-1 text-[11.5px] leading-snug text-muted">
              <li>Present a road-router fallback as official mapped cycling data.</li>
              <li>Guarantee that a fallback line follows a cycling-suitable road.</li>
              <li>Call any line safe, accessible or lit.</li>
              <li>Use a crossing count the source does not publish.</li>
            </ul>
            <div className="mt-2 border-t border-rule pt-2">
              <EvidenceLegend compact />
            </div>
          </div>
        </aside>

        <div className="min-w-0">
          {pickTarget ? (
            <Notice tone="info" className="mb-3">
              <span className="flex flex-wrap items-center gap-2">
                <span>
                  Click the map to set the {pickTarget === "start" ? "start point" : "destination"}. The
                  coordinates stay editable in the panel.
                </span>
                <button
                  type="button"
                  className="font-semibold underline underline-offset-2"
                  onClick={() => setPickTarget(null)}
                >
                  Cancel
                </button>
              </span>
            </Notice>
          ) : null}
          {preview.isError ? (
            <div>
              <ErrorNote error={preview.error} />
              {preview.error instanceof ApiError && preview.error.code === "no_route_found" ? (
                <Notice tone="warning" className="mt-3" title="No connected mapped route">
                  Try the demo pair, move the points closer to the mapped network, or use a curated route. RideScapes
                  will not invent a connection across unmapped roads.
                </Notice>
              ) : null}
            </div>
          ) : null}
          {preview.isPending ? (
            <div className="space-y-3">
              <Skeleton className="h-[360px] w-full" />
              <Skeleton className="h-24 w-full" />
              <Skeleton className="h-48 w-full" />
            </div>
          ) : null}
          {!preview.isPending && !alternative ? (
            <div>
              <MapView
                points={endpointPoints}
                className="h-[390px] w-full"
                fit
                onMapClick={handleMapClick}
                ariaLabel="Start and destination points; click the map to place the selected point, then build alternatives"
                showScale
              />
              <div className="mt-3 grid-field flex items-start gap-3 border border-dashed border-rule-strong p-4">
                <Compass size={24} className="mt-0.5 flex-none text-muted" aria-hidden />
                <div>
                  <h2 className="text-[16px] font-semibold text-ink">Set two points, then build a line</h2>
                  <p className="mt-1 max-w-[60ch] text-[12.5px] leading-relaxed text-muted">
                    Search a place, type coordinates, or choose{" "}
                    <span className="font-semibold text-ink-soft">pick on map</span> and click the map to
                    place the start or destination. The planner works from the active LTA cycling-path dataset.
                    Every returned line carries its evidence sections, unverified connectors, terrain confidence
                    and mapped-lamp proximity. If the mapped network cannot connect the points, the result is
                    labelled as a general road-router fallback.
                  </p>
                </div>
              </div>
            </div>
          ) : null}
          {alternative ? (
            <div className="space-y-4">
              {preview.data && preview.data.alternatives.length > 1 ? (
                <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Route alternatives">
                  {preview.data.alternatives.map((alt, index) => (
                    <button
                      key={alt.variant}
                      type="button"
                      className={cn(
                        "min-h-[36px] rounded-[2px] border px-3 text-[12px] font-semibold",
                        index === selectedAlt
                          ? "border-ink bg-ink text-surface"
                          : "border-rule bg-surface text-ink-soft hover:border-ink-soft",
                      )}
                      aria-pressed={index === selectedAlt}
                      onClick={() => setSelectedAlt(index)}
                    >
                      {alt.variant === "most_mapped" ? "Most mapped" : alt.variant === "most_direct" ? "Most direct" : alt.variant}
                      <span className="ml-2 font-normal opacity-75">{formatDistance(alt.distance_m)}</span>
                    </button>
                  ))}
                </div>
              ) : null}
              {alternative.fallback_used ? (
                <Notice tone="warning" title="General road-router fallback — not an official cycling route">
                  No connected route exists in the LTA mapped cycling-path network. This line was built by{" "}
                  {alternative.router ?? "a general road router"} over OpenStreetMap. It may use roads or paths
                  unsuitable for cycling; check signs and conditions before riding.
                  {alternative.attribution ? (
                    <span className="mt-1 block text-[11px] text-muted">{alternative.attribution}</span>
                  ) : null}
                </Notice>
              ) : null}
              <div className="relative">
                <MapView
                  lines={mapLines}
                  points={endpointPoints}
                  className="h-[390px] w-full"
                  fit
                  onMapClick={handleMapClick}
                  ariaLabel="Route preview map with evidence sections; click to reposition the selected start or destination"
                  showScale
                />
                <div className="pointer-events-none absolute left-2 top-2 max-w-[260px] bg-surface/95 p-2 text-[10.5px] leading-snug text-muted shadow-sm">
                  Solid: mapped geometry. Dashed: inferred or estimated link. Hover a line for its evidence category.
                </div>
              </div>
              <div className="border border-rule bg-surface">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-rule p-4">
                  <div>
                    <p className="flex items-center gap-2 text-[12px] font-semibold text-ink">
                      <ArrowRight size={14} aria-hidden />
                      {start.label} → {loop ? `Loop around ${start.label}` : end.label}
                    </p>
                    <h2 className="mt-1 text-[24px] font-semibold tracking-[-0.03em] text-ink">
                      {alternative.variant === "loop"
                        ? "Loop alternative"
                        : alternative.variant === "road_fallback"
                          ? "General road-router fallback"
                          : alternative.variant === "most_mapped"
                            ? "Most mapped alternative"
                            : "Most direct alternative"}
                    </h2>
                    <p className="mt-1 max-w-[72ch] text-[12.5px] leading-relaxed text-muted">
                      {alternative.evidence_summary}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {alternative.fallback_used ? (
                      <>
                        <EvidenceBadge
                          category="product_estimate"
                          status="unverified"
                          compact
                          statusAction={primaryReviewSection ? () => openReview(primaryReviewSection) : undefined}
                        />
                        <span className="chip chip-ochre">Road-router fallback · not official</span>
                      </>
                    ) : (
                      <>
                        <EvidenceBadge
                          category="official_mapped"
                          status="unverified"
                          compact
                          statusAction={primaryReviewSection ? () => openReview(primaryReviewSection) : undefined}
                        />
                        {unverifiedLinkCount ? (
                          <a
                            href="#route-sections"
                            className="chip chip-ochre underline decoration-dotted underline-offset-2 hover:border-ink-soft"
                            title="Jump to the unverified sections below"
                          >
                            {unverifiedLinkCount} unverified link{unverifiedLinkCount === 1 ? "" : "s"} ↓
                          </a>
                        ) : (
                          <span className="chip chip-park">
                            <Check size={11} aria-hidden /> No inferred links in this alternative
                          </span>
                        )}
                      </>
                    )}
                  </div>
                </div>
                {reviewSuccess ? (
                  <div className="border-b border-rule p-4">
                    <Notice tone="success" title="Review submitted">
                      Thanks — your review of “{reviewSuccess}” was recorded. Moderators will use it to prioritise checks.
                    </Notice>
                  </div>
                ) : null}
                <MetricPlate
                  items={[
                    { label: "Distance", value: formatDistance(alternative.distance_m) },
                    {
                      label: "Planning time",
                      value: formatDurationRange(alternative.duration_min_low, alternative.duration_min_high),
                      note: "Wide range; stops add time",
                    },
                    {
                      label: "Mapped coverage",
                      value:
                        alternative.mapped_cycling_path_coverage_pct == null
                          ? "Unknown"
                          : `${alternative.mapped_cycling_path_coverage_pct.toFixed(1)}%`,
                      note: "Official line presence only",
                    },
                    {
                      label: "Ascent",
                      value: alternative.elevation.available ? `${alternative.elevation.ascent_m ?? "—"} m` : "Unavailable",
                      note: alternative.elevation.available ? "DEM surface estimate" : "No profile fabricated",
                    },
                  ]}
                />
                <div className="p-4">
                  <div className="grid gap-4">
                    <div>
                      <h3 className="mb-2 flex items-center gap-2 text-[13px] font-semibold text-ink">
                        <Mountain size={14} className="text-park" aria-hidden /> Terrain
                      </h3>
                      <ElevationChart result={alternative.elevation} />
                    </div>
                    <div className="grid gap-4 md:grid-cols-2">
                      <div>
                        <h3 className="mb-2 flex items-center gap-2 text-[13px] font-semibold text-ink">
                          <Lamp size={14} className="text-ochre" aria-hidden /> Mapped-lamp proximity
                        </h3>
                        <LightingPanel lighting={alternative.lighting_evidence} />
                      </div>
                      <div>
                        <h3 className="mb-2 flex items-center gap-2 text-[13px] font-semibold text-ink">
                          <CloudSun size={14} className="text-ochre" aria-hidden /> Forecast
                        </h3>
                        <WeatherPanel weather={alternative.weather_preview} />
                      </div>
                    </div>
                  </div>
                  <div className="mt-5 scroll-mt-24" id="route-sections">
                    <h3 className="mb-2 text-[13px] font-semibold text-ink">Sections and evidence</h3>
                    <ol className="border-t border-rule">
                      {alternative.sections.map((section) => (
                        <li
                          key={section.sequence}
                          className={cn(
                            "grid grid-cols-[auto_minmax(0,1fr)] gap-3 border-b border-rule py-2.5 last:border-b-0",
                            (section.section_kind === "unverified_connector" ||
                              section.section_kind === "access_link") &&
                              "bg-panel/40",
                          )}
                        >
                          <span className="data-num mt-0.5 text-[11px] font-semibold text-muted">{section.sequence}</span>
                          <span className="min-w-0">
                            <span className="flex flex-wrap items-center gap-2">
                              <span className="text-[13px] font-semibold text-ink">{section.name}</span>
                              <EvidenceBadge
                                category={section.source_category}
                                status={section.evidence_status}
                                compact
                                statusAction={
                                  section.evidence_status === "unverified" ? () => openReview(section) : undefined
                                }
                              />
                              <span className="text-[11px] text-muted">{formatDistance(section.distance_m)}</span>
                            </span>
                            {section.notes ? <span className="mt-1 block text-[11.5px] leading-relaxed text-muted">{section.notes}</span> : null}
                          </span>
                        </li>
                      ))}
                    </ol>
                  </div>
                  <div className="mt-4 flex flex-wrap items-center gap-2">
                    <Link href={`/planner`} className="btn btn-secondary min-h-[38px] px-3 py-1.5 text-[12px]" onClick={(event) => event.preventDefault()}>
                      <ShieldQuestion size={14} aria-hidden /> Evidence above is the review
                    </Link>
                    <span className="text-[11px] text-muted">
                      Route lines are product estimates assembled from mapped segments; no field review is implied.
                    </span>
                  </div>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="border border-rule bg-surface p-3">
                  <h3 className="text-[12px] font-semibold text-ink">Preference status</h3>
                  {preview.data?.preference_status?.length ? (
                    <ul className="mt-1.5 space-y-1.5 text-[12px] leading-snug">
                      {preview.data.preference_status.map((item) => (
                        <li key={item.preference} className="flex gap-2">
                          <span className={item.applied ? "font-semibold text-park" : "font-semibold text-warning"}>
                            {item.applied ? "Applied" : "Not applied"}
                          </span>
                          <span className="text-muted">{item.reason}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-1 text-[12px] text-muted">No extra preference was requested.</p>
                  )}
                </div>
                <div className="border border-rule bg-surface p-3">
                  <h3 className="text-[12px] font-semibold text-ink">Uncertainty</h3>
                  <ul className="mt-1.5 space-y-1 text-[12px] leading-snug text-muted">
                    {Object.entries(alternative.uncertainty).map(([key, value]) => (
                      <li key={key}>
                        <span className="font-semibold capitalize text-ink-soft">{key}</span>: {value}
                      </li>
                    ))}
                  </ul>
                  <details className="mt-2 border-t border-rule pt-1.5 text-[11.5px] text-muted">
                    <summary className="cursor-pointer font-semibold text-ink-soft">Method and data versions</summary>
                    <p className="mt-1 leading-relaxed">{preview.data?.methodology}</p>
                    <ul className="mt-1 list-disc pl-4">
                      {preview.data?.data_versions?.map((version, index) => (
                        <li key={index}>
                          {String(version.dataset ?? "Dataset")} · {String(version.version_label ?? "version unknown")}
                        </li>
                      ))}
                    </ul>
                    <ul className="mt-1 list-disc pl-4">
                      {preview.data?.limitations?.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </details>
                </div>
              </div>
            </div>
          ) : null}
        </div>
      </div>
      <PreviewReviewDialog
        open={reviewSection !== null}
        section={reviewSection}
        start={{ lat: start.lat, lng: start.lng }}
        end={{ lat: end.lat, lng: end.lng }}
        signInHref={signInHref}
        onClose={() => setReviewSection(null)}
        onSubmitted={(section) => setReviewSuccess(section.name)}
      />
    </div>
  );
}

function EndpointField({
  label,
  value,
  onChange,
  onUseLocation,
  savedPlaces = [],
  onSave,
  onPick,
  picking = false,
}: {
  label: string;
  value: Endpoint;
  onChange: (value: Endpoint) => void;
  onUseLocation?: () => void;
  savedPlaces?: SavedPlace[];
  onSave?: () => void;
  onPick?: () => void;
  picking?: boolean;
}) {
  const [query, setQuery] = useState("");
  const [term, setTerm] = useState("");
  const [open, setOpen] = useState(false);
  const results = useQuery({
    queryKey: ["planner-geocode", term],
    queryFn: () =>
      apiFetch<{ available: boolean; results: PlaceResult[]; reason?: string }>(
        `/api/v1/geocode/search?q=${encodeURIComponent(term)}&limit=5`,
        { auth: false },
      ),
    enabled: term.length >= 2,
    staleTime: 10 * 60_000,
  });
  return (
    <div className="border border-rule bg-ground/40 p-2.5">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-semibold uppercase tracking-[0.06em] text-muted">{label}</span>
        <div className="flex flex-wrap items-center justify-end gap-2">
          {onPick ? (
            <button
              type="button"
              className={cn(
                "flex items-center gap-1 text-[10.5px] font-semibold hover:text-ink",
                picking ? "text-ink underline decoration-ink underline-offset-2" : "text-ink-soft",
              )}
              onClick={onPick}
              aria-pressed={picking}
            >
              <MapPin size={11} aria-hidden /> {picking ? "click map" : "pick on map"}
            </button>
          ) : null}
          {onSave ? (
            <button
              type="button"
              className="flex items-center gap-1 text-[10.5px] font-semibold text-ink-soft hover:text-ink"
              onClick={onSave}
            >
              <BookmarkPlus size={11} aria-hidden /> save
            </button>
          ) : null}
          {onUseLocation ? (
            <button type="button" className="flex items-center gap-1 text-[10.5px] font-semibold text-ink-soft hover:text-ink" onClick={onUseLocation}>
              <Crosshair size={11} aria-hidden /> use my area
            </button>
          ) : null}
        </div>
      </div>
      <p className="mt-0.5 truncate text-[13px] font-semibold text-ink">{value.label}</p>
      <p className="data-num mt-0.5 text-[10.5px] text-muted">
        {value.lat.toFixed(5)}, {value.lng.toFixed(5)}
      </p>
      {savedPlaces.length ? (
        <div className="mt-1.5">
          <SavedPlaceSelect
            places={savedPlaces}
            label={label}
            onSelect={(place) => onChange({ lat: place.lat, lng: place.lng, label: place.name })}
          />
        </div>
      ) : null}
      <div className="mt-1.5 flex gap-1.5">
        <Input
          aria-label={`Search ${label.toLowerCase()} place`}
          placeholder="Search OneMap or enter coordinates"
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          className="min-h-[34px] px-2 py-1 text-[12px]"
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              setTerm(query.trim());
              setOpen(true);
            }
          }}
        />
        <Button
          type="button"
          size="sm"
          variant="secondary"
          aria-label={`Search ${label.toLowerCase()}`}
          onClick={() => {
            setTerm(query.trim());
            setOpen(true);
          }}
        >
          <Search size={13} aria-hidden />
        </Button>
      </div>
      {open && term ? (
        <div className="mt-1 border-t border-rule pt-1">
          {results.isLoading ? <p className="text-[11px] text-muted">Searching…</p> : null}
          {results.data?.available === false ? <p className="text-[10.5px] text-muted">{results.data.reason}</p> : null}
          {results.data?.results?.map((result) => (
            <button
              key={`${result.lat}-${result.lng}-${result.name}`}
              type="button"
              className="block w-full border-t border-rule py-1.5 text-left first:border-t-0"
              onClick={() => {
                onChange({ lat: result.lat, lng: result.lng, label: result.name });
                setQuery("");
                setTerm("");
                setOpen(false);
              }}
            >
              <span className="block text-[11.5px] font-semibold text-ink">{result.name}</span>
              <span className="block text-[10.5px] text-muted">{result.address}</span>
            </button>
          ))}
          {results.data?.available && !results.data.results.length ? (
            <p className="text-[10.5px] text-muted">No place found. Try another spelling or use the demo pair.</p>
          ) : null}
        </div>
      ) : null}
      <div className="mt-1.5 grid grid-cols-2 gap-1.5">
        <Input
          aria-label={`${label} latitude`}
          type="number"
          step="0.00001"
          value={value.lat}
          onChange={(event) => onChange({ ...value, lat: Number(event.target.value), label: "Custom point" })}
          className="min-h-[32px] px-1.5 py-0.5 text-[11px]"
        />
        <Input
          aria-label={`${label} longitude`}
          type="number"
          step="0.00001"
          value={value.lng}
          onChange={(event) => onChange({ ...value, lng: Number(event.target.value), label: "Custom point" })}
          className="min-h-[32px] px-1.5 py-0.5 text-[11px]"
        />
      </div>
    </div>
  );
}

function LightingPanel({ lighting }: { lighting: LightingEvidence }) {
  return (
    <div>
      <p className="text-[11.5px] leading-snug text-muted">
        Mapped-lamp proximity coverage, at 10 / 20 / 30 m. This is not lighting coverage and does not prove a lamp works
        or a path is lit.
      </p>
      {lighting.sources?.map((source) => (
        <div key={source.source} className="mt-2 border-t border-rule pt-1.5">
          <p className="flex items-center justify-between gap-2 text-[11.5px] font-semibold text-ink">
            <span>{source.label}</span>
            <span className="font-normal text-muted">{source.available ? `${source.mapped_lamps_within_30m ?? 0} mapped within 30 m` : "unavailable"}</span>
          </p>
          {source.mapped_lamp_proximity_coverage?.length ? (
            <div className="mt-1 space-y-1">
              {source.mapped_lamp_proximity_coverage.map((item) => (
                <div key={item.radius_m} className="grid grid-cols-[28px_minmax(0,1fr)_38px] items-center gap-2 text-[10.5px] text-muted">
                  <span className="data-num">{item.radius_m}m</span>
                  <span className="h-[5px] overflow-hidden rounded-[1px] bg-rule">
                    <span className="block h-full rounded-[1px]" style={{ width: `${Math.min(100, item.percentage)}%`, background: "var(--ochre)" }} />
                  </span>
                  <span className="data-num text-right font-semibold text-ink-soft">{item.percentage}%</span>
                </div>
              ))}
            </div>
          ) : (
            <p className="mt-0.5 text-[10.5px] leading-snug text-muted">{source.reason ?? "No mapped lamp proximity data."}</p>
          )}
        </div>
      ))}
      <p className="mt-2 text-[10px] leading-snug text-muted">{lighting.disclaimer}</p>
    </div>
  );
}

function WeatherPanel({ weather }: { weather: WeatherPreview }) {
  return (
    <div className="border-t border-rule pt-2">
      <p className="flex items-center gap-1.5 text-[12px] font-semibold text-ink">
        <CloudSun size={13} className="text-ochre" aria-hidden /> Forecast
      </p>
      {weather.available ? (
        <>
          <p className="mt-0.5 text-[12px] text-ink-soft">
            {weather.area} · {weather.forecast} · until {weather.valid_period?.end ? formatTime(weather.valid_period.end) : "—"}
          </p>
          <p className="mt-0.5 text-[10.5px] leading-snug text-muted">2-hour area forecast, not an observation or street-level prediction.</p>
        </>
      ) : (
        <p className="mt-0.5 text-[11px] leading-snug text-muted">{weather.reason ?? "Forecast unavailable."}</p>
      )}
    </div>
  );
}
