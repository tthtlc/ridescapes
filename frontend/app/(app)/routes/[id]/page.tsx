"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  ArrowLeft,
  ArrowUpRight,
  CalendarClock,
  Download,
  FileJson,
  Flag,
  Lamp,
  MapPin,
  Mountain,
  Route as RouteIcon,
  ShieldQuestion,
  TriangleAlert,
} from "lucide-react";
import { apiFetch, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { ROUTE_KINDS, SECTION_KIND_LABELS, evidenceMeta, statusLabel } from "@/lib/evidence";
import { formatDistance, formatDurationRange, formatTime } from "@/lib/format";
import type {
  LightingEvidence,
  ReportCategory,
  RouteDetail,
  RouteSection,
  WeatherPreview,
} from "@/lib/types";
import { MapView, type MapLine, type MapPoint } from "@/components/MapView";
import { ElevationChart } from "@/components/ElevationChart";
import { EvidenceBadge, EvidenceSwatch, RouteRibbon } from "@/components/evidence";
import { CategoryBadges, EvidenceSummary, MetricPlate, RouteKindChip, StopsList } from "@/components/routes";
import {
  Button,
  ButtonLink,
  Checkbox,
  ErrorNote,
  Field,
  Notice,
  PageHeader,
  Select,
  Skeleton,
  Textarea,
} from "@/components/ui";
import { cn } from "@/lib/cn";

export default function RouteDetailPage() {
  const params = useParams<{ id: string }>();
  const id = params.id;
  const queryClient = useQueryClient();
  const { user } = useAuth();
  const [selectedSection, setSelectedSection] = useState<number | null>(null);
  const [reportOpen, setReportOpen] = useState(false);

  const routeQuery = useQuery({
    queryKey: ["route", id],
    queryFn: () => apiFetch<RouteDetail>(`/api/v1/routes/${id}`, { auth: false }),
    enabled: !!id,
  });
  const weatherQuery = useQuery({
    queryKey: ["route-weather", id],
    queryFn: () => apiFetch<WeatherPreview & { disclaimer: string }>(`/api/v1/routes/${id}/weather-preview`, { auth: false }),
    enabled: !!id,
  });
  const lightingQuery = useQuery({
    queryKey: ["route-lighting", id],
    queryFn: () => apiFetch<LightingEvidence>(`/api/v1/routes/${id}/lighting-evidence`, { auth: false }),
    enabled: !!id,
  });
  const categoriesQuery = useQuery({
    queryKey: ["report-categories"],
    queryFn: () => apiFetch<{ items: ReportCategory[] }>("/api/v1/reports/categories", { auth: false }),
    enabled: reportOpen,
  });

  const route = routeQuery.data;
  const lighting = lightingQuery.data ?? route?.lighting_evidence;
  const mapLines = useMemo<MapLine[]>(() => {
    if (!route) return [];
    const sections = route.sections.length
      ? route.sections
      : [{ sequence: 1, name: "Route line", source_category: "product_estimate", evidence_status: "unverified", geometry: route.geometry } as RouteSection];
    return sections
      .filter((section) => !!section.geometry)
      .map((section, index) => ({
        id: `section-${section.sequence}-${index}`,
        coords: section.geometry!.coordinates,
        colour: evidenceMeta(section.source_category).mapColour,
        weight: selectedSection === section.sequence ? 6 : 4.5,
        dashArray: section.source_category === "product_estimate" ? "7 5" : undefined,
        title: section.name,
        popup: `${evidenceMeta(section.source_category).label} · ${statusLabel(section.evidence_status)}`,
      }));
  }, [route, selectedSection]);
  const mapPoints = useMemo<MapPoint[]>(() => {
    if (!route) return [];
    return route.stops
      .filter((stop) => stop.location)
      .map((stop) => ({
        id: stop.id,
        lat: stop.location!.coordinates[1],
        lng: stop.location!.coordinates[0],
        title: `${stop.sequence}. ${stop.title}`,
        colour: ROUTE_KINDS[route.kind].mapColour,
        description: stop.stopping_guidance ?? stop.description ?? undefined,
      }));
  }, [route]);

  if (routeQuery.isLoading) {
    return <RouteSkeleton />;
  }
  if (routeQuery.isError || !route) {
    return (
      <div>
        <ErrorNote error={routeQuery.error} />
        <div className="mt-4">
          <ButtonLink href="/explore" variant="secondary">
            <ArrowLeft size={15} aria-hidden /> Back to the map
          </ButtonLink>
        </div>
      </div>
    );
  }

  const kindMeta = ROUTE_KINDS[route.kind];
  const playerHref = route.kind === "heritage" ? `/heritage/${route.id}` : route.kind === "nature" ? `/nature/${route.id}` : null;
  const durationRange = formatDurationRange(route.estimated_duration_min_low, route.estimated_duration_min_high);
  const mappedCoverage = route.mapped_cycling_path_coverage_pct ?? route.route_card?.mapped_cycling_path_coverage_pct ?? null;

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-3 text-[11.5px] text-muted">
        <Link href="/explore" className="flex items-center gap-1 hover:text-ink">
          <ArrowLeft size={13} aria-hidden /> Map explorer
        </Link>
        <span aria-hidden>/</span>
        <span>{kindMeta.short}</span>
        <span aria-hidden>/</span>
        <span className="truncate">{route.title}</span>
      </div>
      <div className="grid gap-6 pb-5 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="min-w-0">
          <h1 className="page-title max-w-[18ch]">{route.title}</h1>
          <p className="mt-3 max-w-[72ch] text-[15px] leading-relaxed text-ink-soft">{route.summary}</p>
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <RouteKindChip kind={route.kind} />
            {route.is_demo ? <span className="chip chip-ochre">Demo fixture</span> : null}
            <span className="chip">Version {route.route_version_id.slice(0, 8)}</span>
            {route.published_at ? <span className="chip">Published {new Date(route.published_at).toLocaleDateString("en-SG")}</span> : null}
            {playerHref ? (
              <ButtonLink href={playerHref} size="sm" variant="secondary">
                Open {route.kind === "heritage" ? "heritage player" : "nature route"} <ArrowUpRight size={13} aria-hidden />
              </ButtonLink>
            ) : null}
          </div>
        </div>
        <aside className="min-w-0 border border-rule bg-surface p-3">
          <p className="flex items-center gap-1.5 text-[12px] font-semibold text-ink">
            <ShieldQuestion size={14} aria-hidden /> Review before departure
          </p>
          <ul className="mt-2 space-y-1.5 text-[11.5px] leading-snug text-muted">
            {(route.route_card?.checks ?? [
              "Check current signs, closures and no-riding or dismount instructions.",
              "Review unverified sections and decide whether they suit your group.",
            ]).map((check) => (
              <li key={check} className="flex gap-2">
                <span className="mt-[3px] block h-1.5 w-1.5 flex-none rounded-full bg-ink" aria-hidden />
                {check}
              </li>
            ))}
          </ul>
          <div className="mt-3 border-t border-rule pt-2">
            <p className="text-[11px] leading-snug text-muted">
              This route card is a planning aid. It is not a safety, accessibility or lighting assessment.
            </p>
          </div>
        </aside>
      </div>

      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_320px]">
        <div className="min-w-0 space-y-5">
          <div className="border border-rule bg-surface">
            <div className="p-4">
              <RouteRibbon
                sections={route.sections}
                stops={route.stops}
                geometry={route.geometry}
                colour={kindMeta.colour}
                height={108}
                onSelectSection={setSelectedSection}
                selectedSection={selectedSection}
              />
              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-rule pt-2">
                <CategoryBadges sections={route.sections} />
                <span className="text-[11px] text-muted">Click a band segment to highlight its evidence section.</span>
              </div>
            </div>
            <MetricPlate
              items={[
                { label: "Distance", value: formatDistance(route.distance_m) },
                { label: "Planning time", value: durationRange, note: "Range, not a target" },
                {
                  label: "Mapped coverage",
                  value: mappedCoverage == null ? "Unverified" : `${mappedCoverage.toFixed(1)}%`,
                  note: "Official line presence only",
                },
                {
                  label: "Ascent",
                  value: route.elevation?.available ? `${route.elevation.ascent_m ?? "—"} m` : "Unavailable",
                  note: "DEM surface estimate",
                },
                {
                  label: "Unverified sections",
                  value: route.route_card?.unverified_connector_count ?? route.sections.filter((section) => section.unverified).length,
                  note: "Read before departing",
                },
              ]}
            />
          </div>

          <div className="grid gap-4">
            <div className="map-shell">
              <MapView
                lines={mapLines}
                points={mapPoints}
                className="h-[340px] w-full"
                fit
                ariaLabel={`Map of ${route.title}`}
                showScale
              />
            </div>
            <div className="border border-rule bg-surface p-4">
              <h2 className="section-title">Elevation and terrain</h2>
              <p className="mt-1 text-[12px] leading-snug text-muted">
                {route.elevation?.available
                  ? `${route.elevation.source ?? "DEM"} · ${route.elevation.confidence ?? "unknown"} confidence · ${route.elevation.sample_date ?? "sample date unavailable"}`
                  : "No elevation profile stored. Request one from the elevation API when the DEM service is available."}
              </p>
              <div className="mt-2">
                <ElevationChart result={route.elevation} />
              </div>
            </div>
          </div>

          <div>
            <div className="mb-2 flex items-end justify-between gap-2 border-t border-rule pt-3">
              <h2 className="section-title">Stops</h2>
              <span className="text-[11px] text-muted">{route.stops.length} listed</span>
            </div>
            <StopsList stops={route.stops} />
          </div>

          <div>
            <div className="mb-2 flex items-end justify-between gap-2 border-t border-rule pt-3">
              <h2 className="section-title">Route sections</h2>
              <span className="text-[11px] text-muted">Evidence band order</span>
            </div>
            {route.sections.length ? (
              <div className="border-t border-rule">
                {route.sections.map((section) => {
                  const meta = evidenceMeta(section.source_category);
                  const active = selectedSection === section.sequence;
                  return (
                    <div
                      key={section.id}
                      className={cn("grid grid-cols-[auto_minmax(0,1fr)_auto] gap-3 border-b border-rule py-3", active && "bg-panel/55")}
                    >
                      <span className="data-num mt-0.5 text-[11px] font-semibold text-muted">{section.sequence}</span>
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-[13.5px] font-semibold text-ink">{section.name}</span>
                          <EvidenceBadge category={section.source_category} status={section.evidence_status} compact />
                          <span className="text-[11px] text-muted">{SECTION_KIND_LABELS[section.section_kind] ?? section.section_kind}</span>
                        </div>
                        {section.notes ? <p className="mt-1 text-[12px] leading-relaxed text-muted">{section.notes}</p> : null}
                        <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[10.5px] text-muted">
                          <span>{formatDistance(section.distance_m)}</span>
                          {section.source_segment_ids?.length ? <span>{section.source_segment_ids.length} source feature{section.source_segment_ids.length === 1 ? "" : "s"}</span> : null}
                          {section.unverified ? <span>Requires review</span> : null}
                        </div>
                      </div>
                      <div className="flex flex-col items-end gap-1">
                        <span className="h-2 w-8 rounded-[1px]" style={{ background: meta.colour }} aria-hidden />
                        <Link href="#evidence" className="link-underline text-[10.5px] text-muted">
                          Evidence
                        </Link>
                      </div>
                    </div>
                  );
                })}
              </div>
            ) : (
              <p className="border-t border-rule py-3 text-[12.5px] text-muted">No section-level evidence is published yet.</p>
            )}
          </div>

          <section id="evidence" className="scroll-mt-24">
            <div className="mb-2 flex items-end justify-between gap-2 border-t border-rule pt-3">
              <h2 className="section-title">Evidence and sources</h2>
              <span className="text-[11px] text-muted">{route.evidence.length} source records</span>
            </div>
            {route.evidence.length ? (
              <div className="border-t border-rule">
                {route.evidence.map((item) => (
                  <div key={item.id} className="border-b border-rule py-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <EvidenceBadge category={item.evidence_category} status={item.evidence_status} compact />
                      <span className="text-[13px] font-semibold text-ink">{item.title}</span>
                      {item.confidence ? <span className="chip">Confidence {item.confidence}</span> : null}
                    </div>
                    {item.description ? <p className="mt-1 max-w-[78ch] text-[12px] leading-relaxed text-ink-soft">{item.description}</p> : null}
                    <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-muted">
                      {item.source_url ? (
                        <a href={item.source_url} target="_blank" rel="noreferrer" className="link-underline font-medium text-ink-soft">
                          Open source
                        </a>
                      ) : null}
                      {item.dataset_version ? <span>Dataset version {item.dataset_version}</span> : null}
                      {item.verified_at ? <span>Verified {new Date(item.verified_at).toLocaleDateString("en-SG")}</span> : null}
                      {item.limitations ? <span className="max-w-[75ch]">{item.limitations}</span> : null}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="border-t border-rule py-3 text-[12.5px] text-muted">No evidence sources are attached to this route.</p>
            )}
          </section>

          <section>
            <div className="mb-2 flex items-end justify-between gap-2 border-t border-rule pt-3">
              <h2 className="section-title">Report an issue</h2>
              <button
                type="button"
                className="link-underline flex items-center gap-1 text-[12px] font-semibold text-ink-soft"
                onClick={() => setReportOpen((open) => !open)}
                aria-expanded={reportOpen}
              >
                <Flag size={13} aria-hidden /> {reportOpen ? "Close" : "Open report form"}
              </button>
            </div>
            {reportOpen ? (
              <ReportForm
                route={route}
                categories={categoriesQuery.data?.items ?? []}
                signedIn={!!user}
                onSubmitted={() => {
                  void queryClient.invalidateQueries({ queryKey: ["route", id] });
                }}
              />
            ) : (
              <p className="border-t border-rule py-2 text-[12px] leading-relaxed text-muted">
                Reports are linked to a route section, kept in a moderation queue, and published only when verified.
                Reporter identity is not exposed publicly.
              </p>
            )}
          </section>
        </div>

        <aside className="min-w-0 space-y-4">
          <div className="border border-rule bg-surface p-3">
            <h2 className="section-title text-[16px]">Route card</h2>
            <dl className="mt-2 grid grid-cols-2 gap-x-3 gap-y-2 text-[12px]">
              <div>
                <dt className="data-label">Distance</dt>
                <dd className="data-num mt-0.5 text-[17px] font-semibold">{formatDistance(route.distance_m)}</dd>
              </div>
              <div>
                <dt className="data-label">Planning time</dt>
                <dd className="data-num mt-0.5 text-[17px] font-semibold">{durationRange}</dd>
              </div>
              <div>
                <dt className="data-label">Unverified links</dt>
                <dd className="data-num mt-0.5 text-[17px] font-semibold">{route.route_card?.unverified_connector_count ?? route.sections.filter((section) => section.unverified).length}</dd>
              </div>
              <div>
                <dt className="data-label">Stops</dt>
                <dd className="data-num mt-0.5 text-[17px] font-semibold">{route.stops.length}</dd>
              </div>
            </dl>
            <div className="mt-3 border-t border-rule pt-2">
              <EvidenceSummary summary={route.evidence_summary} />
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <a
                href={`/api/v1/routes/${route.id}/gpx`}
                className="btn btn-secondary min-h-[36px] px-2.5 py-1.5 text-[11.5px]"
                download
              >
                <Download size={13} aria-hidden /> GPX
              </a>
              <a
                href={`/api/v1/routes/${route.id}/geojson`}
                className="btn btn-secondary min-h-[36px] px-2.5 py-1.5 text-[11.5px]"
                download
              >
                <FileJson size={13} aria-hidden /> GeoJSON
              </a>
              <a
                href={`/api/v1/routes/${route.id}/offline-package`}
                className="btn btn-secondary min-h-[36px] px-2.5 py-1.5 text-[11.5px]"
              >
                <Download size={13} aria-hidden /> Offline JSON
              </a>
            </div>
            <p className="mt-2 text-[10.5px] leading-snug text-muted">
              Offline packages include text and public imagery references; heritage audio remains gated by a stop
              unlock.
            </p>
          </div>

          <div className="border border-rule bg-surface p-3">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <Lamp size={15} className="text-ochre" aria-hidden /> Mapped-lamp proximity
            </h2>
            <p className="mt-1 text-[11.5px] leading-snug text-muted">
              {lighting?.disclaimer ?? "Not lighting coverage."}
            </p>
            {lighting?.sources?.map((source) => (
              <div key={source.source} className="mt-2 border-t border-rule pt-1.5">
                <p className="flex items-center justify-between gap-2 text-[11.5px] font-semibold">
                  <span>{source.label}</span>
                  <span className="font-normal text-muted">{source.available ? "available" : "unavailable"}</span>
                </p>
                {source.mapped_lamp_proximity_coverage?.map((item) => (
                  <div key={item.radius_m} className="mt-0.5 flex items-center justify-between text-[10.5px] text-muted">
                    <span>{item.radius_m} m</span>
                    <span className="data-num font-semibold text-ink-soft">{item.percentage}%</span>
                  </div>
                ))}
              </div>
            ))}
          </div>

          <div className="border border-rule bg-surface p-3">
            <h2 className="flex items-center gap-2 text-[14px] font-semibold">
              <CalendarClock size={15} className="text-ochre" aria-hidden /> Forecast
            </h2>
            {weatherQuery.isLoading ? (
              <Skeleton className="mt-2 h-10 w-full" />
            ) : weatherQuery.data?.available ? (
              <>
                <p className="mt-1 text-[12px] text-ink-soft">
                  {weatherQuery.data.area} · {weatherQuery.data.forecast} · until {formatTime(weatherQuery.data.valid_period?.end)}
                </p>
                <p className="mt-1 text-[10.5px] leading-snug text-muted">
                  {weatherQuery.data.disclaimer ?? "Forecast only, not an observation."}
                </p>
              </>
            ) : (
              <p className="mt-1 text-[11px] leading-snug text-muted">{weatherQuery.data?.reason ?? "Forecast unavailable."}</p>
            )}
          </div>

          <div className="border border-rule bg-panel/40 p-3">
            <p className="flex items-start gap-2 text-[11.5px] leading-relaxed text-muted">
              <TriangleAlert size={14} className="mt-0.5 flex-none text-warning" aria-hidden />
              This page never establishes that a path is safe, accessible or lit. It shows the sources, review states
              and estimates behind the line.
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}

function ReportForm({
  route,
  categories,
  signedIn,
  onSubmitted,
}: {
  route: RouteDetail;
  categories: ReportCategory[];
  signedIn: boolean;
  onSubmitted: () => void;
}) {
  const [category, setCategory] = useState(categories[0]?.slug ?? "obstruction");
  const [sectionId, setSectionId] = useState(route.sections[0]?.id ?? "");
  const [description, setDescription] = useState("");
  const [isPublic, setIsPublic] = useState(false);
  const [submitted, setSubmitted] = useState<string | null>(null);
  const mutation = useMutation({
    mutationFn: async () => {
      const section = route.sections.find((item) => item.id === sectionId) ?? route.sections[0];
      return apiFetch<{ id: string; status: string }>("/api/v1/reports", {
        method: "POST",
        body: {
          category_slug: category,
          target_type: "route_section",
          target_id: sectionId,
          description,
          is_public: isPublic,
        },
      });
    },
    onSuccess: (data) => {
      setSubmitted(data.id);
      onSubmitted();
    },
  });
  if (!route.sections.length) {
    return <p className="border-t border-rule py-2 text-[12px] text-muted">This route has no section to link a report to.</p>;
  }
  if (!signedIn) {
    return (
      <div className="border-t border-rule py-3">
        <p className="text-[12px] text-muted">Sign in to submit a path report. Reports are linked to a route section and moderated.</p>
        <ButtonLink href="/login" variant="secondary" size="sm" className="mt-2">
          Sign in to report
        </ButtonLink>
      </div>
    );
  }
  if (submitted) {
    return (
      <Notice tone="success" title="Report submitted" className="mt-2">
        Report {submitted.slice(0, 8)} is in the moderation queue. It is not public until a moderator verifies it.
      </Notice>
    );
  }
  return (
    <form
      className="border border-rule bg-surface p-3"
      onSubmit={(event) => {
        event.preventDefault();
        mutation.mutate();
      }}
    >
      <div className="grid gap-3 sm:grid-cols-2">
        <Field label="Category" htmlFor="report-category">
          <Select
            id="report-category"
            value={category}
            onChange={(event) => setCategory(event.target.value)}
          >
            {categories.map((item) => (
              <option key={item.slug} value={item.slug}>
                {item.name}
              </option>
            ))}
          </Select>
        </Field>
        <Field label="Route section" htmlFor="report-section">
          <Select id="report-section" value={sectionId} onChange={(event) => setSectionId(event.target.value)}>
            {route.sections.map((section) => (
              <option key={section.id} value={section.id}>
                {section.sequence}. {section.name}
              </option>
            ))}
          </Select>
        </Field>
      </div>
      <Field label="What did you observe?" htmlFor="report-description" className="mt-2" hint="Be specific; avoid personal information. A report is not an official inspection.">
        <Textarea
          id="report-description"
          value={description}
          onChange={(event) => setDescription(event.target.value)}
          minLength={5}
          maxLength={2000}
          required
          placeholder="e.g. A fallen branch partly blocks the path near the market."
        />
      </Field>
      <Checkbox
        className="mt-1"
        label="I understand this may be shown publicly with an approximate location after moderation"
        checked={isPublic}
        onChange={(event) => setIsPublic(event.target.checked)}
      />
      <div className="mt-2 flex items-center gap-2">
        <Button type="submit" size="sm" loading={mutation.isPending} disabled={description.trim().length < 5}>
          Submit report
        </Button>
        {mutation.isError ? <span className="text-[11.5px] text-danger">{errorMessage(mutation.error)}</span> : null}
      </div>
    </form>
  );
}

function RouteSkeleton() {
  return (
    <div className="space-y-4">
      <Skeleton className="h-4 w-40" />
      <Skeleton className="h-12 w-2/3" />
      <Skeleton className="h-5 w-5/6" />
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_320px]">
        <Skeleton className="h-[420px] w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    </div>
  );
}
